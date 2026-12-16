"""Tests for ClassAction gate adapter, proposal quarantine, attorney vetting, and crypto/OPSEC."""

from __future__ import annotations

import hashlib
import time

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa

from modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake import (
    ClerkIntakePolicy,
)
from modules.foundups.classaction.src.attorney_vetting import (
    BarRecord,
    ConflictScreenRecord,
    FirmDomainRecord,
    IdentityRecord,
    VettingPacket,
    evaluate_vetting_packet,
)
from modules.foundups.classaction.src.crypto_watermark_opsec import (
    create_watermark_record,
    screen_sensitive_patterns,
    sha256_digest,
    sign_ed25519,
    verify_ed25519,
)
from modules.foundups.classaction.src.gate_adapter import (
    ClassActionGateAdapter,
    GateEnvironment,
    GateMode,
    RevocationStore,
    validate_allowlisted_return_route,
)
from modules.foundups.classaction.src.proposal_quarantine import (
    CounselApproval,
    ProposalAssessment,
    ProposalQuarantineStore,
)

ISSUER = "https://identity.example.com"
ORIGIN = "https://foundups.example.com"


@pytest.fixture(scope="module")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def clerk_policy(rsa_key) -> ClerkIntakePolicy:
    pem = rsa_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return ClerkIntakePolicy(
        issuer=ISSUER,
        authorized_parties=(ORIGIN,),
        public_key_pem=pem.decode("ascii"),
    )


def _signed_headers(rsa_key, sub: str = "user_CounselA", origin: str = ORIGIN) -> dict[str, str]:
    now = int(time.time())
    payload = {
        "iss": ISSUER,
        "azp": origin,
        "sub": sub,
        "sid": "sess_counsel1",
        "v": 2,
        "iat": now,
        "nbf": now - 5,
        "exp": now + 60,
    }
    token = jwt.encode(payload, rsa_key, algorithm="RS256")
    return {"Authorization": f"Bearer {token}", "Origin": origin}


def _requester_handle(sub: str) -> str:
    return "clerk_" + hashlib.sha256((ISSUER + "\0" + sub).encode("utf-8")).hexdigest()


class TestGateAdapter:
    def test_production_rejects_poc_transparent(self, clerk_policy):
        with pytest.raises(ValueError, match="production_rejects_poc_transparent_mode"):
            ClassActionGateAdapter(
                mode=GateMode.POC_TRANSPARENT,
                environment=GateEnvironment.PRODUCTION,
                clerk_policy=clerk_policy,
            )

    def test_poc_transparent_allows_public_and_synthetic_but_denies_restricted(self):
        gate = ClassActionGateAdapter(
            mode=GateMode.POC_TRANSPARENT,
            environment=GateEnvironment.LOCAL_DEMO,
        )
        pub = gate.authorize(visibility_class="PUBLIC_APPROVED", case_scope="CUBE-CA-001")
        syn = gate.authorize(visibility_class="SYNTHETIC_DEMO", case_scope="CUBE-CA-001")
        res = gate.authorize(
            visibility_class="RESTRICTED_COUNSEL",
            case_scope="CUBE-CA-001",
            client_flags={"isAdmin": True, "bypassGate": True},
        )
        assert pub.allowed is True and pub.simulated is True
        assert syn.allowed is True and syn.simulated is True
        assert res.allowed is False
        assert res.reason == "poc_transparent_denies_real_restricted_assets"

    def test_zero_trust_enforced_fail_closed_and_cross_case_isolation(self, rsa_key, clerk_policy):
        revocations = RevocationStore()
        handle_a = _requester_handle("user_CounselA")
        gate = ClassActionGateAdapter(
            mode=GateMode.ZERO_TRUST_ENFORCED,
            environment=GateEnvironment.PRODUCTION,
            clerk_policy=clerk_policy,
            counsel_entitlements={handle_a: frozenset({"CUBE-CA-001"})},
            revocation_store=revocations,
        )

        # Anonymous request fails closed even with tampered client flags.
        anon = gate.authorize(
            visibility_class="RESTRICTED_COUNSEL",
            case_scope="CUBE-CA-001",
            headers={},
            client_flags={"authenticated": True, "counsel": True},
        )
        assert anon.allowed is False

        # Missing policy fails closed.
        no_policy_gate = ClassActionGateAdapter(
            mode=GateMode.ZERO_TRUST_ENFORCED,
            environment=GateEnvironment.PRODUCTION,
            clerk_policy=None,
        )
        assert no_policy_gate.authorize(
            visibility_class="RESTRICTED_COUNSEL",
            case_scope="CUBE-CA-001",
            headers=_signed_headers(rsa_key, "user_CounselA"),
        ).allowed is False

        # Valid RS256 counsel token accesses scoped case CUBE-CA-001 only.
        ok = gate.authorize(
            visibility_class="RESTRICTED_COUNSEL",
            case_scope="CUBE-CA-001",
            headers=_signed_headers(rsa_key, "user_CounselA"),
        )
        assert ok.allowed is True
        assert ok.requester_handle == handle_a

        # Cross-case request to CUBE-CA-002 denied.
        cross = gate.authorize(
            visibility_class="RESTRICTED_COUNSEL",
            case_scope="CUBE-CA-002",
            headers=_signed_headers(rsa_key, "user_CounselA"),
        )
        assert cross.allowed is False
        assert cross.reason == "cross_case_scope_denied"

        # Revocation takes immediate effect.
        revocations.revoke(handle_a)
        revoked = gate.authorize(
            visibility_class="RESTRICTED_COUNSEL",
            case_scope="CUBE-CA-001",
            headers=_signed_headers(rsa_key, "user_CounselA"),
        )
        assert revoked.allowed is False
        assert revoked.reason == "counsel_access_revoked"

    def test_allowlisted_return_routes_reject_open_redirects_and_tokens(self):
        assert validate_allowlisted_return_route("/member/") == "/member/"
        assert validate_allowlisted_return_route("/member/foundup.html?id=classaction") == "/member/foundup.html?id=classaction"
        assert validate_allowlisted_return_route("https://evil.example/steal") is None
        assert validate_allowlisted_return_route("//evil.example/steal") is None
        assert validate_allowlisted_return_route("/member/?token=secret123") is None


