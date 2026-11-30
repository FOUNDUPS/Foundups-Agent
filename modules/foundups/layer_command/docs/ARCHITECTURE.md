# Layer Command architecture

2026-11-05 current layer: [regional prototype](REGIONAL_PROTOTYPE.md). region.py
extends this module with a separate versioned regional referee, own-view controller
and economy. It reuses frozen arena validation/geometry/digest helpers, existing
local_web HTTP guards, pixel sprites, LM Studio lifecycle and WRE research events.
It does not mutate legacy campaign sources or introduce an inference client or
scheduler. Earlier proposed encounter sections below are historical design context.

Current implementation update, 2026-11-02: [the RSI laboratory](RSI_LAB.md)
connects a small headless referee, parameterized policies, fixed evaluator,
guarded advisory adapter and isolated WRE research-event storage. The
[runtime contract](RSI_RUNTIME_INTEGRATION.md) separates that direct adapter
from native OpenClaw/Hermes and signed WRE admission. The wider architecture
below remains a staged product design, not a deployed agent hierarchy.

Status: **local geographic observation demo implemented; combat architecture
SPECIFIED**, 2026-11-02 JST. The current spatial direction supersedes the former
fixed-grid proposal. Geographic extent, simulation coordinates and screen
resolution are separate concepts.

## Ownership and provenance

FoundUps Earth remains the spatial platform; Layer Command is a game consumer.
The current local component uses a pinned coarse Natural Earth country asset
from the same upstream lineage. It is not an embedded Earth Cesium runtime.
[Verified capabilities and future adapter](EARTH_MAP_INTEGRATION.md) describe
the current Google-key startup dependency and planned platform interfaces.

The scenario records a selected region and source revision. Static geographic
geometry and labels are public context. Fictional factions, units, reserves,
contacts and reports are independent game state. No inherited live-data layer
or real force observation is connected.

## Implemented observation component

[MAP_DEMO.md](MAP_DEMO.md) and [INTERFACE.md](../INTERFACE.md) own actual exports.
The model chooses a seeded geographic footprint and advances scripted patrols
with continuous positions. The renderer uses an SVG world/region viewport;
resize, pan and zoom cannot mutate simulation state or report history.

The component is intentionally client-local. It can enforce a clean policy
projection in code but cannot hide referee state from browser developer tools.
No secure multiplayer, isolated remote policy or trained AI is implemented.
The complete combat referee below remains future work.

## Proposed authoritative game boundary

A versioned scenario, ruleset and seed enter a headless referee. The referee
produces team observations, admits committed orders, resolves one shared turn,
then projects scoped events. A renderer consumes a projection; it never owns
game truth, randomness, scoring or the authoritative clock.

Policies propose orders from their own visible history. Explanatory prose cannot
authorize mutation, alter rules, execute arbitrary tools or expose another
team's state. Future untrusted policies run outside the referee process through
a bounded observation/order channel and independently admitted resource limits.

Reuse existing WRE for authorized work/evaluation and the existing FoundUp
lifecycle. Do not create a second platform scheduler or economic simulator.
Game points and materials confer no UPS/F_i or payment authority.

## Spatial contract before combat implementation

The next planned slice fixes a continuous coordinate frame, geometry precision,
world extent and deterministic arithmetic. It must define:

- Accepted destinations and paths with no fixed cell coordinates or lattice
  occupancy.
- Unit footprints, movement distances, crossings, overlaps and obstacles.
- Objective membership, visibility, attack and repair predicates.
- Post-movement rechecks from one common snapshot.
- Geometric boundary, invalid-value and order-enumeration cases.

Camera pixel sizes and source longitude/latitude must not become accidental
physics units. The current overview projection does not measure physical
weapon range. Spatial movement/vision/range numbers remain unselected for
combat; the former integer tile values have no new unit conversion.

## Report footprints and received knowledge

