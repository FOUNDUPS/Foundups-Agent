# Bounded local policy campaign

Current native evidence and the closed allocation are recorded in
[validation](VALIDATION.md). Hourly local development/tests continue through
[the thread heartbeat](AUTONOMOUS_CONTINUATION.md).

## WRE observations

Future runs call campaign_memory.persist_campaign_observation after saving their
checkpoint, using existing PatternMemory.record_learning_event and an explicit
run-local pattern_memory.db. Only research_observation is recorded; no skill
outcome, variation, shared DB or promotion is written. Observability failure does
not change game results, selection gates or native budgets.

Historical V3/feedback/goal records were backfilled afterward. The helper checks
the checkpoint/report join and exact archived source hashes before opening the
DB, preserves the superseded settled-prefix disposition, and labels BACKFILL/
logged_during_trial=false. Repeated recording is idempotent. This proves local
observation persistence, not production memory admission.

`src/campaign.py` is a foreground research consumer of the existing arena and
experiment functions. It does not register work, start a scheduler, choose a
provider, execute generated code, change rules, train weights or promote software.
No runtime produces a halted receipt, not a manufactured model proposal.

## Ownership and reuse

Discovery read the existing `WREAutoResearcher` in
`modules/infrastructure/wre_core/src/wre_auto_researcher.py`, its README and
INTERFACE section “ROC research evaluator and dry-run producer.” That owner
implements isolated scratch-code dry runs, not resumable game-policy leagues.
It remains the owner of that work; this consumer does not duplicate its git or
scratch-target lifecycle.

AI Gateway's `model_autoresearch_campaign_execution.py` consumes signed
model-benchmark plans and injected runners/verifiers. Its configured runtime and
promotion gates remain separate. A local game run does not grant those rights.
This campaign reuses `arena.validate_config`, policy schemas, `experiment.play`,
replay verification and paired fitness. It writes no shared PatternMemory DB.

## API

```python
from pathlib import Path
from modules.foundups.layer_command.src import campaign

folder = Path("<new outside-repository run directory>")
campaign.create_campaign(folder, config=None, caps=None,
                         seed_namespace="<private unique namespace>",
                         history=None, warmup=None, runtime_root=None)
# runtime is an explicitly admitted existing owner, never a model-name shortcut.
report = campaign.run_campaign(folder, runtime, max_batches=1)
state = campaign.load_campaign(folder)  # read only; checks source/config/digests
report = campaign.run_campaign(folder, runtime, resume=True)
```

`create_campaign` requires an absent directory and fixes rules, source SHA-256
bindings, league references, caps and minimum gains. Source/config drift rejects
resume. `load_campaign` returns the serialized incumbent for explicit later use.
The checkpoint is a local integrity record, not signed admission or protection
against an arbitrary host process rewriting every record.

The current checkpoint version is `layer-command-campaign-2`. Version 1 source
and receipts remain archived; changing source does not authorize editing an old
checkpoint to make resume pass. A separately bound lane may import a validated
`layer-command-history-1` export, as described below.

Default ceilings are eight batches, sixteen `ask` attempts, 900,000 accounted
tokens, USD 1, 1,800 foreground seconds and 4,000 started matches. Each batch uses
eight new training seeds, four validation seeds and four test seeds. Paired
control/candidate evaluations across four references and both sides yield up to
256 matches per initial batch; accepted archived policies expand the league.
Counts are measured, not promised if model/budget/data failures stop the run.

## Runtime and budgets

The injected runtime supplies `quote(prompt, role)` and `ask(prompt, role)`.
A quote requires `ok`, `reservation_usd`, `max_input_tokens`,
`max_output_tokens`, `remaining_calls`, `remaining_usd` and
`budget_contract_digest`. It is data for campaign ceilings, not authorization.
The runtime must independently reserve and revalidate its own durable budget
before actual entry. Campaign code never resets or refunds that ledger.
The qualified native invocation can reserve three internal requests: sixteen
invocations at `(16,384 + 1,800) * 3` reserve at most 872,832 tokens. These are
worst-case accounted ledger amounts, not a claim that the provider actually used
that many tokens. Provider measurements remain in raw evidence separately.

The campaign consumes its own call slot and checkpoints the quote before asking.
Token quote bounds must cover the entire agent invocation, including every
internal model turn. A per-request context bound alone is insufficient. The
runtime's enforced `timeout_seconds` (120 seconds if omitted) must also fit the
remaining campaign time before entry. The CLI is included in source bindings.
The response must use the existing `{ok,content,evidence}` shape. Complete evidence
includes `accounting_complete` or `cost_accounting_complete`, `cost_usd` and
`usage.total_tokens`. Evidence is checkpointed before parsing/evaluation. Unknown
effects retain their pending USD reservation in the report. Complete known ledger
debits are recorded even when the agent's proposal or invocation failed. Unknown
accounting, provider failure or reported reservation overrun halts. A pending
call on interruption cannot be retried by resume. Known no-network refusal is
distinguished from unknown effects. USD values use decimal arithmetic; caps are
admission ceilings against the runtime's quote and reported consumption, not
invoice reconciliation or a claim that the external provider cannot misbill.

## Batch and retention contract

