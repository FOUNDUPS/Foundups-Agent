# HapticSign Tests

```bash
python -m pytest modules/foundups/hapticsign/tests
```

## Coverage

- `test_action_gate_verification_binding.py` -- process-local result identity,
  unchanged nested action and policy snapshots, exact policy/store/time binding,
  copy/manual-result rejection before approval consumption, retained one-use
  behavior and weak-reference cleanup. All keys and stores are synthetic.
  Additional deterministic policy-revocation scheduling and a caller-supplied
  lifecycle-lock fixture distinguish snapshot drift detection from the required
  trusted-host serialization contract. No actual host lock is installed.

- `test_hapticsign_trust_boundary.py` -- full 18-case deterministic HS-001/HS-002 trust-boundary matrix (Cases 01-12 + HS-002 Cases 13-18: binding mismatch, expired/revoked/consumed receipts, concurrent nonce/receipt races + SQLite WAL restart durability, duplicate JSON keys/bool-as-int/non-canonical encoding, future skew/revoked/wrong-principal keys, inert nested forwarded messages), non-bypassable gate test, `reconcile_hapticsign_roster_snapshot`, and AST stdlib-only purity check.
- `test_hapticsign_manifest.py` -- manifest validation, `hapticsign`/`HAPTIC` identity, `TOKEN_DEFERRED`, `/f/hapticsign`, `idb_hapticsign`, readiness flags all `False`, locked execution routing, hidden registry row, `registry_only` score catalog entry, and read-only programmatic verification via `score_overlay`, `member_catalog_export`, `public_catalog_projector`, and `pfmall.api` that `hapticsign` stays excluded from public artifacts while discoverable in internal shell fixtures.