class TestProposalQuarantine:
    def test_quarantine_requires_two_evidenced_assessments_and_counsel_and_invalidates_on_edit(self):
        store = ProposalQuarantineStore(max_bytes=4096, max_per_submitter=2)
        p = store.submit_proposal(
            submitter_id="sub_1",
            title="Kistenmacher Docket Follow-Up",
            summary="Track N.D. Cal. 5:26-cv-13448 docket schedule.",
            source_urls=["https://www.govinfo.gov/app/details/USCOURTS-cand-3_26-cv-13448"],
        )
        assert p.status == "QUARANTINED"
        assert store.list_public_approved() == []

        # Dedup returns same proposal without incrementing submitter count.
        dup = store.submit_proposal(
            submitter_id="sub_1",
            title="Kistenmacher Docket Follow-Up",
            summary="Track N.D. Cal. 5:26-cv-13448 docket schedule.",
            source_urls=["https://www.govinfo.gov/app/details/USCOURTS-cand-3_26-cv-13448"],
        )
        assert dup.proposal_id == p.proposal_id

        # Self-assessment blocked.
        with pytest.raises(ValueError, match="submitter_cannot_self_assess"):
            store.add_assessment(
                p.proposal_id,
                ProposalAssessment("sub_1", p.content_sha256, ["doc:1"], "EVIDENCED_PASS"),
            )

        # Single assessment insufficient.
        store.add_assessment(
            p.proposal_id,
            ProposalAssessment("reviewer_1", p.content_sha256, ["doc:1"], "EVIDENCED_PASS"),
        )
        with pytest.raises(ValueError, match="requires_two_independent_evidenced_assessments"):
            store.promote(p.proposal_id)

        # Second assessment without counsel approval insufficient.
        store.add_assessment(
            p.proposal_id,
            ProposalAssessment("reviewer_2", p.content_sha256, ["doc:2"], "EVIDENCED_PASS"),
        )
        with pytest.raises(ValueError, match="requires_designated_counsel_approval"):
            store.promote(p.proposal_id)

        # Counsel approval binds to current hash; editing invalidates!
        store.set_counsel_approval(
            p.proposal_id,
            CounselApproval("counsel_1", p.content_sha256, approved=True),
        )
        store.revise_proposal(
            p.proposal_id,
            title="Kistenmacher Docket Follow-Up (Edited)",
            summary="Updated summary invalidates prior approvals.",
            source_urls=["https://www.govinfo.gov/app/details/USCOURTS-cand-3_26-cv-13448"],
        )
        assert p.revision == 2
        with pytest.raises(ValueError, match="requires_two_independent_evidenced_assessments"):
            store.promote(p.proposal_id)

        # Re-assess and re-approve against revision 2 hash succeeds.
        store.add_assessment(
            p.proposal_id,
            ProposalAssessment("reviewer_1", p.content_sha256, ["doc:1"], "EVIDENCED_PASS"),
        )
        store.add_assessment(
            p.proposal_id,
            ProposalAssessment("reviewer_2", p.content_sha256, ["doc:2"], "EVIDENCED_PASS"),
        )
        store.set_counsel_approval(
            p.proposal_id,
            CounselApproval("counsel_1", p.content_sha256, approved=True),
        )
        assert store.promote(p.proposal_id) == "PUBLIC_APPROVED"
        exported = store.list_public_approved()
        assert len(exported) == 1
        assert "submitter_id" not in exported[0]


