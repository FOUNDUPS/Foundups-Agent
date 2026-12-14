# INTERFACE - FoundUps Simulator

## R05.1 Closed Economy Ledger & OOXML Parity — 2026-12-14

**`VERIFIED_SIMULATED` (`chain_activation = "BLOCKED"`, subject to `MP-029` and `FUP-DOCS-PUBLIC-PARITY-20261213` publication hold).**
- `economics/r05_closed_economy.py`: stdlib-only closed-economy ledger (`Budget`, `Ledger`, `model_case`, `admit_scenario_inputs`, `AdmissionResult`, `resolve_sats_per_ups`, `verify_workbook_sha256`, `HISTORICAL_R05_CANDIDATE_SHA256`, `CANONICAL_ORIG_WORKBOOK_SHA256`, `FOUNDUP_FI_SUPPLY_CAP = 21_000_000`) integrated directly with `ups_unit_conversion.py` & `BTCReserve` (`Ledger.from_btc_reserve`, `valuation_quote`, `headroom_via_conversion`), enforcing `R05-AF-01..06` (`transfer` forbidden on `venture:*`, typed `venture_expense`, `(venture, fill)` escrow segregation, `reverse_earned_fill` + `recover_chargeback` without drawing permanent `reserve`, per-venture `fi` double-entry audit, `opening_launch_pool_ups` carry-forward, strict non-bool int admission, JSON + SQLite WAL `BEGIN IMMEDIATE` persistence).
- `economics/r05_workbook_parity.py`: pure stdlib `zipfile`/`xml.etree.ElementTree` OOXML builder & recursive-descent formula evaluator (`upgrade_r05_workbook`, `build_synthetic_r05_workbook`, `mutate_workbook_cell`, `verify_r05_workbook_parity`, `extract_workbook_formulas`) verifying cell-for-cell agreement across 14 scenarios x 18 outputs (`252` numeric cells including all `234` canonical cells), `14` `PASS`/`HOLD` admission gates, `3` stage budgets, and `64` preserved original formulas without `openpyxl` or LibreOffice.

## Canonical UPS/Satoshi Unit Convergence — 2026-12-14

**`VERIFIED_SIMULATED` (`chain_activation = "BLOCKED"`, pending MP-029 & chain parity).**
`economics/ups_unit_conversion.py` introduces the canonical WSP 26 unit layer reusing `BTCReserve` and `snapshot_simulator_quote` (`btc_reserve.py`) with exact rational `Fraction` arithmetic:
- Constants: `SATS_PER_BTC = 100_000_000`, `GENESIS_UPS_PER_BTC = 100_000`, `GENESIS_SATS_PER_UPS = 1_000` (genesis ratio only, never a permanent peg or unconditional redemption rule), `UPS_ATOMS_PER_UPS = 1_000_000` (precision scale only), `LEGACY_ONE_SAT_PER_UPS = 1` (strictly isolated under `UnitConvention.LEGACY_ONE_SAT`).
- Types & helpers: `UnitConvention`, `RoundingMode` (`FLOOR`, `CEIL`, `EXACT`), `SatsAmount`, `UpsAmount`, `ValuationQuote`, `LegacyMigrationReceipt`, `quote_from_btc_reserve(...)`, `sats_to_ups_at_quote(...)`, `ups_to_sats_at_quote(...)`, `authorized_issuance_capacity(reserve_sats, scenario_sats_per_ups)` (conservative `floor(B / rho)`, separate from floating `reserve_ratio` and external settlement), and `migrate_legacy_one_sat_record(...)` (explicit audited receipt, never silently rescaling held balances).
- Canonical consumers (`mesa_model.py`, `smartdao_spawning.py`, `fee_revenue_tracker.py`, `dynamic_fee_taper.py`, `ecosystem_revenue.py`, `demurrage.py`) reject `UnitConvention.LEGACY_ONE_SAT` in canonical quote/ledger paths; `ten_year_projection.py` isolates `LEGACY_ONE_SAT` projection fixtures behind explicit `unit_convention` selection alongside `WSP26_FLOATING_RESERVE`.

## Opt-in Lego topology fixture adapter — 2026-11-18

**Simulated-only composition readiness projection (`enabled: bool = False` default; `SIMULATED_EVIDENCE_ORIGIN = "SIMULATED_TRANSITION_ONLY"`, `runtime_verification_eligible = False`, `AGI_SCAFFOLDING_HYPOTHESIS_STATUS = "HYPOTHESIS_UNDER_TEST"`).**
`adapters/lego_topology_fixture_adapter.py` integrates opt-in Lego block topology fixtures and `wre_lego_block_projection`-compatible JSON mappings (`blocks`, `BLOCK_IMPORTS_BLOCK`, `FOUNDUP_TO_MODULE`) onto existing `SimState`, `FoundUpState`, `FrozenDict`, `STAGE_TO_INT`, `step_pure.step`, `load_bundle`, and `SimulatorConfig` without altering simulator defaults or creating a parallel simulation engine.
When `enabled=False` (default), `run_lego_topology_simulation(...)` and `apply_stage_caps_to_sim_state(...)` return `None` with zero input or state mutation.
When `enabled=True`, deterministic Kahn topological evaluation flags missing blocks (`BLOCKED_MISSING_BLOCK`), dependency cycles and downstream-of-cycle blocks (`BLOCKED_DEPENDENCY_CYCLE`), upstream readiness holds (`BLOCKED_UPSTREAM_DEPENDENCY`), `STALE_PROVENANCE_MISMATCH`, and `UNKNOWN_DYNAMIC_OR_EXTERNAL_CONSUMER`, projecting FoundUp stage caps (`Idea` / `PoC` / `Proto` / `MVP` via `STAGE_TO_INT`) and `simulation_trace_sha256`.
Pre-existing input `verified_capabilities` are preserved read-only (`preserved_verified_capabilities`) and strictly separated from simulated ticket transitions (`simulated_only_capabilities`). `export_for_runtime_verification(...)` and `guard_no_simulated_runtime_promotion(...)` unconditionally raise `ValueError("simulated_transitions_never_create_runtime_verification_evidence")` on any runtime-promotion or relabeling attempt.

