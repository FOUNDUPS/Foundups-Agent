#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teach Me PoC contract tests -- pure, offline, deterministic, no PII."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from modules.foundups.teachme.src.teachme_contracts import (
    AUTOPOST_GEOSNAP_FOLLOWUP_SLICE,
    PRIVACY_DISALLOWED_PUBLIC_FIELDS,
    TEACHME_REUSE_BOUNDARY,
    VENUE_NON_ENDORSEMENT_NOTICE,
    AvailabilitySlot,
    BenefitReceipt,
    BookingRegistry,
    DeferredLocationCaptureProvider,
    LessonOffer,
    TeacherProfile,
    TeachMeActionGate,
    TeachMeContractError,
    Venue,
    VenueConsentRecord,
    build_private_preview_projection,
    build_public_offer_projection,
    build_real_offer_projection,
    reconcile_teachme_roster_snapshot,
    validate_real_offer_venue_consent,
)

CONTRACTS_SRC = (
    Path(__file__).resolve().parents[1] / "src" / "teachme_contracts.py"
)


def _approved_teacher() -> TeacherProfile:
    return TeacherProfile(
        teacher_id="tch_001",
        display_name="Sensei Sample",
        languages=("en", "ja"),
        subjects=("English Conversation",),
        verification_state="APPROVED",
        publication_consent=True,
        member_id_ref="mem_private_001",
    )


def _approved_venue(*, claims_endorsement: bool = False) -> Venue:
    return Venue(
        venue_id="ven_001",
        public_name="Sakai Community Cafe (Sample)",
        approved_public_location="Fukui / Sakai District",
        permission_status="APPROVED",
        accessibility="Step-free entrance",
        terms_evidence_ref="private_consent_ref_001",
        claims_endorsement=claims_endorsement,
    )


def _approved_offer(
    *,
    price_minor: int = 1500,
    is_recurring: bool = False,
    visibility: str = "PUBLIC_DISCOVERY",
    venue_id: str = "ven_001",
) -> LessonOffer:
    return LessonOffer(
        offer_id="off_001",
        teacher_id="tch_001",
        venue_id=venue_id,
        language="en",
        level="beginner",
        modality="in_person",
        duration_minutes=60,
        capacity=2,
        price_minor=price_minor,
        currency="JPY",
        cancellation_terms="24h notice",
        visibility=visibility,
        status="APPROVED",
        is_recurring=is_recurring,
    )


def _venue_consent(
    *,
    venue_id: str = "ven_001",
    consent_scope: str = "ONE_OFF_FREE",
    allows_paid: bool = False,
    allows_recurring: bool = False,
    granted_at_utc: str = "2026-12-01T00:00:00Z",
    expires_at_utc: str = "2026-12-31T23:59:59Z",
    revoked: bool = False,
    revoked_at_utc: str | None = None,
    endorsement_granted: bool = False,
) -> VenueConsentRecord:
    return VenueConsentRecord(
        consent_id="cns_001",
        venue_id=venue_id,
        granted_at_utc=granted_at_utc,
        expires_at_utc=expires_at_utc,
        consent_scope=consent_scope,
        allows_paid=allows_paid,
        allows_recurring=allows_recurring,
        revoked=revoked,
        revoked_at_utc=revoked_at_utc,
        endorsement_granted=endorsement_granted,
        evidence_ref="private_signed_consent_001",
    )


def test_action_gate_fail_closed_and_role_gated():
    gate = TeachMeActionGate()
    assert gate.allows("browse", is_member=False) is True
    assert gate.allows("view", is_member=False) is True
    assert gate.allows("search_lens", is_member=False) is True
    assert gate.allows("request_slot", is_member=False) is False
    assert gate.allows("request_slot", is_member=True) is True
    assert gate.allows("create_offer", is_member=True, is_verified_teacher=True, is_venue_approved=False) is False
    assert gate.allows("create_offer", is_member=True, is_verified_teacher=True, is_venue_approved=True, has_valid_venue_consent=False) is False
    assert gate.allows("create_offer", is_member=True, is_verified_teacher=True, is_venue_approved=True, has_valid_venue_consent=True) is True
    assert gate.allows("unknown_admin_override", is_member=True, is_verified_teacher=True, is_venue_approved=True) is False


