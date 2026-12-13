# Teach Me Tests

```bash
python -m pytest modules/foundups/teachme/tests
```

## Coverage

- `test_teachme_manifest.py` -- manifest validation, `teachme`/`TEACHME` identity, `TOKEN_DEFERRED`, `/f/teachme`, `idb_teachme`, readiness flags all `False`, locked execution routing, hidden registry row, absence from public catalog projection, revision-safe roster reconciliation (`foundup_manifest.json`, `foundup_registry.json`, `foundup_score_catalog.json`), and read-only exporter exclusions (`public/member/discovery/foundup-scores.json`, `build_mall_catalog`, `generate_projection`) vs valid internal shell discovery.
- `test_teachme_contracts.py` -- synthetic teacher/venue/offer/slot/booking contracts, fail-closed action gate, real-offer `VenueConsentRecord` gate (mismatched/expired/revoked/one-off-free paid-or-recurring denial), explicit venue-non-endorsement boundary, private preview projection, `GetK`/`AutoPost`/Fractal Mall reuse framing, roster drift rejection, unapproved venue rejection, invalid price/duration/capacity rejection, unauthorized cross-tenant transition rejection, stale slot/booking revision rejection, duplicate idempotency rejection, overbooking denial, cancellation/expiry capacity release, PII stripping, deferred provider, and AST purity scan.
