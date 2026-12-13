#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Teach Me PoC Contracts -- pure, declarative location-first marketplace contract model.

Teach Me ("TEACHME") is a location-first marketplace PoC connecting independent
teachers and learners around verified public meeting venues, subjects, and
availability slots. This module is the offline PoC CONTRACT layer only: typed
packets, state transitions, fail-closed venue-consent gates, and roster/reuse
boundary declarations.

WSP 97 TRUTH BOUNDARIES:
  - Pure data + rules (stdlib dataclasses, datetime, typing only). No network,
    subprocess, file IO, or external imports.
  - Synthetic fixtures only: no private addresses, phone numbers, emails, or
    exact participant whereabouts in public projections.
  - No venue consent or partner endorsement is claimed; unapproved, mismatched,
    expired, or revoked venue consents fail closed; one-off free approvals never
    authorize paid or recurring offers.
  - Reuse framing preserved: identity/membership via GetK, GeoSnap via AutoPost,
    and storefront/runtime hosting via shared Fractal Mall (/f/teachme, idb_teachme).
  - Live AutoPost GeoSnap, translation, bookings, payments, and token issuance
    are deferred and fail closed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, FrozenSet, List, Mapping, Optional, Set, Tuple

AUTOPOST_GEOSNAP_FOLLOWUP_SLICE = "TEACHME_AUTOPOST_GEOSNAP_ADAPTER_PHASE2"

TEACHME_REUSE_BOUNDARY: Dict[str, str] = {
    "getk": "Reuse GetK membership, identity, and discovery primitives instead of duplicating member auth.",
    "autopost": f"Reuse AutoPost GeoSnap intent capture via {AUTOPOST_GEOSNAP_FOLLOWUP_SLICE}.",
    "pfmall": "Reuse shared Fractal Mall shell (/f/teachme) and tenant namespace (idb_teachme).",
}

VENUE_NON_ENDORSEMENT_NOTICE = (
    "Listed meeting venue denotes approved session location consent only; "
    "no venue endorsement or sponsorship is implied."
)

VENUE_OFFER_STATUSES: FrozenSet[str] = frozenset(
    {"DRAFT", "REVIEW_PENDING", "APPROVED", "SUSPENDED"}
)

VENUE_CONSENT_SCOPES: FrozenSet[str] = frozenset(
    {"ONE_OFF_FREE", "RECURRING_FREE", "PAID_SINGLE", "PAID_AND_RECURRING"}
)

BOOKING_STATES: FrozenSet[str] = frozenset(
    {"REQUESTED", "ACCEPTED", "DECLINED", "CANCELLED", "EXPIRED", "COMPLETED"}
)

ALLOWED_VISIBILITIES: FrozenSet[str] = frozenset(
    {"DRAFT", "PRIVATE_PREVIEW", "PUBLIC_DISCOVERY"}
)

PUBLIC_DISCOVERY_ACTIONS: FrozenSet[str] = frozenset(
    {"browse", "view", "search_lens"}
)

MEMBER_GATED_ACTIONS: FrozenSet[str] = frozenset(
    {
        "request_slot",
        "propose_venue",
        "create_offer",
        "accept_booking",
        "decline_booking",
        "cancel_booking",
        "complete_lesson",
    }
)

PRIVACY_DISALLOWED_PUBLIC_FIELDS: FrozenSet[str] = frozenset(
    {
        "member_id",
        "member_id_ref",
        "learner_id",
        "learner_ref",
        "private_address",
        "phone",
        "email",
        "exact_coordinates",
        "terms_evidence_ref",
        "consent_id",
        "consent_evidence_ref",
        "evidence_ref",
        "granted_at_utc",
    }
)

_TERMINAL_BOOKING_STATES: FrozenSet[str] = frozenset(
    {"DECLINED", "CANCELLED", "EXPIRED", "COMPLETED"}
)


class TeachMeContractError(ValueError):
    """Raised when a Teach Me contract invariant or gate is violated."""


