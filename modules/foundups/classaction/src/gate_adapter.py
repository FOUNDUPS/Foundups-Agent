"""Attorney-entry and gate adapter reusing foundups.com ClerkIntakePolicy.

Separates:
  - GATE_MODE=POC_TRANSPARENT: public-approved docs & synthetic demo only; no restricted bypass.
  - GATE_MODE=ZERO_TRUST_ENFORCED: RS256 Clerk token verification, counsel entitlement,
    cross-case isolation, revocation check, and fail-closed on missing config.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, FrozenSet, Optional, Set
from urllib.parse import urlsplit

from modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake import (
    ClerkIntakePolicy,
    _verify_session,
)

ALLOWED_RETURN_PREFIXES = (
    "/member/",
    "/member/foundup.html",
    "/f/classaction",
    "/classaction/",
)


class GateMode(str, Enum):
    POC_TRANSPARENT = "POC_TRANSPARENT"
    ZERO_TRUST_ENFORCED = "ZERO_TRUST_ENFORCED"


class GateEnvironment(str, Enum):
    LOCAL_DEMO = "local_demo"
    PREVIEW = "preview"
    PRODUCTION = "production"


def validate_allowlisted_return_route(candidate: Optional[str]) -> Optional[str]:
    """Allow only same-origin relative return paths without credentials or query tokens."""
    if not candidate or type(candidate) is not str:
        return None
    stripped = candidate.strip()
    if not stripped.startswith("/") or stripped.startswith("//"):
        return None
    parsed = urlsplit(stripped)
    if parsed.scheme or parsed.netloc or parsed.username or parsed.password:
        return None
    low_query = parsed.query.lower()
    for forbidden_token in ("token=", "bearer=", "session=", "secret=", "key=", "email=", "ssn="):
        if forbidden_token in low_query:
            return None
    if not any(parsed.path == prefix or parsed.path.startswith(prefix) for prefix in ALLOWED_RETURN_PREFIXES):
        return None
    return parsed.path + (f"?{parsed.query}" if parsed.query else "")


@dataclass
class RevocationStore:
    """In-memory revocation ledger (Stage 2 scaffold; live DB adapter required in Stage 3)."""

    revoked_handles: Set[str] = field(default_factory=set)

    def revoke(self, requester_handle: str) -> None:
        self.revoked_handles.add(requester_handle)

    def is_revoked(self, requester_handle: str) -> bool:
        return requester_handle in self.revoked_handles


@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    reason: str
    gate_mode: GateMode
    simulated: bool = False
    requester_handle: Optional[str] = None
    resource_visibility: str = "PUBLIC_APPROVED"
    case_scope: Optional[str] = None


class ClassActionGateAdapter:
    """Authorizes requests against visibility class, case scope, and existing Clerk gate."""

    def __init__(
        self,
        *,
        mode: GateMode,
        environment: GateEnvironment,
        clerk_policy: Optional[ClerkIntakePolicy] = None,
        counsel_entitlements: Optional[Dict[str, FrozenSet[str]]] = None,
        revocation_store: Optional[RevocationStore] = None,
    ) -> None:
        if environment == GateEnvironment.PRODUCTION and mode == GateMode.POC_TRANSPARENT:
            raise ValueError("production_rejects_poc_transparent_mode")
        self.mode = mode
        self.environment = environment
        self.clerk_policy = clerk_policy
        self.counsel_entitlements: Dict[str, FrozenSet[str]] = dict(counsel_entitlements or {})
        self.revocation_store = revocation_store or RevocationStore()

    def authorize(
        self,
        *,
        visibility_class: str,
        case_scope: Optional[str],
        headers: Optional[Dict[str, str]] = None,
        client_flags: Optional[Dict[str, object]] = None,
    ) -> AccessDecision:
        """Evaluate access fail-closed. Client flags never influence authorization."""
        _ = client_flags  # Client-side flags/params are untrusted and explicitly ignored.

        if visibility_class == "PUBLIC_APPROVED":
            return AccessDecision(
                allowed=True,
                reason="public_approved_resource",
                gate_mode=self.mode,
                simulated=(self.mode == GateMode.POC_TRANSPARENT),
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        if visibility_class == "SYNTHETIC_DEMO":
            if self.environment == GateEnvironment.PRODUCTION:
                return AccessDecision(
                    allowed=False,
                    reason="synthetic_demo_disabled_in_production",
                    gate_mode=self.mode,
                    simulated=False,
                    resource_visibility=visibility_class,
                    case_scope=case_scope,
                )
            return AccessDecision(
                allowed=True,
                reason="synthetic_demo_walkthrough",
                gate_mode=self.mode,
                simulated=True,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        if visibility_class == "QUARANTINED":
            return AccessDecision(
                allowed=False,
                reason="quarantined_proposals_never_exposed_through_public_or_member_gate",
                gate_mode=self.mode,
                simulated=False,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        if visibility_class != "RESTRICTED_COUNSEL":
            return AccessDecision(
                allowed=False,
                reason="unknown_visibility_fail_closed",
                gate_mode=self.mode,
                simulated=False,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        # RESTRICTED_COUNSEL never bypasses in POC_TRANSPARENT!
        if self.mode == GateMode.POC_TRANSPARENT:
            return AccessDecision(
                allowed=False,
                reason="poc_transparent_denies_real_restricted_assets",
                gate_mode=self.mode,
                simulated=True,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        if self.clerk_policy is None:
            return AccessDecision(
                allowed=False,
                reason="missing_clerk_policy_fail_closed",
                gate_mode=self.mode,
                simulated=False,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        ctx = _verify_session(dict(headers or {}), self.clerk_policy)
        if not ctx.authenticated or not ctx.requester_handle:
            return AccessDecision(
                allowed=False,
                reason="not_authorized",
                gate_mode=self.mode,
                simulated=False,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        if self.revocation_store.is_revoked(ctx.requester_handle):
            return AccessDecision(
                allowed=False,
                reason="counsel_access_revoked",
                gate_mode=self.mode,
                simulated=False,
                requester_handle=ctx.requester_handle,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        allowed_cases = self.counsel_entitlements.get(ctx.requester_handle)
        if not allowed_cases:
            return AccessDecision(
                allowed=False,
                reason="counsel_entitlement_missing",
                gate_mode=self.mode,
                simulated=False,
                requester_handle=ctx.requester_handle,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        if case_scope and case_scope != "shared" and case_scope not in allowed_cases:
            return AccessDecision(
                allowed=False,
                reason="cross_case_scope_denied",
                gate_mode=self.mode,
                simulated=False,
                requester_handle=ctx.requester_handle,
                resource_visibility=visibility_class,
                case_scope=case_scope,
            )

        return AccessDecision(
            allowed=True,
            reason="counsel_authorized",
            gate_mode=self.mode,
            simulated=False,
            requester_handle=ctx.requester_handle,
            resource_visibility=visibility_class,
            case_scope=case_scope,
        )

