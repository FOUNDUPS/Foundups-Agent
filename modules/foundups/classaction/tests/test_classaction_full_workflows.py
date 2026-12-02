"""End-to-end backend unit and FastAPI RS256 HTTP tests for ClassAction full workflows.

Covers:
  - Open public editions (all 6 TILE-DOC-00..05, no silent CUBE-CA-001 fallback, supersession)
  - Durable SQLite WAL reaction service (intents, 60s unlisted/reshare policy, idempotency,
    moderation, author withdrawal, provider drift delisting, audience-before-pagination)
  - Private documented-source intake, case proposals, and checked governance owner receipts
  - Unavailable external analysis, settlement or protected workspace returns an explicit result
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
from modules.foundups.classaction.src.reaction_provider import VideoObservation
from modules.foundups.classaction.src.workflows_service import ClassActionWorkflowOwners, ClassActionWorkflowsService
from modules.foundups.pfmall.http_api import app
from modules.foundups.pfmall.tile_graph_store import TileGraphAuthPolicy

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
    # Admission and external service evidence are configured independently.

    monkeypatch.setattr(app.state, "clerk_intake_policy", policy, raising=False)
    monkeypatch.setattr(app.state, "classaction_reaction_service", rx_svc, raising=False)
    monkeypatch.setattr(app.state, "classaction_workflows_service", wf_svc, raising=False)
    monkeypatch.setattr(app.state, "classaction_operator_handles", frozenset({operator_handle}), raising=False)
    monkeypatch.setattr(app.state, "classaction_admission_policy",
                        TileGraphAuthPolicy((), admitted_member_actors=(member_handle, operator_handle)), raising=False)
    monkeypatch.setattr(app.state, "classaction_provider_verifier",
                        lambda video_id: VideoObservation(True, "unlisted", True, True, 59000), raising=False)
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
            video_id="vidOK001abc",
            duration_ms=45000,
            link_reshare_consent=True,
            title="Hencely Reaction",
            audience="PUBLIC_APPROVED",
            guest_viewing_consent=True,
        )
        assert created["idempotent_replay"] is False
        assert created["status"] == "pending_review"
        replay = svc.attach_reaction(
            actor_id="member_1",
            idempotency_key="k-ok",
            intent_token=intent["intent_token"],
            video_id="vidOK001abc",
            duration_ms=45000,
            link_reshare_consent=True,
            title="Hencely Reaction",
            audience="PUBLIC_APPROVED",
            guest_viewing_consent=True,
        )
        assert replay["idempotent_replay"] is True
        assert replay["reaction_id"] == created["reaction_id"]

        # Audience before pagination & guest consent gate
        with pytest.raises(ReactionConflictError, match="publication_evidence_required"):
            svc.moderate_reaction(reaction_id=created["reaction_id"], decision="approve")
        svc.record_provider_observation(created["reaction_id"], VideoObservation(True, "unlisted", True, True, 45000), False)
        svc.moderate_reaction(reaction_id=created["reaction_id"], decision="approve")
        assert svc.query_discoverable_reactions(doc_id="TILE-DOC-01", viewer_role="guest", guest_consent=False)["consent_required"] is True
        res = svc.query_discoverable_reactions(doc_id="TILE-DOC-01", case_id="CUBE-CA-001", viewer_role="guest", guest_consent=True)
        assert res["total_eligible"] == 1
        assert res["items"][0]["video_id"] == "vidOK001abc"
        assert {"actor_id", "idempotency_key", "intent_token"}.isdisjoint(res["items"][0])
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
                video_id=f"vid_000000{idx}",
                duration_ms=10000,
                link_reshare_consent=True,
                audience="MEMBER_ONLY" if idx < 2 else "PUBLIC_APPROVED",
                guest_viewing_consent=idx == 2,
                now=1000.0 + idx,
            )
            svc.record_provider_observation(rx["reaction_id"], VideoObservation(True, "unlisted", True, True, 10000), False)
            svc.moderate_reaction(reaction_id=rx["reaction_id"], decision="approve")
        guest_page = svc.query_discoverable_reactions(doc_id="TILE-DOC-01", viewer_role="guest", guest_consent=True, limit=1, offset=0)
        assert guest_page["total_eligible"] == 1
        assert guest_page["items"][0]["video_id"] == "vid_0000002"
        svc.close()


class TestWorkflowsFAMAndHTTP:
    def test_configured_application_persists_reviewed_publication_across_startup(self, tmp_path, rsa_key, monkeypatch):
        import httpx

        member = _clerk_handle("user_member1")
        operator = _clerk_handle("user_operator1")
        policy_file = tmp_path / "clerk.json"
        policy_file.write_text(json.dumps({
            "issuer": ISSUER, "authorized_parties": [ORIGIN],
            "public_key_pem": rsa_key.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode("ascii"),
        }))
        provider_file = tmp_path / "provider-setting"
        provider_file.write_text("fixture")
        config_file = tmp_path / "classaction.json"
        config_file.write_text(json.dumps({
            "data_directory": str(tmp_path / "private"), "admitted_member_actors": [member, operator],
            "operator_actors": [operator], "youtube_api_key_file": str(provider_file),
        }))
        monkeypatch.setenv("PFMALL_CLASSACTION_CONFIG_FILE", str(config_file))
        monkeypatch.setenv("PFMALL_CLERK_POLICY_FILE", str(policy_file))
        media = {"id": "abcdefghijk", "status": {"uploadStatus": "processed", "privacyStatus": "unlisted",
                                                  "embeddable": True}, "contentDetails": {"duration": "PT1M"}}
        def fetch_provider(url, *, params, headers, timeout, follow_redirects):
            assert params["id"] == media["id"]
            return httpx.Response(200, request=httpx.Request("GET", url), json={"items": [media]})
        monkeypatch.setattr(httpx, "get", fetch_provider)
        path = "/pfmall/classaction/reactions"
        hdrs = _auth_headers(rsa_key)
        editor = _auth_headers(rsa_key, sub="user_operator1")
        query = {"doc_id": "TILE-DOC-01", "case_id": "CUBE-CA-001", "guest_consent": True}
        intent = {"doc_id": query["doc_id"], "case_id": query["case_id"], "return_to": "/member/?foundup=classaction"}
        source = {"case_id": query["case_id"], "doc_id": query["doc_id"], "citation_url": "https://research.example/edition",
                  "edition_revision": PUBLIC_EDITIONS_BY_ID[query["doc_id"]]["edition_revision"],
                  "source_revision": "edition-one", "review_consent": True, "idempotency_key": "source-1"}
        with TestClient(app) as client:
            added = client.post("/pfmall/classaction/documentation", headers=hdrs, json=source)
            assert added.status_code == 201
            contribution = added.json()["contribution_id"]
            assert client.post(path + "/intent", json=intent, headers=_auth_headers(rsa_key, sub="user_visitor")).status_code == 403
            created = client.post(path + "/intent", json=intent, headers=hdrs)
            assert created.status_code == 201
            upload = dict(idempotency_key="upload-receipt", intent_token=created.json()["intent_token"],
                          video_id=media["id"], title="Reviewed response", duration_ms=60000, segment_count=1,
                          privacy_status="unlisted", embeddable=True, public_playlist=False, link_reshare_consent=True,
                          audience="PUBLIC_APPROVED", guest_viewing_consent=True)
            result = client.post(path + "/attach", json=upload, headers=hdrs)
            assert result.status_code == 201
            assert set(result.json()) == {"reaction_id", "status", "idempotent_replay"}
            rid = result.json()["reaction_id"]
            assert client.get(path, params=query).json()["items"] == []
            approved = client.post(f"{path}/{rid}/moderate", headers=editor,
                                   json={"decision": "approve", "in_public_playlist": False})
            assert approved.status_code == 200
        with TestClient(app) as client:
            restored = client.post("/pfmall/classaction/documentation", headers=hdrs, json=source)
            assert restored.status_code == 200 and restored.json()["contribution_id"] == contribution
            assert restored.json()["idempotent_replay"]
            listed = client.get(path, params=query)
            assert listed.json()["items"][0]["video_id"] == media["id"]
            assert "no-store" in listed.headers["cache-control"]
            assert client.post(path + "/attach", headers=hdrs, json=upload).json()["idempotent_replay"]
            assert client.post(path + "/attach", headers=hdrs, json={**upload, "title": "Different"}).status_code == 409
            media["status"]["privacyStatus"] = "public"
            synced = client.post(f"{path}/{rid}/provider-sync", headers=editor, json={"in_public_playlist": False})
            assert synced.json()["status"] == "delisted"
            assert client.get(path, params=query).json()["items"] == []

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
                "audience": "PUBLIC_APPROVED",
                "guest_viewing_consent": True,
            },
        )
        assert ar.status_code == 201
        rid = ar.json()["reaction_id"]
        assert client.post(f"/pfmall/classaction/reactions/{rid}/moderate", headers=hdrs, json={"decision": "approve"}).status_code == 403
        assert client.post(f"/pfmall/classaction/reactions/{rid}/provider-sync", headers=hdrs, json={"provider_privacy_status": "unlisted"}).status_code == 403
        assert client.post(f"/pfmall/classaction/reactions/{rid}/moderate", headers=op_hdrs,
                           json={"decision": "approve", "in_public_playlist": False}).status_code == 200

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

        submission = {"case_id": "CUBE-CA-002", "doc_id": "TILE-DOC-02", "citation_url": "https://research.example/brief",
                      "edition_revision": PUBLIC_EDITIONS_BY_ID["TILE-DOC-02"]["edition_revision"],
                      "source_revision": "owner-edition-2", "review_consent": True, "idempotency_key": "source-one"}
        base = "/pfmall/classaction"
        assert client.post(base + "/documentation", headers=hdrs, json={**submission, "review_consent": False}).status_code == 422
        receipt = client.post(base + "/documentation", headers=hdrs, json=submission)
        assert receipt.status_code == 201 and receipt.json()["quarantine_status"] == "QUARANTINED_PENDING_REVIEW"
        assert client.post(base + "/documentation", headers=hdrs, json=submission).json()["contribution_id"] == receipt.json()["contribution_id"]
        assert client.post(base + "/documentation", headers=hdrs, json={**submission, "source_revision": "another"}).status_code == 409
        compute = {"case_id": "CUBE-CA-001", "credits_amount": 30, "idempotency_key": "compute-one"}
        assert client.post(base + "/compute/assign", headers=hdrs, json=compute).status_code == 503
        assert client.post(base + "/reddog/analyze", headers=hdrs, json={"case_id": "CUBE-CA-001"}).status_code == 503

        proposal = {"title": "Synthetic research request", "case_subject": "Fixture", "summary": "Check the public record."}
        creation = client.post(base + "/proposals", headers=hdrs, json={**proposal, "idempotency_key": "first"})
        assert creation.status_code == 201
        pid, first = creation.json()["proposal_id"], creation.json()["content_sha256"]
        promote = f"{base}/proposals/{pid}/promote"
        revision = {**proposal, "summary": "Check two records.", "source_urls": [], "expected_content_sha256": first}
        assert client.post(f"{base}/proposals/{pid}/revise", headers=op_hdrs, json=revision).status_code == 404
        updated = client.post(f"{base}/proposals/{pid}/revise", headers=hdrs, json=revision)
        assert updated.status_code == 200
        digest = updated.json()["content_sha256"]
        data = {"child_foundup_id": "classaction_ca_003", "expected_content_sha256": digest}
        assert client.post(promote, headers=hdrs, json=data).status_code == 403
        assert client.post(promote, headers=op_hdrs, json={**data, "expected_content_sha256": first}).status_code == 409
        assert client.post(promote, headers=op_hdrs, json={**data, "approved": True}).status_code == 503

        case = "CUBE-CA-002"
        interest = {"case_id": case, "bar_state": "CA", "firm_domain": "counsel.example", "endorsement_consent": True}
        assert client.post(base + "/attorney/interest", headers=hdrs, json=interest).status_code == 200
        vet = {"case_id": case, "target_actor_id": member_handle, "vetting_status": "vetted"}
        assert client.post(base + "/attorney/vetting", headers=hdrs, json=vet).status_code == 403
        reviewed = client.post(base + "/attorney/vetting", headers=op_hdrs, json={**vet, "bar_verified": True})
        assert reviewed.json()["vetting_status"] == "review_required"
        assert client.get(base + "/attorney/counsel-workspace", params={"case_id": case}, headers=hdrs).status_code == 403
        assert client.post(base + "/endorsements", headers=hdrs, json={"case_id": case, "candidate_label": "Firm A"}).status_code == 503


def test_explicit_root_video_scope_across_cases(configured_client):
    client, service, _ = configured_client
    for number, (case, audience, approve) in enumerate([
        ("CUBE-CA-001", "PUBLIC_APPROVED", True), ("CUBE-CA-002", "PUBLIC_APPROVED", True),
        ("CUBE-CA-002", "MEMBER_ONLY", True), ("CUBE-CA-001", "PUBLIC_APPROVED", False),
    ]):
        intent = service.create_capture_intent(actor_id="synthetic", case_id=case, doc_id="TILE-DOC-03", return_to="/member/")
        record = service.attach_reaction(actor_id="synthetic", idempotency_key=str(number), intent_token=intent["intent_token"],
                                        video_id=f"root_00000{number}", duration_ms=8000, audience=audience,
                                        link_reshare_consent=True, guest_viewing_consent=audience == "PUBLIC_APPROVED")
        if approve:
            service.record_provider_observation(record["reaction_id"], VideoObservation(True, "unlisted", True, True, 8000), False)
            service.moderate_reaction(reaction_id=record["reaction_id"], decision="approve")
    route = "/pfmall/classaction/reactions"
    assert client.get(route, params={"guest_consent": True}).status_code == 422
    assert client.get(route, params={"foundup_id": "other", "guest_consent": True}).status_code == 422
    assert client.get(route, params={"foundup_id": "classaction"}).json()["consent_required"]
    query = {"foundup_id": "classaction", "guest_consent": True, "limit": 1}
    first = client.get(route, params=query).json()
    second = client.get(route, params={**query, "offset": 1}).json()
    assert first["total_eligible"] == second["total_eligible"] == 2
    assert {first["items"][0]["case_id"], second["items"][0]["case_id"]} == {"CUBE-CA-001", "CUBE-CA-002"}


def test_member_capabilities_require_exact_origin_and_isolated_preview_identity(configured_client, rsa_key, monkeypatch):
    from modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake import ClerkIntakePolicy
    preview = "https://site--classaction-preview.web.app"
    prod = "https://play.example.org"
    key = rsa_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    path = "/pfmall/classaction/capabilities"
    client, _, _ = configured_client
    assert client.get(preview + path).json() == {"member_actions_available": False}
    policy = ClerkIntakePolicy(ISSUER, (preview, prod), key.decode("ascii"))
    monkeypatch.setattr(app.state, "classaction_clerk_policy", policy, raising=False)
    assert client.get(prod + path).json() == {"member_actions_available": True}
    assert client.get(preview + path).json() == {"member_actions_available": False}
    now = int(time.time())
    token = jwt.encode({"iss": ISSUER, "azp": preview, "sub": "user_member1", "sid": "sess_member1", "v": 2,
                        "iat": now, "nbf": now - 5, "exp": now + 120}, rsa_key, algorithm="RS256")
    response = client.post(preview + "/pfmall/classaction/proposals",
                           headers={"Origin": preview, "Authorization": "Bearer " + token},
                           json={"title": "Fixture", "case_subject": "Scope", "summary": "Private draft", "idempotency_key": "p1"})
    assert response.status_code == 503 and response.json()["detail"] == "preview_identity_unavailable"
    isolated = ClerkIntakePolicy("https://isolated-fixture.clerk.accounts.dev", (preview,), key.decode("ascii"))
    monkeypatch.setattr(app.state, "classaction_clerk_policy", isolated)
    ready = client.get(preview + path)
    assert ready.json() == {"member_actions_available": True} and "no-store" in ready.headers["cache-control"]
    assert client.get(preview + path, headers={"Origin": prod}).json() == {"member_actions_available": False}
    monkeypatch.delattr(app.state, "classaction_workflows_service")
    assert client.get(preview + path).json() == {"member_actions_available": False}


def test_legacy_governance_records_require_fresh_evidence(tmp_path):
    import sqlite3
    path = tmp_path / "workflows.sqlite3"
    service = ClassActionWorkflowsService(path)
    original = dict(actor_id="owner", idempotency_key="first", title="Source", case_subject="Fixture", summary="Review")
    confirmed = service.submit_case_proposal(**original)
    service.register_attorney_interest(actor_id="owner", case_id="CUBE-CA-001", bar_state="CA", firm_domain="fixture.example")
    service.close()
    with sqlite3.connect(path) as old:
        old.execute("""UPDATE proposal_quarantine SET submission_sha=NULL, content_sha256='legacy_hash',
                       quarantine_status='PROMOTED', promoted_foundup_id='classaction_legacy'""")
        old.execute("UPDATE attorney_profiles SET vetting_status='vetted', revalidate_epoch=NULL")
    reopened = ClassActionWorkflowsService(path)
    try:
        receipt = reopened.submit_case_proposal(**original)
        assert receipt["proposal_id"] == confirmed["proposal_id"] and receipt["idempotent_replay"]
        assert receipt["quarantine_status"] == "LEGACY_PROMOTION_UNVERIFIED"
        assert not reopened.check_counsel_workspace_access(actor_id="owner", case_id="CUBE-CA-001")
    finally:
        reopened.close()


def test_serving_governance_evidence_and_eligible_ballot(configured_client, rsa_key):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from modules.foundups.classaction.src.attorney_vetting import (
        BarRecord, ConflictScreenRecord, FirmDomainRecord, IdentityRecord, VettingPacket,
    )
    from modules.foundups.classaction.src.proposal_quarantine import CounselApproval, ProposalAssessment, QuarantinedProposal

    client, _, service = configured_client
    member, operator = _clerk_handle("user_member1"), _clerk_handle("user_operator1")
    mh, oh = _auth_headers(rsa_key), _auth_headers(rsa_key, sub="user_operator1")
    base, case = "/pfmall/classaction", "CUBE-CA-002"
    proposal = client.post(base + "/proposals", headers=mh, json={
        "idempotency_key": "reviewed", "title": "Review fixture", "summary": "Compare public records.", "case_subject": "Research"})
    pid, digest = proposal.json()["proposal_id"], proposal.json()["content_sha256"]
    record = QuarantinedProposal(pid, member, "Review fixture", "Compare public records.", [], digest)
    reviews = lambda proposal_id, sha: record
    path = f"{base}/proposals/{pid}/promote"
    child = "classaction_reviewed"
    data = {"child_foundup_id": child, "expected_content_sha256": digest}
    service.owners = ClassActionWorkflowOwners(proposal_reviews=reviews)
    assert client.post(path, headers=oh, json=data).json()["detail"] == "requires_two_independent_evidenced_assessments"
    record.assessments = [ProposalAssessment(who, digest, ["private-review-ref"], "EVIDENCED_PASS") for who in ("one", "two")]
    assert client.post(path, headers=oh, json=data).json()["detail"] == "requires_designated_counsel_approval"
    record.counsel_approval = CounselApproval("designated", digest, True)
    assert client.post(path, headers=oh, json=data).status_code == 503
    registration = SimpleNamespace(foundup_id=child, immutable_metadata={})
    registry = SimpleNamespace(get_foundup=lambda child_id: registration)
    service.owners = ClassActionWorkflowOwners(proposal_reviews=reviews, child_registry=registry)
    assert client.post(path, headers=oh, json=data).status_code == 409
    registration.immutable_metadata.update(parent_foundup_id="classaction", proposal_id=pid, content_sha256=digest)
    assert client.post(path, headers=oh, json=data).json()["quarantine_status"] == "PROMOTED"
    assert client.post(path, headers=oh, json=data).json()["idempotent_replay"]

    now = datetime.now(timezone.utc)
    at = now.isoformat()
    packet = VettingPacket(member, case, BarRecord("CA", "synthetic", "ACTIVE", "fixture", at, "one state"),
        FirmDomainRecord("Synthetic firm", "counsel.example", False, "fixture", at),
        IdentityRecord(member, "idp_plus_bar_attestation", at),
        ConflictScreenRecord("NO_MATCH_FOUND", "synthetic case only", at, "one case"),
        "ADMIT", (now + timedelta(days=1)).isoformat())
    service.owners = ClassActionWorkflowOwners(vetting_packet=lambda actor, scope: packet)
    service.electorates = {case: frozenset({operator})}
    interest = {"bar_state": "CA", "firm_domain": "counsel.example", "case_id": case}
    vet = {"target_actor_id": member, "case_id": case, "vetting_status": "vetted"}
    client.post(base + "/attorney/interest", headers=mh, json=interest).raise_for_status()
    hidden = client.post(base + "/attorney/vetting", headers=oh, json=vet).json()
    assert hidden["vetting_status"] == "vetted" and hidden["candidate_id"] is None
    assert client.get(base + "/endorsements", headers=oh, params={"case_id": case}).json()["candidates"] == {}
    shown = client.post(base + "/attorney/interest", headers=mh, json={**interest, "endorsement_consent": True})
    candidate = shown.json()["candidate_id"]
    assert candidate and client.get(base + "/endorsements", headers=oh, params={"case_id": case}).json()["candidates"] == {candidate: "counsel.example"}
    vote = {"case_id": case, "candidate_id": candidate}
    assert client.post(base + "/endorsements", headers=mh, json=vote).status_code == 403
    assert client.post(base + "/endorsements", headers=oh, json={**vote, "candidate_id": "free text"}).status_code == 422
    for _ in range(2):
        assert client.post(base + "/endorsements", headers=oh, json=vote).json()["tally"]["counts"] == {candidate: 1}
    assert client.get(base + "/attorney/counsel-workspace", headers=mh, params={"case_id": case}).status_code == 503
    assert client.get(base + "/attorney/counsel-workspace", headers=mh, params={"case_id": "CUBE-CA-001"}).status_code == 403
    assert client.post(base + "/attorney/vetting", headers=oh, json={**vet, "vetting_status": "revoked"}).status_code == 200
    assert client.get(base + "/endorsements", headers=oh, params={"case_id": case}).json()["tally"]["total_votes"] == 0
    assert client.post(base + "/endorsements", headers=oh, json={"case_id": case, "withdraw": True}).json()["status"] == "withdrawn"
