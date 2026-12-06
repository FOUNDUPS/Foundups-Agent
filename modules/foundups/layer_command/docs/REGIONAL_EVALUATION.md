# Fixed regional public-development evaluation

Current2026-11-06: evaluatorV3 binds regional-v2 sources and nine-district/crew
rules. It preserves V2 processing interval definitions but adds descriptive
drone losses, crew losses and pre-decision standby drone phases. Initial roster
counts derive from the referee. Winner fitness is unchanged in definition,
not comparable across rulesets. No current regional policy is retained.
Earlier public results below are historical v1 evidence; canonical private
packets are now source-stale and cannot be executed by current owners.
[Succession audit](DRONE_SYSTEM_AUDIT.md).


Status: public evaluation and separate private-input staging IMPLEMENTED.
Private phase execution, regional retention and autonomous policy improvement
remain NOT_ADMITTED. [Private staging](REGIONAL_PRIVATE_SPLITS.md) has its own ledger.
[Receipt](REGIONAL_EVALUATION_RECEIPT_20261105.json) records source-qualified runs.

regional_evaluation.contract(namespace) pins five owner sources, the regional
scenario/catalogue/horizon/supply digest, two fixed scripted reference policies,
two public-development spawn-jitter seeds and equal weights over both sides.
Each policy plays8 games. compare(output, candidate, contract) compares the
candidate and the fixed regional DEFAULT control on exactly that schedule:
16 games total,120-second wall cap, no model execution and no policy retention.
The legacy arena incumbent is not imported as a regional control.

Only win/draw/loss determines fitness (1/0.5/0). Additional descriptive metrics
are influence margin, uncontested held-district phases, occupied/available slot
phases, terminal available/reserved/spent credits, produced units and survivors.
Side-specific fitness is reported separately. These metrics do not alter the
objective or manufacture an improvement from a changed JSON plan.

## Version2 production intervals

The original V1 code summed end-of-phase queue/capacity snapshots. That omitted
the last processing phase of a completed job and counted new workshop capacity
in its completion phase. A three-phase scout therefore measured2 busy phases;
a six-phase upgrade measured5 and granted one extra capacity-phase.

V2 metrics(frames, side, admitted_orders) counts the queue before processing,
removes admitted cancellations, adds new starts and uses pre-phase capacity.
The completion interval counts; new upgrade capacity begins next phase. A scout
counts3 occupied phases. A level1→2 upgrade counts6, and total available capacity
over72 phases is6×1+66×2=138. Cancellation before phase2 processing leaves1 busy
phase; cancellation before phase3 leaves2. Game rules, credits and winner fitness
are unchanged. [Correction receipt](REGIONAL_INTERVAL_METRICS_RECEIPT_20261105.json).

V1 source snapshots, reports, gains and WRE evidence remain immutable. Its fields
describe boundary samples, not the V2 processing integrals. Do not pool versions
or use the V1 metric oracle as a V2 verifier. This wakeup re-measures archived
replays rather than rerunning public policy comparisons or selecting a winner.

Contracts are checked through canonical serialization, distinguishing false
from zero and integers from floats. Caller changes to sources, references,
weights, schedules, caps or validation/retention labels fail before games/writes.
Output must be new and outside the repository. Compute and owner replay checks
finish before output creation. Snapshots, exact replay inputs, hashes, report
and an existing WRE research observation are saved; completion receipt is last.
An interrupted partial output is preserved, never reset or silently resumed.

The public evaluator consumes no private validation/test packet. A separate
staging adapter reserves private IDs without executing them. Source labels cannot
turn these public comparisons into held-out tests. Positive development gains
do not select a policy or authorize a model, payment, promotion or deployment.
The one authored map and small spawn variations do not establish balance,
physical realism, player enjoyment or broad strategic superiority.

The existing Qwen plans were compared in fixed A/B order without regeneration.
Both the original source qualification and a second qualification after strict
canonical pinning are preserved. The independent host oracle reconstructs the
controllers, states, schedule, winner fitness, resource/territory metrics and
paired gains for every saved game. All model calls in this layer are zero.

The [once-only phase consumer](REGIONAL_PHASE_USE.md) is qualified on isolated
fixtures with a fixed decision, validation-to-test gate and feedback privacy.
Canonical private execution and retention remain separately scoped. Keep old arena retirement/history and provider ledgers
unchanged. Construction-site gameplay is still a separate next product layer.
