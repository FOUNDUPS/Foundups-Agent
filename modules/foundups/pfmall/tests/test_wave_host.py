"""Contract tests for Cloud Run WAVE host adapter (wave_host.py + wave_host_routes.py)."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import time
from typing import Any, Dict, Optional
import zlib

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import jwt
import pytest

try:
    from modules.foundups.pfmall.wave_host import (
        _ATTACHMENTS,
        _POSTGRES,
        create_wave_app,
    )
    from modules.infrastructure.database.src.db_manager import DatabaseManager
except ImportError as exc:
    pytest.skip(f"Portable engine/wave modules unavailable: {exc}", allow_module_level=True)

ISSUER = "https://clerk.test.example.com"
ORIGIN = "https://foundups.example.com"
ASSET_ORIGIN = "https://assets.example.com"
HOST_BASE_URL = "https://wave.example.com"


@pytest.fixture(scope="module")
def rsa_keypair():
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_pem = priv.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    return priv, pub_pem


@pytest.fixture(autouse=True)
def reset_db_singleton():
    DatabaseManager.reset_for_tests()
    yield
    DatabaseManager.reset_for_tests()


def _principal_for(sub: str) -> str:
    return "clerk_" + hashlib.sha256((ISSUER + "\0" + sub).encode("utf-8")).hexdigest()


def _sign_jwt(priv: Any, *, sub: str = "user_Owner1", sid: str = "sess_Owner1", origin: str = ORIGIN, iat_offset: int = 0, ttl: int = 60) -> str:
    now = int(time.time()) + iat_offset
    payload = {
        "iss": ISSUER,
        "azp": origin,
        "sub": sub,
        "sid": sid,
        "v": 2,
        "iat": now,
        "nbf": now - 1,
        "exp": now + ttl,
    }
    return jwt.encode(payload, priv, algorithm="RS256")


def _auth_headers(priv: Any, **jwt_kw: Any) -> Dict[str, str]:
    tok = _sign_jwt(priv, **jwt_kw)
    return {"Authorization": f"Bearer {tok}", "Origin": ORIGIN, "Content-Type": "application/json"}


def _png_bytes(width: int = 2, height: int = 2) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress((b"\x00" + b"\x01\x02\x03" * width) * height)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def _write_policy(
    tmp_path: Path,
    pub_pem: str,
    *,
    storage_backend: str = "sqlite",
    edge_overrides: Optional[Dict[str, Any]] = None,
    extra_roles: Optional[Dict[str, str]] = None,
) -> Path:
    roles = {_principal_for("user_Owner1"): "owner", _principal_for("user_Contrib1"): "contributor"}
    if extra_roles:
        roles.update(extra_roles)
    cfg: Dict[str, Any] = {
        "issuer": ISSUER,
        "authorized_parties": [ORIGIN],
        "public_key_pem": pub_pem,
        "principal_roles": roles,
        "storage_backend": storage_backend,
        "sqlite_path": str(tmp_path / "wave.sqlite"),
        "kitchen_sqlite_path": str(tmp_path / "kitchen.sqlite"),
        "agent_db_path": str(tmp_path / "agent_db.sqlite"),
        "asset_base_url": ASSET_ORIGIN,
    }
    if edge_overrides:
        cfg["edge_policy"] = edge_overrides
    policy_file = tmp_path / "wave_policy.json"
    policy_file.write_text(json.dumps(cfg), encoding="utf-8")
    return policy_file


def test_invalid_or_missing_policy_file_fails_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    _priv, pub_pem = rsa_keypair
    monkeypatch.delenv("WAVE_HOST_POLICY_FILE", raising=False)
    with pytest.raises(RuntimeError, match="wave_host_configuration_invalid"):
        create_wave_app()

    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", "relative/policy.json")
    with pytest.raises(RuntimeError, match="wave_host_configuration_invalid"):
        create_wave_app()

    dup = tmp_path / "dup.json"
    dup.write_text('{"issuer":"https://a.example.com","issuer":"https://b.example.com"}', encoding="utf-8")
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(dup))
    with pytest.raises(RuntimeError, match="wave_host_configuration_invalid"):
        create_wave_app()

    oversized = tmp_path / "big.json"
    oversized.write_text("{" + '"x":"' + ("a" * 33000) + '"}', encoding="utf-8")
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(oversized))
    with pytest.raises(RuntimeError, match="wave_host_configuration_invalid"):
        create_wave_app()

    pg_policy = _write_policy(tmp_path, pub_pem, storage_backend="postgres")
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(pg_policy))
    monkeypatch.setenv("WAVE_POSTGRES_DSN", "postgresql://wave:pw@db.internal:5432/wavedb?sslmode=disable")
    with pytest.raises(RuntimeError, match="wave_host_configuration_invalid"):
        create_wave_app()


def test_healthz_cors_preflight_tls_and_auth_guards(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    policy_file = _write_policy(tmp_path, pub_pem)
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    monkeypatch.setenv("WAVE_AGENT_TOKEN_SECRET", "test-agent-secret-material-32bytes")
    app = create_wave_app()

    with TestClient(app, base_url=HOST_BASE_URL) as client:
        hz = client.get("/healthz")
        assert hz.status_code == 200
        assert hz.json()["status"] == "ready"
        assert hz.headers["cache-control"] == "no-store"
        assert hz.headers["x-content-type-options"] == "nosniff"

        opt_ok = client.options("/api/wave/rooms", headers={"Origin": ORIGIN})
        assert opt_ok.status_code == 204
        assert opt_ok.headers["access-control-allow-origin"] == ORIGIN
        assert opt_ok.headers["cache-control"] == "private, no-store"
        assert opt_ok.headers["vary"] == "Authorization, Origin"

        assert client.options("/api/wave/rooms", headers={"Origin": "https://evil.example.com"}).status_code == 403

        # Unauthenticated / expired / wrong origin / forged JWT -> 401.
        wuri = "wave://alpha_hub/tile:alpha_hub:overview/member/main"
        assert client.get("/api/wave/rooms", params={"wavelet_uri": wuri}).status_code == 401
        expired_h = _auth_headers(priv, sub="user_Owner1", iat_offset=-300, ttl=60)
        assert client.get("/api/wave/rooms", params={"wavelet_uri": wuri}, headers=expired_h).status_code == 401
        wrong_origin_h = {**_auth_headers(priv, sub="user_Owner1"), "Origin": "https://other.example.com"}
        assert client.get("/api/wave/rooms", params={"wavelet_uri": wuri}, headers=wrong_origin_h).status_code == 403
        unlisted_h = _auth_headers(priv, sub="user_Unlisted1")
        assert client.get("/api/wave/rooms", params={"wavelet_uri": wuri}, headers=unlisted_h).status_code == 403

        # Client-asserted identity headers / query params / body fields fail closed -> 403.
        owner_h = _auth_headers(priv, sub="user_Owner1")
        for bad_hdr in ("X-Mall-Principal", "X-Wave-Principal", "X-Test-Principal"):
            assert client.get("/api/wave/rooms", params={"wavelet_uri": wuri}, headers={**owner_h, bad_hdr: "012"}).status_code == 403
        assert client.get("/api/wave/rooms", params={"wavelet_uri": wuri, "principal": "012"}, headers=owner_h).status_code == 403
        assert client.post("/api/wave/draft", headers=owner_h, json={"wavelet_uri": wuri, "anchor_key": "a", "body": "x", "principal_id": "forged"}).status_code == 403

    # Non-TLS request fails when require_tls=True.
    with TestClient(app, base_url="http://wave.example.com") as http_client:
        assert http_client.get("/api/wave/rooms", params={"wavelet_uri": wuri}, headers=owner_h).status_code == 403


def test_two_foundup_multi_depth_isolation_and_cross_tenant_denial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    policy_file = _write_policy(tmp_path, pub_pem)
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    app = create_wave_app()
    owner_h = _auth_headers(priv, sub="user_Owner1")
    contrib_h = _auth_headers(priv, sub="user_Contrib1", sid="sess_Contrib1")
    owner_pid = _principal_for("user_Owner1")
    contrib_pid = _principal_for("user_Contrib1")

    uri_a0 = "wave://alpha_hub/tile:alpha_hub:d0/member/main"
    uri_a3 = "wave://alpha_hub/tile:alpha_hub:d3/member/main"
    uri_b2 = "wave://beta_lab/tile:beta_lab:d2/steward/main"

    with TestClient(app, base_url=HOST_BASE_URL) as client:
        for uri in (uri_a0, uri_a3):
            assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": uri, "target_principal_id": owner_pid, "grant_role": "owner"}).status_code == 200
            assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": uri, "target_principal_id": contrib_pid, "grant_role": "contributor"}).status_code == 200
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": uri_b2, "target_principal_id": owner_pid, "grant_role": "owner"}).status_code == 200

        assert client.post("/api/wave/deltas", headers=contrib_h, json={"wavelet_uri": uri_a0, "base_version": 0, "client_op_id": "op-a0", "ops": [{"kind": "create_blip", "blip_id": "b_a0", "body": "Alpha depth 0"}]}).status_code == 200
        assert client.post("/api/wave/deltas", headers=owner_h, json={"wavelet_uri": uri_a3, "base_version": 0, "client_op_id": "op-a3", "ops": [{"kind": "create_blip", "blip_id": "b_a3", "body": "Alpha depth 3"}]}).status_code == 200
        assert client.post("/api/wave/deltas", headers=owner_h, json={"wavelet_uri": uri_b2, "base_version": 0, "client_op_id": "op-b2", "ops": [{"kind": "create_blip", "blip_id": "b_b2", "body": "Beta depth 2"}]}).status_code == 200

        assert client.post("/api/wave/draft", headers=contrib_h, json={"wavelet_uri": uri_a0, "anchor_key": "reply", "body": "Draft A0"}).status_code == 200
        assert client.post("/api/wave/draft", headers=contrib_h, json={"wavelet_uri": uri_a3, "anchor_key": "reply", "body": "Draft A3"}).status_code == 200
        assert client.get("/api/wave/draft", headers=contrib_h, params={"wavelet_uri": uri_a0, "anchor_key": "reply"}).json()["body"] == "Draft A0"
        assert client.get("/api/wave/draft", headers=contrib_h, params={"wavelet_uri": uri_a3, "anchor_key": "reply"}).json()["body"] == "Draft A3"

        # Contributor has zero grant on beta_lab -> 403, and cross-tenant write denied.
        assert client.get("/api/wave/rooms", headers=contrib_h, params={"wavelet_uri": uri_b2}).status_code == 403
        assert client.post("/api/wave/deltas", headers=contrib_h, json={"wavelet_uri": uri_a0, "base_version": 1, "client_op_id": "op-xref", "resource_owner_tenant": "beta_lab", "ops": [{"kind": "create_blip", "blip_id": "b_x", "body": "Cross"}]}).status_code == 403


def test_attachment_upload_without_scanner_fails_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(_write_policy(tmp_path, pub_pem)))
    app = create_wave_app()
    owner_h = _auth_headers(priv)
    wuri = "wave://alpha_hub/tile:alpha_hub:docs/member/main"
    body = {"wavelet_uri": wuri, "filename": "clean.png", "claimed_mime": "image/png",
            "content_b64": base64.b64encode(_png_bytes()).decode("ascii")}
    with TestClient(app, base_url=HOST_BASE_URL) as client:
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": _principal_for("user_Owner1"), "grant_role": "owner"}).status_code == 200
        assert client.post("/api/wave/attachments", headers={"Origin": ORIGIN}, json=body).status_code == 401
        response = client.post("/api/wave/attachments", headers=owner_h, json=body)
        assert response.status_code == 503
        assert response.json()["code"] == "ATTACHMENT_SCANNER_UNAVAILABLE"
        assert response.headers["cache-control"] == "private, no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert client.post("/api/wave/attachments", headers=owner_h, json={**body, "scanner": "CLEAN"}).status_code == 503
        assert not any(row["event_type"] == "WAVE_ATTACHMENT_STAGED" for row in app.state.wave_host.store.list_audit_log(limit=20))


def test_invalid_attachment_scanner_fails_startup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    _priv, pub_pem = rsa_keypair
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(_write_policy(tmp_path, pub_pem)))
    with pytest.raises(RuntimeError, match="wave_host_configuration_invalid"):
        create_wave_app(attachment_scanner=object())


@pytest.mark.parametrize("verdict", ["ERROR", "UNKNOWN", "RAISE"])
def test_configured_scanner_failure_never_issues_download(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair, verdict):
    priv, pub_pem = rsa_keypair
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(_write_policy(tmp_path, pub_pem)))

    class FailedScanner:
        def scan(self, raw_bytes: bytes, *, detected_mime: str, sha256_digest: str):
            if verdict == "RAISE":
                raise RuntimeError("synthetic_scanner_unavailable")
            return {"verdict": verdict, "detail": "synthetic_failure"}

    app = create_wave_app(attachment_scanner=FailedScanner())
    owner_h = _auth_headers(priv)
    wuri = "wave://alpha_hub/tile:alpha_hub:docs/member/main"
    with TestClient(app, base_url=HOST_BASE_URL) as client:
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": _principal_for("user_Owner1"), "grant_role": "owner"}).status_code == 200
        response = client.post("/api/wave/attachments", headers=owner_h, json={"wavelet_uri": wuri, "filename": "clean.png", "claimed_mime": "image/png", "content_b64": base64.b64encode(_png_bytes()).decode("ascii")})
        assert response.status_code == 400
        assert "signed_download" not in response.json()
        assert not any(row["event_type"] == "WAVE_ATTACHMENT_STAGED" for row in app.state.wave_host.store.list_audit_log(limit=20))


def test_attachment_quarantine_signed_download_and_revocation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    policy_file = _write_policy(tmp_path, pub_pem)
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    class SyntheticCleanScanner:
        """Controlled test fixture; never a deployed malware scanner."""

        def scan(self, raw_bytes: bytes, *, detected_mime: str, sha256_digest: str):
            return {"verdict": "CLEAN", "detail": "synthetic_test_only"}

    app = create_wave_app(attachment_scanner=SyntheticCleanScanner())
    owner_h = _auth_headers(priv, sub="user_Owner1")
    contrib_h = _auth_headers(priv, sub="user_Contrib1", sid="sess_Contrib2")
    contrib_pid = _principal_for("user_Contrib1")
    wuri = "wave://alpha_hub/tile:alpha_hub:docs/member/main"

    with TestClient(app, base_url=HOST_BASE_URL) as client:
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": _principal_for("user_Owner1"), "grant_role": "owner"}).status_code == 200
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": contrib_pid, "grant_role": "contributor"}).status_code == 200

        # Magic mismatch & pixel bomb rejected.
        bad_magic = client.post("/api/wave/attachments", headers=contrib_h, json={"wavelet_uri": wuri, "filename": "x.png", "claimed_mime": "image/png", "content_b64": base64.b64encode(b"<html><script>").decode("ascii")})
        assert bad_magic.status_code == 400
        bomb_png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sIIBBBBB", 13, b"IHDR", 9999, 9999, 8, 2, 0, 0, 0) + b"\x00" * 16
        assert client.post("/api/wave/attachments", headers=contrib_h, json={"wavelet_uri": wuri, "filename": "bomb.png", "claimed_mime": "image/png", "content_b64": base64.b64encode(bomb_png).decode("ascii")}).status_code == 400

        # Scanner quarantine -> 400.
        class _InfectedScanner:
            def scan(self, raw_bytes: bytes, *, detected_mime: str, sha256_digest: str):
                return {"verdict": "INFECTED", "detail": "eicar"}

        orig_scanner = app.state.wave_host.attachment_scanner
        app.state.wave_host.attachment_scanner = _InfectedScanner()
        valid_b64 = base64.b64encode(_png_bytes()).decode("ascii")
        assert client.post("/api/wave/attachments", headers=contrib_h, json={"wavelet_uri": wuri, "filename": "clean.png", "claimed_mime": "image/png", "content_b64": valid_b64}).status_code == 400
        app.state.wave_host.attachment_scanner = orig_scanner

        # Clean upload + proxy download + distinct asset origin signed download.
        up = client.post("/api/wave/attachments", headers=contrib_h, json={"wavelet_uri": wuri, "filename": "clean.png", "claimed_mime": "image/png", "content_b64": valid_b64})
        assert up.status_code == 201
        att_id = up.json()["attachment"]["attachment_id"]
        token = up.json()["signed_download"]["token"]

        proxy_dl = client.get(f"/api/wave/attachments/{att_id}", headers=contrib_h)
        assert proxy_dl.status_code == 200
        assert proxy_dl.headers["x-content-type-options"] == "nosniff"
        assert proxy_dl.headers["content-security-policy"] == "sandbox"
        assert proxy_dl.headers["content-disposition"] == 'attachment; filename="clean.png"'

        # Signed token refused on app origin!
        assert client.get(f"/api/wave/attachments/{att_id}", params={"token": token}, headers={"Origin": ORIGIN}).status_code == 403

        with TestClient(app, base_url=ASSET_ORIGIN) as asset_client:
            signed_dl = asset_client.get(f"/api/wave/attachments/{att_id}", params={"token": token}, headers={"Origin": ORIGIN})
            assert signed_dl.status_code == 200
            assert signed_dl.headers["x-content-type-options"] == "nosniff"
            assert signed_dl.headers["content-security-policy"] == "sandbox"

        # Revocation immediately blocks both proxy and signed downloads.
        assert client.post("/api/wave/grants/revoke", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": contrib_pid}).status_code == 200
        assert client.get(f"/api/wave/attachments/{att_id}", headers=contrib_h).status_code == 403
        with TestClient(app, base_url=ASSET_ORIGIN) as asset_client:
            assert asset_client.get(f"/api/wave/attachments/{att_id}", params={"token": token}, headers={"Origin": ORIGIN}).status_code == 403


def test_rate_limit_429_sse_stream_cap_503_and_audit_redaction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    policy_file = _write_policy(tmp_path, pub_pem, edge_overrides={"rate_limit_requests": 3, "rate_limit_window_seconds": 60, "max_streams_per_principal": 1})
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    app = create_wave_app()
    owner_h = _auth_headers(priv, sub="user_Owner1")
    owner_pid = _principal_for("user_Owner1")
    wuri = "wave://alpha_hub/tile:alpha_hub:stream/member/main"

    with TestClient(app, base_url=HOST_BASE_URL) as client:
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": owner_pid, "grant_role": "owner"}).status_code == 200
        sse = client.get("/api/wave/stream", headers=owner_h, params={"wavelet_uri": wuri, "max_events": 1})
        assert sse.status_code == 200
        assert "event: connected" in sse.text
        assert app.state.wave_host.edge_guard.streams.active_count() == 0

        # Exceed rate limit (4th request within window -> 429).
        assert client.get("/api/wave/rooms", headers=owner_h, params={"wavelet_uri": wuri}).status_code == 200
        assert client.get("/api/wave/rooms", headers=owner_h, params={"wavelet_uri": wuri}).status_code == 429

        # Reset quota and test stream cap 503.
        app.state.wave_host.edge_guard.quota.reset()
        app.state.wave_host.edge_guard.acquire_stream(owner_pid, "held-stream-1")
        assert client.get("/api/wave/stream", headers=owner_h, params={"wavelet_uri": wuri, "max_events": 1}).status_code == 503
        app.state.wave_host.edge_guard.release_stream("held-stream-1")

        # Audit log redacts authorization headers.
        audit_rows = app.state.wave_host.store.list_audit_log(limit=20)
        stream_audits = [r for r in audit_rows if r["event_type"] == "WAVE_STREAM_OPENED"]
        assert stream_audits and stream_audits[0]["detail"]["headers"]["authorization"] == "REDACTED"


def test_postgres_host_failover_and_encrypted_backup_restore_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    pg_policy = _write_policy(tmp_path, pub_pem, storage_backend="postgres")
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(pg_policy))
    monkeypatch.setenv("WAVE_POSTGRES_DSN", "postgresql://wave:pw@db.internal:5432/wavedb?sslmode=verify-full")

    primary_db = tmp_path / "pg_primary.sqlite"
    standby_db = tmp_path / "pg_standby.sqlite"

    def _connect(path: Path):
        conn = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    app1 = create_wave_app(postgres_connection_factory=lambda: _connect(primary_db))
    owner_h = _auth_headers(priv, sub="user_Owner1")
    owner_pid = _principal_for("user_Owner1")
    wuri = "wave://kitchen/WAVE-PG-1/steward/main"

    with TestClient(app1, base_url=HOST_BASE_URL) as c1:
        assert c1.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": owner_pid, "grant_role": "owner"}).status_code == 200
        assert c1.post("/api/wave/deltas", headers=owner_h, json={"wavelet_uri": wuri, "base_version": 0, "client_op_id": "pg-op-1", "ops": [{"kind": "create_blip", "blip_id": "b_pg", "body": "Failover durable blip"}]}).status_code == 200
        assert c1.post("/api/wave/kitchen/commands", headers=owner_h, json={"command": "create_ticket", "ticket_id": "WAVE-PG-1", "expected_revision": 0, "idempotency_key": "pg-t1", "payload": {"wavelet_uri": wuri, "title": "PG Failover Ticket"}}).status_code == 200

    # Export AES-256-GCM encrypted backup from primary and restore to fresh standby host.
    backup_key = b"k" * 32
    blob = _POSTGRES.WaveBackupManager.export_encrypted_backup(
        app1.state.wave_host.store, key_32_bytes=backup_key, backup_id="bkp-pg-1", created_at_iso="2026-12-15T10:00:00Z"
    )
    app2 = create_wave_app(postgres_connection_factory=lambda: _connect(standby_db))
    restored = _POSTGRES.WaveBackupManager.restore_encrypted_backup(
        blob, app2.state.wave_host.store, key_32_bytes=backup_key
    )
    assert restored["restored"] is True and restored["hash_chain_verified"] is True

    with TestClient(app2, base_url=HOST_BASE_URL) as c2:
        room = c2.get("/api/wave/rooms", headers=owner_h, params={"wavelet_uri": wuri})
        ticket = c2.get("/api/wave/kitchen/tickets/WAVE-PG-1", headers=owner_h)
        assert room.status_code == 200
        assert room.json()["snapshot"]["blips"]["b_pg"]["body"] == "Failover durable blip"
        assert ticket.status_code == 200 and ticket.json()["ticket"]["status"] == "READY"
        assert c2.post("/api/wave/kitchen/commands", headers=owner_h, json={"command": "create_ticket", "ticket_id": "WAVE-PG-GJ", "expected_revision": 0, "idempotency_key": "pg-gj", "sink_collection": "gotjunk_items", "payload": {"wavelet_uri": wuri, "title": "Blocked"}}).status_code == 403

        rt2 = app2.state.wave_host
        readonly_tok = rt2.delegated_authority.issue_token(agent_id="0102-reader", session_id="sess-pg-r", principal_id="agent_pg_reader", delegated_by=owner_pid, tenant_id="kitchen", allowed_wavelets=[wuri], allowed_actions=("READ_ROOM",), policy_revision=rt2.access.policy_revision)
        assert c2.post("/api/wave/kitchen/commands", headers={**owner_h, "X-Wave-Agent-Token": readonly_tok}, json={"command": "claim_ticket", "ticket_id": "WAVE-PG-1", "expected_revision": 1, "idempotency_key": "pg-ro", "payload": {"lease_expires_at": "2026-12-16T12:00:00Z"}}).status_code == 403

        builder_tok = rt2.delegated_authority.issue_token(agent_id="0102-builder", session_id="sess-pg-b", principal_id="agent_pg_builder", delegated_by=owner_pid, tenant_id="kitchen", allowed_wavelets=[wuri], allowed_actions=("READ_ROOM", "POST_BLIP"), policy_revision=rt2.access.policy_revision)
        auditor_tok = rt2.delegated_authority.issue_token(agent_id="0102-auditor", session_id="sess-pg-a", principal_id="agent_pg_auditor", delegated_by=owner_pid, tenant_id="kitchen", allowed_wavelets=[wuri], allowed_actions=("READ_ROOM", "POST_BLIP"), policy_revision=rt2.access.policy_revision)
        hb, ha = {**owner_h, "X-Wave-Agent-Token": builder_tok}, {**owner_h, "X-Wave-Agent-Token": auditor_tok}
        assert c2.post("/api/wave/kitchen/commands", headers=hb, json={"command": "claim_ticket", "ticket_id": "WAVE-PG-1", "expected_revision": 1, "idempotency_key": "pg-c1", "payload": {"lease_expires_at": "2026-12-16T12:00:00Z"}}).status_code == 200
        assert c2.post("/api/wave/kitchen/commands", headers=hb, json={"command": "submit_build", "ticket_id": "WAVE-PG-1", "expected_revision": 2, "idempotency_key": "pg-b1", "payload": {"evidence_commit_sha": "abcdef1234", "test_summary": "pg ok"}}).status_code == 200
        assert c2.post("/api/wave/kitchen/commands", headers=hb, json={"command": "record_audit", "ticket_id": "WAVE-PG-1", "expected_revision": 4, "idempotency_key": "pg-sa", "payload": {"verdict": "PASS"}}).status_code == 403
        assert c2.post("/api/wave/kitchen/commands", headers=ha, json={"command": "record_audit", "ticket_id": "WAVE-PG-1", "expected_revision": 4, "idempotency_key": "pg-a1", "payload": {"verdict": "PASS"}}).status_code == 200
        assert c2.post("/api/wave/kitchen/commands", headers=owner_h, json={"command": "complete_ticket", "ticket_id": "WAVE-PG-1", "expected_revision": 5, "idempotency_key": "pg-comp1", "payload": {"integration_commit_sha": "123456abcd"}}).status_code == 200
        assert c2.get("/api/wave/kitchen/tickets/WAVE-PG-1", headers=owner_h).json()["ticket"]["status"] == "INTEGRATED"

        # Verify persisted PostgreSQL create_direction survives across worker instances.
        wuri_dir = "wave://kitchen/WAVE-PG-DIR1/steward/main"
        assert c2.post("/api/wave/kitchen/commands", headers=owner_h, json={"command": "create_direction", "ticket_id": "WAVE-PG-DIR1", "expected_revision": 0, "idempotency_key": "pg-dir1", "payload": {"wavelet_uri": wuri_dir, "direction_text": "Durable PG direction"}}).status_code == 200
        app3 = create_wave_app(postgres_connection_factory=lambda: _connect(standby_db))
        with TestClient(app3, base_url=HOST_BASE_URL) as c3:
            dir_state = c3.get("/api/wave/kitchen/tickets/WAVE-PG-DIR1", headers=owner_h)
            assert dir_state.status_code == 200 and dir_state.json()["ticket"]["status"] == "DIRECTED"
            assert c3.post("/api/wave/kitchen/commands", headers=owner_h, json={"command": "create_ticket", "ticket_id": "WAVE-PG-DIR1", "expected_revision": 0, "idempotency_key": "pg-dir-t1", "payload": {"title": "From Durable Direction"}}).status_code == 200
            assert c3.get("/api/wave/kitchen/tickets/WAVE-PG-DIR1", headers=owner_h).json()["ticket"]["wavelet_uri"] == wuri_dir


def test_multi_worker_grant_sync_rejects_stale_bootstrap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    policy_file = _write_policy(tmp_path, pub_pem, extra_roles={_principal_for("user_Owner2"): "owner"})
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    w1, w2 = create_wave_app(), create_wave_app()
    owner1_h = _auth_headers(priv, sub="user_Owner1")
    owner2_h = _auth_headers(priv, sub="user_Owner2", sid="sess_Owner2")
    owner1_pid, owner2_pid = _principal_for("user_Owner1"), _principal_for("user_Owner2")
    wuri = "wave://alpha_hub/tile:alpha_hub:shared/member/main"

    with TestClient(w1, base_url=HOST_BASE_URL) as c1, TestClient(w2, base_url=HOST_BASE_URL) as c2:
        assert c1.post("/api/wave/grants", headers=owner1_h, json={"wavelet_uri": wuri, "target_principal_id": owner1_pid, "grant_role": "owner"}).status_code == 200
        # Worker 2 did not create the grant in-memory; it must sync from store and reject ungranted Owner2 bootstrap.
        assert c2.post("/api/wave/grants", headers=owner2_h, json={"wavelet_uri": wuri, "target_principal_id": owner2_pid, "grant_role": "owner"}).status_code == 403


def test_sse_stream_requires_read_deltas_for_catchup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    policy_file = _write_policy(tmp_path, pub_pem)
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    app = create_wave_app()
    rt = app.state.wave_host
    owner_h = _auth_headers(priv, sub="user_Owner1")
    owner_pid, contrib_pid = _principal_for("user_Owner1"), _principal_for("user_Contrib1")
    wuri = "wave://alpha_hub/tile:alpha_hub:sse_scope/member/main"

    with TestClient(app, base_url=HOST_BASE_URL) as client:
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": owner_pid, "grant_role": "owner"}).status_code == 200
        assert client.post("/api/wave/grants", headers=owner_h, json={"wavelet_uri": wuri, "target_principal_id": contrib_pid, "grant_role": "contributor"}).status_code == 200
        sub_only_tok = rt.delegated_authority.issue_token(
            agent_id="0102-sub", session_id="sess-sub", principal_id=contrib_pid,
            delegated_by=owner_pid, tenant_id="alpha_hub", allowed_wavelets=[wuri],
            allowed_actions=("SUBSCRIBE",), policy_revision=rt.access.policy_revision,
        )
        sub_h = {**owner_h, "X-Wave-Agent-Token": sub_only_tok}
        assert client.get("/api/wave/stream", headers=sub_h, params={"wavelet_uri": wuri, "max_events": 1}).status_code == 200
        assert client.get("/api/wave/stream", headers=sub_h, params={"wavelet_uri": wuri, "since_version": 0, "max_events": 1}).status_code == 403


def test_duplicate_origin_and_authorization_headers_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rsa_keypair):
    priv, pub_pem = rsa_keypair
    policy_file = _write_policy(tmp_path, pub_pem)
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    app = create_wave_app()
    tok = _sign_jwt(priv, sub="user_Owner1")
    wuri = "wave://alpha_hub/tile:alpha_hub:hdrs/member/main"

    with TestClient(app, base_url=HOST_BASE_URL) as client:
        dup_origin = client.get("/api/wave/rooms", params={"wavelet_uri": wuri}, headers=[("Authorization", f"Bearer {tok}"), ("Origin", ORIGIN), ("origin", ORIGIN)])
        assert dup_origin.status_code == 403
        dup_auth = client.get("/api/wave/rooms", params={"wavelet_uri": wuri}, headers=[("Origin", ORIGIN), ("Authorization", f"Bearer {tok}"), ("authorization", f"Bearer {tok}")])
        assert dup_auth.status_code == 401


@pytest.mark.parametrize("subject", ["FoundUps.com", "Lunar phases"])
def test_reddog_learning_preview_browser(tmp_path, monkeypatch, rsa_keypair, subject):
    """Actual browser assets + authenticated ASGI command + portable registry, no listener."""
    playwright = pytest.importorskip("playwright.sync_api")
    from modules.foundups.pfmall.learning_preview import LearningObject, foundups_orientation, request_learning_preview

    priv, pub_pem = rsa_keypair
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(_write_policy(tmp_path, pub_pem)))
    monkeypatch.setenv("FOUNDUPS_DB_PATH", str(tmp_path / "agent_db.sqlite"))
    courses = {
        "FoundUps.com": foundups_orientation(),
        "Lunar phases": [
            LearningObject("full", "Full Moon", "The near side appears fully illuminated."),
            LearningObject("quarter", "First quarter", "Half the visible disk is sunlit."),
        ],
    }
    lessons = courses[subject]
    member_dir = Path(__file__).resolve().parents[4] / "public/member"
    shell_html = ('<div class="mall-tile-field-wrapper"><section id="mallTileField"></section></div>'
                  '<aside id="accountPlane"><div data-reddog-concierge></div></aside>'
                  '<div id="accountPlaneScrim"></div>')
    with TestClient(create_wave_app(), base_url=HOST_BASE_URL) as client, playwright.sync_playwright() as pw:
        headers = _auth_headers(priv)
        commands = []

        def post_command(command):
            commands.append(command)
            response = client.post("/api/wave/kitchen/commands", headers=headers, json=command)
            response.raise_for_status()
            return response.json()

        def submit(utterance):
            return request_learning_preview(utterance, public_courses=courses, ticket_id="PREVIEW-1",
                                            idempotency_key="preview-1", post_command=post_command)

        with pw.chromium.launch() as browser:
            page = browser.new_page()
            page.route("**/*", lambda route: route.fulfill(body=shell_html, content_type="text/html")
                       if route.request.is_navigation_request() else route.abort())
            page.goto("http://localhost/member/?devMall=1")
            for asset in ("mall-tile-graph-client.js", "mall-tile-field.js",
                          "pfmall-control-dispatcher.js", "account-concierge.js"):
                page.add_script_tag(path=member_dir / "js" / asset)
            page.expose_function("localKitchen", submit)
            page.evaluate("mallTileField.initialize([])")
            request_preview = "(text) => redDog.requestLocalLearningPreview(text)"
            utterance = "Teach me " + subject
            assert page.evaluate(request_preview, utterance)["ok"] is False
            assert page.evaluate("redDog.bindLocalLearningPreview(window.localKitchen)") is False
            assert not commands
            page.evaluate("redDog.setMemberAdmission(true)")
            page.evaluate("redDog.setIdentity({id:'user_Owner1'}, {username:'local'})")
            assert page.evaluate("redDog.bindLocalLearningPreview(window.localKitchen)")
            with pytest.raises(playwright.Error, match="No unique public course"):
                page.evaluate(request_preview, "Teach me an unpublished course")
            assert not commands
            headers = _auth_headers(priv, sub="user_Unlisted1")
            with pytest.raises(playwright.Error, match="403"):
                page.evaluate(request_preview, utterance)
            assert page.locator(".fractal-tile").count() == 0
            headers = _auth_headers(priv)
            page.evaluate("redDog.openSearchMall()")
            search = page.locator("[data-reddog-search-input]")
            search.fill(utterance)
            search.press("Enter")
            page.locator(".fractal-tile.is-leaf").first.wait_for(timeout=4000)
            assert commands[-1]["payload"]["direction_text"] == utterance
            ticket = client.get("/api/wave/kitchen/tickets/PREVIEW-1", headers=headers)
            assert ticket.json()["ticket"]["status"] == "DIRECTED"
            assert ticket.json()["ticket"]["direction_principal_id"] == _principal_for("user_Owner1")
            assert page.locator(".fractal-tile.is-leaf").count() == len(lessons)
            for lesson in lessons:
                card = page.locator(f'article[data-tile-id="tile:learning_preview:{lesson.key}"]')
                assert lesson.title in card.inner_text()
            assert page.evaluate(request_preview, utterance)["ok"]  # retry, same Kitchen direction
            page.evaluate("(key) => mallTileField.explodeTile('tile:learning_preview:' + key)", lessons[0].key)
            reader = page.locator('[data-content-source="engine_document"]').first
            assert lessons[0].text in reader.inner_text(timeout=3000)
            assert len(commands) == 3  # one denied command, then one accepted command and its replay
            assert page.evaluate("""async () => {
                let deliver;
                redDog.bindLocalLearningPreview(() => new Promise(resolve => { deliver = resolve; }));
                const pending = redDog.requestLocalLearningPreview('Teach me anything');
                redDog.setMemberAdmission(false);
                deliver(null);
                return (await pending).reason;
            }""") == "preview_superseded"
            page.goto("https://foundups.example.com/member/?devMall=1")
            page.add_script_tag(path=member_dir / "js/account-concierge.js")
            page.evaluate("redDog.setMemberAdmission(true)")
            page.evaluate("redDog.setIdentity({id:'user_Owner1'}, {username:'local'})")
            assert page.evaluate("redDog.bindLocalLearningPreview(window.localKitchen)") is False
