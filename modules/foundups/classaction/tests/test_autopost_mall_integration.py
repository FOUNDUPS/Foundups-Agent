"""Cross-client Mall + ClassAction + AutoPost integration test suite.

Covers:
  - Composed Node VM execution (mall_autopost_bridge_vm.mjs)
  - FastAPI /pfmall/classaction/reactions/{intent,attach,moderate,withdraw,provider-sync}
  - Valid callers (HPC + ClassAction), direct entry, malformed/expired fallback
  - Wrong principal (403), wrong tenant (403), revoked access (403)
  - Stale document edition rejection (422)
  - Repeated submit idempotency (201 -> 200 replay, 409 conflict)
  - Partial upload / attachment failure & unavailable verifier (503)
  - Zero private content in static catalogs/responses and zero WAVE 503 substitution
"""

from __future__ import annotations

import hashlib
import importlib
import json
import secrets
import shutil
import subprocess
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient

from modules.foundups.classaction.src.public_editions import PUBLIC_EDITIONS_BY_ID
from modules.foundups.classaction.src.reaction_provider import (
    ReactionProviderUnavailable,
    VideoObservation,
)
from modules.foundups.classaction.src.reaction_service import ClassActionReactionService
from modules.foundups.pfmall.http_api import FoundUpTeamAuthPolicy, app
from modules.foundups.pfmall.tile_graph_store import TileGraphAuthPolicy
from modules.foundups.pfmall.wave_host import create_wave_app
from modules.infrastructure.database.src.db_manager import DatabaseManager

ISSUER = "https://identity.example.com"
ORIGIN = "https://play.foundups.com"
REPO_ROOT = Path(__file__).resolve().parents[4]


def _resolve_node() -> str | None:
    node = shutil.which("node")
    if node:
        return node
    win_default = Path(r"C:\Program Files\nodejs\node.exe")
    return str(win_default) if win_default.exists() else None


def _clerk_handle(sub: str) -> str:
    return "clerk_" + hashlib.sha256((ISSUER + "\0" + sub).encode("utf-8")).hexdigest()


@pytest.fixture(scope="module")
def signing_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _bearer_headers(key, *, sub: str, origin: str = ORIGIN) -> dict[str, str]:
    now = int(time.time())
    sid_suffix = sub.removeprefix("user_")
    token = jwt.encode(
        {
            "iss": ISSUER,
            "azp": origin,
            "sub": sub,
            "sid": f"sess_{sid_suffix}",
            "v": 2,
            "iat": now,
            "nbf": now - 5,
            "exp": now + 120,
        },
        key,
        algorithm="RS256",
    )
    return {
        "Authorization": f"Bearer {token}",
        "Origin": origin,
        "Content-Type": "application/json",
    }


@pytest.fixture
def mall_client(tmp_path, signing_key, monkeypatch):
    clerk_mod = importlib.import_module("modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake")
    pem = signing_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    clerk_policy = clerk_mod.ClerkIntakePolicy(
        issuer=ISSUER,
        authorized_parties=(ORIGIN, "https://classaction.foundups.com", "https://foundups.com"),
        public_key_pem=pem.decode("ascii"),
    )
    rx_svc = ClassActionReactionService(tmp_path / "reactions.sqlite3")
    member_a = _clerk_handle("user_Alpha1")
    member_b = _clerk_handle("user_Beta1")
    operator_h = _clerk_handle("user_Operator1")
    admission = TileGraphAuthPolicy((), admitted_member_actors=(member_a, member_b, operator_h))
    team_policy = FoundUpTeamAuthPolicy(
        foundup_team_roles={"classaction": {operator_h: frozenset({"team_editor"})}},
        action_permissions={"classaction": {member_a: frozenset({"participate"})}},
        team_resources={"classaction": {"checklist-01": {"title": "Private Team Checklist", "secret_note": "PRIVATE_DO_NOT_LEAK"}}},
    )

    monkeypatch.setattr(app.state, "clerk_intake_policy", clerk_policy, raising=False)
    monkeypatch.setattr(app.state, "classaction_clerk_policy", clerk_policy, raising=False)
    monkeypatch.setattr(app.state, "classaction_reaction_service", rx_svc, raising=False)
    monkeypatch.setattr(app.state, "classaction_admission_policy", admission, raising=False)
    monkeypatch.setattr(app.state, "classaction_operator_handles", frozenset({operator_h}), raising=False)
    monkeypatch.setattr(app.state, "foundup_team_auth_policy", team_policy, raising=False)
    monkeypatch.setattr(
        app.state,
        "classaction_provider_verifier",
        lambda video_id: VideoObservation(True, "unlisted", True, True, 44_000),
        raising=False,
    )

    with TestClient(app) as client:
        yield client, rx_svc, signing_key, member_a, member_b, operator_h
    rx_svc.close()


