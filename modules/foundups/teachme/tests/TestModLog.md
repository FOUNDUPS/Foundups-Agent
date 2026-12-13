# Teach Me TestModLog

## 2026-12-13 - Offline integration, venue-consent gate, and roster reconciliation (`TEACHME-ONBOARD-20261213`)

- Extended `test_teachme_contracts.py` with tests for `VenueConsentRecord` scope invariants, fail-closed `validate_real_offer_venue_consent` / `build_real_offer_projection` checks (missing/mismatched/expired/revoked consent and `ONE_OFF_FREE` denying paid/recurring offers), explicit venue-non-endorsement boundary, `build_private_preview_projection`, `TEACHME_REUSE_BOUNDARY`, and `reconcile_teachme_roster_snapshot` drift rejection.
- Extended `test_teachme_manifest.py` with revision-safe roster reconciliation across `foundup_manifest.json`, `foundup_registry.json`, and `foundup_score_catalog.json` plus programmatic verification via read-only `pfmall`/`public_catalog_projector` exporters that `teachme` stays excluded from `public/member/discovery/foundup-scores.json`, `build_mall_catalog()`, and `generate_projection()` while valid in internal shell discovery.

## 2026-12-13 - Phase 1 PoC contract and manifest tests (`TEACHME-ONBOARD-20261213`)

- Added `test_teachme_manifest.py` and `test_teachme_contracts.py` covering manifest compliance, hidden registry boundaries, booking state machine, concurrency/idempotency, privacy sanitization, and AST purity.
