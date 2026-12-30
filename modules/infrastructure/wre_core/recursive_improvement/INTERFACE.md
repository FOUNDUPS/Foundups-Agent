# Recursive Improvement Interface

## Kitchen snapshot audit

Run `python -m modules.infrastructure.wre_core.recursive_improvement.src.kitchen_audit`
from the repository root. Pipe one JSON object on standard input from a trusted
host. The caller must select a complete, authorized snapshot of a single scope
and use current evidence. Do not commit snapshots, raw correspondence or exports.
The audit does not connect to providers or infer approval from account access.

* `menu` contains projected Kitchen Menu rows. Retain `Key`, `Kitchen order`
  (one ticket ID), `Ready?`, `Subdomain?`, `Landing page?`, `Pop-up?`,
  `Theme skill?`, and `Mall opens?`. Normalize flags to Yes or No. Add
  `scope` (public or hold), boolean verification fields `tls`, `identity`,
  `tenant`, `guest`, `member`, and `pr` plus `reviewed_head` from independent
  review. For multiple dependencies provide `pr_dependencies` as a list of
  objects with `pr` and `reviewed_head` per change. The legacy single PR is
  checked alongside this list. Never infer review from a monitor head.
  Held rows may use No or N/A for Ready?. Explicitly set `no_pr_required` true for approved exceptions only.
* `work` contains Work rows with Ticket, Owner and Status, including relevant
  archived DONE rows. `claims` contains only active unsent-register rows
  projected to Ticket and Owner. Normalize aliases before comparing and
  retain duplicates. Omit claims or use null if unavailable. An empty list
  means the register was checked and has no active claims. Never pass a draft.
* `pr_review` contains the PR review tab columns PR and Head. This list tracks
  all open PRs independently of which ones block individual Menu rows.
  Omit it when unavailable. An empty list means no PRs are monitored.
* `prs` contains scoped GitHub rows with number, state, headRefOid,
  mergeStateStatus and reviewDecision. Include merged PRs and enrich each
  with boolean `main_verified` after independently checking the landed change.
  Include every open PR in the monitored repository.

* `work_orders` (optional) contains projected work-order/draft bindings with
  `work_order_id`/`draft_id`, `Ticket`/`ticket_id`, `status`, optional `revision`,
  `owner`, and `readback` (`is_draft`, empty recipients, matching IDs/revision).
  `audit()` flags `orphan_work_order`, `stale_active_work_order`, `duplicate_work_order`,
  `work_order_owner_mismatch`, `missing_reciprocal_readback`, `admission_readback_mismatch`,
  `misplaced_open_row`, `misplaced_terminal_row`, and `unkeyed_row` without
  exposing raw values.
* `verify_work_order_admission(...)`: deterministic fail-closed admission guard
  requiring reciprocal draft readback, duplicate-key/revision prevention, and
  stale/replayed receipt rejection (`work_authority=False`).
* `enforce_claim_integrity(...)` verifies an exclusive claim transition after
  provider compare-and-set. A missing input or readback fails closed. See the
  restricted claim record below.
* `build_trash_can_learning_records(...)` / `emit_trash_can_learning_to_engine(...)`:
  structured Trash Can (`CAN-20261213-001`) failure-to-regression learning
  records (`dispatch_authority=False`, `deletion_action=False`, `learning_only=True`)
  bridged into `RecursiveLearningEngine` proposals (still non-applying until verified).
* `reconcile_merged_pr_vs_kitchen_tickets(...)` (also wired into `audit()`):
  reconciles merged PRs (`main_verified`, `independent_review_verified`) against
  Kitchen `work` rows, flagging `stale_kitchen_after_verified_merge` and
  `post_merge_main_ci_unverified` while preserving separate `held_scopes`
  (`physical_iphone_acceptance`, `runtime_activation`, `platform_wsp62_monoliths`,
  `apex_footer_scope`) fail-closed (`reconciliation_action="record_merge_receipt_preserve_holds"`,
  `auto_close_allowed=False`, `work_authority=False`).
* `verify_recipe_draft_binding(...)`: parent `KITCHEN-SCHEMA-RSI-20261212` validator
  resolving by stable `draft_id` across rotating `message_id`s, issuing
  `HOLD_FOR_CORRECTION` on predecessor-only/owner/order mismatch, keeping edit-in-place
  single-recipe (`duplicate_dispatches=0`), and rejecting multi-recipient drafts.
