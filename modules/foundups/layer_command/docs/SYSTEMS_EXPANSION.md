# Layer Command campaign and information systems

Current scope update2026-11-06: [regional v2 audit](DRONE_SYSTEM_AUDIT.md)
implements nine districts, fixed-workshop queues/tiers, crew-dependent drones,
finite counter attrition and own-view detection. The broader campaign, drone
role families, upper air and report transport below remain specified. The
legacy arena results and old date-stamped statements are historical.


2026-11-03 additions remain SPECIFIED_NOT_IMPLEMENTED: workbench-to-factory
tiers, finite production queues, upgrade/investment tradeoffs and a saved
geographic border scenario. The Risk-like ownership graph and Total War-style
local battle stay separate. [Learning and production research](LEARNING_AND_PRODUCTION_RESEARCH.md)
sets measurable conservation and replay requirements. The existing local policy
campaign is executed separately and does not qualify this broader campaign.

Status: **SPECIFIED**, 2026-11-02 JST. This expands the product direction from
012's follow-up. The small [map demo](MAP_DEMO.md) demonstrates selected
information concepts. It does not implement the [revised combat PoC](intake/POC_SCOPE.md),
a campaign, artillery, minefields, satellite operations, or a trained commander.

## Product direction

Use a Total War-style separation between a campaign view and a local battle view.
Players set objectives for AI commanders and inspect their choices. A campaign
eventually tracks finite units, replenishment and commitments across encounters;
local battles resolve detailed game interactions under incomplete information.
The first combat implementation still uses simultaneous turns and continuous
positions within a selected geographic footprint. No movement lattice remains
a default. A later RTS
clock and an embodied FPS mode require separate gates.

Grounding comes from consequential information limits, changing availability,
delays, finite resources and competing priorities. [Current conflict research](CURRENT_CONFLICT_CONTEXT.md)
does not establish a universal law that all hostile observers must be removed
before movement. Ground movement remains legal under contested observation.
Possessing territory never means knowing everything within it, and an empty
display never establishes that a location is safe.

## Game references and limits

