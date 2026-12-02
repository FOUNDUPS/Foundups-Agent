"""End-to-end backend unit and FastAPI RS256 HTTP tests for ClassAction full workflows.

Covers:
  - Open public editions (all 6 TILE-DOC-00..05, no silent CUBE-CA-001 fallback, supersession)
  - Durable SQLite WAL reaction service (intents, 60s unlisted/reshare policy, idempotency,
    moderation, author withdrawal, provider drift delisting, audience-before-pagination)
  - Durable SQLite WAL workflows + real FAM ComputeAccessService reserve/debit/release
  - Red Dog analysis + recoverable outage + CA-v1 quarantine + idempotent child FoundUp promotion
  - Attorney interest vs revocable case-scoped vetting + deduplicated non-binding ballot
  - FastAPI /pfmall/classaction/* fail-closed 503 / RS256 401 / Cache-Control private, no-store
  - Negative discovery assertions: reactions never leak into Mall catalog, fractal graph, or SW caches
"""

from __future__ import annotations

import hashlib
import importlib
import json
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from modules.foundups.classaction.src.public_editions import (
    PUBLIC_EDITIONS_BY_ID,
    check_edition_supersession,
    get_public_edition,
    list_public_editions,
)
from modules.foundups.classaction.src.reaction_service import (
    ClassActionReactionService,
    ReactionConflictError,
    ReactionValidationError,
    is_allowed_return_url,
)
from modules.foundups.classaction.src.workflows_service import (
    ClassActionWorkflowsService,
    RedDogProviderUnavailable,
    WorkflowStateError,
)
from modules.foundups.pfmall.http_api import app

ISSUER = "https://identity.example.com"
ORIGIN = "https://foundups.example.com"
REPO_ROOT = Path(__file__).resolve().parents[4]


@pytest.fixture(scope="module")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _clerk_handle(sub: str) -> str:
    return "clerk_" + hashlib.sha256((ISSUER + "\0" + sub).encode("utf-8")).hexdigest()


def _auth_headers(key, *, sub: str = "user_member1", payload_bytes: int = 0):
    now = int(time.time())
    sid_suffix = sub.removeprefix("user_")
    token = jwt.encode(
        {"iss": ISSUER, "azp": ORIGIN, "sub": sub, "sid": f"sess_{sid_suffix}", "v": 2, "iat": now, "nbf": now - 5, "exp": now + 120},
        key,
        algorithm="RS256",
    )
    return {
        "Authorization": f"Bearer {token}",
        "Origin": ORIGIN,
        "Content-Type": "application/json",
    }


@pytest.fixture
def configured_client(tmp_path, rsa_key, monkeypatch):
    clerk_mod = importlib.import_module("modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake")
    pem = rsa_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    policy = clerk_mod.ClerkIntakePolicy(issuer=ISSUER, authorized_parties=(ORIGIN,), public_key_pem=pem.decode("ascii"))
    rx_svc = ClassActionReactionService(tmp_path / "reactions.sqlite3")
    wf_svc = ClassActionWorkflowsService(tmp_path / "workflows.sqlite3")
    member_handle = _clerk_handle("user_member1")
    operator_handle = _clerk_handle("user_operator1")
    wf_svc.fam_market.purchase_credits(member_handle, 100, "test_rail", "ref_001")
    wf_svc.fam_market.activate_compute_plan(member_handle, "builder", monthly_credit_allocation=0)

    monkeypatch.setattr(app.state, "clerk_intake_policy", policy, raising=False)
    monkeypatch.setattr(app.state, "classaction_reaction_service", rx_svc, raising=False)
    monkeypatch.setattr(app.state, "classaction_workflows_service", wf_svc, raising=False)
    monkeypatch.setattr(app.state, "classaction_operator_handles", frozenset({operator_handle}), raising=False)
    with TestClient(app) as client:
        yield client, rx_svc, wf_svc
    rx_svc.close()
    wf_svc.close()