def _parse_utc_iso(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise TeachMeContractError("Timestamp must be a non-empty ISO-8601 UTC string")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise TeachMeContractError(f"Invalid ISO-8601 timestamp: {value}") from exc
    if dt.tzinfo is None:
        raise TeachMeContractError(f"Timestamp must include UTC offset or 'Z': {value}")
    return dt


@dataclass
class TeacherProfile:
    """Synthetic/opaque teacher profile; private member_id_ref is never public."""

    teacher_id: str
    display_name: str
    languages: Tuple[str, ...]
    subjects: Tuple[str, ...]
    bio: str = ""
    verification_state: str = "DRAFT"
    publication_consent: bool = False
    member_id_ref: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.teacher_id or not self.display_name:
            raise TeachMeContractError("teacher_id and display_name are required")
        if self.verification_state not in VENUE_OFFER_STATUSES:
            raise TeachMeContractError(
                f"Invalid teacher verification_state: {self.verification_state}"
            )
        if not self.languages or not self.subjects:
            raise TeachMeContractError("At least one language and one subject are required")

    def to_public_dict(self) -> Dict[str, object]:
        return {
            "teacher_id": self.teacher_id,
            "display_name": self.display_name,
            "languages": list(self.languages),
            "subjects": list(self.subjects),
            "bio": self.bio,
            "verification_state": self.verification_state,
        }


@dataclass
class Venue:
    """Meeting venue contract; unapproved venues and endorsement claims fail closed."""

    venue_id: str
    public_name: str
    approved_public_location: str
    permission_status: str = "DRAFT"
    accessibility: str = ""
    terms_evidence_ref: Optional[str] = None
    claims_endorsement: bool = False

    def __post_init__(self) -> None:
        if not self.venue_id or not self.public_name or not self.approved_public_location:
            raise TeachMeContractError(
                "venue_id, public_name, and approved_public_location are required"
            )
        if self.permission_status not in VENUE_OFFER_STATUSES:
            raise TeachMeContractError(
                f"Invalid venue permission_status: {self.permission_status}"
            )

    def to_public_dict(self) -> Dict[str, object]:
        if self.claims_endorsement:
            raise TeachMeContractError(
                "Venue non-endorsement boundary violated: claims_endorsement must be False"
            )
        return {
            "venue_id": self.venue_id,
            "public_name": self.public_name,
            "approved_public_location": self.approved_public_location,
            "permission_status": self.permission_status,
            "accessibility": self.accessibility,
            "venue_endorsement": False,
        }


@dataclass(frozen=True)
class VenueConsentRecord:
    """Scoped, time-bounded, revocable consent record for real venue offers."""

    consent_id: str
    venue_id: str
    granted_at_utc: str
    expires_at_utc: str
    consent_scope: str = "ONE_OFF_FREE"
    allows_paid: bool = False
    allows_recurring: bool = False
    revoked: bool = False
    revoked_at_utc: Optional[str] = None
    endorsement_granted: bool = False
    evidence_ref: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.consent_id or not self.venue_id:
            raise TeachMeContractError("consent_id and venue_id are required")
        if self.consent_scope not in VENUE_CONSENT_SCOPES:
            raise TeachMeContractError(f"Invalid venue consent_scope: {self.consent_scope}")
        if self.consent_scope == "ONE_OFF_FREE" and (self.allows_paid or self.allows_recurring):
            raise TeachMeContractError(
                "ONE_OFF_FREE consent cannot set allows_paid=True or allows_recurring=True"
            )
        if self.consent_scope == "RECURRING_FREE" and self.allows_paid:
            raise TeachMeContractError("RECURRING_FREE consent cannot set allows_paid=True")
        if self.consent_scope == "PAID_SINGLE" and self.allows_recurring:
            raise TeachMeContractError("PAID_SINGLE consent cannot set allows_recurring=True")
        granted_dt = _parse_utc_iso(self.granted_at_utc)
        expires_dt = _parse_utc_iso(self.expires_at_utc)
        if expires_dt <= granted_dt:
            raise TeachMeContractError("expires_at_utc must be strictly after granted_at_utc")
        if self.revoked_at_utc is not None:
            _parse_utc_iso(self.revoked_at_utc)


@dataclass
class LessonOffer:
    """Declarative lesson offer linked to a teacher and venue."""

    offer_id: str
    teacher_id: str
    venue_id: str
    language: str
    level: str
    modality: str
    duration_minutes: int
    capacity: int
    price_minor: int
    currency: str = "JPY"
    cancellation_terms: str = ""
    visibility: str = "DRAFT"
    status: str = "DRAFT"
    is_recurring: bool = False

    def __post_init__(self) -> None:
        if not self.offer_id or not self.teacher_id or not self.venue_id:
            raise TeachMeContractError("offer_id, teacher_id, and venue_id are required")
        if self.duration_minutes <= 0:
            raise TeachMeContractError("duration_minutes must be > 0")
        if self.capacity < 1:
            raise TeachMeContractError("capacity must be >= 1")
        if self.price_minor < 0:
            raise TeachMeContractError("price_minor must be >= 0")
        if self.visibility not in ALLOWED_VISIBILITIES:
            raise TeachMeContractError(f"Invalid visibility: {self.visibility}")
        if self.status not in VENUE_OFFER_STATUSES:
            raise TeachMeContractError(f"Invalid offer status: {self.status}")


@dataclass
class AvailabilitySlot:
    """Time-bounded slot with capacity and optimistic revision counter."""

    slot_id: str
    offer_id: str
    start_utc: str
    end_utc: str
    timezone_iana: str
    capacity: int
    booked_count: int = 0
    revision: int = 1

    def __post_init__(self) -> None:
        if not self.slot_id or not self.offer_id:
            raise TeachMeContractError("slot_id and offer_id are required")
        if not self.timezone_iana or "/" not in self.timezone_iana:
            raise TeachMeContractError("timezone_iana must be a valid IANA zone string")
        start_dt = _parse_utc_iso(self.start_utc)
        end_dt = _parse_utc_iso(self.end_utc)
        if end_dt <= start_dt:
            raise TeachMeContractError("end_utc must be strictly after start_utc")
        if self.capacity < 1:
            raise TeachMeContractError("capacity must be >= 1")
        if self.booked_count < 0 or self.booked_count > self.capacity:
            raise TeachMeContractError("booked_count must be within [0, capacity]")
        if self.revision < 1:
            raise TeachMeContractError("revision must be >= 1")

    def reserve(self, expected_revision: int) -> None:
        if expected_revision != self.revision:
            raise TeachMeContractError(
                f"Stale slot revision: expected {expected_revision}, actual {self.revision}"
            )
        if self.booked_count >= self.capacity:
            raise TeachMeContractError("Slot is at full capacity; overbooking denied")
        self.booked_count += 1
        self.revision += 1

    def release(self) -> None:
        if self.booked_count <= 0:
            raise TeachMeContractError("Cannot release capacity from an empty slot")
        self.booked_count -= 1
        self.revision += 1


@dataclass
class BookingRequest:
    """Declarative booking request state machine with idempotency and expiry."""

    request_id: str
    slot_id: str
    learner_ref: str
    idempotency_key: str
    expires_at_utc: str
    state: str = "REQUESTED"
    version: int = 1

    def __post_init__(self) -> None:
        if not self.request_id or not self.slot_id or not self.learner_ref or not self.idempotency_key:
            raise TeachMeContractError(
                "request_id, slot_id, learner_ref, and idempotency_key are required"
            )
        _parse_utc_iso(self.expires_at_utc)
        if self.state not in BOOKING_STATES:
            raise TeachMeContractError(f"Invalid booking state: {self.state}")
        if self.version < 1:
            raise TeachMeContractError("version must be >= 1")

    def transition(
        self,
        next_state: str,
        *,
        actor_role: str,
        actor_ref: str,
        teacher_ref: str,
        slot: AvailabilitySlot,
        expected_version: int,
        now_utc: str,
    ) -> None:
        if next_state not in BOOKING_STATES:
            raise TeachMeContractError(f"Unknown booking state: {next_state}")
        if expected_version != self.version:
            raise TeachMeContractError(
                f"Stale booking version: expected {expected_version}, actual {self.version}"
            )
        if self.state in _TERMINAL_BOOKING_STATES:
            raise TeachMeContractError(f"Cannot transition from terminal state {self.state}")
        if slot.slot_id != self.slot_id:
            raise TeachMeContractError("Slot mismatch for booking transition")

        now_dt = _parse_utc_iso(now_utc)
        exp_dt = _parse_utc_iso(self.expires_at_utc)

        if next_state == "EXPIRED":
            if self.state != "REQUESTED" or now_dt < exp_dt:
                raise TeachMeContractError("Booking has not expired or is not REQUESTED")
            slot.release()
        elif next_state in ("ACCEPTED", "DECLINED"):
            if self.state != "REQUESTED":
                raise TeachMeContractError(f"Can only {next_state} from REQUESTED")
            if actor_role != "teacher" or actor_ref != teacher_ref:
                raise TeachMeContractError("Unauthorized teacher transition")
            if next_state == "DECLINED":
                slot.release()
        elif next_state == "CANCELLED":
            if self.state not in ("REQUESTED", "ACCEPTED"):
                raise TeachMeContractError("Can only CANCEL from REQUESTED or ACCEPTED")
            is_owner_learner = actor_role == "learner" and actor_ref == self.learner_ref
            is_owner_teacher = actor_role == "teacher" and actor_ref == teacher_ref
            if not (is_owner_learner or is_owner_teacher):
                raise TeachMeContractError("Unauthorized cross-tenant cancellation")
            slot.release()
        elif next_state == "COMPLETED":
            if self.state != "ACCEPTED":
                raise TeachMeContractError("Can only COMPLETE an ACCEPTED booking")
            if actor_role != "teacher" or actor_ref != teacher_ref:
                raise TeachMeContractError("Unauthorized completion transition")
        else:
            raise TeachMeContractError(f"Unsupported transition target: {next_state}")

        self.state = next_state
        self.version += 1


class BookingRegistry:
    """In-memory synthetic booking index enforcing idempotency and capacity."""

    def __init__(self) -> None:
        self._seen_idempotency: Set[Tuple[str, str]] = set()
        self._active_by_slot_learner: Set[Tuple[str, str]] = set()
        self._requests: Dict[str, BookingRequest] = {}

    def submit_request(
        self,
        *,
        request_id: str,
        slot: AvailabilitySlot,
        expected_slot_revision: int,
        learner_ref: str,
        idempotency_key: str,
        expires_at_utc: str,
    ) -> BookingRequest:
        key_pair = (learner_ref, idempotency_key)
        if key_pair in self._seen_idempotency:
            raise TeachMeContractError("Duplicate idempotency_key for learner")
        active_pair = (slot.slot_id, learner_ref)
        if active_pair in self._active_by_slot_learner:
            raise TeachMeContractError("Duplicate active booking for learner and slot")

        slot.reserve(expected_slot_revision)
        req = BookingRequest(
            request_id=request_id,
            slot_id=slot.slot_id,
            learner_ref=learner_ref,
            idempotency_key=idempotency_key,
            expires_at_utc=expires_at_utc,
        )
        self._seen_idempotency.add(key_pair)
        self._active_by_slot_learner.add(active_pair)
        self._requests[request_id] = req
        return req

    def release_active(self, req: BookingRequest) -> None:
        if req.state in ("DECLINED", "CANCELLED", "EXPIRED"):
            self._active_by_slot_learner.discard((req.slot_id, req.learner_ref))


@dataclass
class BenefitReceipt:
    """Minimized proof record emitted only for verified completed bookings."""

    proof_id: str
    booking_id: str
    consented_summary: str
    verified_completion: bool

    def __post_init__(self) -> None:
        if not self.proof_id or not self.booking_id or not self.consented_summary:
            raise TeachMeContractError("proof_id, booking_id, and consented_summary are required")
        if not self.verified_completion:
            raise TeachMeContractError("BenefitReceipt requires verified_completion=True")


@dataclass
class TeachMeActionGate:
    """Fail-closed action gate: public discovery open; deeper actions gated."""

    def allows(
        self,
        action: str,
        *,
        is_member: bool,
        is_verified_teacher: bool = False,
        is_venue_approved: bool = False,
        has_valid_venue_consent: bool = True,
    ) -> bool:
        if action in PUBLIC_DISCOVERY_ACTIONS:
            return True
        if action not in MEMBER_GATED_ACTIONS:
            return False
        if not is_member:
            return False
        if action == "create_offer":
            return bool(is_verified_teacher and is_venue_approved and has_valid_venue_consent)
        if action in ("accept_booking", "decline_booking", "complete_lesson"):
            return bool(is_verified_teacher)
        return True


def validate_real_offer_venue_consent(
    venue: Venue,
    offer: LessonOffer,
    consent: Optional[VenueConsentRecord],
    *,
    now_utc: str,
) -> VenueConsentRecord:
    """Fail-closed venue-consent gate for real Teach Me offers."""
    if consent is None:
        raise TeachMeContractError("Real offer requires an active VenueConsentRecord")
    if venue.permission_status != "APPROVED":
        raise TeachMeContractError("Unapproved venue cannot accept real offers")
    if venue.claims_endorsement or consent.endorsement_granted:
        raise TeachMeContractError(
            "Venue non-endorsement boundary violated: endorsement cannot be claimed or granted"
        )
    if offer.venue_id != venue.venue_id or consent.venue_id != venue.venue_id:
        raise TeachMeContractError("Venue consent mismatch for offer venue_id")
    if consent.revoked:
        raise TeachMeContractError("Revoked venue consent cannot authorize offer")

    now_dt = _parse_utc_iso(now_utc)
    if consent.revoked_at_utc is not None and now_dt >= _parse_utc_iso(consent.revoked_at_utc):
        raise TeachMeContractError("Venue consent was revoked before evaluation timestamp")
    if now_dt < _parse_utc_iso(consent.granted_at_utc):
        raise TeachMeContractError("Venue consent is not yet active")
    if now_dt >= _parse_utc_iso(consent.expires_at_utc):
        raise TeachMeContractError("Expired venue consent cannot authorize offer")

    if offer.price_minor > 0 and (
        not consent.allows_paid or consent.consent_scope in ("ONE_OFF_FREE", "RECURRING_FREE")
    ):
        raise TeachMeContractError(
            "Free or one-off free venue consent cannot authorize a paid offer"
        )
    if offer.is_recurring and (
        not consent.allows_recurring or consent.consent_scope in ("ONE_OFF_FREE", "PAID_SINGLE")
    ):
        raise TeachMeContractError(
            "One-off venue consent cannot authorize a recurring offer"
        )
    return consent


def _assert_clean_public_payload(payload: Dict[str, object]) -> None:
    teacher_dict = payload.get("teacher")
    venue_dict = payload.get("venue")
    for private_key in PRIVACY_DISALLOWED_PUBLIC_FIELDS:
        if (
            private_key in payload
            or (isinstance(teacher_dict, dict) and private_key in teacher_dict)
            or (isinstance(venue_dict, dict) and private_key in venue_dict)
        ):
            raise TeachMeContractError(f"PII field leaked in public projection: {private_key}")


def build_public_offer_projection(
    teacher: TeacherProfile,
    venue: Venue,
    offer: LessonOffer,
    *,
    venue_consent: Optional[VenueConsentRecord] = None,
    now_utc: Optional[str] = None,
    require_venue_consent: bool = False,
) -> Dict[str, object]:
    """Build a sanitized public discovery card after enforcing publish gates."""
    if offer.teacher_id != teacher.teacher_id:
        raise TeachMeContractError("Offer teacher_id mismatch")
    if offer.venue_id != venue.venue_id:
        raise TeachMeContractError("Offer venue_id mismatch")
    if venue.permission_status != "APPROVED":
        raise TeachMeContractError("Unapproved venue cannot be published")
    if venue.claims_endorsement:
        raise TeachMeContractError(
            "Venue non-endorsement boundary violated: claims_endorsement must be False"
        )
    if teacher.verification_state != "APPROVED" or not teacher.publication_consent:
        raise TeachMeContractError("Teacher must be approved with publication_consent=True")
    if offer.status != "APPROVED" or offer.visibility != "PUBLIC_DISCOVERY":
        raise TeachMeContractError("Offer must be APPROVED with visibility=PUBLIC_DISCOVERY")
    if require_venue_consent or venue_consent is not None:
        validate_real_offer_venue_consent(
            venue,
            offer,
            venue_consent,
            now_utc=now_utc or "",
        )

    payload: Dict[str, object] = {
        "offer_id": offer.offer_id,
        "language": offer.language,
        "level": offer.level,
        "modality": offer.modality,
        "duration_minutes": offer.duration_minutes,
        "capacity": offer.capacity,
        "price_minor": offer.price_minor,
        "currency": offer.currency,
        "is_recurring": offer.is_recurring,
        "cancellation_terms": offer.cancellation_terms,
        "venue_endorsement": False,
        "venue_non_endorsement_notice": VENUE_NON_ENDORSEMENT_NOTICE,
        "teacher": teacher.to_public_dict(),
        "venue": venue.to_public_dict(),
    }
    _assert_clean_public_payload(payload)
    return payload


def build_real_offer_projection(
    teacher: TeacherProfile,
    venue: Venue,
    offer: LessonOffer,
    *,
    venue_consent: VenueConsentRecord,
    now_utc: str,
) -> Dict[str, object]:
    """Build a public offer projection with mandatory real-offer venue consent verification."""
    return build_public_offer_projection(
        teacher,
        venue,
        offer,
        venue_consent=venue_consent,
        now_utc=now_utc,
        require_venue_consent=True,
    )


def build_private_preview_projection(
    teacher: TeacherProfile,
    venue: Venue,
    offer: LessonOffer,
    *,
    venue_consent: Optional[VenueConsentRecord] = None,
    now_utc: Optional[str] = None,
    require_venue_consent: bool = False,
) -> Dict[str, object]:
    """Build a private-preview fixture card for hidden Mall preview testing."""
    if offer.teacher_id != teacher.teacher_id:
        raise TeachMeContractError("Offer teacher_id mismatch")
    if offer.venue_id != venue.venue_id:
        raise TeachMeContractError("Offer venue_id mismatch")
    if venue.permission_status != "APPROVED":
        raise TeachMeContractError("Unapproved venue cannot be projected")
    if venue.claims_endorsement:
        raise TeachMeContractError(
            "Venue non-endorsement boundary violated: claims_endorsement must be False"
        )
    if teacher.verification_state != "APPROVED" or not teacher.publication_consent:
        raise TeachMeContractError("Teacher must be approved with publication_consent=True")
    if offer.status != "APPROVED" or offer.visibility not in ("PRIVATE_PREVIEW", "PUBLIC_DISCOVERY"):
        raise TeachMeContractError(
            "Private preview requires APPROVED offer with PRIVATE_PREVIEW or PUBLIC_DISCOVERY visibility"
        )
    if require_venue_consent or venue_consent is not None:
        validate_real_offer_venue_consent(
            venue,
            offer,
            venue_consent,
            now_utc=now_utc or "",
        )

    payload: Dict[str, object] = {
        "offer_id": offer.offer_id,
        "language": offer.language,
        "level": offer.level,
        "modality": offer.modality,
        "duration_minutes": offer.duration_minutes,
        "capacity": offer.capacity,
        "price_minor": offer.price_minor,
        "currency": offer.currency,
        "is_recurring": offer.is_recurring,
        "visibility": offer.visibility,
        "preview_only": True,
        "public_release": False,
        "venue_endorsement": False,
        "venue_non_endorsement_notice": VENUE_NON_ENDORSEMENT_NOTICE,
        "teacher": teacher.to_public_dict(),
        "venue": venue.to_public_dict(),
    }
    _assert_clean_public_payload(payload)
    return payload


@dataclass(frozen=True)
class TeachMeRosterConsistencyReport:
    """Revision-safe reconciliation snapshot across manifest, registry, and score catalog."""

    foundup_id: str
    project_ticker: str
    public_surface_status: str
    score_eligibility: str
    is_public_excluded: bool
    reuse_targets: Tuple[str, ...]


def reconcile_teachme_roster_snapshot(
    manifest: Mapping[str, object],
    registry_entry: Mapping[str, object],
    score_record: Mapping[str, object],
) -> TeachMeRosterConsistencyReport:
    """Verify Teach Me identity and hidden/non-public status across canonical records."""
    foundup_id = str(manifest.get("foundup_id") or "").strip()
    if foundup_id != "teachme":
        raise TeachMeContractError(f"Expected manifest foundup_id='teachme', got {foundup_id!r}")
    if registry_entry.get("foundup_id") != "teachme" or score_record.get("foundup_id") != "teachme":
        raise TeachMeContractError("foundup_id drift across manifest, registry, and score catalog")

    ticker = str(manifest.get("project_ticker") or "").strip()
    if ticker != "TEACHME" or registry_entry.get("project_ticker") != "TEACHME":
        raise TeachMeContractError("project_ticker drift for teachme")
    if manifest.get("routing_prefix") != "/f/teachme" or manifest.get("data_namespace") != "idb_teachme":
        raise TeachMeContractError("WSP 104 namespace drift on teachme manifest")
    if manifest.get("token_status") != "TOKEN_DEFERRED" or manifest.get("token_symbol") is not None:
        raise TeachMeContractError("Token deferral invariant violated on teachme manifest")
    if registry_entry.get("token_status") != "TOKEN_DEFERRED" or registry_entry.get("token_symbol") is not None:
        raise TeachMeContractError("Token deferral invariant violated on teachme registry row")

    public_status = str(registry_entry.get("public_surface_status") or "").strip()
    if public_status != "hidden" or registry_entry.get("mall_entry_status") != "not_listed":
        raise TeachMeContractError("teachme registry entry must remain hidden and not_listed")
    if registry_entry.get("portfolio_ready") is not False:
        raise TeachMeContractError("teachme portfolio_ready must remain False")

    score_eligibility = str(score_record.get("eligibility") or "").strip()
    if score_eligibility not in ("registry_only", "private_hold"):
        raise TeachMeContractError(
            f"teachme score record must stay non-public (registry_only/private_hold), got {score_eligibility!r}"
        )
    if (
        score_record.get("advisory_only") is not True
        or score_record.get("grants_promotion") is not False
        or score_record.get("grants_token_or_access") is not False
    ):
        raise TeachMeContractError("teachme score record violated advisory-only invariants")

    return TeachMeRosterConsistencyReport(
        foundup_id=foundup_id,
        project_ticker=ticker,
        public_surface_status=public_status,
        score_eligibility=score_eligibility,
        is_public_excluded=True,
        reuse_targets=tuple(sorted(TEACHME_REUSE_BOUNDARY.keys())),
    )


class DeferredLocationCaptureProvider:
    """Deferred AutoPost GeoSnap / intent-capture seam (no network, no live API)."""

    deferred = True
    followup_slice = AUTOPOST_GEOSNAP_FOLLOWUP_SLICE

    def capture_intent(self, text: str, *, locale: str = "ja-JP") -> None:
        raise NotImplementedError(
            "Live AutoPost GeoSnap capture is deferred in Teach Me Phase 1. "
            f"Owned by {AUTOPOST_GEOSNAP_FOLLOWUP_SLICE}."
        )
