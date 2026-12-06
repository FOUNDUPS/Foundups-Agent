# Shared construction and unit-production account

Status: headless production-only adapter QUALIFIED locally. The pixel app,
pinned referee, canonical private packets and retained policies are unchanged.
[Receipt](SHARED_ECONOMY_RECEIPT_20261105.json).

shared_economy calls the existing construction and regional step owners. Each
team has exactly one stored economy with60 initial credits. Component states
contain no economy fields. Temporary owner projections are derived from that
account and the existing construction reservations; their starting balances
are never added together. The constructor's60-credit template grants no funds.

Unit reservations keep the referee's team-job IDs; sites keep team-site IDs.
The adapter checks unique/disjoint identities, reserved credits against both
queues, strict nonnegative integer balances and initial+earned = available+
reserved+spent. Existing owners retain their completion/refund/tier/supply
rules. The referee supplies its normal income; construction adds no income.

One order per team contains unit and site actions, each nullable. All new
reservations must fit the team's available credits BEFORE processing. Same-phase
refunds, completions and income cannot fund starts. For example, with24 available,
a24-credit site and6-credit scout cannot both start although each is individually
affordable. Both owners operate on detached projections; an invalid team/order
or aggregate overspend rejects the entire shared step without changing input.

Cancellation returns each unfinished reservation once. Completion settles that
reservation to spent once. At every shared phase, the adapter joins unit/site
balances into the single authoritative account, keeping both component clocks
aligned over the72-phase horizon. Unfinished final reservations persist.

A site completing at tick6 emits one ready event, available_from7. Later phases
report its ready slot without emitting another event. This is an explicit handoff
for a future consumer. It does not raise the base workshop's tier, expand its
queue or create a unit. Unit output still comes solely from the existing unit
queue. The adapter submits no movement orders; it qualifies production/accounting
and cannot evaluate regional combat, policy fitness or strategic superiority.

APIs: reset(seed), validate(state), observe(state, team), step(state, orders),
trace(seed, orders), verify(record). Detached own-view observations contain the
single balance, own unit queue/base level, sites/placements, ready slots/events.
They omit the opposing economy and queues. Replay binds the new adapter source,
unchanged constructor/referee/helper sources, exact admission/handoff rules,
seed/orders, all state hashes and terminal state. Contract drift fails first.

Qualification:18 adapter cases plus38 construction/regional regressions pass.
The initial55pass/1failure was a fixture that hit occupied workshop capacity
before the intended budget guard; its raw result is preserved. The corrected
fixture waits for the real upgrade/queue to finish, then proves aggregate
rejection with24 credits. No rule or production-capacity check was relaxed.

An independent finite-job oracle derives cash from one endowment, declared
income, completed spending and current reservations. It checks64 scenarios/
4,608 committed phases, including385 rejected order sets and50 individually
affordable aggregate conflicts, without mutating rejected inputs. Queues, tiers,
unit counts, site lifetimes, ready-event timing, every balance and source-bound
replays are checked;8 representative traces are saved. No model call or private
game input was required. One isolated existing WRE research observation records
the qualification, without policy retention or production admission.

The [public projector/exporter](PRODUCTION_EXPORT.md) now qualifies these joint
traces. Next: a client admission/import/renderer layer displaying the shared
balance and ready handoff without exposing private research data or claiming
auxiliary slots are consumed.
Actual auxiliary queue routing, source/provenance succession and default-game/UI
integration remain separate layers. All quantities remain fictional/normalized.
