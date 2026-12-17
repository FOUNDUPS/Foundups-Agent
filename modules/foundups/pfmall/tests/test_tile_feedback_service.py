#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for universal Fractal Mall Tile Video Feedback service and HTTP routes."""

from __future__ import annotations

import base64
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Optional

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from modules.foundups.pfmall.http_api import app
from modules.foundups.pfmall.tile_feedback_service import TileFeedbackService
from modules.foundups.pfmall.wave_host import create_wave_app


@pytest.fixture()
def feedback_env(tmp_path: Path):
    """Configure isolated SQLite feedback service and clean app.state."""
    db_path = tmp_path / "tile_feedback.sqlite3"
    grants = {
        ("member_a", "classaction", "write"): True,
        ("member_a", "classaction", "read"): True,
        ("member_a", "hpc", "write"): True,
        ("member_a", "hpc", "read"): True,
        ("member_b", "classaction", "read"): True,
        ("member_b", "hpc", "read"): True,
        ("team_lead", "classaction", "write"): True,
        ("team_lead", "classaction", "write_team"): True,
        ("team_lead", "classaction", "read"): True,
        ("team_lead", "classaction", "read_team"): True,
        ("mod_op", "classaction", "moderate"): True,
        ("mod_op", "classaction", "read"): True,
    }
    entitlements = {
        "member_a": "active",
        "member_b": "active",
        "team_lead": "active",
        "mod_op": "active",
        "free_acct": "free",
        "invite_acct": "invite_only",
        "expired_acct": "expired",
        "revoked_acct": "revoked",
        "pending_acct": "pending",
        "unknown_acct": "unknown",
    }
    now = [1_766_000_000.0]
    revisions: Dict[tuple[str, str], str] = {
        ("classaction", "classaction-readme"): "2de1db1a7fd8",
        ("classaction", "classaction/docs/classaction-readme"): "2de1db1a7fd8",
        ("hpc", "hpc"): "rev-hpc-1",
    }

    def grant_checker(principal_id: Optional[str], foundup_id: str, tile_id: str, action: str) -> bool:
        if principal_id is None:
            return False
        return grants.get((principal_id, foundup_id, action), False)

    def entitlement_checker(principal_id: Optional[str]) -> str:
        if principal_id is None:
            return "guest"
        return entitlements.get(principal_id, "unknown")

    def rev_resolver(foundup_id: str, tile_id: str) -> Optional[str]:
        return revisions.get((foundup_id, tile_id))

    svc = TileFeedbackService(
        db_path,
        grant_checker=grant_checker,
        entitlement_checker=entitlement_checker,
        source_revision_resolver=rev_resolver,
        clock=lambda: now[0],
    )

    def auth_fn(request) -> Optional[str]:
        auth = request.headers.get("authorization", "")
        if not auth.startswith("Bearer "):
            return None
        return auth[len("Bearer "):].strip() or None

    saved = {
        "tile_feedback_service": getattr(app.state, "tile_feedback_service", None),
        "tile_feedback_auth": getattr(app.state, "tile_feedback_auth", None),
        "tile_feedback_allowed_origins": getattr(app.state, "tile_feedback_allowed_origins", None),
    }
    app.state.tile_feedback_service = svc
    app.state.tile_feedback_auth = auth_fn
    app.state.tile_feedback_allowed_origins = {"http://127.0.0.1:8100"}

    try:
        yield {
            "db_path": db_path,
            "svc": svc,
            "grants": grants,
            "entitlements": entitlements,
            "now": now,
            "revisions": revisions,
            "client": TestClient(app),
            "grant_checker": grant_checker,
            "entitlement_checker": entitlement_checker,
            "rev_resolver": rev_resolver,
            "auth_fn": auth_fn,
        }
    finally:
        for key, value in saved.items():
            if value is None and hasattr(app.state, key):
                delattr(app.state, key)
            elif value is not None:
                setattr(app.state, key, value)


_MINIMAL_WEBM = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01\x42\xf2\x81\x04\x42\xf3\x81\x08\x42\x82\x84webm\x42\x87\x81\x02\x42\x85\x81\x02"