def test_unapproved_venue_and_unconsented_teacher_denied():
    teacher = _approved_teacher()
    unapproved_venue = Venue(
        venue_id="ven_002",
        public_name="Unverified Cafe",
        approved_public_location="Fukui",
        permission_status="DRAFT",
    )
    offer = LessonOffer(
        offer_id="off_002",
        teacher_id="tch_001",
        venue_id="ven_002",
        language="en",
        level="beginner",
        modality="in_person",
        duration_minutes=45,
        capacity=1,
        price_minor=1000,
        visibility="PUBLIC_DISCOVERY",
        status="APPROVED",
    )
    with pytest.raises(TeachMeContractError):
        build_public_offer_projection(teacher, unapproved_venue, offer)

    no_consent_teacher = TeacherProfile(
        teacher_id="tch_001",
        display_name="Sensei Sample",
        languages=("en",),
        subjects=("English",),
        verification_state="APPROVED",
        publication_consent=False,
    )
    with pytest.raises(TeachMeContractError):
        build_public_offer_projection(no_consent_teacher, _approved_venue(), _approved_offer())


def test_real_offer_venue_consent_gate_fail_closed():
    now_utc = "2026-12-13T12:00:00Z"
    venue = _approved_venue()
    teacher = _approved_teacher()
    free_one_off_offer = _approved_offer(price_minor=0, is_recurring=False)
    paid_offer = _approved_offer(price_minor=1500, is_recurring=False)
    recurring_free_offer = _approved_offer(price_minor=0, is_recurring=True)

    # Missing consent fails closed.
    with pytest.raises(TeachMeContractError):
        validate_real_offer_venue_consent(venue, free_one_off_offer, None, now_utc=now_utc)
    with pytest.raises(TeachMeContractError):
        build_public_offer_projection(teacher, venue, free_one_off_offer, require_venue_consent=True, now_utc=now_utc)

    # Mismatched venue consent denied.
    with pytest.raises(TeachMeContractError):
        validate_real_offer_venue_consent(
            venue,
            free_one_off_offer,
            _venue_consent(venue_id="ven_other"),
            now_utc=now_utc,
        )

    # Expired or not-yet-active consent denied.
    with pytest.raises(TeachMeContractError):
        validate_real_offer_venue_consent(
            venue,
            free_one_off_offer,
            _venue_consent(expires_at_utc="2026-12-13T12:00:00Z"),
            now_utc=now_utc,
        )
    with pytest.raises(TeachMeContractError):
        validate_real_offer_venue_consent(
            venue,
            free_one_off_offer,
            _venue_consent(granted_at_utc="2026-12-14T00:00:00Z"),
            now_utc=now_utc,
        )

    # Revoked consent (flag or timestamp <= now) denied.
    with pytest.raises(TeachMeContractError):
        validate_real_offer_venue_consent(
            venue,
            free_one_off_offer,
            _venue_consent(revoked=True),
            now_utc=now_utc,
        )
    with pytest.raises(TeachMeContractError):
        validate_real_offer_venue_consent(
            venue,
            free_one_off_offer,
            _venue_consent(revoked_at_utc="2026-12-13T11:59:59Z"),
            now_utc=now_utc,
        )

    # One-off free approval authorizes one-off free offer, NEVER paid or recurring use.
    one_off_free_consent = _venue_consent(consent_scope="ONE_OFF_FREE")
    proj = build_real_offer_projection(
        teacher,
        venue,
        free_one_off_offer,
        venue_consent=one_off_free_consent,
        now_utc=now_utc,
    )
    assert proj["venue_endorsement"] is False
    assert proj["venue_non_endorsement_notice"] == VENUE_NON_ENDORSEMENT_NOTICE
    with pytest.raises(TeachMeContractError):
        build_real_offer_projection(
            teacher,
            venue,
            paid_offer,
            venue_consent=one_off_free_consent,
            now_utc=now_utc,
        )
    with pytest.raises(TeachMeContractError):
        build_real_offer_projection(
            teacher,
            venue,
            recurring_free_offer,
            venue_consent=one_off_free_consent,
            now_utc=now_utc,
        )

    # Scope construction guards prevent malformed ONE_OFF_FREE / RECURRING_FREE / PAID_SINGLE records.
    with pytest.raises(TeachMeContractError):
        _venue_consent(consent_scope="ONE_OFF_FREE", allows_paid=True)
    with pytest.raises(TeachMeContractError):
        _venue_consent(consent_scope="ONE_OFF_FREE", allows_recurring=True)
    with pytest.raises(TeachMeContractError):
        _venue_consent(consent_scope="RECURRING_FREE", allows_paid=True)
    with pytest.raises(TeachMeContractError):
        _venue_consent(consent_scope="PAID_SINGLE", allows_recurring=True)

    # Paid and recurring consent authorizes paid recurring offers.
    paid_rec_consent = _venue_consent(
        consent_scope="PAID_AND_RECURRING",
        allows_paid=True,
        allows_recurring=True,
    )
    paid_rec_proj = build_real_offer_projection(
        teacher,
        venue,
        _approved_offer(price_minor=2000, is_recurring=True),
        venue_consent=paid_rec_consent,
        now_utc=now_utc,
    )
    assert paid_rec_proj["price_minor"] == 2000
    assert paid_rec_proj["is_recurring"] is True


