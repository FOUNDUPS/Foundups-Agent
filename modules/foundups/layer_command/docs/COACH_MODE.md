# Regional coach mode

2026-11-10 JST. The loopback coach preview runs at
[Layer Command](http://localhost:8769/frontend/region/). Open **Coach match**,
choose a faction and set the three bars. **Run coached match** submits one
starting plan and opens that faction's replay. Use **Play** or **Replay phase**
to watch. Referee shows both factions after the match has been computed.

| Bar | What it changes | Choices |
| --- | --- | --- |
| Production | Earliest workshop upgrade phase in the plan | Units first, Balanced, Capacity first |
| Aggression | Queue preference for occupation squads and support | Crew first, Mixed roster, Squads first |
| Risk | Credit reserve for new purchases | Keep 24, 14, or 4 credits |

Queue slots, tier, supply and funds still determine when an upgrade or build
can start. The selected controller uses its own observation and the existing
regional plan grammar. Its opponent keeps the reference plan in this preview.
The Risk bar limits new purchases. Other game expenses follow their own rules.
The match receipt records the submitted settings and compiled plan provenance.
The match finishes before playback and settings apply to the next match.

The workshop cards show actual occupied slots and job progress. The **Drone
catalogue** reads public build credits, phases and tiers from the recording.
Current air roles are Scout, Screen and Protected-link scout. An operator crew
supplies two game slots. Screen is the existing abstract counter. Air
observation contributes to local pressure and squads establish control.

## Grounded game systems

The [UN Human Rights Monitoring Mission report](https://ukraine.ohchr.org/en/Deadly-drones-Civilians-at-risk-from-short-range-drones-in-frontline-areas-of-Ukraine-24-February-2022-30-April-2025)
documents the civilian consequences of short-range drones and describes FPV as
a camera viewpoint. Its findings provide historical context. The
[StarCraft II resource guide](https://news.blizzard.com/en-us/article/4488900/game-guide-resources)
provides a game precedent for costs and tier gates that force choices between
quantity, capacity and specialist roles. Layer Command uses fictional
scenarios and game units for those tradeoffs.

The next board revision needs its own version and replay checks. Use a larger
authored region with public terrain categories and deterministic game travel
costs. Give roads, fields and barriers distinct rules. Test placeable workshops
and barriers against the existing construction ledger. Persist changes to
terrain and structure state across phases. Disclose hidden placements only
through the team's admitted observations. Represent day and night with a
recorded game clock and an explicit visibility rule. Compare team and referee
replays at the same phase before adding another rule.

Add catalogue roles one at a time. Relay, logistics and persistent survey are
separate gameplay jobs. A low-cost observer, a resource-intensive support
piece and a scarce screen should create choices with visible budget and
queue consequences. Start proposed balance mods with one bounded fictional
credit cost, build time or roster preference. Replay paired matches from a
fixed referee, then check conservation, queue timing and hidden-state
boundaries before considering a proposal. This coach mode varies starting
policies. The catalogue remains a read-only view of the recording.

For the agent league, attach a coach profile and an agent identity to a match
brief. Start with a local challenge and a shareable replay summary. During a
future interactive match, 012 and the agent see only their faction's state.
Expose the referee recording when play ends. A local worker can propose one
typed plan change, a second role can critique it, and the replay verifier
decides whether the recorded result is valid.

## Verification

The local browser submitted Orange with Capacity first, Squads first and a
24-credit reserve. The coached recording showed a squad building at phase 2,
with two phases left and Blue production hidden. Loopback tests exercise
opt-in admission, same-origin checks, invalid settings, plan compilation and
team scope. The OpenClaw fixture tests use a local synthetic provider and the
local-worker tests use fixture responses. The live LM Studio route reported
server unreachable. The Docker engine was unavailable for the pinned
OpenClaw CLI fixture. Live worker execution and policy improvement remain open.

The preview uses the existing web owner with a separate regional output root.
The original regional preview remains available on port 8768.
