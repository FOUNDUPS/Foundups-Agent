# TestModLog — `modules/foundups/openip/monitoring_dae/tests/`

## 2026-12-13 — Offline Acceptance Hardening (`OPENIP-MONITOR-DAE-20261213`)
- Extended `test_openip_monitoring_dae.py` to 10 deterministic offline synthetic tests covering:
  - `JP_PCT_ROUTE_AND_DATE`: explicit `NOT_APPLICABLE`, `NEEDS_VERIFICATION`, `UPCOMING_ESTIMATE`, and `ELAPSED_ESTIMATE` classification, conflicting domestic-vs-PCT fail-closed routing, non-authoritative notice separation from verified JP status, and guard ensuring elapsed windows never inflate WSP 15 due-soon urgency (`deferability=1`).
  - `DRAFT_IS_NOT_PUBLICATION`: `DRAFT` + `CONTENT_INTEGRITY_ONLY` + `bars_future_claims=False` in EN/JP dossier text, and negative/positive `verify_defensive_publication_release` gates requiring version-matched publicly accessible artifact + independently evidenced availability date + counsel approval.
  - `PRE_PRIORITY_SCREEN_NOT_EXHAUSTIVE`: strict `publication_date < target_priority_date` gate, `COUNSEL_REVIEW` routing for earlier-filed / later-published references, and non-exhaustive screening metadata (`is_exhaustive_search=False`, `is_legal_determination=False`).
- Verification commands:
  - `o:/Foundups-Agent/.venv/Scripts/python.exe -B -m pytest --basetemp=O:/pytest_tmp/w1_openip modules/foundups/openip/monitoring_dae/tests/test_openip_monitoring_dae.py scripts/tests/test_generate_reddog_backend_manifest.py -v`
  - `o:/Foundups-Agent/.venv/Scripts/python.exe -B modules/infrastructure/wre_core/scripts/generate_test_registry.py --check`

## 2026-12-13 — Synthetic Unit Suite Absorption (`OPENIP-MONITOR-DAE-20261213`)
- `test_openip_monitoring_dae.py`: 8 deterministic offline synthetic tests covering:
  - Feed normalization, status distinction, and `(jurisdiction, publication_number, family_id)` deduplication.
  - 30-month Japan PCT window math including month-end clamping.
  - FoundUp schema matching and WSP 15 MPS prioritization/bounds validation.
  - Strict pre-priority-date (`publication_date < target_priority_date`) and fail-closed private-marker classification (`PrivateLeakageError`).
  - Bilingual EN/JP dossier assembly, non-retroactive forward defensive publications, and bounded idempotent sweep pipeline.
- Uses canonical `modules.foundups.openip.monitoring_dae` imports (zero network calls, zero private Drive IDs, zero secrets).
