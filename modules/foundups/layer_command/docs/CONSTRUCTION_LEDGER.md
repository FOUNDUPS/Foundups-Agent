# Isolated construction-site ledger

Status: headless construction component QUALIFIED locally, separate from the
pinned regional referee and pixel app. [Receipt](CONSTRUCTION_RECEIPT_20261105.json).
The regional game still uses its two original workshops. No private game input,
model route, battle unit or retained policy changes in this qualification.

construction reuses region's economy shape, validation/digest helpers, shared
phase convention and simultaneous admission/reserve/settle patterns. A separate
owner is necessary because the current unit queue has no construction job kind,
and changing its source would invalidate existing regional reservations. This
adds a small pure data layer, without another runner or inference transport.

Each team has two authored auxiliary sockets inside its existing home polygon.
Sockets limit placements; they do not define a movement grid. A site costs24
fictional credits and takes6 processing intervals, borrowing the existing first
upgrade's illustrative values. These values have no physical or currency scale.
The isolated balance starts at60 credits/team using the existing regional reset
template. There is no income or unit spending in this component. These accounts
must never be added to a battle balance as another free endowment.

step(state, orders) admits one start/cancel/idle action from each team against
the same unchanged state, then advances one phase. Starts reserve credits once;
completion transfers that reservation to spent once. A site started at tick0 is
building through tick5 and ready at tick6. Its slot is available to orders for
the following processing phase. A completed site contributes one ready slot;
it does not create a unit or change a battle workshop's tier.

Cancellation before a phase processes refunds exactly the unfinished site's
reservation, including cancellation immediately before its completion interval.
Ready sites cannot be canceled or restarted. A canceled socket can be rebuilt
with a fresh monotonically increasing site ID. There are at most four active/
ready sites, two/team, over a72-phase horizon. Unfinished sites at the horizon
retain their reservations; there is no automatic refund or duplicate completion.

Every transition checks initial = available + reserved + spent, reserved = cost
of unfinished sites, spent = cost of completed sites, valid own sockets, unique
IDs, exact completion times and strict integer fields. observe(state, team)
returns detached own economy/sites/sockets and ready_slots. It excludes the
other team's balance and construction queue.

reset(), validate(state), observe(state, team), step(state, orders), trace(orders)
and verify(record) are pure local APIs. Partial traces up to72 phases include
the exact source/rule contract, admitted orders, every state hash and final
ledger. Verification checks the contract before reconstructing the trace;
changing costs, sources, orders, hashes or the final balance fails.

Qualification:21 construction cases plus17 existing regional regressions pass.
The independent equation/job-lifetime oracle checks80 deterministic scenarios,
5,760 shared phases,2,092 starts,1,830 cancellations and155 completions. It derives
balances afresh from active/ready sites, checks every state and replay, and saves
16 representative traces. Existing WRE records one isolated research observation;
no model request is needed for this deterministic conservation layer.

The [shared-economy adapter](SHARED_ECONOMY.md) now qualifies construction and unit
reservations against one account, disjoint identities and explicit ready-slot
handoff. It is headless; qualify projection/queue consumption and source lineage
before changing the pinned regional game.
UI placement, upgrades, damage, inventories and production/agent integration are
subsequent layers. This component establishes accounting and timing, not balance,
player enjoyment or physical realism.
