# HapticSign INTERFACE (WSP 11)

Offline, deterministic Horizon 1 trust-boundary engine. Python stdlib only; no network calls, subprocesses, or live model/hardware IO.

## `hapticsign_trust_boundary` (`modules/foundups/hapticsign/src/hapticsign_trust_boundary.py`)

### Serialization & Digest Primitives

- `StrictJsonError(reason, detail="")` -- raised on duplicate keys, non-standard JSON constants (`NaN`/`Infinity`), non-object envelopes, or non-canonical wire encoding.
- `canonical_bytes(obj: Mapping[str, Any]) -> bytes` -- deterministic UTF-8 canonical JSON (`sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False`).
- `canonical_sha256(obj: Mapping[str, Any]) -> str` -- SHA-256 hex digest of `canonical_bytes(obj)`.
- `strict_parse_json_object(raw_json: str, *, require_canonical_wire: bool = True) -> dict[str, Any]`.

### Key Identity & Persistent Atomic Replay Store

- `KeyRecord(kid, principal_id, sender_id, secret, revoked=False)`
- `PersistentReplayStore(db_path: str)`
  - Thread-safe SQLite WAL (`PRAGMA journal_mode=WAL;`) store using `BEGIN IMMEDIATE` transactions.
  - `try_claim_nonce(*, principal_id, sender_id, nonce, claimed_at) -> bool`
  - `try_consume_approval(*, receipt_id, consumed_at, action, target) -> bool`
  - `close() -> None`

### Envelope Verification & Non-Bypassable Action Gate

- `ReceiverPolicy(expected_principal, expected_audience, channel, max_skew_sec, sender_scopes, keys, approval_hmac_key, revoked_receipt_ids=set())`
- `compute_mac(body_without_mac, secret) -> str`
- `sign_envelope(body_without_mac, secret) -> dict[str, Any]`
- `sign_approval_receipt(*, receipt_id, principal_id, action, target, params, artifact_digest, expires_at, approval_hmac_key, single_use=True) -> dict[str, Any]`
- `verify_envelope(raw_wire, *, policy, store, now_epoch, require_canonical_wire=True) -> EnvelopeResult`
  - Verifies canonical JSON, top-level schema, strict int `ts_epoch`, principal match, sender allowlist, key ID/revocation/binding, HMAC-SHA256 MAC, audience match, scope allowlist, symmetric freshness bounds (`[now - max_skew, now + max_skew]`), and atomic nonce claim. Nested `data` / forwarded messages remain inert.
- `evaluate_action_gate(envelope_res, *, approval_receipt, policy, store, now_epoch) -> ActionGateResult`
  - Requires the exact process-local result issued by `verify_envelope`, unchanged result/policy snapshots, the same policy and replay-store objects and the same explicit integer `now_epoch`. Copied or manually constructed result values fail closed before consuming approval. Use `process_wire_message` for one verification/evaluation call; serialize wire messages, not verification authority.
  - This identity seal is defensive call-chain binding inside trusted Python, not isolation from arbitrary in-process code. The gate uses detached verified action data. The legacy `effect_executed` field is a simulated fixture result, not evidence of external execution; this module calls no executor.
  - Caller prerequisite: serialize all receiver-policy changes with the entire verification/evaluation operation using one host policy-lifecycle lock, held through gate consumption/decision. This module does not supply or enforce that host lock. Snapshot rechecks are drift detection, not atomic concurrent revocation. SQLite atomicity covers nonce/approval single-use consumption only; production host wiring remains unqualified.
  - Fails closed (`BLOCKED`) unless `envelope_res.decision == "ACCEPT_MESSAGE"`.
  - Requires exact 9-field principal-signed `approval_receipt`, checks revocation and expiry, verifies `(principal_id, action, target, params_digest, artifact_digest)` binding, and atomically consumes `single_use` receipts.
- `process_wire_message(raw_wire, *, approval_receipt, policy, store, now_epoch, require_canonical_wire=True) -> VerificationOutcome`

### Roster Reconciliation Contract

- `HapticSignContractError`
- `HapticSignRosterConsistencyReport(foundup_id, project_ticker, public_surface_status, score_eligibility, is_public_excluded)`
- `reconcile_hapticsign_roster_snapshot(manifest, registry_entry, score_record) -> HapticSignRosterConsistencyReport`