def _hdr(principal: str, origin: str = "http://127.0.0.1:8100") -> Dict[str, str]:
    return {"Authorization": f"Bearer {principal}", "Origin": origin}


def test_fail_closed_when_unconfigured() -> None:
    """Routes return 503 when tile_feedback_service or policy is unset."""
    client = TestClient(app)
    res = client.post(
        "/pfmall/tile-feedback/intent",
        json={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert res.status_code == 503


def test_two_foundups_nested_tile_and_fresh_reopen_persistence(feedback_env: Dict[str, Any]) -> None:
    """Document anchor and video timestamp replies survive fresh DB reopen across two FoundUps."""
    client: TestClient = feedback_env["client"]

    # 1) ClassAction nested document passage feedback
    doc_intent = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={
            "foundup_id": "classaction",
            "tile_id": "classaction/docs/classaction-readme",
            "level": 1,
            "target_kind": "document",
            "source_revision": "2de1db1a7fd8",
            "passage_anchor": "sec-overview",
            "audience": "members",
        },
    )
    assert doc_intent.status_code == 200, doc_intent.text
    token = doc_intent.json()["intent_token"]

    upload = client.post(
        "/pfmall/tile-feedback/media-upload",
        headers={**_hdr("member_a"), "Content-Type": "video/webm;codecs=vp8", "X-Feedback-Intent-Token": token},
        content=_MINIMAL_WEBM,
    )
    assert upload.status_code == 200, upload.text
    media_id = upload.json()["media_id"]
    assert upload.json()["media_mime"] == "video/webm"

    attached = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": token,
            "idempotency_key": "idem-doc-001",
            "provider": "autopost_local",
            "provider_video_id": media_id,
            "media_id": media_id,
            "duration_sec": 34,
            "consent_unlisted": True,
            "current_source_revision": "2de1db1a7fd8",
            "title": "Evidence anchor check",
            "caption": "Verified passage match",
        },
    )
    assert attached.status_code == 200, attached.text
    assert attached.json()["status"] == "attached"

    # Idempotent retry produces identical single row without duplicating writes
    retry = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": token,
            "idempotency_key": "idem-doc-001",
            "provider": "synthetic_fixture",
            "provider_video_id": "synth_ca_readme_01",
            "duration_sec": 34,
            "consent_unlisted": True,
            "current_source_revision": "2de1db1a7fd8",
        },
    )
    assert retry.status_code == 200
    assert retry.json()["status"] == "already_attached"
    assert retry.json()["reply"]["reply_id"] == attached.json()["reply"]["reply_id"]

    # 2) HPC video timestamp feedback
    vid_intent = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={
            "foundup_id": "hpc",
            "tile_id": "hpc",
            "level": 0,
            "target_kind": "video",
            "source_revision": "rev-hpc-1",
            "video_id": "hpc-clip-01",
            "timestamp_sec": 42,
            "audience": "unlisted_link",
        },
    )
    assert vid_intent.status_code == 200, vid_intent.text
    vid_attach = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": vid_intent.json()["intent_token"],
            "idempotency_key": "idem-hpc-042",
            "provider": "autopost_local",
            "provider_video_id": "ap_hpc_042_clip",
            "duration_sec": 58,
            "consent_unlisted": True,
            "current_source_revision": "rev-hpc-1",
            "title": "HPC timestamp feedback",
        },
    )
    assert vid_attach.status_code == 200, vid_attach.text

    # Reopen SQLite file from a brand new service instance and fresh client
    reopened = TileFeedbackService(
        feedback_env["db_path"],
        grant_checker=feedback_env["grant_checker"],
        entitlement_checker=feedback_env["entitlement_checker"],
        source_revision_resolver=feedback_env["rev_resolver"],
        clock=lambda: feedback_env["now"][0],
    )
    app.state.tile_feedback_service = reopened
    fresh_client = TestClient(app)

    ca_list = fresh_client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("member_b"),
        params={"foundup_id": "classaction", "tile_id": "classaction/docs/classaction-readme"},
    )
    assert ca_list.status_code == 200
    assert len(ca_list.json()["replies"]) == 1
    ca_rep = ca_list.json()["replies"][0]
    assert ca_rep["passage_anchor"] == "sec-overview"
    assert ca_rep["playback_state"] == "access_controlled"
    assert ca_rep["playback_url"] == f"/pfmall/tile-feedback/media/{ca_rep['reply_id']}"

    media_ok = fresh_client.get(ca_rep["playback_url"], headers=_hdr("member_b"))
    assert media_ok.status_code == 200
    assert media_ok.headers["content-type"].startswith("video/webm")
    assert media_ok.headers["accept-ranges"] == "bytes"
    assert media_ok.content == _MINIMAL_WEBM
    assert "private, no-store" in media_ok.headers["cache-control"]

    hpc_list = fresh_client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("member_b"),
        params={"foundup_id": "hpc", "tile_id": "hpc", "video_id": "hpc-clip-01", "timestamp_sec": 42},
    )
    assert hpc_list.status_code == 200
    assert len(hpc_list.json()["replies"]) == 1
    assert hpc_list.json()["replies"][0]["timestamp_sec"] == 42

    guest_list = fresh_client.get(
        "/pfmall/tile-feedback/list",
        headers={"Origin": "http://127.0.0.1:8100"},
        params={"foundup_id": "hpc", "tile_id": "hpc"},
    )
    assert guest_list.status_code == 403
    assert guest_list.json()["code"] == "membership_required"
    assert "replies" not in guest_list.json()

    with sqlite3.connect(feedback_env["db_path"]) as conn:
        count = conn.execute("SELECT COUNT(*) FROM tile_feedback_replies").fetchone()[0]
    assert count == 2