| Primary reference checked 2026-11-02 | Useful precedent | What it does not establish |
|---|---|---|
| [SEGA Total War series](https://totalwar.sega.com/en/) | Turn-based empire building combined with real-time battles | A reusable engine, a particular AI quality level, or a modern conflict simulation |
| [Official Rome II campaign manual](https://r2encv2.totalwar.com/en/manual/single-player/0012_enc_page_campaign_play/index.html) | AI-controlled factions take their campaign turns | Evidence of a specific planner, model architecture or measured commander quality |
| [SEGA director announcement, 2026-02-09](https://totalwar.sega.com/en/details/40kannouncement.html) | Total War: WARHAMMER 40,000 is in development in a futuristic setting | A released contemporary warfare title; the announcement supplies no release date |
| [Eugen's WARNO description](https://store.steampowered.com/app/1611600/WARNO/) | A 1989-set strategy game combines RTS play with turn-based Army General campaigns | A current-Ukraine model or evidence that its unit statistics transfer to this game |

These references inform presentation, scale and game structure. The project
uses original assets and synthetic scenarios. No commercial engine or content
license is inferred from a reference link.

## Separate state layers

| Layer | Proposed game state | Player-facing meaning |
|---|---|---|
| Territory | Owner or neutral, objective progress | What the scenario says a faction holds |
| Referee truth | Actual pieces, conditions and pending events | Never a commander's automatic knowledge |
| Local sensing | Footprints observed by an available friendly piece | A dated observation, with a defined audience |
| Commander's reports | Delivered sightings and prior history | What that commander may currently reason from |
| Air bands | LOW, HEAVY, UPPER with explicit interaction masks | Abstract role/occupancy categories without physical altitudes |
| Orbital overview | Scheduled coarse snapshot and delivery delay | A synthetic information event; no real orbit, feed or targeting data |
| Communications | Delivery availability, queued reports, missing acknowledgments | A report can exist without having arrived |
| Readiness and reserves | Available, committed, unavailable, returning and lost pieces | Finite game capacity rather than unlimited spawning |
| Scenario hazards | Authored uncertain zones and later game-only hazard rules | An additional exploration constraint, not a real mine-laying model |

Show territory and information as separately switchable overlays. Distinguish
own unit status, currently delivered sightings, historical contacts and unknown
space. An air-control indicator is a scoped observation summary with a timestamp;
it is not an omniscient certainty meter or movement permission.

## Report contract

A future report has `report_id`, `source_id`, `audience`, `observed_turn`,
`received_turn`, continuous location and observed footprint, reported category and a qualitative
quality label. Confidence labels are interface categories until calibrated on
synthetic tests; do not display invented real-world accuracy percentages.

1. The referee records an observation at its source time.
2. A delivery event is scheduled under explicit game rules.
3. Only a delivered report enters the commander's history. Pending reports,
   hidden entities and the referee's seed do not enter policy inputs.
4. At decision turn `t`, observation age is `t - observed_turn`; transit delay
   is `received_turn - observed_turn`. A report arriving now can already be old.
5. Delivery does not make the report's position current. Keep observed and
   received timestamps separate in the interface.
6. A late older report cannot overwrite a newer sighting. Retain provenance and
   order records deterministically using observation time and a stable tie rule.
7. Hidden movement or hidden destruction cannot silently refresh, move or remove
   a stale report. Confirmed losses require an allowed observation/event.

The revised PoC can initially use boundary-only contacts after its continuous
spatial contract is frozen. The delay contract is separate; it must not silently change
old replays. The observation demo uses a small synthetic delivery rule to make
the distinction visible before adding it to a complete game.

## Finite forces and commitments

Campaign reserves eventually use a conserved ledger:

```text
initial pieces + explicitly admitted reinforcements
  = available + queued + deployed + returning + refitting + lost
```

These states are mutually exclusive. Moving between them records an event,
prevents double commitment and consumes only declared game resources. Pending
replacement is visible to its owning team; opponents receive no hidden inventory
through the map, UI counts or policy diagnostics. Reaching zero reserve disables
replacement rather than creating a negative balance or free piece.

Opportunity cost is a design goal: using a scarce piece now reduces later choices.
Repair and recovery compete for game time and resources. Production, reinforcement
arrival, campaign persistence, squad aggregation and loss accounting must each
receive their own acceptance cases before joining the combat loop. The first
geographic combat PoC continues to use fixed rosters with no reinforcements.

## Unit families and scale

The expanded roster may include small ground squads, tractors/support, scouts,
upper interceptors, heavy effect pieces, abstract indirect-support pieces and
air-denial pieces. Future ranged pieces need explicit continuous game-unit reach, fictional
effect values, availability and public feedback. Do not import real weapon
ranges, accuracy curves, drone effectiveness or deployment layouts into this
entertainment design.

Squads can be displayed as formations while the referee owns their permitted
state. Specify whether a squad is one aggregate piece or several pieces before
testing; a camera zoom is not a change in simulation scale. Hazard zones and
abstract indirect effects are later content experiments with synthetic values.
No real assault sequence, mine pattern or target-selection policy is specified.

For the question “does the recon arrive?”, the eventual game should allow an
attempt to produce a timely report, an old report, no report or an explicitly
observed loss. These outcomes come from disclosed fictional rules. Silence alone
must not reveal the hidden cause. The current demo illustrates outages and aging
information without implementing combat interception.

## AI responsibilities

| Role | Permitted responsibility | Boundary |
|---|---|---|
| Player commander | Give bounded intent and select a game policy | Text cannot rewrite rules or grant knowledge |
| Campaign policy | Make synthetic commitments from its own history and resources | No referee truth, current enemy reserves or future reports |
| Observation policy | Patrol and select information-refresh goals | Own projected observation only |
| Local battle policy | Submit the validated orders of its current ruleset | No automatic extra actions when clocks speed up |
| Referee | Resolve state and project audience-specific events | Never an opposing agent or a prompt-controlled authority |
| Evaluator | Compare frozen synthetic policies and retained replays | Post-match truth never feeds a live commander |

The browser demo uses deterministic scripted policies. A model-backed commander,
training run, game-theory solver and secure remote policy runner are future work;
no such execution is implied by animated pieces.

## Game theory research and evaluation

[Hansen, Bernstein and Zilberstein, AAAI 2004](https://cdn.aaai.org/AAAI/2004/AAAI04-112.pdf)
formalize partially observable stochastic games, where agents act under private
information. This supports treating each commander's observation history as an
input boundary. It does not make solving a large RTS tractable or validate a
battlefield model.

[Athey and Levin, author manuscript dated December 2001](https://web.stanford.edu/~jdlevin/Papers/VOI.pdf)
study the value of imperfect information in decision problems. For this game,
compare a policy with fresh reports against the same policy with delayed reports
under frozen synthetic scenarios. Additional information may have different
value for different game objectives; no universal recon-value constant follows.

[α-Rank, 2019](https://arxiv.org/abs/1903.01373) is a multi-agent evaluation method
that accommodates strategy cycles. A matchup matrix should expose observation,
preservation and objective-oriented policies with different strengths. An overall
win rate alone can hide those relationships. No α-Rank experiment has run here.

Before combining systems, measure each addition against the fixed baseline:
paired seeds/sides, report ages, unavailable-sensor turns, reserve conservation,
objective results, draw rate and policy compute budget. Keep rewards about the
synthetic game's objectives. These experiments do not optimize real operations
or establish military predictions. The demo has no battle outcome or policy
quality score to mistake for such a result.

## Layered delivery order

1. A local synthetic information-map demo: map, simple patrol policies, finite
   replacements, delayed reports, clear controls and offline shell.
2. Freeze the continuous spatial contract, then the headless four-role encounter
   with admission, visibility, simultaneous resolution, scoring and replay gates.
3. A single added information-delay rule, followed by its noninterference and
   replay tests before another system is added.
4. Campaign commitments and reserves, then squad display and one additional unit
   family per tested experiment.
5. Timed turns and RTS scheduling, with fair budgets, then separately gated FPS
   feasibility.

The broader vision is recorded now; the implementation remains one small layer
at a time. [Roadmap](../ROADMAP.md) owns slice state and prioritization.
