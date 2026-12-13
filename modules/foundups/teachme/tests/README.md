# Teach Me Tests

```bash
python -m pytest modules/foundups/teachme/tests
```

## Coverage

- `test_teachme_manifest.py` -- manifest validation, `teachme`/`TEACHME` identity, `TOKEN_DEFERRED`, `/f/teachme`, `idb_teachme`, readiness flags all `False`, locked execution routing, hidden registry row, and absence from public catalog projection.
- `test_teachme_contracts.py` -- synthetic teacher/venue/offer/slot/booking contracts, fail-closed action gate, unapproved venue rejection, invalid price/duration/capacity rejection, unauthorized cross-tenant transition rejection, stale slot/booking revision rejection, duplicate idempotency rejection, overbooking denial, cancellation/expiry capacity release, PII stripping, deferred provider, and AST purity scan.