* `verify_claim_mirror_recovery(...)` checks multiple attempts against the
  single observed operation, or verifies a legacy mirror or owner release.

### Exclusive claim record

This intentionally tightens both helper contracts. Use only a complete,
exclusive claim record with an authoritative provider revision. Do not strip
fields from live tickets to fit the record. Raw rows with nested state, unknown
fields, expired claims, blocked status or unresolved scope require owner review.

1. The trusted host authenticates the worker, enforces assignment and validates
   scope, holds and all nested leases before attempting a conditional write.
   A new record must have ticket_id, OPEN status and revision. Optional
   assigned_owner and owner must not conflict. An explicit active flag must
   be false and claim_state must be UNCLAIMED or RELEASED when present.
2. Bind each authorized attempt to its own operation_id and claim_revision.
   Only the successful writer may supply written_revision from its provider
   response. A fresh read must match this new revision and the entire expected
   record, including claimant, owner, claim_op_id, claim_revision, status
   CLAIMED, claim_state ACTIVE and active true. Never borrow another writer's
   response, reuse an operation or treat a failed read as write success.
3. For release, validate the actual receipt externally and bind its ID to the
   claimed ticket, owner and operation. Require that same operation_id,
   a fresh required_revision and readback with receipt_id, status and
   claim_state RELEASED and active false. Keep terminal history.
4. These are offline evidence checks. They cannot authenticate a session,
   issue credentials, arbitrate concurrent writes or dispatch work. Even
   accepted results carry work_authority false. Live use requires the existing
   owner and independent review gates.

Exit 0 means no exceptions were detected in the supplied snapshot. Exit 1
returns aggregate WRE ErrorPattern records. Exit 2 rejects malformed input.
The caller can inspect counts and revisit the source privately. The command
cannot grant access, release, claim, close tickets, start a learning engine
or write memory. See the synthetic fixture in `tests/test_kitchen_audit.py`.

## `RecursiveLearningEngine`

### `process_error(error, context=None) -> Improvement`

Extracts/persists an error pattern, generates a solution proposal, and returns
an improvement proposal. The result is not executed or independently verified.

### `extract_pattern(error, context=None) -> ErrorPattern`

Extracts and stores a heuristic error-pattern record. Similarity, type, root
cause, and structural confidence are learning metadata, not correctness proof.

### `remember_solution(pattern) -> Solution`

Returns or generates a solution proposal and stores it in proposal memory. Its
confidence/source fields do not prove execution, outcome quality, or promotion.

### `generate_improvement(pattern, solution) -> Improvement`

Creates and persists before/after proposal text linked to the supplied pattern
and solution. It does not apply, evaluate, activate, or roll back that text.

### `apply_improvement(improvement, *, verification_evidence=None, target_applicator=None, measurement_evidence=None) -> bool`

Verification-gated application contract:

- **Legacy zero-evidence call (`verification_evidence=None`, `target_applicator=None`, `measurement_evidence=None`)**:
  returns `False`, keeps `improvement.applied == False` and `applied_at == None`,
  sets `improvement.tokens_saved = None`, `improvement.metrics["token_reduction_measured"] = False`,
  and `improvement.metrics["application_status"] = "blocked_unimplemented"`.
- **Verification gate (`verification_evidence` + `target_applicator`)**:
  requires non-self-authored `AUTONOMOUS_SLICE_VERIFIER_ACCEPT`, linked
  `OUTCOME_RATCHET_RECORDED`, and `HELD_OUT_RECURSIVE_IMPROVEMENT_REGRESSION_GATE_ACCEPT`
  (`pattern_memory_admission_allowed is True`) plus a reversible `target_applicator(before_state, after_state) -> (applied_state, rollback_fn)`
  producing a non-identical state digest. Invalid verification or no-op state returns
  `False` with `application_status = "blocked_verification_rejected"`.
