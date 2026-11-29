# Regional control and production prototype

## Current version2,2026-11-06

[Drone system audit](DRONE_SYSTEM_AUDIT.md) is the current rules/limits record.
There are now nine contested polygons plus two homes. The six initial roles
now include a seventh actor, a ground drone_team crew (10 credits/four phases).
Every drone requires a living same-faction crew slot; no crew means standby
without movement, sensing, coverage or counter effects. Active screens cause
bounded detected abstract drone attrition; protected-link scouts are vulnerable.
Only squads occupy. Range-limited current detection replaces whole-district
reveal; Blue/Orange projections exclude hidden truth and enemy crew metadata.
Referee is a separate explicit view.

The remaining sections document the historical v1 prototype and its receipts.
Their three-district counts, six-actor endowment, sensor scope, Qwen qualification
and results do not describe v2. Production credit/time rules remain as stated;
operator control slots are synthetic and have no real workload calibration.


012's2026-11-05 correction supersedes the single-circle arena as the product
target. Territory, squads, observation, supporting roles, production and time
form the game loop. The old arena remains a frozen research fixture. Its scores
and retained policy do not evaluate this different ruleset.

Status: regional kernel and pixel PWA IMPLEMENTED; [execution receipt](REGIONAL_RECEIPT_20261105.json)
records tests and limits. This is a fictional systems prototype, not a physically
calibrated model of a current conflict.

## Implemented layer

Open http://127.0.0.1:8768/ or /frontend/region/. Two teams play automatically
over two home districts and three irregular contested districts. Positions are
continuous: polygon districts express territory rather than movement cells.
The authored synthetic map is not yet an Earth terrain simulation.

Only squads establish district ownership, after three consecutive uncontested
phases. Contest or absence resets an unfinished claim. Ownership persists until
replaced; uncontested ownership generates influence and credits. Higher influence
at the end of72 shared phases leads; equality draws. There is no central circle
or universal hostile-drones-cleared gate before ground movement.

| Role | Current responsibility |
|---|---|
| Squad | Occupation, finite cohesion, return home for credit-funded recovery |
| Scout drone | Observation and bounded abstract district pressure |
| Screen drone | Opposes ordinary scout game coverage in the same district |
| Protected-link scout | Costlier tier2 coverage trait; one living or queued per side |
| Armor | Abstract support; current controller alternates its rear position |
| Support battery | Abstract support from a rear assignment |

Armor and batteries cannot occupy or contest territory. Drone observation and
rear support contribute to an abstract pressure contest between squads, with
cohesion changes every third phase. There is no weapon-targeting API, projectile
model, real range or calibrated attrition. The requested fiber-linked concept
uses a fictional protected-link trait rather than a construction recipe, real
communications model or universal immunity. Home recovery costs one credit per
restored squad cohesion.

## Production and time

Each side starts with60 build credits, a level1 workshop and finite deployed
reserves: three squads, one scout, one armor and one battery. Initial reserves
are scenario endowments, not free manufactured outputs. Base income is2 per
phase plus1 per uncontested owned district. Match credits have no money/UPS/F_i value.

| Build | Credits | Phases | Minimum level |
|---|---:|---:|---:|
| Squad | 10 | 4 | 1 |
| Scout | 6 | 3 | 1 |
| Screen | 8 | 4 | 1 |
| Armor | 24 | 9 | 2 |
| Support battery | 18 | 7 | 2 |
| Protected-link scout | 22 | 8 | 2 |

Level1→2 costs24/takes6 phases; level2→3 costs48/takes12. Level sets parallel
capacity. A pending upgrade grants neither its tier nor extra slots early.
Each side may start or cancel one job per phase. Inputs reserve once, completion
occurs once at the saved ready phase, and a new unit appears at home. Cancellation
refunds exactly the reservation. Living units plus queued builds are capped at18;
the rare-unit cap counts both living units and pending jobs.

Every phase checks initial+earned = available+reserved+spent, and reserved equals
unfinished job costs. Camera and playback speed cannot change these mechanics.
Phases and costs are synthetic hypotheses, without a real-world time conversion.
Current buildings are two fixed workshops. Placing/destroying workshops, component
inventories, transport and construction-site queues remain subsequent layers.
The [isolated construction ledger](CONSTRUCTION_LEDGER.md) now qualifies timed
auxiliary sites separately; it does not inject credits or slots into this game.

## Local AI and provenance

Existing LMStudioBackend/managed lifecycle owners generated two data-only Qwen
plans and a separate critique:2 local calls,878 reported tokens, zero cloud calls
or provider charges. Controllers execute valid build/sector plans from their own
observations. They receive neither seed, enemy economy/queue nor spectator truth.
The human spectator explicitly sees both sides. These are public-development candidates,
with no retained regional improvement or neural weight-training claim.

The critique invented armor-before-screen prerequisites and misread reserves.
Its narrative was rejected and retained as negative evidence. Executable grammar,
admission, economy and replay checks remain authoritative. A qualified outside-
repository policy packet binds candidate bytes to the region.py source hash;
stale qualification fails. Missing plans use a clearly labeled scripted reference.
Playback never invokes a model or silently falls back to a paid provider.

Public regional sessions are capped at16 matches, with source snapshots, complete
inputs/hashes, public views and existing WRE research observations outside Git.
The PWA caches its own shell and saves one replay. API/POST traffic is not cached.
Legacy source-bound history, incumbent, retired inputs and all paid debits remain
intact. Its continuation stays at epoch013; more old-arena epochs are no longer
the automation's primary task.

## Research and next gate

RTS production structures and rally behavior have an established precedent in
Blizzard's [building guide](https://news.blizzard.com/en-us/article/4488317/game-guide-buildings).
Factorio separates crafting duration, machine speed and simulation ticks in its
[time documentation](https://wiki.factorio.com/Time). These support the architecture,
not this prototype's particular values. AlphaStar's [league research](https://deepmind.google/blog/alphastar-grandmaster-level-in-starcraft-ii-using-multi-agent-reinforcement-learning/)
used substantial imitation/RL training infrastructure; our data-only executor is
not that system. Sources checked2026-11-05; no assets or recipes copied.

The first [fixed public-development evaluator](REGIONAL_EVALUATION.md) is now
implemented; it grants no retention or held-out-test authority. The separate
[private reservation ledger](REGIONAL_PRIVATE_SPLITS.md) now stages fresh IDs.
The [phase consumer](REGIONAL_PHASE_USE.md) is now fixture-qualified. Canonical
private execution remains separately scoped, with paired sides, explicit scenario
variation, controls and independent conservation/replay before policy retention.
Separate public development from fresh validation/test inputs. Measure control
time, side bias, queue utilization, idle/reserved credits, replacement delay and
cohort survival alongside influence. Never pool scores with the old arena or
select on the displayed candidate matchup. The [shared production account](SHARED_ECONOMY.md)
now qualifies joint reservations and ready handoffs headlessly. Their [public
projection](PRODUCTION_EXPORT.md) is qualified; next add an explicit client
import/renderer before queue consumption/app integration, followed
separately by richer reports, authored terrain and the pinned Earth
adapter. Physical realism, balance and player enjoyment remain unvalidated.