def test_security_limits_cas_privacy_and_moderation(feedback_env: Dict[str, Any]) -> None:
    """Enforce 60s limit, unlisted consent, expiry, CAS 409, revocation, privacy, and moderation."""
    client: TestClient = feedback_env["client"]

    # Forged identity headers and origin mismatch rejected
    forged = client.post(
        "/pfmall/tile-feedback/intent",
        headers={**_hdr("member_a"), "X-Principal-Id": "admin"},
        json={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert forged.status_code == 403

    bad_origin = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a", origin="https://evil.example"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert bad_origin.status_code == 403

    # Shared audience requires consent_unlisted=True; duration > 60s fails
    shared_intent = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={
            "foundup_id": "classaction",
            "tile_id": "classaction-readme",
            "target_kind": "document",
            "source_revision": "2de1db1a7fd8",
            "audience": "unlisted_link",
        },
    ).json()["intent_token"]

    too_long = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": shared_intent,
            "idempotency_key": "idem-61s",
            "provider": "youtube_unlisted",
            "provider_video_id": "yt_abc12345",
            "duration_sec": 61,
            "consent_unlisted": True,
        },
    )
    assert too_long.status_code == 400
    assert too_long.json()["code"] == "duration_limit_exceeded"

    no_consent = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": shared_intent,
            "idempotency_key": "idem-noconsent",
            "provider": "youtube_unlisted",
            "provider_video_id": "yt_abc12345",
            "duration_sec": 30,
            "consent_unlisted": False,
        },
    )
    assert no_consent.status_code == 400
    assert no_consent.json()["code"] == "consent_required"

    # CAS mismatch (409) when source revision changed
    cas_fail = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": shared_intent,
            "idempotency_key": "idem-cas",
            "provider": "youtube_unlisted",
            "provider_video_id": "yt_abc12345",
            "duration_sec": 30,
            "consent_unlisted": True,
            "current_source_revision": "newer-sha-999",
        },
    )
    assert cas_fail.status_code == 409

    # Private reply stays private
    priv_intent = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={
            "foundup_id": "classaction",
            "tile_id": "classaction-readme",
            "audience": "private",
        },
    ).json()["intent_token"]
    priv_attach = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": priv_intent,
            "idempotency_key": "idem-priv",
            "provider": "synthetic_fixture",
            "provider_video_id": "synth_priv_1",
            "duration_sec": 12,
            "consent_unlisted": False,
        },
    )
    assert priv_attach.status_code == 200
    priv_id = priv_attach.json()["reply"]["reply_id"]

    other_list = client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("member_b"),
        params={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert other_list.status_code == 200
    assert other_list.json()["replies"] == []

    owner_list = client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("member_a"),
        params={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert len(owner_list.json()["replies"]) == 1

    # Moderation remove hides reply from owner/members list
    mod_res = client.post(
        "/pfmall/tile-feedback/moderate",
        headers=_hdr("mod_op"),
        json={"reply_id": priv_id, "action": "remove", "reason": "test cleanup"},
    )
    assert mod_res.status_code == 200
    after_mod = client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("member_a"),
        params={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert after_mod.json()["replies"] == []

    # Expired intent returns 410 and revoked write grant returns 403
    exp_intent = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme", "ttl_seconds": 30},
    ).json()["intent_token"]
    feedback_env["now"][0] += 31
    exp_attach = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": exp_intent,
            "idempotency_key": "idem-exp",
            "provider": "synthetic_fixture",
            "provider_video_id": "synth_exp_1",
            "duration_sec": 10,
            "consent_unlisted": False,
        },
    )
    assert exp_attach.status_code == 410

    feedback_env["grants"][("member_a", "classaction", "write")] = False
    denied = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert denied.status_code == 403