class TestPublicEditionsAndScoping:
    def test_all_six_open_editions_are_public_and_case_strict(self):
        all_eds = list_public_editions()
        assert len(all_eds) == 6
        for ed in all_eds:
            assert ed["visibility_class"] == "PUBLIC_APPROVED"
            assert ed["open_access_tier"] == "PUBLIC_OPEN"
            assert ed["edition_revision"].startswith("sha256:")

        ca2_eds = list_public_editions(case_id="CUBE-CA-002")
        assert all("CUBE-CA-002" in e["applicable_case_ids"] for e in ca2_eds)
        assert "TILE-DOC-01" not in {e["doc_id"] for e in ca2_eds}

        with pytest.raises(ValueError, match="does not apply"):
            get_public_edition("TILE-DOC-01", case_id="CUBE-CA-002")
        with pytest.raises(ValueError, match="Unknown"):
            list_public_editions(case_id="UNKNOWN-CASE")

    def test_edition_supersession_warning(self):
        ed = get_public_edition("TILE-DOC-01", case_id="CUBE-CA-001", edition_revision="sha256:oldrev")
        assert ed["supersession"]["superseded"] is True
        assert "sha256:oldrev" in ed["supersession"]["notice"]
        cur = check_edition_supersession("TILE-DOC-01", PUBLIC_EDITIONS_BY_ID["TILE-DOC-01"]["edition_revision"])
        assert cur["superseded"] is False


class TestReactionServiceDurableWAL:
    def test_allowlisted_return_urls(self):
        assert is_allowed_return_url("https://play.foundups.com/member/?foundup=classaction&fractal=1")
        assert is_allowed_return_url("https://classaction.foundups.com/classaction/doc/TILE-DOC-01")
        assert is_allowed_return_url("https://foundupscom--classaction-fractal-preview-1234abcd.web.app/member/")
        assert is_allowed_return_url("http://127.0.0.1:5000/classaction/")
        assert not is_allowed_return_url("https://evil.example/phish")
        assert not is_allowed_return_url("//evil.example/member/")
        assert not is_allowed_return_url("javascript:alert(1)")

    def test_intent_attach_moderation_drift_and_wal_persistence(self, tmp_path):
        db_file = tmp_path / "rx.db"
        svc = ClassActionReactionService(db_file)
        intent = svc.create_capture_intent(
            actor_id="member_1",
            case_id="CUBE-CA-001",
            doc_id="TILE-DOC-01",
            section_anchor="sec-1-hencely-rule",
            scroll_offset=220,
            return_to="https://play.foundups.com/member/?foundup=classaction&fractal=1",
        )
        # Policy rejections
        with pytest.raises(ReactionValidationError, match="reshare consent"):
            svc.attach_reaction(
                actor_id="member_1",
                idempotency_key="k-noconsent",
                intent_token=intent["intent_token"],
                video_id="vidA",
                duration_ms=10000,
                link_reshare_consent=False,
            )
        with pytest.raises(ReactionValidationError, match="60000"):
            svc.attach_reaction(
                actor_id="member_1",
                idempotency_key="k-toolong",
                intent_token=intent["intent_token"],
                video_id="vidA",
                duration_ms=60001,
                link_reshare_consent=True,
            )
        with pytest.raises(ReactionValidationError, match="unlisted"):
            svc.attach_reaction(
                actor_id="member_1",
                idempotency_key="k-public",
                intent_token=intent["intent_token"],
                video_id="vidA",
                duration_ms=30000,
                privacy_status="public",
                link_reshare_consent=True,
            )

        # Valid attach + idempotency replay
        created = svc.attach_reaction(
            actor_id="member_1",
            idempotency_key="k-ok",
            intent_token=intent["intent_token"],
            video_id="vidOK001",
            duration_ms=45000,
            link_reshare_consent=True,
            title="Hencely Reaction",
        )
        assert created["idempotent_replay"] is False
        assert created["status"] == "pending_review"
        replay = svc.attach_reaction(
            actor_id="member_1",
            idempotency_key="k-ok",
            intent_token=intent["intent_token"],
            video_id="vidOK001",
            duration_ms=45000,
            link_reshare_consent=True,
        )
        assert replay["idempotent_replay"] is True
        assert replay["reaction_id"] == created["reaction_id"]

        # Audience before pagination & guest consent gate
        svc.moderate_reaction(reaction_id=created["reaction_id"], decision="approve")
        assert svc.query_discoverable_reactions(doc_id="TILE-DOC-01", viewer_role="guest", guest_consent=False)["consent_required"] is True
        res = svc.query_discoverable_reactions(doc_id="TILE-DOC-01", case_id="CUBE-CA-001", viewer_role="guest", guest_consent=True)
        assert res["total_eligible"] == 1
        assert res["items"][0]["video_id"] == "vidOK001"
        assert svc.query_discoverable_reactions(doc_id="TILE-DOC-02", case_id="CUBE-CA-002", viewer_role="guest", guest_consent=True)["empty"] is True
        svc.close()

        # Re-open from disk (WAL durability) and delist via privacy drift
        reopened = ClassActionReactionService(db_file)
        reopened.sync_provider_status(reaction_id=created["reaction_id"], provider_privacy_status="public")
        after_drift = reopened.query_discoverable_reactions(doc_id="TILE-DOC-01", case_id="CUBE-CA-001", viewer_role="guest", guest_consent=True)
        assert after_drift["empty"] is True
        reopened.close()

    def test_audience_enforced_before_pagination(self, tmp_path):
        svc = ClassActionReactionService(tmp_path / "pag.db")
        for idx in range(3):
            it = svc.create_capture_intent(
                actor_id="m1",
                case_id="CUBE-CA-001",
                doc_id="TILE-DOC-01",
                return_to="https://play.foundups.com/member/",
            )
            rx = svc.attach_reaction(
                actor_id="m1",
                idempotency_key=f"aud-{idx}",
                intent_token=it["intent_token"],
                video_id=f"vid_{idx}",
                duration_ms=10000,
                link_reshare_consent=True,
                audience="COUNSEL_ONLY" if idx < 2 else "PUBLIC_APPROVED",
                now=1000.0 + idx,
            )
            svc.moderate_reaction(reaction_id=rx["reaction_id"], decision="approve")
        guest_page = svc.query_discoverable_reactions(doc_id="TILE-DOC-01", viewer_role="guest", guest_consent=True, limit=1, offset=0)
        assert guest_page["total_eligible"] == 1
        assert guest_page["items"][0]["video_id"] == "vid_2"
        svc.close()