def test_composed_node_vm_bridge_suite():
    node = _resolve_node()
    assert node, "Node.js binary is required for composed VM suite"
    proc = subprocess.run(
        [node, str(REPO_ROOT / "public/member/tests/mall_autopost_bridge_vm.mjs")],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    assert '"passed":true' in proc.stdout


def test_reaction_lifecycle_principal_tenant_revocation_stale_idempotency_and_failure(mall_client, monkeypatch):
    client, rx_svc, key, member_a, member_b, operator_h = mall_client
    headers_a = _bearer_headers(key, sub="user_Alpha1")
    headers_b = _bearer_headers(key, sub="user_Beta1")
    headers_op = _bearer_headers(key, sub="user_Operator1")
    current_rev = PUBLIC_EDITIONS_BY_ID["TILE-DOC-01"]["edition_revision"]

    # 1. Stale document edition rejection
    stale_resp = client.post(
        "/pfmall/classaction/reactions/intent",
        headers=headers_a,
        json={
            "doc_id": "TILE-DOC-01",
            "case_id": "CUBE-CA-001",
            "edition_revision": "sha256:" + "0" * 64,
            "section_anchor": "sec-1-hencely-rule",
            "scroll_offset": 120,
            "return_to": "https://play.foundups.com/member/?foundup=classaction&fractal=1&ca_doc=TILE-DOC-01",
        },
    )
    assert stale_resp.status_code == 422
    assert stale_resp.json()["detail"] == "invalid_reaction_intent"

    # 2. Malformed / cross-origin caller return_to rejected
    bad_return = client.post(
        "/pfmall/classaction/reactions/intent",
        headers=headers_a,
        json={
            "doc_id": "TILE-DOC-01",
            "case_id": "CUBE-CA-001",
            "edition_revision": current_rev,
            "return_to": "https://evil.example/steal?token=private",
        },
    )
    assert bad_return.status_code == 422

    # 3. Direct entry route (/classaction/doc/TILE-DOC-01) allowed as intent return_to
    direct_intent = client.post(
        "/pfmall/classaction/reactions/intent",
        headers=headers_a,
        json={
            "doc_id": "TILE-DOC-01",
            "case_id": "CUBE-CA-001",
            "edition_revision": current_rev,
            "section_anchor": "sec-1-hencely-rule",
            "scroll_offset": 240,
            "return_to": "https://play.foundups.com/classaction/doc/TILE-DOC-01",
        },
    )
    assert direct_intent.status_code == 201
    token_a = direct_intent.json()["intent_token"]

    # 4. Wrong principal (409/422) cannot consume principal_alpha's intent_token
    wrong_principal_attach = client.post(
        "/pfmall/classaction/reactions/attach",
        headers=headers_b,
        json={
            "idempotency_key": "idem-wrong-principal",
            "intent_token": token_a,
            "video_id": "dQw4w9WgXcQ",
            "duration_ms": 30_000,
            "segment_count": 1,
            "privacy_status": "unlisted",
            "public_playlist": False,
            "embeddable": True,
            "link_reshare_consent": True,
            "guest_viewing_consent": True,
            "audience": "PUBLIC_APPROVED",
            "title": "Hijacked attach",
        },
    )
    assert wrong_principal_attach.status_code == 409

    # 5. Partial upload / invalid attachment policy rejected cleanly without consuming intent
    partial_attach = client.post(
        "/pfmall/classaction/reactions/attach",
        headers=headers_a,
        json={
            "idempotency_key": "idem-partial-bad",
            "intent_token": token_a,
            "video_id": "dQw4w9WgXcQ",
            "duration_ms": 60_001,
            "segment_count": 1,
            "privacy_status": "unlisted",
            "public_playlist": False,
            "embeddable": True,
            "link_reshare_consent": True,
            "guest_viewing_consent": True,
            "audience": "PUBLIC_APPROVED",
            "title": "Too long",
        },
    )
    assert partial_attach.status_code == 422

    # 6. Valid attach + repeated submit idempotency (201 -> 200 replay, 409 on mismatched key reuse)
    attach_payload = {
        "idempotency_key": "idem-valid-001",
        "intent_token": token_a,
        "video_id": "dQw4w9WgXcQ",
        "duration_ms": 44_000,
        "segment_count": 1,
        "privacy_status": "unlisted",
        "public_playlist": False,
        "embeddable": True,
        "link_reshare_consent": True,
        "guest_viewing_consent": True,
        "audience": "PUBLIC_APPROVED",
        "title": "Hencely reaction",
    }
    first_attach = client.post("/pfmall/classaction/reactions/attach", headers=headers_a, json=attach_payload)
    assert first_attach.status_code == 201
    rx_id = first_attach.json()["reaction_id"]
    assert first_attach.json()["idempotent_replay"] is False

    replay_attach = client.post("/pfmall/classaction/reactions/attach", headers=headers_a, json=attach_payload)
    assert replay_attach.status_code == 200
    assert replay_attach.json()["idempotent_replay"] is True
    assert replay_attach.json()["reaction_id"] == rx_id

    conflict_attach = client.post(
        "/pfmall/classaction/reactions/attach",
        headers=headers_a,
        json={**attach_payload, "video_id": "abc12345678"},
    )
    assert conflict_attach.status_code == 409

    # 7. Non-operator cannot moderate or provider-sync (403)
    mod_denied = client.post(
        f"/pfmall/classaction/reactions/{rx_id}/moderate",
        headers=headers_b,
        json={"decision": "approve", "in_public_playlist": False, "reason": "spoof"},
    )
    assert mod_denied.status_code == 403

    sync_denied = client.post(
        f"/pfmall/classaction/reactions/{rx_id}/provider-sync",
        headers=headers_b,
        json={"in_public_playlist": False},
    )
    assert sync_denied.status_code == 403

    # Operator approves with verified observation, then provider-sync detects drift (public -> delisted)
    mod_ok = client.post(
        f"/pfmall/classaction/reactions/{rx_id}/moderate",
        headers=headers_op,
        json={"decision": "approve", "in_public_playlist": False, "reason": "verified"},
    )
    assert mod_ok.status_code == 200
    assert mod_ok.json()["status"] == "approved"

    # Guest query never leaks actor_id, idempotency_key, or intent_token
    guest_list = client.get(
        "/pfmall/classaction/reactions",
        params={"doc_id": "TILE-DOC-01", "case_id": "CUBE-CA-001", "viewer_role": "guest", "guest_consent": "true"},
    )
    assert guest_list.status_code == 200
    items = guest_list.json()["items"]
    assert len(items) == 1
    assert {"actor_id", "idempotency_key", "intent_token"}.isdisjoint(items[0])

    # Wrong principal cannot withdraw another member's reaction (403)
    withdraw_denied = client.post(f"/pfmall/classaction/reactions/{rx_id}/withdraw", headers=headers_b, json={})
    assert withdraw_denied.status_code == 403

    # Provider outage during sync fails closed with 503
    def _raise_unavailable(_vid: str):
        raise ReactionProviderUnavailable("youtube_quota_exhausted")

    monkeypatch.setattr(app.state, "classaction_provider_verifier", _raise_unavailable, raising=False)
    sync_503 = client.post(
        f"/pfmall/classaction/reactions/{rx_id}/provider-sync",
        headers=headers_op,
        json={"in_public_playlist": False},
    )
    assert sync_503.status_code == 503

    # Provider drift sync to public delists reaction cleanly
    monkeypatch.setattr(
        app.state,
        "classaction_provider_verifier",
        lambda _vid: VideoObservation(True, "public", True, True, 44_000),
        raising=False,
    )
    sync_drift = client.post(
        f"/pfmall/classaction/reactions/{rx_id}/provider-sync",
        headers=headers_op,
        json={"in_public_playlist": False},
    )
    assert sync_drift.status_code == 200
    assert sync_drift.json()["status"] == "delisted"

    # Author withdraw succeeds
    withdraw_ok = client.post(f"/pfmall/classaction/reactions/{rx_id}/withdraw", headers=headers_a, json={})
    assert withdraw_ok.status_code == 200
    assert withdraw_ok.json()["status"] == "withdrawn"

    # 8. Wrong tenant (403) & Revoked access (403)
    wrong_tenant = client.get("/pfmall/foundups/hpc/team-resources/checklist-01", headers=headers_op)
    assert wrong_tenant.status_code == 403

    # Revoke member_a admission mid-session -> immediate 403
    monkeypatch.setattr(
        app.state,
        "classaction_admission_policy",
        TileGraphAuthPolicy((), admitted_member_actors=(member_b, operator_h)),
        raising=False,
    )
    revoked_intent = client.post(
        "/pfmall/classaction/reactions/intent",
        headers=headers_a,
        json={
            "doc_id": "TILE-DOC-01",
            "case_id": "CUBE-CA-001",
            "edition_revision": current_rev,
            "return_to": "https://play.foundups.com/member/?foundup=classaction&fractal=1&ca_doc=TILE-DOC-01",
        },
    )
    assert revoked_intent.status_code == 403
    assert revoked_intent.json()["detail"] == "member_admission_required"


def test_wave_attachments_503_boundary_stays_isolated_and_zero_private_catalog_leaks(tmp_path, signing_key, monkeypatch):
    """WAVE attachments without explicit scanner fail closed (503) and static catalogs stay leak-free."""
    import base64
    import struct
    import zlib

    pem = signing_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode("ascii")
    owner_h = _clerk_handle("user_WaveOwner1")
    policy_file = tmp_path / "wave_policy.json"
    policy_file.write_text(
        json.dumps(
            {
                "issuer": ISSUER,
                "authorized_parties": [ORIGIN],
                "public_key_pem": pem,
                "principal_roles": {owner_h: "owner"},
                "storage_backend": "sqlite",
                "sqlite_path": str(tmp_path / "wave.sqlite3"),
                "kitchen_sqlite_path": str(tmp_path / "kitchen.sqlite3"),
                "agent_db_path": str(tmp_path / "agent_db.sqlite3"),
                "asset_base_url": "https://assets.example.com",
            }
        ),
        encoding="utf-8",
    )
    ihdr = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    idat = zlib.compress((b"\x00" + b"\x01\x02\x03" * 2) * 2)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr) & 0xFFFFFFFF)
        + struct.pack(">I", len(idat)) + b"IDAT" + idat + struct.pack(">I", zlib.crc32(b"IDAT" + idat) & 0xFFFFFFFF)
        + struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF)
    )
    wuri = "wave://classaction/tile:classaction:TILE-DOC-01/member/main"
    owner_headers = _bearer_headers(signing_key, sub="user_WaveOwner1")
    DatabaseManager.reset_for_tests()
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_file))
    monkeypatch.setenv("WAVE_AGENT_TOKEN_SECRET", secrets.token_hex(16))
    wave_app = create_wave_app()
    try:
        with TestClient(wave_app, base_url="https://wave.example.com") as wclient:
            wclient.post(
                "/api/wave/grants",
                headers=owner_headers,
                json={"wavelet_uri": wuri, "target_principal_id": owner_h, "grant_role": "owner"},
            )
            resp = wclient.post(
                "/api/wave/attachments",
                headers=owner_headers,
                json={
                    "wavelet_uri": wuri,
                    "filename": "clip.png",
                    "claimed_mime": "image/png",
                    "content_b64": base64.b64encode(png_bytes).decode("ascii"),
                },
            )
            assert resp.status_code == 503
            assert resp.json()["code"] == "ATTACHMENT_SCANNER_UNAVAILABLE"
    finally:
        DatabaseManager.reset_for_tests()

    # Verify bridge & UI never call /api/wave/attachments and keep ca_ri_ server token off AutoPost URLs
    bridge_text = (REPO_ROOT / "public/member/js/classaction-reaction-bridge.js").read_text(encoding="utf-8")
    assert "/api/wave/attachments" not in bridge_text
    assert "const API = '/pfmall/classaction/reactions'" in bridge_text
    assert "request('/intent'" in bridge_text
    assert "request('/attach'" in bridge_text
    assert "generateTabCorrelationId" in bridge_text
    assert "message.intentId.startsWith('ca_ri_')" in bridge_text
    assert "buildAutoPostUrl(session.intentId, result.return_to)" in bridge_text

    # Static catalogs contain zero private markers or capture secrets
    for rel in (
        "public/classaction/open-research.json",
        "public/member/foundup-directory.json",
        "public/member/discovery/docs/classaction.public.json",
    ):
        raw = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "PRIVATE_DO_NOT_LEAK" not in raw
        assert "intent_token" not in raw
        assert "idempotency_key" not in raw