def test_venue_non_endorsement_boundary_enforced():
    now_utc = "2026-12-13T12:00:00Z"
    teacher = _approved_teacher()
    offer = _approved_offer(price_minor=0)

    claiming_venue = _approved_venue(claims_endorsement=True)
    with pytest.raises(TeachMeContractError):
        claiming_venue.to_public_dict()
    with pytest.raises(TeachMeContractError):
        build_public_offer_projection(teacher, claiming_venue, offer)
    with pytest.raises(TeachMeContractError):
        validate_real_offer_venue_consent(
            _approved_venue(),
            offer,
            _venue_consent(endorsement_granted=True),
            now_utc=now_utc,
        )


def test_private_preview_projection_and_reuse_framing():
    now_utc = "2026-12-13T12:00:00Z"
    preview_offer = _approved_offer(price_minor=0, visibility="PRIVATE_PREVIEW")
    preview = build_private_preview_projection(
        _approved_teacher(),
        _approved_venue(),
        preview_offer,
        venue_consent=_venue_consent(),
        now_utc=now_utc,
        require_venue_consent=True,
    )
    assert preview["visibility"] == "PRIVATE_PREVIEW"
    assert preview["preview_only"] is True
    assert preview["public_release"] is False
    assert preview["venue_endorsement"] is False
    for key in PRIVACY_DISALLOWED_PUBLIC_FIELDS:
        assert key not in preview
        assert key not in preview["teacher"]
        assert key not in preview["venue"]

    assert set(TEACHME_REUSE_BOUNDARY.keys()) == {"getk", "autopost", "pfmall"}
    assert "GetK" in TEACHME_REUSE_BOUNDARY["getk"]
    assert AUTOPOST_GEOSNAP_FOLLOWUP_SLICE in TEACHME_REUSE_BOUNDARY["autopost"]
    assert "/f/teachme" in TEACHME_REUSE_BOUNDARY["pfmall"]


def test_roster_consistency_snapshot_rejects_public_drift():
    manifest = {
        "foundup_id": "teachme",
        "project_ticker": "TEACHME",
        "routing_prefix": "/f/teachme",
        "data_namespace": "idb_teachme",
        "token_status": "TOKEN_DEFERRED",
        "token_symbol": None,
    }
    registry_row = {
        "foundup_id": "teachme",
        "project_ticker": "TEACHME",
        "public_surface_status": "hidden",
        "mall_entry_status": "not_listed",
        "portfolio_ready": False,
        "token_status": "TOKEN_DEFERRED",
        "token_symbol": None,
    }
    score_row = {
        "foundup_id": "teachme",
        "eligibility": "registry_only",
        "advisory_only": True,
        "grants_promotion": False,
        "grants_token_or_access": False,
    }
    report = reconcile_teachme_roster_snapshot(manifest, registry_row, score_row)
    assert report.is_public_excluded is True
    assert report.public_surface_status == "hidden"

    with pytest.raises(TeachMeContractError):
        reconcile_teachme_roster_snapshot(
            manifest,
            {**registry_row, "public_surface_status": "listed"},
            score_row,
        )
    with pytest.raises(TeachMeContractError):
        reconcile_teachme_roster_snapshot(
            manifest,
            registry_row,
            {**score_row, "eligibility": "public_catalog"},
        )


def test_public_projection_strips_private_identity_and_evidence_refs():
    proj = build_public_offer_projection(_approved_teacher(), _approved_venue(), _approved_offer())
    for key in PRIVACY_DISALLOWED_PUBLIC_FIELDS:
        assert key not in proj
        assert key not in proj["teacher"]
        assert key not in proj["venue"]


def test_invalid_price_duration_capacity_and_timestamps_rejected():
    with pytest.raises(TeachMeContractError):
        LessonOffer("o", "t", "v", "en", "b", "in_person", 0, 1, 100)
    with pytest.raises(TeachMeContractError):
        LessonOffer("o", "t", "v", "en", "b", "in_person", 60, 0, 100)
    with pytest.raises(TeachMeContractError):
        LessonOffer("o", "t", "v", "en", "b", "in_person", 60, 1, -1)
    with pytest.raises(TeachMeContractError):
        AvailabilitySlot("s", "o", "2026-12-20T10:00:00Z", "2026-12-20T09:00:00Z", "Asia/Tokyo", 1)