class TestWorkflowsFAMAndHTTP:
    def test_fail_closed_503_when_unconfigured(self, monkeypatch):
        monkeypatch.delattr(app.state, "classaction_reaction_service", raising=False)
        monkeypatch.delattr(app.state, "classaction_workflows_service", raising=False)
        with TestClient(app) as client:
            assert client.get("/pfmall/classaction/reactions?doc_id=TILE-DOC-01").status_code == 503
            assert client.post("/pfmall/classaction/documentation", json={}).status_code == 503

    def test_http_full_workflows_with_rs256_and_negative_discovery(self, configured_client, rsa_key):
        client, rx_svc, wf_svc = configured_client
        hdrs = _auth_headers(rsa_key, sub="user_member1")
        op_hdrs = _auth_headers(rsa_key, sub="user_operator1")
        member_handle = _clerk_handle("user_member1")

        # Open editions over HTTP
        eds_res = client.get("/pfmall/classaction/editions")
        assert eds_res.status_code == 200
        assert eds_res.json()["count"] == 6
        assert client.get("/pfmall/classaction/editions/TILE-DOC-01?case_id=CUBE-CA-002").status_code == 422
        assert client.get("/pfmall/classaction/editions/TILE-DOC-01?case_id=CUBE-CA-001&edition_revision=sha256:old").json()["supersession"]["superseded"] is True

        # Unauthenticated write rejected 401
        unauth = client.post("/pfmall/classaction/reactions/intent", json={"doc_id": "TILE-DOC-01", "return_to": "/classaction/"})
        assert unauth.status_code == 401

        # Authenticated intent + attach + approve + withdraw
        ir = client.post(
            "/pfmall/classaction/reactions/intent",
            headers=hdrs,
            json={"case_id": "CUBE-CA-001", "doc_id": "TILE-DOC-01", "section_anchor": "sec-1-ca001-fit", "return_to": "/member/?foundup=classaction&fractal=1"},
        )
        assert ir.status_code == 201
        token = ir.json()["intent_token"]
        ar = client.post(
            "/pfmall/classaction/reactions/attach",
            headers=hdrs,
            json={
                "idempotency_key": "http-rx-1",
                "intent_token": token,
                "video_id": "httpVidCA01",
                "duration_ms": 59000,
                "segment_count": 1,
                "privacy_status": "unlisted",
                "public_playlist": False,
                "embeddable": True,
                "link_reshare_consent": True,
            },
        )
        assert ar.status_code == 201
        rid = ar.json()["reaction_id"]
        assert client.post(f"/pfmall/classaction/reactions/{rid}/moderate", headers=hdrs, json={"decision": "approve"}).status_code == 403
        assert client.post(f"/pfmall/classaction/reactions/{rid}/provider-sync", headers=hdrs, json={"provider_privacy_status": "unlisted"}).status_code == 403
        assert client.post(f"/pfmall/classaction/reactions/{rid}/moderate", headers=op_hdrs, json={"decision": "approve"}).status_code == 200

        q_ok = client.get("/pfmall/classaction/reactions?case_id=CUBE-CA-001&doc_id=TILE-DOC-01&guest_consent=true")
        assert q_ok.status_code == 200
        assert q_ok.headers["cache-control"] == "private, no-store"
        assert len(q_ok.json()["items"]) == 1
        rx_video_id = q_ok.json()["items"][0]["video_id"]

        # Negative discovery assertions: ClassAction reaction video NEVER leaks into public catalog/graph/SW
        mall_cat = (REPO_ROOT / "public/member/mall-catalog.json").read_text(encoding="utf-8")
        pub_graph = (REPO_ROOT / "modules/foundups/pfmall/projections/fractal_tile_graph.public.json").read_text(encoding="utf-8")
        sw_js = (REPO_ROOT / "public/member/member-sw.js").read_text(encoding="utf-8")
        assert rx_video_id not in mall_cat
        assert rx_video_id not in pub_graph
        assert "'/pfmall/classaction'" in sw_js

        # Author withdrawal removes from discoverable list
        assert client.post(f"/pfmall/classaction/reactions/{rid}/withdraw", headers=hdrs, json={}).status_code == 200
        assert client.get("/pfmall/classaction/reactions?case_id=CUBE-CA-001&doc_id=TILE-DOC-01&guest_consent=true").json()["empty"] is True

        # Add documentation (quarantined)
        doc_sub = client.post(
            "/pfmall/classaction/documentation",
            headers=hdrs,
            json={"case_id": "CUBE-CA-002", "doc_id": "TILE-DOC-02", "citation_url": "https://www.supremecourt.gov/", "note": "Rule 23 filing link"},
        )
        assert doc_sub.status_code == 201
        assert doc_sub.json()["quarantine_status"] == "QUARANTINED_PENDING_REVIEW"

        # FAM Compute reserve/debit/release on failure -> clean debit on retry
        comp_fail = client.post(
            "/pfmall/classaction/compute/assign",
            headers=hdrs,
            json={"case_id": "CUBE-CA-001", "credits_amount": 30, "idempotency_key": "cmp-fail", "simulate_failure": True},
        )
        assert comp_fail.status_code == 201
        assert comp_fail.json()["state"] == "released"
        assert comp_fail.json()["wallet"]["credit_balance"] == 100

        comp_ok = client.post(
            "/pfmall/classaction/compute/assign",
            headers=hdrs,
            json={"case_id": "CUBE-CA-001", "credits_amount": 25, "idempotency_key": "cmp-ok"},
        )
        assert comp_ok.status_code == 201
        assert comp_ok.json()["state"] == "committed"
        assert comp_ok.json()["wallet"]["credit_balance"] == 75

        # Red Dog outage -> retry + durable CA-v1 proposal + idempotent promotion
        assert client.post("/pfmall/classaction/reddog/analyze", headers=hdrs, json={"case_id": "CUBE-CA-002", "simulate_outage": True}).status_code == 503
        assert client.post("/pfmall/classaction/reddog/analyze", headers=hdrs, json={"case_id": "CUBE-CA-002"}).status_code == 200
        prop = client.post(
            "/pfmall/classaction/proposals",
            headers=hdrs,
            json={"idempotency_key": "prop-1", "title": "Consumer Safety Case", "case_subject": "Public Widget Co", "summary": "Public docket citations"},
        )
        assert prop.status_code == 201
        pid = prop.json()["proposal_id"]
        sha = prop.json()["content_sha256"]
        assert client.post(f"/pfmall/classaction/proposals/{pid}/promote", headers=hdrs, json={"expected_content_sha256": sha, "child_foundup_id": "classaction_ca_003"}).status_code == 403
        assert client.post(f"/pfmall/classaction/proposals/{pid}/promote", headers=op_hdrs, json={"expected_content_sha256": "wrong", "child_foundup_id": "classaction_ca_003"}).status_code == 409
        prom1 = client.post(f"/pfmall/classaction/proposals/{pid}/promote", headers=op_hdrs, json={"expected_content_sha256": sha, "child_foundup_id": "classaction_ca_003"})
        prom2 = client.post(f"/pfmall/classaction/proposals/{pid}/promote", headers=op_hdrs, json={"expected_content_sha256": sha, "child_foundup_id": "classaction_ca_003"})
        assert prom1.status_code == 200 and prom1.json()["idempotent_replay"] is False
        assert prom2.status_code == 200 and prom2.json()["idempotent_replay"] is True

        # Attorney interest vs revocable case-scoped vetting + non-binding endorsement ballot
        assert client.post("/pfmall/classaction/attorney/interest", headers=hdrs, json={"case_id": "CUBE-CA-002", "bar_state": "CA", "firm_domain": "counsel.example"}).status_code == 200
        assert client.get("/pfmall/classaction/attorney/counsel-workspace?case_id=CUBE-CA-002", headers=hdrs).status_code == 403
        assert client.post("/pfmall/classaction/attorney/vetting", headers=hdrs, json={"target_actor_id": member_handle, "case_id": "CUBE-CA-002", "vetting_status": "vetted"}).status_code == 403
        assert client.post("/pfmall/classaction/attorney/vetting", headers=op_hdrs, json={"target_actor_id": member_handle, "case_id": "CUBE-CA-002", "vetting_status": "vetted"}).status_code == 200
        assert client.get("/pfmall/classaction/attorney/counsel-workspace?case_id=CUBE-CA-002", headers=hdrs).status_code == 200
        assert client.get("/pfmall/classaction/attorney/counsel-workspace?case_id=CUBE-CA-001", headers=hdrs).status_code == 403
        assert client.post("/pfmall/classaction/attorney/vetting", headers=op_hdrs, json={"target_actor_id": member_handle, "case_id": "CUBE-CA-002", "vetting_status": "revoked", "revoked_reason": "conflict"}).status_code == 200
        assert client.get("/pfmall/classaction/attorney/counsel-workspace?case_id=CUBE-CA-002", headers=hdrs).status_code == 403

        e1 = client.post("/pfmall/classaction/endorsements", headers=hdrs, json={"case_id": "CUBE-CA-002", "candidate_label": "Firm A"})
        e2 = client.post("/pfmall/classaction/endorsements", headers=hdrs, json={"case_id": "CUBE-CA-002", "candidate_label": "Firm B"})
        assert e1.json()["tally"]["total_votes"] == 1
        assert e2.json()["tally"]["counts"] == {"Firm B": 1}
        e3 = client.post("/pfmall/classaction/endorsements", headers=hdrs, json={"case_id": "CUBE-CA-002", "withdraw": True})
        assert e3.json()["tally"]["total_votes"] == 0