Every batch snapshots the league and current incumbent, then retires all its
fresh split IDs before any evaluation. Both roles receive actual baseline-policy
source, unit stats and up to three recent development records: proposed policy,
160-character reflection and critic-reason excerpts, training/validation gains
and critic decision. The window includes rejected proposals and imported history.
Final retention is private because it depends on the sealed test. Neither prompt
receives that bit, test metrics/rows, seed namespace, split IDs or referee state.
The critic sees the frozen candidate and current development gains; it cannot
change policy or gates. The sealed test comparison occurs only after that review.

The four supplied parameters replace every style preset, so a style label alone
cannot change behavior. `objective_weight` ranks MOVE (+0.2 for capturers).
`aggression` ranks an ENGAGE already chosen by the unit branch; it does not change
per-unit fire frequency. `repair_threshold` gates ally HP fraction and ranks
REPAIR; larger thresholds repair earlier. `scout_bias` ranks OBSERVE every third
turn, without changing movement. MOVE heads toward the fixed objective at unit
speed. The command budget selects top priorities, then unit ID. Both prompts
state these mechanics and label hashes as opaque host-verified provenance; model
hash guesses and imagined military behavior are not verification evidence.

Retention requires training gain and fresh validation gain each meeting the fixed
minimum, affirmative well-formed critic review, and nonnegative fresh test gain.
Both sides and identical league schedules are paired. Each completed match is
replayed and persisted; each phase also saves aggregate rows and their digest
for independent gain reconstruction. Rejected candidates remain in batch history. Accepted
policies are saved with their parent and contract, become the next batch's
incumbent and enter a bounded opponent archive. This is local empirical retention,
not proof of general learning, balance or production RSI.

`checkpoint.json` is atomically replaced; provider evidence and in-flight match
reservations survive later failures. An explicit clean resume retains incumbent,
spent budgets and source bindings. Interrupted evaluation batches retire their
split IDs and are abandoned rather than replayed as a new test attempt. A stale
runner lock requires inspection; the runner does not delete another process's
claim. An unknown in-flight provider outcome remains halted.

Unit tests inject an explicitly synthetic runtime. Those tests establish control
flow and real referee execution, and do not count as AI-generated outcomes. Live
native/runtime qualification and actual call receipts must be reported separately.

## Development lineage across source versions

Before replacing source, validate a completed old checkpoint with its original
`load_campaign` and export the following whitelist. The private export contains
the incumbent, old contract/digest/source hashes, original checkpoint SHA-256 and
digest, native budget contract digest, retired split IDs and the last three
development records. It contains no test metrics or test evaluation rows; its
retired IDs include every old phase and must never enter model prompts. The
export has its own canonical `history_digest` and an independently recorded raw
file SHA-256. Retained flags may remain inside this integrity record, but are
removed from the model-facing projection.

Import verifies the export against the original completed checkpoint and
`source-snapshot/{contract.json,*.py}` bytes, checks that referee/evaluator and
configuration match the new lane, and requires the parent's existing native
ledger with the same contract digest and no pending or halted invocation. It
never executes archived source or creates a replacement budget. The new contract
binds the export hashes, old contract/checkpoint, runtime root/digest and initial
retired-seed-set digest. Fresh local counters describe only this lane; the shared
native ledger remains authoritative for cumulative calls and conservative debits.
These hashes detect accidental changes; they do not provide protection against
an actor able to rewrite all local files and hashes.

Optional public warmup input is `training_table.json` plus its sibling
`contract.json`. Source/config hashes and scripted zero-model provenance must
match. Four distinct observed behavior groups are projected once each, together
with table/contract SHA-256, total matches, initial fitness and limitations.
Duplicate parameter profiles do not inflate evidence. The model chooses its own
candidate; the warmup does not install a winner. Public warmup IDs are also
retired from every future split. The 2026-11-02 table records 1,088 actual scripted
games; objective/aggression endpoint equivalence was schedule-specific, with
four repair/scout groups and substantial side asymmetry. This is coordinator
training evidence, not model discovery or a held-out result.

For the authorized three-batch continuation after completed v3, use a NEW output
directory and the SAME v3 runtime root. The latter's immutable ceiling is 22
native calls / USD 0.94939360, with 16 calls already used. The new lane allows six
asks and a USD 0.54454240 ceiling within that ledger's remaining balance:

```powershell
python -B -m modules.foundups.layer_command.src.run_native_campaign `
  --output O:/AgentData/RSI/scratch/layer-command-native-feedback-20261102 `
  --history O:/AgentData/RSI/scratch/layer-command-native-campaign-v3-20261102/history-export.json `
  --runtime-root O:/AgentData/RSI/scratch/layer-command-native-campaign-v3-20261102 `
  --warmup O:/AgentData/RSI/scratch/layer-command-reference-warmup-20261102/training_table.json `
  --batches 3 --calls 6 --campaign-budget-usd 0.54454240 --stop-after-batches 1
```

Then run a fresh process with `--output <same new output> --resume --runtime-root
<same v3 root>` to verify persisted incumbent use. Omit new-lane history/warmup/
cap flags on resume; its frozen contract supplies them. Native ceiling flags, if
provided, must exactly match the existing ledger. `--status` remains read-only
and enters no runtime. Each prompt is checked against 10,000 UTF-8 bytes before
entry; the native owner separately enforces its wire/context/output guards.