def test_booking_idempotency_concurrency_overbooking_and_release():
    slot = AvailabilitySlot(
        slot_id="slot_001",
        offer_id="off_001",
        start_utc="2026-12-20T01:00:00Z",
        end_utc="2026-12-20T02:00:00Z",
        timezone_iana="Asia/Tokyo",
        capacity=1,
    )
    reg = BookingRegistry()

    # Stale slot revision denied.
    with pytest.raises(TeachMeContractError):
        reg.submit_request(
            request_id="req_stale",
            slot=slot,
            expected_slot_revision=99,
            learner_ref="lrn_1",
            idempotency_key="idem_1",
            expires_at_utc="2026-12-19T12:00:00Z",
        )

    req1 = reg.submit_request(
        request_id="req_1",
        slot=slot,
        expected_slot_revision=1,
        learner_ref="lrn_1",
        idempotency_key="idem_1",
        expires_at_utc="2026-12-19T12:00:00Z",
    )
    assert slot.booked_count == 1
    assert slot.revision == 2

    # Duplicate idempotency denied.
    with pytest.raises(TeachMeContractError):
        reg.submit_request(
            request_id="req_dup_idem",
            slot=slot,
            expected_slot_revision=2,
            learner_ref="lrn_1",
            idempotency_key="idem_1",
            expires_at_utc="2026-12-19T12:00:00Z",
        )

    # Overbooking denied.
    with pytest.raises(TeachMeContractError):
        reg.submit_request(
            request_id="req_over",
            slot=slot,
            expected_slot_revision=2,
            learner_ref="lrn_2",
            idempotency_key="idem_2",
            expires_at_utc="2026-12-19T12:00:00Z",
        )

    # Unauthorized cross-tenant cancellation denied.
    with pytest.raises(TeachMeContractError):
        req1.transition(
            "CANCELLED",
            actor_role="learner",
            actor_ref="lrn_intruder",
            teacher_ref="tch_001",
            slot=slot,
            expected_version=1,
            now_utc="2026-12-19T10:00:00Z",
        )

    # Learner cancels -> capacity released cleanly.
    req1.transition(
        "CANCELLED",
        actor_role="learner",
        actor_ref="lrn_1",
        teacher_ref="tch_001",
        slot=slot,
        expected_version=1,
        now_utc="2026-12-19T10:00:00Z",
    )
    reg.release_active(req1)
    assert req1.state == "CANCELLED"
    assert slot.booked_count == 0

    # New learner books and expires -> capacity released.
    req2 = reg.submit_request(
        request_id="req_2",
        slot=slot,
        expected_slot_revision=slot.revision,
        learner_ref="lrn_2",
        idempotency_key="idem_2",
        expires_at_utc="2026-12-19T12:00:00Z",
    )
    req2.transition(
        "EXPIRED",
        actor_role="system",
        actor_ref="system",
        teacher_ref="tch_001",
        slot=slot,
        expected_version=1,
        now_utc="2026-12-19T12:01:00Z",
    )
    reg.release_active(req2)
    assert req2.state == "EXPIRED"
    assert slot.booked_count == 0


def test_benefit_receipt_requires_verified_completion_and_deferred_geosnap():
    with pytest.raises(TeachMeContractError):
        BenefitReceipt("prf_1", "req_1", "Completed sample lesson", verified_completion=False)
    receipt = BenefitReceipt("prf_1", "req_1", "Completed sample lesson", verified_completion=True)
    assert receipt.verified_completion is True

    provider = DeferredLocationCaptureProvider()
    assert provider.deferred is True
    with pytest.raises(NotImplementedError):
        provider.capture_intent("Learn English on weekends")


def test_contracts_module_is_pure_no_network_no_io():
    tree = ast.parse(CONTRACTS_SRC.read_text(encoding="utf-8"))
    banned_modules = {
        "subprocess", "socket", "ssl", "urllib", "requests", "httpx", "http",
        "ftplib", "ctypes", "importlib", "multiprocessing", "os", "sys",
        "shutil", "pathlib", "pickle", "marshal",
    }
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not (imported & banned_modules)

    banned_calls = {"open", "eval", "exec", "compile", "__import__", "input"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in banned_calls
