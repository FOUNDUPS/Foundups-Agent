# HapticSign TestModLog

## 2026-12-28 - Offline verification-result call-chain regressions

- Successor qualification after independent HOLD: add a deterministic revocation
  during receipt validation and a host-lock fixture spanning verification through
  gate decision. Snapshot rechecks are defense in depth, not atomic policy
  revocation. Trusted caller policy serialization remains an explicit prerequisite.
  Full tenant suite: 40 passed / 3 subtests; combined content/tenant suite:
  63 passed / 105 subtests. Optimized tenant: 40 passed / 3 subtests.

- Retained all original 18 HS-001/HS-002 cases and existing manifest checks unchanged.
- Added 11 verification-binding tests (including three explicit clock subcases).
  The original source reported 11 failed / 3 passed including subtest outcomes;
  the corrected module reports 38 passed / 3 subtests passed for the full tenant
  suite, both normal and optimized Python. This is synthetic local evidence only.
- Combined tenant and existing content-campaign suite: 61 passed / 105 subtests
  passed. The existing real SOCIAL adapter's synthetic preparation/reconciliation
  produced no provider/model/storage effect; publish was rejected. No live
  account, release, haptics, human/animal or publication qualification is claimed.

## 2026-12-14 - 18-case trust-boundary + manifest/exporter suite (`HAPTICSIGN-CODEBASE-PAPERS-20261214`)

- Added `test_hapticsign_trust_boundary.py` (20 tests: Cases 01-18 deterministic synthetic matrix, non-bypassable gate + roster consistency snapshot, and AST stdlib-only purity scan).
- Added `test_hapticsign_manifest.py` (7 tests: manifest schema validation, WSP 104 namespaces, readiness flags all `False`, locked execution routing, hidden registry row, and programmatic `score_overlay`/`member_catalog_export`/`public_catalog_projector`/`pfmall.api` exclusion verification).
