# Layer Command solution

## Core solution

2026-11-05 correction: the implemented [regional prototype](../REGIONAL_PROTOTYPE.md)
is now the product's first visible layer: multiple districts, squad occupation,
separate drone/support roles, finite timed production and workshop upgrades.
The old single-objective arena remains a preserved RSI fixture; its numerical
success is not regional evidence. The earlier staged scope below is historical
where it describes fixed rosters, one objective or absence of production.

2026-11-03 scope addition: a Risk-like region view, repeatable Earth-border
scenario and building-game economy join the proposed Total War campaign/battle
structure. Fictional workbenches grow into workshops and assembly facilities;
credits, tiers, capacity and build delays constrain output. The first layer is
a conservation-tested ledger/queue, before any roster or referee change.
[Production research](../LEARNING_AND_PRODUCTION_RESEARCH.md) owns this future
scope. The [managed local loop](../AUTONOMOUS_LOCAL_RUN.md) already runs measured
policy search against the smaller arena, without changing neural weights.

A headless rules referee resolves simultaneous agent orders on a synthetic layered board. Players initially spectate scripted agent styles, then gain an intent-to-orders commander interface. Ground units can capture objectives, air units trade visibility and protection, and support units spend finite resources on repair. Orders, observations and replays make decisions inspectable.

The broader presentation separates campaign commitments from local battles,
following the Total War reference. Finite reserves, squad-scale display,
changing sensing availability, coarse orbital snapshots and delayed reports
will join the game in separately tested layers. [Systems expansion](../SYSTEMS_EXPANSION.md)
owns that direction; [current conflict context](../CURRENT_CONFLICT_CONTEXT.md)
supports broad frictions without real weapon calibration or an assault planner.

The proposed differentiation is the player-as-agent-commander loop combined with understandable air/ground/support tradeoffs and reproducible evaluation. Existing RTS games, programmable games and AI benchmarks establish precedents, not proof of uniqueness or demand. See [Research](../RESEARCH.md).

## Solution stages

### PoC

The selected first executable RSI layer is now [a headless arena](../RSI_LAB.md):
budgeted armor/rover/scout/support teams, simultaneous actions, continuous
geometry, partial observation, objective scoring and replay. A higher-level
proposer can submit bounded policy parameters; lower-level scripted policies
play paired matches, and a frozen evaluator rejects weak changes. WRE records
research observations in an explicit run-local database. The production advisory
route remains fail-closed; a separately qualified native Hermes/OpenRouter path
has now executed the [campaign trials](../VALIDATION.md). Native worker code
construction remains a later, independently admitted test. The arena is a
smaller research contract than the full combat/campaign proof below.

An independent local [PWA map demo](../MAP_DEMO.md) provides coarse geographic
context, seeded region selection, continuous scripted scout movement, footprint
coverage, dated reports and finite reserves. It is smaller than the complete
combat proof. [Earth integration](../EARTH_MAP_INTEGRATION.md) records the shared
geographic-data lineage and still-future direct renderer adapter.

First freeze the continuous spatial contract: movement/precision, footprints,
conflicts, visibility/range, spawns and objective geometry. Then implement one
geographic encounter with two teams, four-role fixed rosters, one geometric
objective and simultaneous turns. Proposed point/resource hypotheses remain
unvalidated. [Scope and oracles](POC_SCOPE.md) define the revised proof.

### Prototype

Add a readable local 2D view and replay, explainable action feedback and a constrained natural-language commander adapter. Measure latency, invalid orders and model expense before enabling hosted model play. Introduce one added band/unit or one mode per evaluated experiment. Command and repair limits remain visible to players. [Prototype gate](PROTOTYPE_GATE.md) controls expansion.

Test a single report-delay rule before campaign replacement/commitment rules,
then squad aggregation and one new abstract role or hazard family. No request
for a broader roadmap silently validates a combat acceptance set. The old
tile-based spatial proposal was explicitly superseded by 012's correction.

### MVP candidate

Evaluate repeatable sessions, player onboarding, policy/version selection, match/replay management, reconnect/recovery, cost limits and accessibility. Freeze actual MVP scope only after PoC evidence and player feedback; demand, operation cost, hosting and monetization are still open. Timed RTS and embodied FPS are separately gated later possibilities, not MVP prerequisites.

## Technical approach

Use a small isolated kernel with explicit versioned rules and PRNG, a referee-only state, per-team observations and constrained order batches. Reuse existing WRE for future authorized agent work and FoundUp lifecycle contracts. Optional PettingZoo/OpenSpiel adapters follow a working native contract. An FPS feasibility experiment may evaluate an existing research engine later with separate code/asset licensing review.

## FoundUp model

The project starts internal and hidden as a skeleton candidate; an independently testable Proto may move to its own product repository. Contributors can improve original game content, policies, evaluation and accessibility under reviewed work receipts. Product decisions stay accountable to 012 and verified evidence. Game currencies and match scores are unrelated to UPS/F_i. No token, wallet, revenue model or live worker admission is selected by this solution.