@pytest.mark.parametrize(
    ("principal", "expected_status"),
    [
        (None, "guest"),
        ("free_acct", "free"),
        ("invite_acct", "invite_only"),
        ("expired_acct", "expired"),
        ("revoked_acct", "revoked"),
        ("pending_acct", "pending"),
        ("unknown_acct", "unknown"),
    ],
)
def test_non_active_accounts_denied_with_zero_leaked_metadata(
    feedback_env: Dict[str, Any],
    principal: Optional[str],
    expected_status: str,
) -> None:
    """Guest and non-active accounts cannot read, count, create, or stream member feedback."""
    client: TestClient = feedback_env["client"]
    seed_int = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme", "audience": "members"},
    ).json()["intent_token"]
    rep = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": seed_int,
            "idempotency_key": "idem-seed-member-1",
            "provider": "access_controlled_local",
            "provider_video_id": "ac_seed_01",
            "duration_sec": 15,
            "consent_unlisted": False,
            "title": "Secret member critique",
        },
    ).json()["reply"]

    hdrs = _hdr(principal) if principal else {"Origin": "http://127.0.0.1:8100"}
    ent = client.get("/pfmall/tile-feedback/entitlement", headers=hdrs)
    assert ent.status_code == 200
    assert ent.json()["membership_status"] == expected_status
    assert ent.json()["active"] is False

    blocked_list = client.get(
        "/pfmall/tile-feedback/list",
        headers=hdrs,
        params={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert blocked_list.status_code == 403
    assert blocked_list.json()["code"] == "membership_required"
    assert "Secret member critique" not in blocked_list.text
    assert "replies" not in blocked_list.json()

    blocked_intent = client.post(
        "/pfmall/tile-feedback/intent",
        headers=hdrs,
        json={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    if principal is None:
        assert blocked_intent.status_code in (401, 403)
        assert blocked_intent.json()["code"] in ("not_authorized", "membership_required")
    else:
        assert blocked_intent.status_code == 403
        assert blocked_intent.json()["code"] == "membership_required"

    blocked_media = client.get(rep["playback_url"], headers=hdrs)
    assert blocked_media.status_code in (401, 403)


def test_team_isolation_unlisted_source_block_and_mid_session_revocation(
    feedback_env: Dict[str, Any],
) -> None:
    """Team replies require team grants; youtube_unlisted stays blocked; revocation cuts off playback."""
    client: TestClient = feedback_env["client"]

    # Seed member reply + team reply on the same public tile
    m_int = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme", "audience": "members"},
    ).json()["intent_token"]
    m_rep = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": m_int,
            "idempotency_key": "idem-m-vis",
            "provider": "access_controlled_local",
            "provider_video_id": "ac_m_vis",
            "duration_sec": 20,
            "consent_unlisted": False,
        },
    ).json()["reply"]

    t_int = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("team_lead"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme", "audience": "team"},
    ).json()["intent_token"]
    t_rep = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("team_lead"),
        json={
            "intent_token": t_int,
            "idempotency_key": "idem-t-vis",
            "provider": "access_controlled_local",
            "provider_video_id": "ac_t_vis",
            "duration_sec": 25,
            "consent_unlisted": False,
            "title": "Internal team briefing",
        },
    ).json()["reply"]

    # Plain active member_b sees member reply ONLY, NOT team reply, and cannot stream team media
    b_list = client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("member_b"),
        params={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert [r["reply_id"] for r in b_list.json()["replies"]] == [m_rep["reply_id"]]
    assert client.get(t_rep["playback_url"], headers=_hdr("member_b")).status_code == 403

    # team_lead with read_team grant sees both
    lead_list = client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("team_lead"),
        params={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    )
    assert len(lead_list.json()["replies"]) == 2

    # Unprotected reshareable youtube_unlisted source for protected audience is blocked from playback
    u_int = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme", "audience": "members"},
    ).json()["intent_token"]
    u_rep = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": u_int,
            "idempotency_key": "idem-unlisted-block",
            "provider": "youtube_unlisted",
            "provider_video_id": "yt_reshare_1",
            "duration_sec": 18,
            "consent_unlisted": True,
        },
    ).json()["reply"]
    assert u_rep["playback_state"] == "blocked_unprotected_source"
    assert u_rep["playback_url"] is None
    assert client.get(f"/pfmall/tile-feedback/media/{u_rep['reply_id']}", headers=_hdr("member_a")).status_code == 403

    # Mid-session membership revocation immediately cuts off playback and reads
    feedback_env["entitlements"]["member_a"] = "revoked"
    assert client.get(m_rep["playback_url"], headers=_hdr("member_a")).status_code == 403
    assert client.get(
        "/pfmall/tile-feedback/list",
        headers=_hdr("member_a"),
        params={"foundup_id": "classaction", "tile_id": "classaction-readme"},
    ).status_code == 403