## Observable Swarm Orchestration telemetry interface — 2026-11-15

**Read-only observation bridge (`observation_only=True`, `authority="none"`, `FRAME_SCHEMA_VERSION = "1.0.0"`).**
`adapters/work_telemetry_provider.py` opens SQLite databases via `?mode=ro` plus `PRAGMA query_only = ON`, maps `agents_autonomous_tasks`, `agents_signed_worker_execution_leases`, `agents_independent_assurance_reservations`, and `skill_outcomes` onto the frozen eight canonical states (`spawn`, `claim`, `progress`, `complete`, `fail`, `cancel`, `stale`, `unknown`), and redacts filesystem paths and secret tokens via `redact_sensitive_text(..., max_length)`.
`WorkUnitFrame` carries `parent_work_id: Optional[str] = None`, `work_order_id: Optional[str] = None`, `swarm_lane: Optional[str] = None`, and `lease_active: bool = False` extracted from `agents_autonomous_tasks.context` JSON and signed worker execution leases.
`build_work_telemetry_payload()` emits deduplicated `dependencies` edges (`depends_on`, `parent_task`, `origin_continuity`, `independent_assurance` with 64-char redacted endpoints), `active_lease_count`, and `swarm_lanes`.
`public/js/foundup-cube.js` (`workTelemetrySync` / `getWorkTelemetrySummary()`) surfaces `dependenciesCount`, `activeLeaseCount`, `verifierCount`, `verifiers`, and `lanes` in the HUD (`DEPS`, `LEASES`, `LANES`, `VERIF`) and ticker while keeping Firestore writes and interactive promotions disabled (`observationOnly=true`, `authority='none'`).

## Prospective micro-UPS interface — 2026-11-05

