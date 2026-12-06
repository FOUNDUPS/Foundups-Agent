# Learning, production and a repeatable Earth scenario

2026-11-06: [regional v2](DRONE_SYSTEM_AUDIT.md) adds funded timed operator
crews, drone losses/standby, nine districts and sensor-local contacts. Local
Qwen was unreachable during this audit; no model generation or weight update
occurred. Prior policy/evaluation evidence is source-bound to its old rules.


Status update2026-11-05: the [regional prototype](REGIONAL_PROTOTYPE.md) now
implements fixed workshops, conserved queues, upgrades and roster handoff in a
separate ruleset. Further construction/inventory and Earth campaign integration
remain specified. The old arena stays frozen. Original research checked2026-11-03. Current game values are
fictional and normalized. This document defines constraints and experiments,
not real weapon construction, deployment or operational calibration.

## Two improvement loops

The likely reference is Andrej Karpathy's autoresearch: an agent changes a small
editable target, runs a fixed experiment, compares its result and keeps or
rejects the change. Its public implementation concerns language-model training
on one GPU. We adapt the experiment pattern to game policies through the
existing campaign/WRE owners; we do not import its unrestricted Git resets or
claim that running games alone trains the local language model's weights.
Sources: [project](https://github.com/karpathy/autoresearch),
[experiment instructions](https://github.com/karpathy/autoresearch/blob/master/program.md).

AlphaStar's league combines broad competitors and opponents that expose
specific weaknesses. PSRO studies responses to mixtures of policies and the
risk of overfitting to particular partners. Our smaller analogue is a fixed
reference league, retained policy opponents, paired sides, fresh validation and
test seeds, and an independently checked action-diversity measurement.
This is an architectural inference, not an implementation of either research
training system. Weight updates need a separately scoped RL learner and data
protocol. Sources: [AlphaStar](https://deepmind.google/blog/alphastar-grandmaster-level-in-starcraft-ii-using-multi-agent-reinforcement-learning/),
[PSRO paper](https://arxiv.org/abs/1711.00832).

The developer loop is distinct: propose one small code change, test against a
fixed oracle, review the diff and preserve failed attempts. WREAutoResearcher
already owns scratch research. Red Dog already owns FoundUps Fusion artifact
generation. OpenRouter Fusion supplies a panel/judge deliberation mechanism;
the official guide recommends selective escalation and notes extra cost/latency.
It is a suitable optional developer critic, while ordinary game decisions stay
local. Live Fusion was not invoked here: the existing paid contract binds
Hermes/Qwen and does not define a Fusion panel's spending envelope.
Sources: [Fusion explanation](https://openrouter.ai/blog/insights/fusion-explainer/),
[Fusion model](https://openrouter.ai/openrouter/fusion).

## Production is a game system, not a real recipe catalogue

The proposed progression is a small workbench, an organized workshop, then an
assembly facility. Levels unlock fictional unit categories and production
capacity. A player spends match-local build credits and occupies a queue for
several simulation ticks. An upgrade competes with producing replacements now.
Multiple small workshops trade coordination and transport costs for resilience;
a larger hub concentrates throughput and investment. Actual prices and durations
remain experiment parameters until tested.

Factorio is useful design evidence for input/output recipes, crafting time,
machine speed and technology gates. We reuse those concepts, not its assets or
recipes. Queueing theory adds a useful constraint: average work in progress,
throughput and flow time are linked by Little's Law under its assumptions.
Faster production must respect input availability and capacity rather than mint
free units. Sources: [crafting](https://wiki.factorio.com/Crafting),
[time and crafting speed](https://wiki.factorio.com/Time),
[MIT queueing notes](https://ocw.mit.edu/courses/1-225j-transportation-flow-systems-fall-2002/55cc67c8b32d96052f72a4a7ead51393_lec8queues.pdf).

| First production experiment | Required invariant |
|---|---|
| Credits and reservations | Initial credits plus declared income equals available, reserved and spent credits |
| Production queue | A job reserves inputs once, occupies finite capacity and completes once |
| Factory upgrade | Time and credits are paid before a higher tier becomes available |
| Tier-gated output | A facility produces only the fictional categories its completed level permits |
| Cancellation/recovery | Declared refunds and losses conserve the ledger; replay cannot duplicate output |
| Battle handoff | A unit_ready event enters a versioned roster-admission interface, not the frozen referee by mutation |

The first module should test this ledger and one queue without combat. The next
layer lets two local agents choose investment versus production. Only after
conservation/replay tests pass should factory output affect the battle roster.
Do not connect build credits to FoundUp tokens, payouts or real purchasing power.

## Fixed scenario, separate experimental randomness

Reuse the existing FoundUps Earth data/renderer boundary. A saved scenario pins
the geography asset hash, selected region, fictional border geometry, layout
seed and ruleset. The region is chosen once and split into two declared sides;
agents do not reroll the board to improve a score. Repeat experiments on that
scenario with paired sides and independently recorded simulation seeds.
Movement remains continuous; no square movement grid is reintroduced.

The strategic layer can use a Risk-like region graph with ownership, reserves
and production, while local battles remain separate, following the Total War
reference. If an administrative outline has no suitable shared border, use an
authored fictional split rather than pretending it is a real front line.
Insurrection is an optional future asymmetric faction mode with declared game
objectives and budgets, not a model of real insurgent operations.
The current normalized research arena is not yet a geographic battle engine.
See [Earth reuse evidence](EARTH_MAP_INTEGRATION.md).

## Evaluate competition, not just a model's explanation

Measure side-paired win/draw score, action diversity, counterplay against an
opponent mixture, resource efficiency, decision latency and reproducibility.
Keep held-out scenario results out of proposal prompts. Report seed-clustered
uncertainty as well as observed gains; a small positive sample is not proof of
general improvement. Production experiments additionally measure utilization,
queue delay, technology investment and whether one build order dominates.
Human playtesting is still needed to establish fun, readability and fair cost.