def test_wave_attachments_endpoint_stays_503_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """WAVE attachment scanner gate stays 503 and is never substituted for tile feedback."""
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_pem = priv.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    sub = "user_Owner1"
    import hashlib
    principal = "clerk_" + hashlib.sha256(("https://clerk.test.example.com\0" + sub).encode("utf-8")).hexdigest()
    now = int(time.time())
    tok = jwt.encode(
        {
            "iss": "https://clerk.test.example.com",
            "azp": "https://foundups.example.com",
            "sub": sub,
            "sid": "sess_Owner1",
            "v": 2,
            "iat": now,
            "nbf": now - 1,
            "exp": now + 60,
        },
        priv,
        algorithm="RS256",
    )
    policy_path = tmp_path / "wave_policy.json"
    policy_path.write_text(
        json.dumps(
            {
                "issuer": "https://clerk.test.example.com",
                "authorized_parties": ["https://foundups.example.com"],
                "public_key_pem": pub_pem,
                "principal_roles": {principal: "owner"},
                "storage_backend": "sqlite",
                "sqlite_path": str(tmp_path / "wave.sqlite"),
                "kitchen_sqlite_path": str(tmp_path / "kitchen.sqlite"),
                "agent_db_path": str(tmp_path / "agent.sqlite"),
                "asset_base_url": "https://assets.example.com",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("WAVE_HOST_POLICY_FILE", str(policy_path))
    monkeypatch.setenv("WAVE_AGENT_TOKEN_SECRET", "test-agent-secret-minimum-32-chars-ok")
    monkeypatch.setenv("WAVE_ATTACHMENT_SIGNING_SECRET", "test-attach-secret-16c")
    from modules.infrastructure.database.src.db_manager import DatabaseManager

    DatabaseManager.reset_for_tests()
    try:
        wave_app = create_wave_app()
        hdrs = {
            "Authorization": f"Bearer {tok}",
            "Origin": "https://foundups.example.com",
            "Content-Type": "application/json",
        }
        wuri = "wave://classaction/tile:classaction:docs/member/feedback"
        with TestClient(wave_app, base_url="https://wave.example.com") as client:
            grant_res = client.post(
                "/api/wave/grants",
                headers=hdrs,
                json={"wavelet_uri": wuri, "target_principal_id": principal, "grant_role": "owner"},
            )
            assert grant_res.status_code == 200, grant_res.text
            open_res = client.get(
                "/api/wave/rooms",
                headers=hdrs,
                params={"wavelet_uri": wuri, "audience_policy": "members"},
            )
            assert open_res.status_code == 200, open_res.text
            delta_res = client.post(
                "/api/wave/deltas",
                headers=hdrs,
                json={
                    "wavelet_uri": wuri,
                    "base_version": open_res.json()["snapshot"]["version"],
                    "client_op_id": "op_feedback_canonical_1",
                    "ops": [{"kind": "create_blip", "blip_id": "blip_fb_1", "body": "Canonical feedback thread blip"}],
                },
            )
            assert delta_res.status_code == 200, delta_res.text
            reloaded = client.get(
                "/api/wave/rooms",
                headers=hdrs,
                params={"wavelet_uri": wuri, "audience_policy": "members"},
            )
            assert reloaded.status_code == 200
            snap = reloaded.json()["snapshot"]
            assert snap["root_thread_id"] == "feedback"
            assert "blip_fb_1" in snap["threads"]["feedback"]["blip_ids"]
            res = client.post(
                "/api/wave/attachments",
                headers=hdrs,
                json={
                    "wavelet_uri": wuri,
                    "filename": "clip.txt",
                    "claimed_mime": "text/plain",
                    "content_b64": base64.b64encode(b"test").decode("ascii"),
                },
            )
            assert res.status_code == 503
            assert res.json()["code"] == "ATTACHMENT_SCANNER_UNAVAILABLE"
    finally:
        DatabaseManager.reset_for_tests()


def test_default_grant_checker_fails_closed_for_all_actions(tmp_path: Path) -> None:
    """Default grant_checker=None must fail closed on read, write, list, and moderation."""
    from modules.foundups.pfmall.tile_feedback_service import TileFeedbackError

    svc = TileFeedbackService(
        tmp_path / "default_grants.sqlite3",
        entitlement_checker=lambda pid: "active" if pid else "guest",
    )
    for fn in (
        lambda: svc.create_intent(principal_id="member_a", foundup_id="classaction", tile_id="classaction-readme"),
        lambda: svc.list_replies(principal_id="member_a", foundup_id="classaction", tile_id="classaction-readme"),
        lambda: svc.list_replies(principal_id="member_a", foundup_id="classaction", tile_id=None),
    ):
        with pytest.raises(TileFeedbackError) as exc_info:
            fn()
        assert exc_info.value.status_code == 403
        assert exc_info.value.code == "access_denied"


def test_foundup_wide_list_filters_restricted_child_tiles(tmp_path: Path) -> None:
    """FoundUp-wide list (no tile_id) must filter every row by per-tile read grant."""
    db_path = tmp_path / "tile_filter.sqlite3"
    restricted_tile = "classaction/docs/restricted-brief"
    public_tile = "classaction/docs/open-brief"
    grants = {
        ("member_a", "classaction", "classaction", "read"): True,
        ("member_a", "classaction", public_tile, "read"): True,
        ("member_a", "classaction", public_tile, "write"): True,
        ("team_lead", "classaction", "classaction", "read"): True,
        ("team_lead", "classaction", restricted_tile, "read"): True,
        ("team_lead", "classaction", restricted_tile, "write"): True,
        ("team_lead", "classaction", restricted_tile, "read_team"): True,
        ("team_lead", "classaction", restricted_tile, "write_team"): True,
    }
    svc = TileFeedbackService(
        db_path,
        grant_checker=lambda p, f, t, a: grants.get((p, f, t, a), False),
        entitlement_checker=lambda p: "active" if p in ("member_a", "team_lead") else "guest",
    )

    pub_int = svc.create_intent(
        principal_id="member_a",
        foundup_id="classaction",
        tile_id=public_tile,
        audience="members",
    )
    svc.attach_reply(
        principal_id="member_a",
        intent_token=pub_int["intent_token"],
        idempotency_key="idem-open-1",
        provider="autopost_local",
        provider_video_id="vid_open_1",
        duration_sec=10,
        consent_unlisted=False,
        title="Open Brief Critique",
    )

    res_int = svc.create_intent(
        principal_id="team_lead",
        foundup_id="classaction",
        tile_id=restricted_tile,
        audience="members",
    )
    svc.attach_reply(
        principal_id="team_lead",
        intent_token=res_int["intent_token"],
        idempotency_key="idem-restricted-1",
        provider="autopost_local",
        provider_video_id="vid_restricted_1",
        duration_sec=12,
        consent_unlisted=False,
        title="Restricted Brief Secret Title",
    )

    # FoundUp-wide query (tile_id omitted) as member_a must only include permitted open_brief!
    member_wide = svc.list_replies(principal_id="member_a", foundup_id="classaction", tile_id=None)
    assert [r["tile_id"] for r in member_wide] == [public_tile]
    assert all("Restricted Brief Secret Title" not in r["title"] for r in member_wide)

    # team_lead with read grant on restricted_tile sees restricted tile in wide query.
    lead_wide = svc.list_replies(principal_id="team_lead", foundup_id="classaction", tile_id=None)
    assert any(r["tile_id"] == restricted_tile for r in lead_wide)


def test_real_webm_upload_range_playback_and_invalid_media_rejected(feedback_env: Dict[str, Any]) -> None:
    """Real video upload validates container bytes, supports HTTP Range playback, and never serves SVG."""
    client: TestClient = feedback_env["client"]
    intent_res = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme", "audience": "members"},
    )
    token = intent_res.json()["intent_token"]

    # Reject non-video SVG/text payloads
    bad_svg = client.post(
        "/pfmall/tile-feedback/media-upload",
        headers={**_hdr("member_a"), "Content-Type": "image/svg+xml", "X-Feedback-Intent-Token": token},
        content=b"<svg/>",
    )
    assert bad_svg.status_code == 400
    assert bad_svg.json()["code"] == "invalid_media_format"

    bad_magic = client.post(
        "/pfmall/tile-feedback/media-upload",
        headers={**_hdr("member_a"), "Content-Type": "video/webm", "X-Feedback-Intent-Token": token},
        content=b"NOT_A_WEBM_HEADER",
    )
    assert bad_magic.status_code == 400
    assert bad_magic.json()["code"] == "invalid_media_format"

    # Attach without uploaded media -> playback fails closed with 404 media_not_uploaded (never SVG)
    no_media_attach = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": token,
            "idempotency_key": "idem-no-media-1",
            "provider": "autopost_local",
            "provider_video_id": "vid_no_media_1",
            "duration_sec": 12,
            "consent_unlisted": False,
        },
    )
    assert no_media_attach.status_code == 200
    no_media_rep = no_media_attach.json()["reply"]
    assert no_media_rep["has_media"] is False
    missing_playback = client.get(no_media_rep["playback_url"], headers=_hdr("member_b"))
    assert missing_playback.status_code == 404
    assert missing_playback.json()["code"] == "media_not_uploaded"

    # Valid WebM upload + attach + Range 206 partial content check
    token2 = client.post(
        "/pfmall/tile-feedback/intent",
        headers=_hdr("member_a"),
        json={"foundup_id": "classaction", "tile_id": "classaction-readme", "audience": "members"},
    ).json()["intent_token"]
    up2 = client.post(
        "/pfmall/tile-feedback/media-upload",
        headers={**_hdr("member_a"), "Content-Type": "video/webm", "X-Feedback-Intent-Token": token2},
        content=_MINIMAL_WEBM,
    )
    assert up2.status_code == 200
    mid2 = up2.json()["media_id"]
    rep2 = client.post(
        "/pfmall/tile-feedback/attach",
        headers=_hdr("member_a"),
        json={
            "intent_token": token2,
            "idempotency_key": "idem-webm-range-1",
            "provider": "autopost_local",
            "provider_video_id": mid2,
            "media_id": mid2,
            "duration_sec": 8,
            "consent_unlisted": False,
        },
    ).json()["reply"]
    assert rep2["has_media"] is True
    assert rep2["media_mime"] == "video/webm"
    partial = client.get(rep2["playback_url"], headers={**_hdr("member_b"), "Range": "bytes=0-7"})
    assert partial.status_code == 206
    assert partial.headers["content-range"] == f"bytes 0-7/{len(_MINIMAL_WEBM)}"
    assert partial.content == _MINIMAL_WEBM[:8]