- **Optional Measured Benefit gate (`measurement_evidence`)**:
  - When `measurement_evidence is None`: `improvement.tokens_saved = None` and
    `improvement.metrics["token_reduction_measured"] = False`.
  - When `measurement_evidence` is supplied: validated fail-closed **before**
    calling `target_applicator` (non-empty `measurement_receipt_id`, non-empty
    `evaluator_id` distinct from `verification_result.receipt.worker_id`, exact
    `work_order_id` match, non-negative non-bool `int` `baseline_tokens` and
    `candidate_tokens` with `candidate_tokens <= baseline_tokens`, and optional
    `before_state_digest` / `after_state_digest` in `sha256:<64-hex>` or `<64-hex>`).
    Post-applicator `after_digest` is also verified against `after_state_digest`
    (invoking `rollback_fn()` on divergence). Any invalid, self-authored,
    regressive, or mismatched measurement sets `application_status = "blocked_measurement_rejected"`
    and returns `False` without retaining target mutation.
  - On valid measured apply: records `improvement.tokens_saved = baseline_tokens - candidate_tokens`,
    `improvement.metrics["token_reduction_measured"] = True`,
    `measurement_receipt_id`, `evaluator_id`, `baseline_tokens`, `candidate_tokens`
    (plus optional non-negative `baseline_latency_ms`, `candidate_latency_ms`,
    `latency_ms_saved`), and increments `self.metrics["total_tokens_saved"]`.

### `rollback_improvement(improvement) -> bool`

Executes the registered `rollback_fn()`, verifies the restored SHA-256 digest matches
`before_state`, marks `improvement.applied = False`, `rollback_available = False`,
and `improvement.metrics["application_status"] = "rolled_back"`. If
`improvement.metrics.get("token_reduction_measured") is True` and
`isinstance(improvement.tokens_saved, int)`, subtracts `improvement.tokens_saved`
from `self.metrics["total_tokens_saved"]` (clamped `>= 0`), records
`improvement.metrics["rolled_back_tokens_saved"]`, resets `improvement.tokens_saved = None`,
and sets `improvement.metrics["token_reduction_measured"] = False`.

### `get_metrics() -> dict`

Returns observed pattern/solution/proposal counters plus verified application and
measured aggregate counters:

```python
{
    "tokens_saved": None,
    "total_tokens_saved": 0,
    "token_reduction_measured": False,
}
```

Engine-level `tokens_saved` and `token_reduction_measured` remain compatibility
proposal sentinels (`None` / `False`), while receipt-backed measured savings
accumulate in `total_tokens_saved` and per-improvement `Improvement.tokens_saved`.

### `shutdown() -> bool`

Signals and joins the optional auto-save thread, then persists the final quantum
state. It returns `True` only when the thread stopped and persistence completed;
errors are redacted and return `False`. Background auto-save is disabled by
default and requires `WRE_RECURSIVE_AUTO_SAVE=1`; constructing the engine does
not otherwise start a persistence thread. Shutdown does not promote or activate
an artifact.

## `WREIntegration`

- `record_error(error, context=None)` forwards an error into proposal learning
  and may return a remembered solution proposal.
- `record_success(operation, context=None, tokens_used=0)` records the caller's
  success assertion in `successes.json`; it does not authenticate the effect,
  and the caller token value remains unverified.
- `get_optimized_approach(operation)` returns historical proposal text or
  `None`; expected savings remain unmeasured.
- `get_statistics()` returns observed/caller-reported counters and explicitly
  unmeasured token fields.

Module-level `get_learning_engine()`, `get_wre_integration()`, `record_error()`,
`record_success()`, and `get_optimized_approach()` expose process-global
compatibility instances. Their persistence is proposal/observation memory, not
effect, evaluator, promoter, Git, worker, provider, or Holo authority.

## Dataclasses

- `ErrorPattern`: extracted exception type, message, trace, context, frequency,
  and timestamps.
- `Solution`: proposed description/implementation, heuristic confidence/source,
  effectiveness defaulting to zero, and a legacy unverified `token_savings`
  field.
- `Improvement`: proposal linkage, target, before/after text, application flag,
  rollback availability, optional receipt-backed `tokens_saved` (`Optional[int]`),
  and metadata.

## Convenience functions

- `get_engine()` returns the process-global compatibility engine.
- `process_error(...)` forwards to that engine.
- `install_global_handler()` installs error-to-proposal capture.

These functions have proposal-memory authority only. They do not grant file,
Git, worker, model-provider, production, or Holo maintenance authority.
