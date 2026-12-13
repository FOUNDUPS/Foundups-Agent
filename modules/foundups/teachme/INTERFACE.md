# Teach Me INTERFACE (WSP 11)

Pure, declarative Phase 1 PoC contracts. No side effects, no network, no IO.

## `teachme_contracts` (`modules/foundups/teachme/src/teachme_contracts.py`)

### Dataclasses

- `TeacherProfile(teacher_id, display_name, languages, subjects, bio="", verification_state="DRAFT", publication_consent=False, member_id_ref=None)`
  - `to_public_dict()` strips `member_id_ref` and `publication_consent`.
- `Venue(venue_id, public_name, approved_public_location, permission_status="DRAFT", accessibility="", terms_evidence_ref=None)`
  - `to_public_dict()` strips `terms_evidence_ref`.
- `LessonOffer(offer_id, teacher_id, venue_id, language, level, modality, duration_minutes, capacity, price_minor, currency="JPY", cancellation_terms="", visibility="DRAFT", status="DRAFT")`
  - Enforces positive duration, capacity >= 1, non-negative `price_minor`, valid visibility/status.
- `AvailabilitySlot(slot_id, offer_id, start_utc, end_utc, timezone_iana, capacity, booked_count=0, revision=1)`
  - Enforces UTC ISO timestamps, `end_utc > start_utc`, IANA timezone, capacity bounds, and optimistic concurrency via `reserve(expected_revision)` / `release()`.
- `BookingRequest(request_id, slot_id, learner_ref, idempotency_key, expires_at_utc, state="REQUESTED", version=1)`
  - `transition(next_state, *, actor_role, actor_ref, teacher_ref, slot, expected_version, now_utc)` enforces valid transitions (`REQUESTED -> ACCEPTED/DECLINED/CANCELLED/EXPIRED`, `ACCEPTED -> CANCELLED/COMPLETED`), role/tenant authorization, optimistic locking, and capacity release on decline/cancel/expiry.
- `BookingRegistry` -- enforces per-learner idempotency keys and prevents duplicate active bookings per `(slot_id, learner_ref)`.
- `BenefitReceipt(proof_id, booking_id, consented_summary, verified_completion)` -- requires `verified_completion=True`.

### Gates & Providers

- `TeachMeActionGate().allows(action, *, is_member, is_verified_teacher=False, is_venue_approved=False) -> bool`
  - Public discovery actions (`browse`, `view`, `search_lens`) allowed for all; member/teacher/venue actions gated; unknown actions fail closed (`False`).
- `build_public_offer_projection(teacher, venue, offer) -> dict`
  - Fails closed unless teacher is `APPROVED` with `publication_consent=True`, venue is `APPROVED`, and offer is `APPROVED` with `PUBLIC_DISCOVERY` visibility; strips all disallowed private fields.
- `DeferredLocationCaptureProvider`
  - `deferred=True`, `followup_slice="TEACHME_AUTOPOST_GEOSNAP_ADAPTER_PHASE2"`; `capture_intent(...)` raises `NotImplementedError`.