class TestAttorneyVettingAndCryptoOpsec:
    def _base_packet(self, **overrides) -> VettingPacket:
        base = dict(
            attorney_id="atty_1",
            case_scope="CUBE-CA-002",
            bar_record=BarRecord("CA", "CA-BAR-SYN-001", "ACTIVE", "State Bar public lookup", "2026-12-02", "Active status checked 2026-12-02"),
            firm_record=FirmDomainRecord("Example Counsel LLP", "examplecounsel.org", False, "Firm domain verification", "2026-12-02"),
            identity_record=IdentityRecord("clerk_abc", "idp_plus_bar_attestation", "2026-12-02"),
            conflict_record=ConflictScreenRecord("NO_MATCH_FOUND", "N.D. Cal. parties", "2026-12-02", "Public party check only"),
            designated_counsel_decision="ADMIT",
            revalidate_after_utc="2027-03-01T00:00:00Z",
        )
        base.update(overrides)
        return VettingPacket(**base)

    def test_screening_outage_and_heuristic_identity_stay_review_required(self):
        outage = evaluate_vetting_packet(
            self._base_packet(
                conflict_record=ConflictScreenRecord("SCREENING_OUTAGE", "N.D. Cal.", "2026-12-02", "Provider timeout"),
            )
        )
        assert outage.status == "REVIEW_REQUIRED" and outage.admitted is False

        heuristic = evaluate_vetting_packet(
            self._base_packet(
                identity_record=IdentityRecord("clerk_abc", "domain_heuristic_only", "2026-12-02"),
            )
        )
        assert heuristic.status == "REVIEW_REQUIRED" and heuristic.admitted is False

        admitted = evaluate_vetting_packet(self._base_packet())
        assert admitted.status == "ADMITTED" and admitted.admitted is True

    def test_ed25519_watermark_and_supplemental_opsec(self):
        priv = ed25519.Ed25519PrivateKey.generate()
        pub = priv.public_key()
        text = "Evidentiary docket text stays untouched."
        sig = sign_ed25519(priv, text)
        assert verify_ed25519(pub, text, sig) is True
        assert verify_ed25519(pub, text + " tampered", sig) is False

        wm = create_watermark_record(
            document_id="TILE-DOC-01",
            evidentiary_text=text,
            counsel_session_tag="counsel_sess_demo",
            issued_at_utc="2026-12-02T09:00:00Z",
        )
        assert wm.content_sha256 == sha256_digest(text)
        assert wm.prevents_copying is False
        assert wm.proves_leaker_identity is False
        assert wm.survives_screenshots is False
        assert wm.claimant_identifiers_embedded is False

        with pytest.raises(ValueError, match="claimant"):
            create_watermark_record(
                document_id="TILE-DOC-01",
                evidentiary_text=text,
                counsel_session_tag="claimant_id_123",
                issued_at_utc="2026-12-02T09:00:00Z",
            )

        clean = screen_sensitive_patterns("Routine accessibility note.")
        assert clean.flagged is False and clean.classification_certified is False
        assert clean.storage_model == "logical_segregation"

        flagged = screen_sensitive_patterns("ATTORNEY-CLIENT PRIVILEGED memo 123-45-6789")
        assert flagged.flagged is True and flagged.halt_flow is True

