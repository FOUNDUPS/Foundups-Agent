"""Cloud Run ASGI WAVE host adapter with Clerk JWT auth and delegated 0102 tokens.

Fails closed on missing or invalid WAVE_HOST_POLICY_FILE, rejects client-asserted
identity inputs, enforces WaveEdgeGuard bounds/CORS/quotas/SSE caps, and wires
either PostgresWaveStore (TLS DSN) or SQLiteWaveStore with KitchenWaveAdapter.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import importlib
import json
import os
from pathlib import Path
import secrets
import sys
from types import MappingProxyType
from typing import Any, Callable, Dict, Mapping, Optional, Tuple
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake import (
    ClerkIntakePolicy,
    _verify_session,
)
from modules.communication.moltbot_bridge.src.kitchen_wave_adapter import (
    KitchenWaveAdapter,
)
from modules.foundups.pfmall.wave_host_kitchen import PostgresKitchenWorkflow
from modules.foundups.pfmall.wave_host_routes import register_wave_routes
from modules.infrastructure.database.src.agent_db import AgentDB
from modules.infrastructure.database.src.db_manager import DatabaseManager

_POLICY_MAX_BYTES = 32 * 1024
_ALLOWED_POLICY_KEYS = frozenset({
    "issuer", "authorized_parties", "public_key_pem", "principal_roles",
    "storage_backend", "sqlite_path", "kitchen_sqlite_path", "agent_db_path",
    "asset_base_url", "denied_storage_prefixes", "edge_policy", "bootstrap_grants",
})
_REQUIRED_POLICY_KEYS = frozenset({
    "issuer", "authorized_parties", "public_key_pem", "principal_roles", "storage_backend",
})


def _load_wave_engine() -> Mapping[str, Any]:
    """Import portable Phase 4 engine.wave modules via FRACTAL_MALL_ROOT or sibling."""
    def _import_bundle() -> Dict[str, Any]:
        return {
            name: importlib.import_module(f"engine.wave.{name}")
            for name in (
                "contracts", "access", "service", "store",
                "auth_host", "edge_guard", "attachments", "postgres_store", "kitchen",
            )
        }

    try:
        return _import_bundle()
    except ImportError:
        repo_root = Path(__file__).resolve().parents[3]
        candidates = []
        for env_key in ("FRACTAL_MALL_ROOT", "FRACTAL_MALL_WAVE_ROOT"):
            raw = os.environ.get(env_key, "").strip()
            if raw:
                candidates.append(Path(raw))
        candidates.extend([
            repo_root / "vendor" / "fractal-mall",
            repo_root.parent / "fractal-mall",
            repo_root.parent.parent / "fractal-mall",
        ])
        for candidate in candidates:
            resolved = candidate.resolve()
            if (resolved / "engine" / "wave" / "auth_host.py").is_file():
                if str(resolved) not in sys.path:
                    sys.path.insert(0, str(resolved))
                return _import_bundle()
        raise ImportError("Unable to locate Phase 4 engine/wave modules; set FRACTAL_MALL_ROOT.")


_WAVE = _load_wave_engine()
_CONTRACTS = _WAVE["contracts"]
_ACCESS = _WAVE["access"]
_SERVICE = _WAVE["service"]
_STORE = _WAVE["store"]
_AUTH_HOST = _WAVE["auth_host"]
_EDGE_GUARD = _WAVE["edge_guard"]
_ATTACHMENTS = _WAVE["attachments"]
_POSTGRES = _WAVE["postgres_store"]
_KITCHEN = _WAVE["kitchen"]


class ClerkAuthError(Exception):
    """Raised when Clerk RS256 session authentication fails (HTTP 401)."""


@dataclass(frozen=True, slots=True)
class ClerkWaveAuthPolicy:
    """Server-side Clerk RS256 auth + verified principal-to-role allowlist."""

    clerk_policy: ClerkIntakePolicy
    principal_roles: Mapping[str, str]
    _roles: MappingProxyType = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if type(self.clerk_policy) is not ClerkIntakePolicy:
            raise ValueError("invalid_clerk_wave_auth_policy")
        if not isinstance(self.principal_roles, Mapping) or not self.principal_roles:
            raise ValueError("invalid_clerk_wave_auth_policy")
        cleaned: Dict[str, str] = {}
        for principal, role in self.principal_roles.items():
            if (
                type(principal) is not str
                or not _CONTRACTS.PARTICIPANT_ID_RE.match(principal)
                or type(role) is not str
                or role not in _CONTRACTS.ALLOWED_ROLES
            ):
                raise ValueError("invalid_clerk_wave_auth_policy")
            cleaned[principal] = role
        object.__setattr__(self, "_roles", MappingProxyType(cleaned))

    def role_for(self, principal_id: str) -> Optional[str]:
        return self._roles.get(principal_id)

    def owner_principals(self) -> Tuple[str, ...]:
        return tuple(p for p, r in self._roles.items() if r == "owner")

    def authenticate(self, headers: Mapping[str, Any]) -> Tuple[str, str, str]:
        """Verify RS256 Clerk JWT and resolve allowlisted principal + role + sid."""
        ctx = _verify_session(dict(headers), self.clerk_policy)
        if not ctx.authenticated or not ctx.requester_handle:
            raise ClerkAuthError("not_authorized")
        role = self._roles.get(ctx.requester_handle)
        if role is None:
            raise _CONTRACTS.WaveAuthDenied("Access denied or resource unavailable.")
        return ctx.requester_handle, role, _extract_verified_sid(headers, self.clerk_policy)


def _extract_verified_sid(headers: Mapping[str, Any], policy: ClerkIntakePolicy) -> str:
    auth_vals = [v for k, v in headers.items() if k.lower() == "authorization"]
    if len(auth_vals) != 1 or type(auth_vals[0]) is not str:
        return "sess_verified"
    token = auth_vals[0].split(" ", 1)[1]
    import jwt

    claims = jwt.decode(
        token, key=policy._public_key, algorithms=["RS256"],
        issuer=policy.issuer, leeway=0, options={"verify_aud": False},
    )
    sid = claims.get("sid")
    return sid if isinstance(sid, str) and sid else "sess_verified"


@dataclass
class WaveHostRuntime:
    """Server-owned WAVE runtime bundle attached to FastAPI app.state.wave_host."""

    auth_policy: ClerkWaveAuthPolicy
    store: Any
    access: Any
    service: Any
    edge_guard: Any
    delegated_authority: Any
    attachments: Any
    attachment_scanner: Any
    kitchen: KitchenWaveAdapter
    storage_backend: str
    asset_base_url: str
    denied_prefixes: Tuple[str, ...]


def _unique_fields(pairs: list) -> dict:
    out = {}
    for key, val in pairs:
        if key in out:
            raise ValueError("duplicate_configuration_field")
        out[key] = val
    return out


def _load_policy_config() -> Dict[str, Any]:
    raw_path = os.environ.get("WAVE_HOST_POLICY_FILE", "")
    if not raw_path:
        raise ValueError("missing_policy_path")
    path = Path(raw_path)
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError("invalid_policy_file")
    with path.open("rb") as handle:
        raw = handle.read(_POLICY_MAX_BYTES + 1)
    if not raw or len(raw) > _POLICY_MAX_BYTES:
        raise ValueError("invalid_policy_size")
    parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
    if type(parsed) is not dict:
        raise ValueError("invalid_policy_object")
    if not _REQUIRED_POLICY_KEYS.issubset(parsed.keys()) or not set(parsed.keys()).issubset(_ALLOWED_POLICY_KEYS):
        raise ValueError("invalid_policy_keys")
    if type(parsed["authorized_parties"]) is not list or not parsed["authorized_parties"]:
        raise ValueError("invalid_authorized_parties")
    if parsed["storage_backend"] not in ("sqlite", "postgres"):
        raise ValueError("invalid_storage_backend")
    return parsed


def _secret_from_env(env_key: str, *, min_len: int) -> bytes:
    raw = os.environ.get(env_key)
    if raw is None:
        return secrets.token_bytes(32)
    encoded = raw.encode("utf-8")
    if len(encoded) < min_len:
        raise ValueError("invalid_secret_length")
    return encoded


def create_wave_app(
    *,
    postgres_connection_factory: Optional[Callable[[], Any]] = None,
    attachment_scanner: Optional[Any] = None,
) -> FastAPI:
    """WAVE host; uploads require an explicitly supplied server-owned scanner.

    Structural validation is not a malware scan. The default CLI factory leaves
    uploads unavailable; a qualified integration may inject AttachmentScannerPort.
    """
    try:
        if attachment_scanner is not None and not callable(getattr(attachment_scanner, "scan", None)):
            raise ValueError("invalid_attachment_scanner")
        cfg = _load_policy_config()
        clerk_policy = ClerkIntakePolicy(cfg["issuer"], tuple(cfg["authorized_parties"]), cfg["public_key_pem"])
        auth_policy = ClerkWaveAuthPolicy(clerk_policy=clerk_policy, principal_roles=cfg["principal_roles"])

        raw_prefixes = cfg.get("denied_storage_prefixes", ["gotjunk_"])
        if type(raw_prefixes) is not list or any(type(p) is not str for p in raw_prefixes):
            raise ValueError("invalid_denied_prefixes")
        denied_prefixes = tuple(dict.fromkeys(["gotjunk_", *raw_prefixes]))

        edge_cfg = cfg.get("edge_policy", {})
        if type(edge_cfg) is not dict:
            raise ValueError("invalid_edge_policy")
        edge_policy = _EDGE_GUARD.WaveEdgePolicy(
            allowed_origins=tuple(edge_cfg.get("allowed_origins", cfg["authorized_parties"])),
            require_tls=edge_cfg.get("require_tls", True),
            trusted_proxy=edge_cfg.get("trusted_proxy", False),
            max_body_bytes=edge_cfg.get("max_body_bytes", 256 * 1024),
            max_history_limit=edge_cfg.get("max_history_limit", 200),
            max_ot_catchup=edge_cfg.get("max_ot_catchup", _CONTRACTS.MAX_OT_LAG),
            rate_limit_requests=edge_cfg.get("rate_limit_requests", 120),
            rate_limit_window_seconds=edge_cfg.get("rate_limit_window_seconds", 60),
            max_streams_per_principal=edge_cfg.get("max_streams_per_principal", 4),
            max_total_streams=edge_cfg.get("max_total_streams", 256),
        )

        storage_backend = cfg["storage_backend"]
        owners = auth_policy.owner_principals() or ("012",)
        if storage_backend == "postgres":
            dsn = _POSTGRES.validate_postgres_dsn(os.environ["WAVE_POSTGRES_DSN"], require_tls=True)
            store = _POSTGRES.PostgresWaveStore(
                dsn, connection_factory=postgres_connection_factory, require_tls=True, denied_prefixes=denied_prefixes
            )
            workflow: Any = PostgresKitchenWorkflow(
                store, wave_modules=_WAVE, authorized_direction_principals=owners
            )
        else:
            sqlite_path = cfg.get("sqlite_path")
            if type(sqlite_path) is not str or not sqlite_path.strip():
                raise ValueError("missing_sqlite_path")
            kitchen_path = cfg.get("kitchen_sqlite_path") or str(Path(sqlite_path).with_name("kitchen_wave.sqlite"))
            store = _STORE.SQLiteWaveStore(sqlite_path, denied_prefixes=denied_prefixes)
            workflow = _KITCHEN.KitchenWaveWorkflow(kitchen_path, authorized_direction_principals=owners)

        agent_db_path = cfg.get("agent_db_path")
        if agent_db_path is not None:
            if type(agent_db_path) is not str or not agent_db_path.strip():
                raise ValueError("invalid_agent_db_path")
            os.environ["FOUNDUPS_DB_PATH"] = agent_db_path
            DatabaseManager.reset_for_tests()
        agent_db = AgentDB()

        access = _ACCESS.WaveAccessController(store=store)
        service = _SERVICE.WaveService(store, access)
        edge_guard = _EDGE_GUARD.WaveEdgeGuard(edge_policy)
        delegated_authority = _AUTH_HOST.DelegatedAgentTokenAuthority(
            _secret_from_env("WAVE_AGENT_TOKEN_SECRET", min_len=32)
        )
        asset_base_url = str(cfg.get("asset_base_url") or "https://assets.invalid")
        if urlsplit(asset_base_url).netloc.lower() in {urlsplit(o).netloc.lower() for o in cfg["authorized_parties"]}:
            raise ValueError("asset_origin_must_be_distinct")
        attachments = _ATTACHMENTS.AttachmentQuarantinePipeline(
            signing_secret=_secret_from_env("WAVE_ATTACHMENT_SIGNING_SECRET", min_len=16),
            app_origins=tuple(cfg["authorized_parties"]),
            max_bytes=min(edge_policy.max_body_bytes, _CONTRACTS.MAX_ATTACHMENT_BYTES),
        )
        kitchen = KitchenWaveAdapter(
            workflow=workflow, agent_db=agent_db, foundup_id="kitchen",
            principal_id=owners[0], denied_prefixes=denied_prefixes,
        )

        for grant in cfg.get("bootstrap_grants", ()):
            access.grant(
                principal_id=grant["principal_id"], tenant_id=grant["tenant_id"],
                wavelet_uri=grant["wavelet_uri"], role=grant["role"],
                ttl_seconds=grant.get("ttl_seconds", _CONTRACTS.MAX_GRANT_SECONDS),
                resource_owner_tenant=grant.get("resource_owner_tenant"),
            )
    except Exception:
        raise RuntimeError("wave_host_configuration_invalid") from None

    runtime = WaveHostRuntime(
        auth_policy=auth_policy, store=store, access=access, service=service,
        edge_guard=edge_guard, delegated_authority=delegated_authority,
        attachments=attachments, attachment_scanner=attachment_scanner,
        kitchen=kitchen, storage_backend=storage_backend,
        asset_base_url=asset_base_url, denied_prefixes=denied_prefixes,
    )
    app = FastAPI(title="FoundUps WAVE Host", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.wave_host = runtime
    register_wave_routes(app, runtime, wave_modules=_WAVE, clerk_auth_error=ClerkAuthError)

    @app.get("/healthz")
    def healthz() -> JSONResponse:
        return JSONResponse(
            {"status": "ready", "storage_backend": runtime.storage_backend},
            headers={**runtime.edge_guard.security_headers(), "Cache-Control": "no-store"},
        )

    return app


__all__ = [
    "ClerkAuthError", "ClerkWaveAuthPolicy",
    "PostgresKitchenWorkflow", "WaveHostRuntime", "create_wave_app",
]