A report contains source, audience, original observation time, receipt time,
immutable observed footprint and captured contacts. Footprints can be circles
or polygons under a declared scenario coordinate system. An administrative
region ID is a label, not evidence that every position in it was observed.

Keep distinct referee truth, source observation, queued transmission and
commander receipt. Only delivered records enter a policy's history. At decision
turn t, age is t minus observation turn, not time since arrival. Moving a hidden
unit cannot move its stale reported position or change a past report.

Newer evidence covering a contact's previous position may retire that
last-known position if the contact was absent. The footprint must actually
contain the position; province membership alone is insufficient. This is
absence evidence at a place, not proof of death or knowledge of its new place.

Ordering rules must preserve newer positive and negative observations.
Private per-identity tombstones prevent an old packet from restoring the same
identity elsewhere after newer clearing. Per-position/footprint evidence
prevents an old sighting from contradicting a more recent empty observation.
Equal-time source priority and exact ties must be deterministic. Pending queues,
private identity metadata, hidden resources and the seed remain outside policy
projections. Delayed-report records belong to their own ruleset version.

## Proposed simultaneous combat lifecycle

1. Produce both boundary observations from the same state; initial index is 0.
2. Admit batches bound to match, team, ruleset, observation version and turn.
   Validate the entire structure before reserving resources.
3. Close the turn after both valid bundles or declared all-WAIT fallbacks.
4. Resolve continuous paths using the yet-to-be-frozen geometry contract.
5. Recheck allowed attacks from a shared post-movement/pre-damage snapshot.
6. Collect attack outcomes before applying simultaneous damage.
7. Allow only surviving-unit repairs; charge material only for restored HP.
8. Score geometric objectives, then terminate or produce next observations.

Proposed first encounter has at most 50 resolutions; score turn 50 before its
cap result. Rendering speed, submission order and network timing cannot
privilege a team. Collision, boundary and mutual-effect fixtures must freeze
before an encounter kernel is accepted.

Each unit has at most one primary order; a team has three command points per
turn. Unknown fields, invalid/nonfinite geometry, foreign unit IDs, stale
versions and hidden targets fail closed without hidden-state diagnostic leaks.
An admitted action can spend its command point even if later geometry invalidates
its effect. Deadlines/work budgets are recorded; replays use admitted fallbacks,
not repeated wall-clock decisions.

## Replay and event audiences

Pin scenario/source/ruleset digests, kernel revision, coordinate/projection
parameters, seed, PRNG algorithm, policy versions, normalized committed orders,
sampled outcomes, fallbacks, per-step canonical digests and terminal result.
Canonical serialization, ordering and numeric precision are explicit contracts.
Fixed timesteps alone do not guarantee determinism.

Reject unsupported old spatial states/replays. Do not reinterpret cell-era
records as continuous states or silently apply new geometry to old orders.

Keep private referee audit, each team view, live spectator projection and
post-match omniscient replay separate. No active policy receives the complete
audit or spectator truth. Timing/cost telemetry cannot change authoritative
arithmetic. A digest is an equality check, not a signature or anti-cheat proof.

## Evaluation and evolution

Freeze scripted policies before adding model-backed commanders. Compare paired
sides/seeds, held-out scenarios, report ages, resource use, invalid/fallback
rates, match length, objective results and compute budgets. Inspect observation
ablations and closed-loop adaptation. A sampled win rate is not exact
exploitability, reasoning quality, player enjoyment or military effectiveness.

PettingZoo/OpenSpiel remain optional later adapters; MicroRTS is a deprecated
reference; ViZDoom is a separate possible embodied experiment.
[Research](RESEARCH.md) records primary-source limits. No package/model
installation or model API is necessary for the current component.

Sequence: geographic demo, spatial contract, seeded encounter, scoped delay
addition, campaign commitments, individual roles/modes, timed RTS, separate FPS.
[Roadmap](../ROADMAP.md) owns gate state. A working map does not pass a complete
combat or campaign acceptance gate.