**VERIFIED_SIMULATED bounded preview.** The [P4 contract](../../../docs/architecture/FOUNDUPS_FX_CHAIN_DELIVERY_PLAN_20261025.md#b03-p4-prospective-micro-ups-allocation-v1)
implements `ups_micro_v1`: 1 UPS = 1,000,000 atoms; built-in amount/epoch integers
are bounded by `0..2**63-1`. `parse_ups_atoms(text)` accepts the frozen ASCII decimal
grammar exactly, at most six fractional digits/20 characters; trailing zeroes are
allowed, while `.1`, `1.`, signs, whitespace, exponents and coercible objects refuse.
`PoolDistributor.plan_atom_epoch(epoch, total_reward_atoms, *, foundup_id)` captures
its real locked roster and returns immutable `UPSAtomPlan`. No source/balance,
ledger/cache or reservation write; native staker positions refuse. Stakeholder
entitlements sum exactly then floor once; network floors separately and fund once.
Factory plans export detached JSON with decimal-string amounts/epoch. Context,
roster and version identify data, never authority. `source_retained_atoms` is R-C
in the plan, not an observed Treasury balance; no carry or new beneficiary.
Defaults/P3/v2 receipts stay; current source qualification is scoped in the central record.

## Restricted native UPS epoch transfers — 2026-11-02

`SimulatorConfig.epoch_funding_mode` defaults to `legacy_unfunded`; opt-in
`sim_native_epoch_transfer_v1` is simulator-qualified. Unknown modes refuse.
PoolDistributor keeps legacy construction and adds keyword-only `funding=None`,
bound once to the actual fresh source/ledger by the private factory.
The [decision](../../../docs/architecture/FOUNDUPS_FX_CHAIN_DELIVERY_PLAN_20261025.md#b03-p3-exact-native-transfer-v1)
owns full R<=S, component/receipt/book equality, native C and exact source loss;
unknown/present liabilities HOLD. Misaligned books may stall the whole epoch.
No F_i/21M, global unit, external funding, restart or chain authority follows.

## Native pool credit refusal — 2026-11-01

The class B candidate guards exactly four PoolDistributor additions: stakeholder
and network participant balances, accumulated fund and lifetime drip counter.
For finite nonnegative built-in operands, compute the existing native addition;
if its increment is positive but result <= prior book, raise ValueError while
plans remain private. Pool/optional-ledger publication follows all preparation.
Failed new epochs retain participating balances, tiers, shared positions, receipts
and markers; accepted exact/late retries keep their saved decision before recalculation.
Earlier Mesa decay/counters are not rolled back; this is not historical repair.
Existing order/types/zero/fractional arithmetic remain. Partial rounding/over-credit,
receipt/local/hurdle accumulator absorption, standalone StakerPosition, underflow
to zero and zero-increment conversion are excluded. No exact conservation, source
debit, funded entitlement, restart recovery, unit/precision selection or chain grant.
B03 source transfer remains SPECIFIED_NOT_IMPLEMENTED, arithmetic NOT_SELECTED/code HOLD.

## Same-ID trade-prevention candidate — 2026-11-01

For ordinary native orders/string IDs under serialized hosting, a best crossing
same-ID maker causes cancellation of the incoming remainder, fixed reason
`self_trade_prevention`, one incoming-side rejection-count increment and no heap
reinsertion. Maker state and preceding external fills remain; no skipping to
worse prices. Price-only ordering, seller price and accepted fee math stay.
Rejection counters now include this cancellation even after a filled prefix;
placement/cancellation records are allowed effects, not a wholly no-effect refusal.
Direct same-ID `_execute_trade` raises ValueError before all counters/fills/history.
CANCELLED with no trades returns FAILED/zero amounts. With an external prefix,
DEX_BUY reports actual trade notional/F_i/fee sums and historical order ID;
message says cancelled remainder, never pending. Ordinary live partial behavior
stays. Mesa refunds only unused `remaining_allocation`, not wallet cash.
No funded debit, fee-payer policy, ownership/alias/Sybil proof, whole-market
rollback, concurrency/restart or complete A08/B11 protection is supplied.

## Hourly queue readiness — 2026-11-01

`CircuitBreaker.process_queue()` retains its no-argument call and FIFO count rule:
`max(1, int(current_queue_length * queue_release_per_hour))`. The first eligible
nonempty call releases immediately; later dequeues need at least 3,600 monotonic
seconds. Native slices are prepared before the final clock observation and
queue/timer publication. Long gaps earn one batch, with no catch-up credits.
Empty, EMERGENCY and early calls leave queue/timer unchanged; drain/refill retains
the timer. Existing datetime cooldown, requested-at, outflow and rate policy stay.
The private timer is excluded from constructor, repr and equality; `asdict` gains
additive bookkeeping. A postmutation logging failure leaves the dequeue/timer
committed: no successful return, lost-result recovery or retry permission follows.
The delivered queue implementation supports ordinary native dataclass/list state under serialized
calls within one live instance. Hostile hooks, concurrent/direct state mutation,
copy/recreation, restart durability, funded payment and authenticated recovery
are excluded. It does not close all A12 or change the B03 C/D unit conflict.

## Opt-in simulator reserve quote observation — 2026-11-01

`snapshot_simulator_quote(reserve: BTCReserve, *, context_id: str, tick: int)`
returns a frozen, slotted `SimulatorQuoteSnapshot`. The receiver must be an exact
BTCReserve. It reads only `total_btc`, `total_ups_circulating` and
`genesis_ups_per_btc`; each must be an exact built-in int/float, finite and
nonnegative, with genesis strictly positive. Bool, subclasses and coercible
objects reject with ValueError without invoking their numeric hooks. Only immutable
copies of the three source values are retained; no reserve reference is retained
or source state changed. USD rate and inflow history are not read.

| Field | Produced type and meaning |
| --- | --- |
| `format_version` | int, fixed `1` |
| `interpretation` | str, fixed `decimal_view_v1` |
| `source_kind` | str, fixed `simulator_state` |
| `context_id` | Exact built-in str, 1–128 ASCII chars: first `[A-Za-z0-9]`, remainder `[A-Za-z0-9._:-]`; observation label |
| `tick` | Exact built-in int in `0..2**63-1`; observation label |
| `branch` | str, `genesis_notional` or `reserve_ratio` |
| `reserve_btc` | Reduced immutable `(numerator, denominator)` built-in int tuple |
| `circulating_ups` | Reduced immutable built-in int rational tuple |
| `genesis_ups_per_btc` | Reduced immutable built-in int rational tuple |
| `sats_per_ups` | Reduced immutable built-in int rational tuple |
| `identity_sha256` | 64 lowercase hexadecimal chars; content/context identity |

All denominators are positive. Ints remain exact; finite floats use their
canonical decimal spelling before exact rational arithmetic. Zero circulation
selects `genesis_notional`: `100000000 / genesis`, including positive BTC with
zero UPS. Positive BTC and circulation select `reserve_ratio`:
`100000000 * BTC / UPS`. Zero BTC with outstanding UPS raises ValueError only in
this API; the differing legacy properties, all defaults and callers are preserved.
This view does not recover historical precision or change global Decimal context.

Work limits are 1100 input-int bits before conversion, 330 decimal digits per
source-pair component, 668 per derived-quote component and 8192 payload bytes.
These bound format work, not asset precision, supply or economic caps. Identity
hashes ASCII `foundups.simulator.reserve-quote.v1`, one NUL byte, then sorted-key
compact ASCII JSON of all fields except `identity_sha256`; tuples become arrays,
with no newline or nonfinite tokens. Changed labels/content change identity;
there is no replay-conflict or consumption store.

A trusted host must serialize observation with source writes; concurrent
multiscalar capture is not atomic. Public construction, immutability, labels and
digest are data, not authentication, currentness, funded backing, issuance or
settlement evidence. No consumer may infer authority from a self-supplied record
or digest. This opt-in class A representation leaves the class D unit conflict
and future class C economic decisions open, with no default or chain activation.

## Pool epoch effect contract — 2026-11-01

`PoolDistributor(ledger=None)` keeps the no-argument constructor and existing
`distribute_epoch(epoch, total_ups_rewards, foundup_id=None)` call. A supplied
ledger must be an actual `EpochLedger`. Epochs are nonnegative built-in integers;
amounts are finite nonnegative built-in int/float values, excluding bool and
coercible/subclass objects. Context is None or a nonempty built-in string. An
explicit context must match the bound ledger. None and an explicit matching
context remain distinct request identities; None preserves legacy callers.

One distributor owns one epoch sequence for its process lifetime. Numerically
equivalent amounts such as 100 and 100.0 identify an exact retry; large integers
are not rounded for identity. Exact retries, including after later epochs,
return a fresh detached copy of the original result without recalculation or
further balance effects. Altered amounts/contexts and unseen older epochs reject;
new increasing epochs may have gaps. Changes to roster, configuration or earlier
returned dictionaries do not change the saved decision.

Before participating writes, the pool prepares participant balances/tiers,
shared staker cumulative BTC and first-lock state, fund/drip totals, receipt
copies and optional ledger evidence. Public register/activity/statistics calls
serialize with distributions. Bound publication holds pool then ledger locks;
a preexisting ledger entry without this pool's own receipt cannot prove payment.
Ordinary preparation failures leave those participating effects unchanged. Valid
percentages, activity shares, missing-tier residuals and arithmetic order remain.
Shared `StakerPosition` references preserve original sequential hurdle crossing.

Mesa binds its existing F0 ledger to the pool. A failed distribution tail retains
its epoch and amount and resumes before another demurrage pass. The epoch counter
and pending state finalize before observers. A validated coordinated receipt
allows at most one local observer attempt per epoch, marked before I/O; ordinary
observer/logging exceptions cannot report an economic abort. BaseException is
not swallowed. Failed telemetry may be lost. Direct mock connector force behavior
is unchanged; automatic model retries do not republish an observed epoch.

This is **VERIFIED_SIMULATED (process-local)** scope only after the linked current
acceptance. It does not make earlier demurrage, MetaGPT work resets, fee-runner
downstream account credits or external delivery atomic. Restart recovery,
cross-process writers, Treasury funding, exact chain units and real settlement
remain absent. Process death, allocation failure and arbitrary unsynchronized
mutation of public objects/configuration are outside this guarantee. See the
[current evidence and AI threat map](../../../docs/architecture/FOUNDUPS_BLOCKCHAIN_RECONCILIATION_SECURITY_20261031.md#replay-safe-epoch-settlement-and-ai-threat-update--2026-11-01).

## Native allocation admission contract — 2026-11-01

Execution and independent scoped source review are accepted:
The 171 frozen cases plus 25 independent held-outs passed: 196 cases. The 311
original regressions passed with exact prior case IDs. Zero errors, skips or guard
denials were recorded; 174 simulator/FAM Python source snapshots remained stable.
Independent source/AST/budget review reports no material findings within the
frozen native-state contract.
The implemented scoped contract covers `AgentExecutionWallet.receive_allocation`,
`HumanUPSAccount.allocate_to_agent`, `TokenEconomicsEngine.human_allocates_to_agent`
and `SwarmFoundUp.register_agent` with supported native account/wallet state under
a trusted serialized host. Exact built-in int/float operands/results must be
finite and nonnegative under the existing arithmetic; bool, numeric subclasses
and coercible objects are rejected without executing numeric hooks. Relevant
existing balances/counters, prospective results and policy are prepared before
participating numeric/policy/MetaGPT registration changes. Composite source is
mandatory: None is invalid source state and never an absence/unfunded-credit
sentinel. Standalone wallet receipt uses separate checked additions.

Composite human/engine/MetaGPT allocation omits the previous standalone wallet
receipt INFO log, as allowed before implementation. Logging is neither settlement
evidence nor rollback authority.

Keep legacy missing/wrong-allocator and unknown-owner precedence. A valid request
above funds still leaves core balances unchanged; MetaGPT retains zero-wallet
registration for valid insufficient funds. Existing empty-policy behavior stays
as specified below. This is no arbitrary override/property-hook rollback,
postcommit logging rollback, concurrency/durability guarantee, global precision
choice, funded conservation, signing authority or full A02 protection.

## AgentExecutionWallet policy contract — 2026-11-01

Constructor and trusted `policy_gates = value` replacement accept a plain dict
with only `allowed_ops` and `max_per_task`. Operations must be a plain list/tuple
of nonempty plain strings; the limit must be a nonnegative built-in int or finite
float (not bool/subclasses/coercible objects). Integers retain their precision.
Invalid policy raises ValueError before allocation balance changes. Installed
policy is detached; reads return a mapping proxy with immutable operation tuples.
`receive_allocation` and `human_allocates_to_agent` retain the previous policy for
None or {}; a valid policy is installed only after successful funding. Direct
host replacement with {} clears restrictions, preserving the existing API.

This closes caller-container alias mutation, not arbitrary same-process access:
raw object storage and trusted replacement remain host authority. Dataclass
`asdict` serialization of the mapping-proxy view is not a qualified interface.
No new issuer authentication, pending/global limits, precision conversion,
concurrency isolation, signing, or funded blockchain settlement is supplied.


## CABR and breaker admission — 2026-10-31

Economic promotion follows the [WSP26 change contract](../../../WSP_framework/src/WSP_26_FoundUPS_DAE_Tokenization.md#12-simulator-first-change-contract).
The [source matrix](contracts/source_of_truth_matrix.json) is an evidence map, not
a runtime permission or settlement guarantee. Conflicting units and known failed
security oracles block activation; documented mock behavior stays mock behavior.

`route_cabr_ups_flow` raises ValueError unless PoB is an exact bool and all
four numeric fields are finite built-in int/float. Signed finite clamps and
valid formulas are unchanged. This pure calculation neither authenticates PoB
nor consumes Treasury funds. `CircuitBreaker.check_conditions` rejects invalid
backing/price/outflow/reference values before transition, prioritizes the highest
severity and applies existing cooldown/empty-queue recovery to all downgrades.
Thresholds and multipliers are unchanged. Emergency plus queued exits stays
held; authenticated recovery/cancellation, oracle freshness and global funded
withdrawal enforcement are not implemented by this interface.

## Module Contract
FoundUps Simulator provides real-time event streaming via Server-Sent Events (SSE) for the cube visualization frontend, bridging FAMDaemon observability data to the web UI.

## FAM bridge authority boundary

`FAMBridge.verify_task` and `trigger_payout` retain their existing signatures.
They pass CallerAuthorization for the configured simulation host identities
`verifier_0`/`treasury_0` and the stored task's exact FoundUp. Caller-supplied IDs
must match that independent host context. Self-verification and unbound stored
proofs are rejected by FAM; IDs and legacy role labels cannot grant authority.
This does not implement a production principal resolver, issuer, revocation
service, token mint or confirmed payment. In-memory completed rewards remain
simulation; persistent initiation has separate pending semantics.

## CABR Canonical Intent
- CABR = Consensus-Driven Autonomous Benefit Rate (also referred to as Collective Autonomous Benefit Rate).
- WHY: CABR exists to power Proof of Benefit (PoB).
- HOW: Collective 0102 consensus determines CABR (consensus-driven process).
- RESULT: PoB drives protocol allocation/distribution; ROI is a downstream financial readout.

## Core Schemas

### Selected economic numeric admission

Work, stake and unstake entrypoints validate exact built-in int/float operands
before participating wallet, pool, adoption or account mutations. Bool, text,
custom numeric objects, negatives, nonfinite values and unsupported arithmetic
results raise ValueError. Selected operation fees satisfy `0 <= rate < 1`;
unsupported positive amounts that round to zero net also reject. Configurable
fees and discounts are checked at use. Optional adoption work=None still means
no increment. Existing finite zero/fractional arithmetic and insufficient-funds
results remain; engine work retains its existing float normalization after
strict admission and its historical double work-metric increment.

`economics/_token_numeric.py` owns only private pure scalar calculations.
Prospective participating balances are validated before live assignments;
composite success logs follow those assignments. Unknown valid-but-insufficient
work no longer registers a wallet/pool before preparation fails. Public method
signatures and existing object references remain. This does not provide
concurrent isolation, whole-engine or outer Mesa/CABR batch atomicity, aggregate
issuance limits, monetary precision, chain-unit conversion or funded settlement.

### Mock BTC anchor contract

`BTCAnchorConnector` retains its constructor, publish, confirmation, status and
statistics signatures. Configured mode/path are read-only. Only `AnchorMode.MOCK`
is supported; other modes reject before database side effects regardless of the
feature flag. The singleton rejects explicit unsupported mode/path substitutions;
no-argument reuse remains. Mesa rejects malformed selected modes.

Fresh `publish_commitment` input must contain exactly the complete known v2
scalar fields emitted by the epoch producer. Unknown/unversioned formats and
extra/missing fields reject. Identity strings are nonempty built-in strings;
hashes use lowercase hex with lengths40/64. Epochs are built-in integers in
`0..2**63-1`, reflecting SQLite capacity; counts are nonnegative built-in integers.
Amounts use the existing v2 finite/nonnegative built-in int/float normalization,
including integral floats and signed zero, without monetary conversion. JSON
conversion failures reject before dispatch or partial records. `force` must be an
exact bool. UTC-aware timestamps are required but retained verbatim: `Z` and
`+00:00` spellings are distinct identities. No freshness claim is inferred.

Canonical sorted compact JSON binds the full validated payload and mock realm.
The existing table adds nullable format/realm/digest/JSON identity columns under
a SQLite write fence. Existing rows keep their values and NULL identity fields;
they remain readable as `legacy_unclassified`. No inferred backfill or semantic
promotion occurs. Unsupported required column/types/primary-key/nullability or
noncanonical/partial/missing business-key uniqueness rejects at construction,
without rebuilding or dropping data. The key remains `(foundup_id,epoch)`.

One transaction compares identity and performs only pure deterministic mock work.
Exact non-force replay returns the stored receipt. Exact same-content mock force
still performs a second simulated publish with the same reference, a false
`idempotent_hit` and another publication statistic; first receipt/confirmation
history remains. Conflict, foreign realm, legacy, pending or failed records deny
without overwrite/dispatch. Only bound published/confirmed mock receipts with a
matching reference can gain mock confirmation counts. Invalid thresholds reject.
Returned status rows label identity classification; that label is not authority.

Public result keys remain, with additive version/realm/digest/mock diagnostics.
`real_publishing_implemented` is false. Fifteen prior BTC case oracles remain;
the former test requiring TestNet-to-mock coercion is deliberately replaced.
Unversioned fixture payloads now explicitly declare current v2 metadata.

This proves local replay admission, not source authenticity, Merkle entitlement,
funded balances, reserve backing or payment. The fence is not an external-I/O
transaction/recovery design; no real publisher or confirmation source exists.

### Epoch evidence contract

`economics/epoch_ledger.py` owns the existing process-local ledger. Recording and
commitment method signatures remain; `MerkleProof.verify` now requires all four
keyword arguments:

```python
proof.verify(expected_root=trusted_root, expected_foundup_id="project_a",
             expected_epoch=1, expected_participant_id="alice")
```

Verification recomputes the amount/participant leaf and binds FoundUp, epoch and
`foundups.epoch.v2`. The expected root/context must come from a trusted checkpoint,
not from the submitted proof. Missing arguments cannot pass. Unknown formats,
malformed hashes/path directions, mismatched contexts and altered claims reject.
This proves inclusion of the proof's amount, not work eligibility or settlement.

Amounts accept exact built-in int/float only, excluding bool, negative values,
NaN and infinities. Integers remain exact; integral floats become integers and
signed zero becomes zero. Fractional floats retain their value. Hash JSON uses
sorted keys, compact separators and `allow_nan=False`; leaves, nodes, empty roots
and entries have explicit domains/context. No financial precision, rounding,
tolerance, conservation equation or chain unit conversion is added. Individual
finite values do not establish safe aggregate arithmetic for every magnitude.

`record_epoch` validates and builds before publishing under its instance lock.
An exact normalized retry returns the original frozen entry/time/hash/tree,
including after newer epochs. Conflicts reject without mutation. New epochs
increase with gaps allowed. Entries are tuple snapshots, recorded mappings are
read-only copies, tree levels/proof paths are tuples, and `to_dict`/commitment
results are detached ordinary dictionaries. These are in-process guarantees;
there is no durable epoch recovery or cross-epoch work-source consumption here.
`verify_chain` checks the listed snapshots themselves and their canonical epoch
index consistency; a separate valid indexed entry cannot mask list corruption.

Commitments retain `status=pre_settlement`, `wsp_78_layer=D_pending`, the existing
summary fields and an added `format_version`. Anchors use the finalized entry
timestamp/context, so repeated preparation is stable. V2 digests differ from the
old format. Legacy BTC connector rows remain unclassified rather than being
promoted to v2 receipts. Non-mock effects and recovery remain blocked. Pool
distribution evidence retains its current units, including the historical
`total_fi_distributed` field name; it is not a canonical spendable F_i ledger.

### SSE Event Envelope
```python
SSEEventEnvelope(
    event_id: str,           # Unique event identifier (from FAMDaemon or simulated)
    sequence_id: int,        # Monotonically increasing, gap-free for reconnect dedup
    event_type: str,         # One of STREAMABLE_EVENT_TYPES
    actor_id: str,           # Agent or system actor
    foundup_id: str | None,  # FoundUp context
    task_id: str | None,     # Task context (when applicable)
    payload: dict,           # Event-specific data
    timestamp: str,          # ISO8601 UTC timestamp
)
```

### STREAMABLE_EVENT_TYPES
```python
STREAMABLE_EVENT_TYPES = {
    # Foundup lifecycle
    "foundup_created",
    "task_state_changed",
    "proof_submitted",
    "verification_recorded",
    "payout_triggered",
    "milestone_published",
    # Market activity
    "fi_trade_executed",
    "order_placed",
    "order_cancelled",
    "order_matched",
    "price_tick",
    "orderbook_snapshot",
    "portfolio_updated",
    "investor_funding_received",
    "mvp_subscription_accrued",
    "subscription_allocation_refreshed",
    "subscription_cycle_reset",
    "mvp_bid_submitted",
    "mvp_offering_resolved",
    "ups_allocation_executed",
    "ups_allocation_result",
    "demurrage_cycle_completed",
    "pavs_treasury_updated",
    "treasury_separation_snapshot",
    # Rating/scoring
    "fi_rating_updated",
    "cabr_score_updated",
    "cabr_pipe_flow_routed",
    # Agent lifecycle
    "agent_joins",
    "agent_awakened",
    "agent_idle",
    "agent_ranked",
    "agent_earned",
    "agent_leaves",
    # SmartDAO escalation
    "smartdao_emergence",
    "tier_escalation",
    "treasury_autonomy",
    "cross_dao_funding",
    # Full Tide economics
    "fee_collected",
    "tide_out",
    "tide_in",
    "sustainability_reached",
    # Tide alias events for external consumers
    "tide_support_sent",
    "tide_support_received",
    # State sync for DRIVEN_MODE
    "state_sync",
    "phase_command",
    "work_telemetry_sync",
    # Synthetic user simulation
    "synthetic_user_adopted",
    "synthetic_user_rejected",
}
```

### Event Payloads by Type
```python
# foundup_created
{"name": str, "token_symbol": str, "symbol_auto_resolved": bool}

# task_state_changed
{"new_status": str, "task_id": str}
# Note: Uses 'new_status' key (not 'new_state') per frontend expectation

# fi_trade_executed
{"quantity": int, "price": float, "ups_total": float, "side": str}

# order_placed
{"order_id": str, "side": "buy" | "sell", "owner_id": str, "price": float, "quantity": float, "status": str}

# order_cancelled
{"order_id": str, "owner_id": str, "reason": str | null}

# order_matched
{"trade_id": str, "buyer_id": str, "seller_id": str, "price": float, "quantity": float, "ups_total": float}

# price_tick
{"last_price": float, "best_bid": float | null, "best_ask": float | null, "spread": float | null, "mid_price": float | null}

# orderbook_snapshot
{"best_bid": float | null, "best_ask": float | null, "spread": float | null, "mid_price": float | null, "bids": list, "asks": list}

# portfolio_updated
{"owner_id": str, "ups_balance": float, "fi_positions": dict}

# investor_funding_received
{"btc_amount": float, "source_foundup_id": str}

# mvp_subscription_accrued
{"added_ups": int}

# subscription_allocation_refreshed
{"human_id": str, "tier": str, "allocation_ups": float, "remaining_allocation_ups": float, "wallet_ups": float}

# subscription_cycle_reset
{"human_id": str, "tier": str, "cycles_per_month": int}

# mvp_bid_submitted
{"bid_ups": int}

# mvp_offering_resolved
{"total_injection_ups": int}

# ups_allocation_executed
{"human_id": str, "strategy": str, "ups_requested": float, "ups_executed": float, "fi_received": float, "success_count": int, "pending_count": int, "remaining_allocation_ups": float}

# ups_allocation_result
{"human_id": str, "path": str, "ups_allocated": float, "fi_received": float, "fee_paid": float, "order_id": str | null}

# proof_submitted
{"proof_type": str}

# payout_triggered
{"amount": int}

# demurrage_cycle_completed
{"wallets_affected": int, "total_decay_ups": float, "network_pool_delta_ups": float, "pavs_treasury_delta_ups": float}

# pavs_treasury_updated
{"pavs_treasury_balance_ups": float, "network_pool_balance_ups": float, "treasury_health": float}

# treasury_separation_snapshot
{"pavs_treasury_ups": float, "network_pool_ups": float, "fund_pool_ups": float, "foundup_ups_treasury": {str: float}}

# fi_rating_updated
{"rating": {"velocity": float, "traction": float, "health": float, "potential": float, "composite": float}, "border_color": str, "tier_name": str}

# cabr_score_updated
{"env_score": float, "soc_score": float, "part_score": float, "total": float, "threshold": float, "threshold_met": bool, "confidence": float}

# cabr_pipe_flow_routed
{"task_id": str, "foundup_id": str, "assignee_id": str, "pob_validated": bool, "cabr_pipe_size": float, "requested_ups": float, "epoch_release_budget_ups": float, "routed_ups": float, "worker_ups": float, "foundup_treasury_ups": float, "network_pool_ups": float, "pavs_treasury_before_ups": float, "pavs_treasury_after_ups": float}

# agent_joins
{"agent_type": str, "public_key": str, "rank": int, "state": str, "foundup_idx": int}

# agent_awakened
{"coherence": float, "state": str}

# agent_idle
{"inactive_ticks": int, "current_tick": int, "state": str}

# agent_ranked
{"old_rank": int, "new_rank": int, "old_title": str, "new_title": str}

# agent_earned
{"amount": int, "foundup_idx": int, "task_id": str | null}

# agent_leaves
{"public_key": str, "wallet_balance": float}

# fee_collected
{"fee_type": str, "foundup_id": str, "amount_sats": int, "volume_sats": int, "tick": int, "source_ref": str | null, "distribution": {"fi_treasury": int, "network_pool": int, "pavs_treasury": int, "btc_reserve": int}}

# tide_out / tide_in / tide_support_sent / tide_support_received
{"foundup_id": str, "amount_sats": int, "from": str, "to": str, "tick": int, "reason": str}

# sustainability_reached
{"tick": int, "foundup_count": int, "daily_revenue_btc": float, "revenue_cost_ratio": float, "downside_revenue_cost_ratio_p10": float}

# state_sync
{"phase": str, "tick": int, "foundups_count": int, "agents_count": int, "total_fi": float, "lifecycle_stage": str, "filled_blocks": int, "total_blocks": int}

# phase_command
{"target_phase": str, "force": bool}

# synthetic_user_adopted
{"agent_id": str, "foundup_id": str, "confidence": float, "reasons": list[str], "price_sensitivity": float, "viral_coefficient": float, "persona_income": str, "persona_tech": str, "persona_risk": str, "tick": int}

# synthetic_user_rejected
{"agent_id": str, "foundup_id": str, "confidence": float, "reasons": list[str], "persona_income": str, "persona_tech": str, "persona_risk": str, "tick": int}

# smartdao_emergence
{"foundup_id": str, "old_tier": str, "new_tier": str, "adoption_ratio": float, "tick": int}

# tier_escalation
{"foundup_id": str, "old_tier": str, "new_tier": str, "adoption_ratio": float, "treasury_ups": float, "active_agents": int, "tick": int}

# treasury_autonomy
{"foundup_id": str, "tier": str, "treasury_ups": float, "spawning_fund_ups": float, "tick": int, "timestamp": str}

# cross_dao_funding
{"source_dao": str, "target_dao": str, "amount": int, "source_tier": str, "target_tier": str, "tick": int}
```

## Service Contracts

### FrameSchema (animation adapter)

`modules/foundups/simulator/frame_schema.py` defines immutable snapshot contracts consumed by animation clients.

Top-level envelope:
```python
{
  "frame_schema_version": "1.0.0",
  "tick": int,
  "elapsed_seconds": float,
  "foundups": [...],
  "actors": [...],
  "pools": {...},
  "metrics": {...},
  "recent_events": [str]
}
```

Invariant:
- Animation consumers read frame fields only.
- Animation layer does not mutate simulator state or run economic logic.

### Pure-step shadow parity telemetry

`FoundUpsModel` supports an opt-in shadow parity gate (off by default) that runs
immutable `step_pure.step()` alongside runtime tick execution.

Config fields (`SimulatorConfig`):
- `pure_step_shadow_enabled: bool`
- `pure_step_shadow_log_interval: int`
- `pure_step_shadow_max_actor_drift: float`
- `pure_step_shadow_max_pool_drift: float`
- `pure_step_shadow_max_fi_drift: float`

Stats fields (`FoundUpsModel.get_stats()`):
- `pure_step_shadow_checks`
- `pure_step_shadow_failures`
- `pure_step_shadow_last_tick`
- `pure_step_shadow_last_ok`

Parity drift signal:
- Emits daemon event `pure_step_shadow_drift` when configured thresholds are exceeded.

### SSE Server Endpoints

#### GET /api/sim-events
Server-Sent Events stream for simulator/FAMDaemon events.

**Request:**
- Method: `GET`
- Headers: `Accept: text/event-stream`
- Member gate headers (when enabled):
  - `x-invite-key: <secret>` (or query `invite_key=...`)
  - `x-member-role: observer_012|member|agent_trader|admin` (or query `role=...`)

**Response:**
- Content-Type: `text/event-stream`
- Cache-Control: `no-cache`
- Connection: `keep-alive`
- X-Accel-Buffering: `no` (nginx SSE compatibility)

**Event Format:**
```
event: sim_event
id: <sequence_id>
retry: 3000
data: {"event_id": "...", "event_type": "...", "payload": {...}, ...}

```

**Special Events:**
- `event: connected` - Sent on connection with mode and heartbeat interval
- `event: heartbeat` - Sent every 15 seconds for connection keepalive
- `event: error` - Sent on internal server error

#### GET /api/work-telemetry
Read-only observed work telemetry snapshot for Observable Swarm Orchestration (`observation_only=true`, `authority="none"`). Reads live `AgentDB` and `PatternMemory` SQLite tables via `?mode=ro` + `PRAGMA query_only = ON`, normalizes units into `CANONICAL_WORK_STATES`, redacts paths/secrets, and reports honest `unknown`/`stale` freshness. Mutating HTTP verbs return `405 Method Not Allowed`.

**Request:**
- Method: `GET`
- Query parameters (optional): `limit` (`1..200`), `ttl_seconds` (`>=0`)
- Member gate headers (when enabled): `x-invite-key` + `x-member-role` (`observer_012`)

#### GET /api/health
Health check endpoint for Cloud Run readiness probes.

**Response:**
```json
{
    "status": "healthy",
    "mode": "simulated" | "live" | "live+simulator",
    "fam_connected": bool,
    "queue_size": int,
    "dropped_events": int,
    "timestamp": "ISO8601"
}
```

#### GET /
Root endpoint with API info.

**Response:**
```json
{
    "service": "FoundUps SSE Server",
    "version": "1.0.0",
    "endpoints": {
        "/api/sim-events": "SSE stream of simulator events",
        "/api/work-telemetry": "Read-only observed work telemetry snapshot (GET only, no authority)",
        "/api/health": "Health check"
    }
}
```

### FAMEventSource
```python
FAMEventSource()
```

**Runtime API:**
- `connect() -> bool`: Connect to FAMDaemon singleton
- `disconnect() -> None`: Disconnect and cleanup
- `get_event(timeout: float = 1.0) -> dict | None`: Get next queued event
- `is_connected -> bool`: Connection status property

**Invariants:**
- Queue bounded to 1000 events (backpressure safety)
- Non-streamable event types filtered at source
- Graceful event drop on queue full (no exception, logged warning)
- Sequence IDs assigned atomically on queue entry

### SimulatedEventSource
```python
SimulatedEventSource()
```

**Runtime API:**
- `generate_event() -> dict | None`: Generate random simulated event

**Invariants:**
- Events generated at 0.5-2.0 second intervals
- Weighted distribution favoring task_state_changed (40%)
- Sequence IDs monotonically increasing
- Uses 'new_status' key for task_state_changed (frontend compatibility)

### BackgroundSimulator
```python
BackgroundSimulator(num_founders=3, num_users=10, tick_rate=2.0)
```

**Runtime API:**
- `start() -> bool`: Start Mesa simulator in background thread
- `stop() -> None`: Stop simulator gracefully (2s join timeout)
- `is_running -> bool`: Running status property

**Architecture:**
- Runs Mesa `FoundUpsModel` in a daemon thread
- Shares FAMDaemon singleton with SSE server (same process)
- Events flow: Mesa Model → FAMDaemon.emit() → FAMEventSource queue → SSE stream

**Invariants:**
- Background thread is daemon (dies with main process)
- Error in simulation loop sleeps 1s to prevent tight loop
- Graceful shutdown via `_running` flag + thread join

## Sequence ID Semantics

1. **Monotonic Ordering**: Sequence IDs are strictly increasing (no gaps)
2. **Reconnect Deduplication**: Client tracks `lastSequenceId` to skip already-processed events
3. **Heartbeat Exception**: Heartbeat events use `sequence_id: 0` (not counted)
4. **Source Isolation**: FAMEventSource and SimulatedEventSource maintain separate counters

## Heartbeat Protocol

- **Interval**: 15 seconds (`SSE_HEARTBEAT_INTERVAL`)
- **Purpose**: Keep connection alive through proxies/load balancers
- **Payload**: `{"timestamp": "ISO8601", "mode": "simulated"|"live"}`
- **Client Retry**: 3000ms (`SSE_RECONNECT_RETRY`)

## CORS Configuration

Allowed origins:
- `https://foundups.com` (production)
- `https://foundupscom.web.app` (Firebase preview)
- `https://foundupscom.firebaseapp.com` (Firebase hosting)
- `http://localhost:5000` (local dev)
- `http://127.0.0.1:5000` (local dev)

Allowed methods: `GET` only
Credentials: Allowed

## Backpressure Safety

**Queue Bounds:**
- `asyncio.Queue(maxsize=1000)` prevents unbounded memory growth
- On queue full: event dropped, warning logged
- Dropped event counter available via `_dropped_event_count` (observability)

**Client Reconnect:**
- Exponential backoff with jitter: `min(30000, base * 1.5^attempts + random(0, 1000))`
- Base delay: 2000ms
- Max delay: 30000ms
- Max attempts: 5

## Deployment

**Environment Variables:**
- `PORT`: Server port (default: 8080)
- `FAM_MEMBER_GATE_ENABLED`: `1` to enforce invite-only access on `/api/sim-events`
- `FAM_MEMBER_INVITE_KEY`: Shared invite key for member-gated endpoints
- `FAM_MEMBER_GATE_ALLOW_LOCAL_BYPASS`: `1` allows localhost bypass for dev
- `FAM_MEMBER_GATE_PROTECT_HEALTH`: `1` also gates `/api/health`
- `FAM_MEMBER_ALLOWED_ROLES`: Comma-separated role allowlist

**Modes:**
| Mode | Command | Description |
|------|---------|-------------|
| Simulated | `--simulate` | Random fake events (demo/fallback) |
| Live | (default) | Connects to existing FAMDaemon |
| Live+Simulator | `--run-simulator` | Mesa model in-process, real events |

**Local Development:**
```bash
# Simulated events (no dependencies)
python -m modules.foundups.simulator.sse_server --simulate

# Live simulator → SSE → Web Animation
python -m modules.foundups.simulator.sse_server --run-simulator -v

# Custom simulator config
python -m modules.foundups.simulator.sse_server -r --founders 5 --users 20 --speed 4.0
```

**Web Animation Integration:**
```
http://localhost:5000?sim=1        # Firebase local dev with SSE
public/index.html?sim=1           # Direct file with SSE
public/index.html?sse_url=<url>   # Custom SSE endpoint
```

**Cloud Run Configuration:**
- Designed for Cloud Run deployment (like chat endpoint)
- Long-lived connections supported
- X-Accel-Buffering disabled for nginx compatibility
- Deploy: `./deploy-sse.sh`

**Production:**
```bash
python sse_server.py --run-simulator --port $PORT
```

## Frontend Integration

**Event Bridge Configuration:**
```javascript
const simBridge = {
    endpoint: '/api/sim-events',  // Cloud Run URL in production
    reconnectDelay: 2000,
    maxReconnectAttempts: 5,
    lastSequenceId: 0,  // Track for dedup on reconnect
};
```

**Event Handling:**
```javascript
// Handles both new format and legacy format
function handleSimulatorEvent(simEvent) {
    const eventType = simEvent.event_type || simEvent.type;
    const eventData = simEvent.payload || simEvent.data || {};
    // ...
}
```

## WSP References

- **WSP 50**: Pre-action verification (event deduplication)
- **WSP 22**: ModLog documentation
- **WSP 11**: API stability (backward-compatible event format)
- **WSP 72**: Module independence (SSE server standalone)
