# GotJunk test inventory

## 2026-12-11 — GotJunk 2 Mall adapter synthetic acceptance (`GOTJUNK-REFACTOR-20261211`)

- `test_mall_adapter.py` (`fixtures/gotjunk2_synthetic_fixture.json`): verifies default `gotjunk1_fallback` mode and zero-write rollback preserving `got-junk-pwa`/`captured_items`, legacy/adapter equivalence across `#2117` `search_gotjunk_public_listings`, `pfmall.shell_core.resolve_route`, manifest metadata, and `#2119` `plan_inventory`, strict owner/cross-FoundUp isolation, alert exclusion, offline deduplication/conflict rejection, and fail-closed `ListingProviderUnavailable`.
- `public/member/tests/gotjunk_mall_adapter_vm.mjs`: Node VM verification of default-OFF fallback, `?adapter=gotjunk2` opt-in mount for `gotjunk_001` only, 44px mobile controls, category filter, owner isolation, offline queueing, and UI rollback click.
- Ambient `.venv` limitation recorded transparently: `test_backend_security.py::test_patched_form_parser_and_multipart_upload` requires an isolated backend environment matching `backend/requirements.txt` (`python-multipart==0.0.31`); all other tests pass against synthetic fixtures with zero cloud access.

## 2026-10-19 — Multipart parser security upgrade

- `test_backend_security.py`: offline Firebase identity/configuration failures,
  issuer/signature checks, per-process rate admission, fixed/chunked body limits,
  and patched form-separator behavior plus FastAPI multipart upload compatibility.
- `test_migration_inventory.py`: metadata-only dry-run ordering/idempotency,
  conflicting owner/digest/state rejection, private-field and tenant rejection,
  redacted reports, and empty inventories without cloud access.
- `test_manifest.py`: FoundUp manifest schema, routing, capability and lifecycle
  contracts. This does not prove deployed service availability.
- `security_rules.mjs`: Firestore/Storage emulator authorization, concurrent
  message/vote synchronization, and reservations; requires the isolated tools
  installation described in `../SECURITY.md`.
- `scripts/tests/test_ci_security_gate.py`: existing deployment regression also
  verifies backend/test-only changes do not trigger frontend/rule production
  rollout, while frontend and authorization-rule changes retain that trigger.

The existing backend test file was extended; no duplicate suite was introduced.
Run Python tests with the backend requirements, pytest and httpx, using
`python -B -m pytest -q -c /dev/null --noconftest -p no:cacheprovider modules/foundups/gotjunk/tests`.
Results and deployment limits are recorded in the module ModLog.
