# Teach Me INTERFACE (WSP 11)

Pure, declarative PoC contracts. No side effects, no network, no IO.

## `teachme_contracts` (`modules/foundups/teachme/src/teachme_contracts.py`)

### Constants

- `TEACHME_REUSE_BOUNDARY`: declarative reuse map for `getk`, `autopost`, and `pfmall` (`/f/teachme`, `idb_teachme`).
- `VENUE_CONSENT_SCOPES`: `{"ONE_OFF_FREE", "RECURRING_FREE", "PAID_SINGLE", "PAID_AND_RECURRING"}`.
- `VENUE_NON_ENDORSEMENT_NOTICE`: explicit statement that listed venues confirm location consent only with zero endorsement.

### Dataclasses

- `TeacherProfile(teacher_id, display_name, languages, subjects, bio="", verification_state="DRAFT", publication_consent=False, member_id_ref=None)`
  - `to_public_dict()` strips `member_id_ref` and `publication_consent`.
- `Venue(venue_id, public_name, approved_public_location, permission_status="DRAFT", accessibility="", terms_evidence_ref=None, claims_endorsement=False)`
  - `to_public_dict()` strips `terms_evidence_ref`, sets `venue_endorsement=False`, and fails closed if `claims_endorsement=True`.
- `VenueConsentRecord(consent_id, venue_id, granted_at_utc, expires_at_utc, consent_scope="ONE_OFF_FREE", allows_paid=False, allows_recurring=False, revoked=False, revoked_at_utc=None, endorsement_granted=False, evidence_ref=None)`
  - Validates UTC timestamps (`expires_at_utc > granted_at_utc`) and scope invariants (`ONE_OFF_FREE` cannot allow paid or recurring offers).
- `LessonOffer(offer_id, teacher_id, venue_id, language, level, modality, duration_minutes, capacity, price_minor, currency="JPY", cancellation_terms="", visibility="DRAFT", status="DRAFT", is_recurring=False)`
  - Enforces positive duration, capacity >= 1, non-negative `price_minor`, valid visibility/status.
- `AvailabilitySlot(slot_id, offer_id, start_utc, end_utc, timezone_iana, capacity, booked_count=0, revision=1)`
  - Enforces UTC ISO timestamps, `end_utc > start_utc`, IANA timezone, capacity bounds, and optimistic concurrency via `reserve(expected_revision)` / `release()`.
- `BookingRequest(request_id, slot_id, learner_ref, idempotency_key, expires_at_utc, state="REQUESTED", version=1)`
  - `transition(next_state, *, actor_role, actor_ref, teacher_ref, slot, expected_version, now_utc)` enforces valid transitions (`REQUESTED -> ACCEPTED/DECLINED/CANCELLED/EXPIRED`, `ACCEPTED -> CANCELLED/COMPLETED`), role/tenant authorization, optimistic locking, and capacity release on decline/cancel/expiry.
- `BookingRegistry` -- enforces per-learner idempotency keys and prevents duplicate active bookings per `(slot_id, learner_ref)`.
- `BenefitReceipt(proof_id, booking_id, consented_summary, verified_completion)` -- requires `verified_completion=True`.
- `TeachMeRosterConsistencyReport(foundup_id, project_ticker, public_surface_status, score_eligibility, is_public_excluded, reuse_targets)` -- output of `reconcile_teachme_roster_snapshot(...)`.

### Gates & Providers

- `TeachMeActionGate().allows(action, *, is_member, is_verified_teacher=False, is_venue_approved=False, has_valid_venue_consent=True) -> bool`
  - Public discovery actions (`browse`, `view`, `search_lens`) allowed for all; member/teacher/venue actions gated; unknown actions fail closed (`False`).
- `validate_real_offer_venue_consent(venue, offer, consent, *, now_utc) -> VenueConsentRecord`
  - Fails closed on missing, mismatched, expired, not-yet-active, or revoked consent; denies paid/recurring offers under `ONE_OFF_FREE`; rejects endorsement claims (`claims_endorsement` / `endorsement_granted`).
- `build_public_offer_projection(teacher, venue, offer, *, venue_consent=None, now_utc=None, require_venue_consent=False) -> dict`
  - Fails closed unless teacher is `APPROVED` with `publication_consent=True`, venue is `APPROVED` (`claims_endorsement=False`), and offer is `APPROVED` with `PUBLIC_DISCOVERY` visibility; strips all disallowed private fields (`member_id_ref`, `terms_evidence_ref`, `consent_id`, `evidence_ref`, etc.) and includes `venue_endorsement=False` + `venue_non_endorsement_notice`.
- `build_real_offer_projection(teacher, venue, offer, *, venue_consent, now_utc) -> dict`
  - Enforces mandatory `validate_real_offer_venue_consent` before building the public offer projection.
- `build_private_preview_projection(teacher, venue, offer, *, venue_consent=None, now_utc=None, require_venue_consent=False) -> dict`
  - Builds a private-preview fixture card (`preview_only=True`, `public_release=False`, `venue_endorsement=False`) for `PRIVATE_PREVIEW` or `PUBLIC_DISCOVERY` approved offers while preserving all consent and privacy gates.
- `reconcile_teachme_roster_snapshot(manifest, registry_entry, score_record) -> TeachMeRosterConsistencyReport`
  - Pure reconciliation check enforcing stable identity, `TOKEN_DEFERRED`, `hidden`/`not_listed` registry status, and `registry_only`/`private_hold` score eligibility.
- `DeferredLocationCaptureProvider`
  - `deferred=True`, `followup_slice="TEACHME_AUTOPOST_GEOSNAP_ADAPTER_PHASE2"`; `capture_intent(...)` raises `NotImplementedError`.
