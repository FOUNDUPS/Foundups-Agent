# Layer Command research dossier

Status: **DESIGN_ONLY / NOT_IMPLEMENTED**. Research checked **2026-11-02 JST**.
Provisional project identifier: `layer_command`. This is a bounded research
baseline for a fictional entertainment game; it is not an exhaustive literature
review, a validated balance model, or evidence of a working product.

The research question is whether a small, reproducible AI-versus-AI turn-based
game can test interesting interactions among airspace, information/command and
ground logistics, while preserving a path to real-time strategy and eventually
an embodied first-person game. No real aircraft, weapons specifications,
targeting models, physical performance data or operational tactics are used.

## Follow-up research and product scope — 2026-11-02

The [current conflict context](CURRENT_CONFLICT_CONTEXT.md) adds six dated public
sources about contested observation, information flow, adaptation and resource
constraints. It keeps reported facts, attributed accounts and fictional design
inferences separate. It supplies no operational sequence or weapon calibration.

The [campaign and information expansion](SYSTEMS_EXPANSION.md) verifies the
Total War comparison, records the announced futuristic title, adds WARNO as a
game reference and connects private information, report delay, finite reserves
and cyclic policy evaluation to primary game-theory research. The original
R01–R16 register below remains the initial foundation; it is not a count of all
sources in the expanded project.

## Evidence and interpretation

Entries R01-R16 are primary sources read during this research. Statements under
**Evidence** summarize the source. **Application** is a project design inference,
not a finding claimed by that source. Licenses describe the inspected upstream
project, not a blanket clearance for its dependencies, assets or trademarks.
Mutable documentation and licenses must be checked again before adoption.

### R01 — OpenSpiel: game representations and research tooling

[Official repository](https://github.com/google-deepmind/open_spiel), checked
2026-11-02; framework paper dates to 2019.

**Evidence:** OpenSpiel represents sequential and simultaneous moves, perfect and
imperfect information, and cooperative, zero-sum and general-sum settings. Its
core is C++ with Python bindings, with analysis and learning tools in both.
The repository identifies Apache-2.0 licensing. **Application:** consider a later
adapter for small game-theoretic experiments. The initial headless referee does
not require OpenSpiel, and the framework is not a ready-made game client.

### R02 — PettingZoo: a simultaneous multi-agent interface

[Parallel API](https://pettingzoo.farama.org/api/parallel/) and
[official license](https://github.com/Farama-Foundation/PettingZoo/blob/main/LICENSE),
checked 2026-11-02.

**Evidence:** The Parallel API steps live agents together using per-agent actions
and observations. It supports differing action/observation spaces and follows a
partially observable stochastic-game model. Parallel/AEC conversion has limits,
including when an environment updates. The inspected license is MIT.
**Application:** model each team commander as an agent with one committed order
bundle per turn; add an API adapter only after the internal contract is stable.

### R03 — MicroRTS: small RTS experiments, with a maintenance caveat

[Official repository and README](https://github.com/Farama-Foundation/MicroRTS),
checked 2026-11-02.

**Evidence:** MicroRTS supports simultaneous durative actions, configurable
observability and deterministic or nondeterministic settings. The README states
that it was deprecated on **2025-08-11** and no further updates or support are
planned. The repository identifies GPL-3.0 licensing. **Application:** use its
small-system approach as a research reference; do not select it as the default
production dependency. Reuse decisions need a separate license and maintenance
review, rather than assuming research availability means product suitability.

### R04 — SMACv2: coordination benchmark scope

[Official repository](https://github.com/oxwhirl/smacv2), checked 2026-11-02.

**Evidence:** SMACv2 evaluates cooperative decentralized micromanagement in
StarCraft II using the SC2 machine-learning interface and PySC2. It randomizes
start positions and unit types and changes sight/attack ranges. The repository
identifies MIT licensing. **Application:** inspect its coordination experiments
and observation conventions, rather than adopting its unit values. This is not
a full economy or base-building benchmark, and the SC2 runtime is a separate
dependency whose rights are not granted by the benchmark license.

### R05 — SMACv2 paper: benchmark shortcuts can resemble intelligence

[Ellis et al., SMACv2](https://arxiv.org/abs/2212.07489), submitted 2022-12-14,
revised 2023-10-17; checked 2026-11-02.

**Evidence:** The authors show that an open-loop policy conditioned only on time
can achieve nontrivial win rates in many original SMAC scenarios. Their revised
benchmark adds procedural variation and an extended partial-observability
challenge. **Application:** hold out maps and seeds; compare observation-aware
agents with time-only and sensor-ablated baselines. Strong performance on a
fixed scenario or against one opponent is insufficient evidence of adaptation,
generalization, or compelling human gameplay.

### R06 — AlphaStar: diverse opponents and long-term decisions

[AlphaStar team's technical account](https://deepmind.google/blog/alphastar-mastering-the-real-time-strategy-game-starcraft-ii/),
published 2019-01-24; checked 2026-11-02.

**Evidence:** The team describes hidden information, scouting, delayed rewards,
hierarchical actions, initialization from human replays and a league that
retains earlier competitors while introducing new ones. **Application:** begin
with a small pool of frozen scripted strategies and publish a pairwise matchup
matrix. Retaining old opponents can reveal regressions and cyclic counters.
AlphaStar's results do not establish this project's compute requirements,
affordability, attainable skill or implementation readiness.

### R07 — Exact exploitability has specific assumptions

[OpenSpiel exploitability source](https://github.com/google-deepmind/open_spiel/blob/master/open_spiel/python/algorithms/exploitability.py),
checked 2026-11-02.

**Evidence:** The exact `exploitability()` implementation requires two players,
turn-based dynamics and constant/zero-sum utility. Its documentation says policy
dependence only on available information is not enforced. **Application:** use
this metric only for a sufficiently small compatible abstraction, with explicit
information-isolation tests. Tournament win rate and a sampled counter-agent
score are different measurements. The game referee must prevent information
leakage; importing a research evaluator does not provide that boundary.

### R08 — Alpha-Rank: inspect matchup structure

[OpenSpiel Alpha-Rank documentation](https://openspiel.readthedocs.io/en/latest/alpha_rank.html),
checked 2026-11-02; underlying research dates to 2019.

**Evidence:** The implementation accepts symmetric and multi-population payoff
tables and demonstrates rock-paper-scissors and asymmetric multiplayer examples.
The documentation also describes sweeping the ranking-intensity parameter.
**Application:** retain the full empirical payoff matrix and optionally analyze
cyclic strategies later. A single rating can hide matchup structure. Alpha-Rank
does not replace adequate matchup sampling, uncertainty reporting, or a direct
assessment of whether people enjoy watching and directing the game.

### R09 — ViZDoom: a later embodied-game research option

[Official repository](https://github.com/Farama-Foundation/ViZDoom), checked
2026-11-02; original platform paper 2016, competition paper 2019.

**Evidence:** ViZDoom supports visual-input agents, custom scenarios,
synchronous/asynchronous multiplayer, off-screen execution and episode recording.
Original ViZDoom code is MIT; inherited ZDoom code has varying licenses. The
README describes Windows as less tested and distinguishes original Doom assets.
**Application:** consider a separate FPS research spike after strategic gameplay
works. Review engine, dependencies and assets separately. This API does not
automatically turn a strategic simulation into a Counter-Strike-like product.

### R10 — Fixed steps separate simulation from presentation

[Glenn Fiedler, Fix Your Timestep!](https://gafferongames.com/post/fix_your_timestep/),
published 2004-06-10; checked 2026-11-02.

**Evidence:** This original engineering article explains fixed updates,
render interpolation, floating-point reproducibility concerns and overload
behavior. **Application:** retain a discrete authoritative clock and separate
rendering from state transitions. A later timed mode can schedule the same
logical transitions. Fixed time alone does not prove determinism: random-number
generation, iteration order, arithmetic, versioning and replay data also need
explicit control and independent checks.

### R11 — OpenRA: RTS information, production and spectators

[Official project overview](https://www.openra.net/about/) and
[legal notice](https://www.openra.net/legal/), checked 2026-11-02.

**Evidence:** OpenRA describes production queues, unit stances, fog of war,
capturable structures, replays and a streaming-oriented observer interface.
Its engine is GPL3; original game assets remain separately owned by Electronic
Arts. **Application:** use these mechanics to identify future RTS requirements,
while keeping production outside the first PoC. Observer support should be a
separate information projection. Do not reuse C&C art, names or game assets
under an assumption that the engine license grants them.

### R12 — Team Fortress 2: King of the Hill scoring

[Valve's official King of the Hill introduction](https://www.teamfortress.com/classless/day02.php),
published as part of the 2009 Classless Update; checked 2026-11-02.

**Evidence:** Valve describes one central capture point and separate team
countdown clocks: holding the point advances its owner's clock while the
opponent's clock pauses. **Application:** territorial presence can produce a
clear score and visible reason to contest space. Layer Command instead proposes
a turn-based eight-point target and an empty-neutral hill; those are its own
rules, not a claim to reproduce TF2. No Valve code or assets are selected.

### R13 — Frozen Synapse Prime: simultaneous turn commitment

[Double Eleven's developer explanation](https://blog.playstation.com/2014/09/11/frozen-synapse-prime-combat-basics-on-ps-vita/),
published 2014-09-11; checked 2026-11-02.

**Evidence:** Players plan paths and orders independently, both commit their
turns, and the two plans then play out together. The developer also describes
optional plan simulation. **Application:** the plan/commit/resolve loop is a
direct precedent for a turn-based game that displays simultaneous action. It
does not require real-time policy inference. An optional local plan preview
must use only information available to its team; this project does not yet
implement previews or copy the commercial game's mechanics or assets.

### R14 — Wesnoth: dodge probability and damage are separate

[Official Defense and resistance documentation](https://wiki.wesnoth.org/Defense_and_resistance),
checked 2026-11-02.

**Evidence:** Wesnoth distinguishes terrain-dependent chance to avoid a hit
from resistance that changes damage after a successful hit. **Application:**
give fictional units separate hit-difficulty and durability fields so a small,
hard-to-hit scout need not also be heavily armored. Any proposed probability
formula and numeric table are untested project choices. This source describes
a game mechanic; it provides no evidence about the physical difficulty of
hitting a drone or the accuracy of a real weapon.

### R15 — Beyond All Reason: local work capacity and logistics

[Official economy guide](https://www.beyondallreason.info/guide/in-depth-look-at-economy),
checked 2026-11-02.

**Evidence:** The guide separates metal, energy and build power. Build power
determines build, repair and reclaim rates and is local to the construction
unit or facility rather than a single global resource. **Application:** a
tractor can matter through limited repair opportunity and material without
being another damage unit. The PoC uses finite repair stock and no production;
energy networks, reclamation and full economy simulation are deferred. The
reference does not validate the proposed repair values or select BAR code.

### R16 — Mindustry: programmable game automation

[Official logic manual](https://mindustrygame.github.io/wiki/logic/0-introduction/),
checked 2026-11-02.

**Evidence:** Mindustry's in-game scripting language supports querying blocks
and units, controlling units/buildings and storing information, as part of its
automation and strategy systems. The manual identifies itself as incomplete.
**Application:** player-authored policies and structured orders can be a useful
gameplay layer before introducing LLM interpretation. Layer Command proposes
a narrow order schema rather than an executable scripting environment. No
claim about untrusted-code sandboxing follows from this reference, and no
Mindustry dependency is selected.

## Synthesis for the first layer

These are project choices inferred from the evidence, with acceptance criteria
still to be implemented and measured:

1. One small symmetric map, two commanders and a single control objective.
   Simultaneous committed orders preserve the uncertainty of opposing intent.
2. Fictional spatial bands and dimensionless unit values. Balance information,
   command budget and logistics together; air control gives an advantage without
   making ground movement universally impossible when contested.
3. Scripted agents before LLM inference or reinforcement-learning training.
   Separate the game-quality question from the model-capability question.
4. A deterministic referee owns state. Agents receive only legal observations
   and submit validated proposals. Replays make outcomes inspectable.
5. Evaluate paired sides, multiple opponents, held-out maps/seeds, invalid-order
   rates, resource use, decision latency and cost. Do not equate winning with
   reasoning, enjoyment or transfer to another domain.
6. Treat real-time strategy and embodied FPS as later gated projects. Strategic
   command contracts may survive; movement, perception, networking and controls
   require new work and validation.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the proposed boundaries. No upstream
package was installed, no paid model was called and no research benchmark was
run for this dossier.

## Open questions and evidence gaps

- Is simultaneous turn resolution legible and enjoyable to players directing
  agents? Test with paper turns and explanations before adding a renderer.
- Which small roster produces multiple viable strategies without excessive
  rule complexity? Proposed numeric values require playtesting; none are
  calibrated to physical systems.
- How much information decay creates useful uncertainty rather than arbitrary
  guessing? Compare full observation, stale contacts and bounded scouting.
- Does command bandwidth produce meaningful priorities, or merely busywork?
  Compare explicit order budgets with a generous-budget baseline.
- Which frozen opponent pool and map split expose specialization without
  making evaluation unaffordable? Report the sample count and uncertainty.
- What do natural-language orders add over a structured intent selector?
  Measure legal-action rate, latency, cost and human preference only after the
  scripted loop is sound.
- Is the intended first-person mode direct human control, agent control or
  both? That choice changes observation fairness and networking requirements.
- Upstream licenses, dependency health and platform support need exact-version
  review before implementation. Research references are not dependency locks.

## Retrieval evaluation and method receipt

The delegated research/worker lane executed WSP_00 and checked its gate. The
local source-bound owner bridge was queried lexically for game strategy,
deterministic replay and agent observations with `modules/foundups` as the
existing module hint. It reported `bundle_ok=true`, `freshness=UNKNOWN`,
`index_gap_detected=true`, `bundle_authority=workspace_overlay` at workspace HEAD
`95516e81ee6c1cf3ccec588492929662cc671c62`. This is local context, not accepted
semantic-generation freshness.

Retrieval evaluation: broad terms surfaced economic-simulator/synthetic-persona
noise, so relevant sources were reranked to current domain contracts,
`NAVIGATION.py` and the explicit game scope. Tier-0 domain README/INTERFACE were
present; optional SPEC/PRD were absent. Bundle excerpts were capped at 12 KB;
current domain README and navigation were read directly. Duplicate evidence was
collapsed into R01-R16, mutable-source dates are explicit, and the target module
was independently observed absent before this documentation write. Root owns
FoundUp intake, registry and cross-module reconciliation.
