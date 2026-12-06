# Layer Command

Current2026-11-06 correction: [drone system audit](docs/DRONE_SYSTEM_AUDIT.md).
The [startup guard](docs/STARTUP_READINESS.md) now waits for an admitted recording
before enabling controls, preserving the first available perspective choice.
The optional last-seen lab now [separates marker captions](docs/HISTORY_LABELS.md)
from known district/unit geometry; default gameplay and the offline gate remain unchanged.
An [opt-in last-seen display lab](docs/LAST_SEEN_DISPLAY.md) now stages dated
markers and expiry using saved own-view data. Normal gameplay remains unchanged;
disconnected-browser qualification is still required before default promotion.
The [dated-contact query](docs/DATED_CONTACTS.md) now qualifies a read-only
last-seen/expiry component; its pixel lab is staged separately and controller
integration is not implemented. Current gameplay uses instantaneous contacts.
Regional v2 has nine contested districts, faction-owned crew-dependent drones,
finite losses/replacements, local sensor footprints and separate Blue/Orange
fog-of-war views. Earlier receipts are historical. Current code is a local
research branch; browser/PR/main-CI/RSI evidence must be assessed separately.


**Provisional name.** An AI-versus-AI strategy game in which players give their agents objectives and watch them compete over layered airspace, ground objectives, and limited command and repair resources.

Status: **regional control/production prototype implemented; full game incomplete**,2026-11-05 JST.
The primary pixel app shows squads contesting nine districts, drone observation,
rear support and timed workshop production. [Regional contract](docs/REGIONAL_PROTOTYPE.md).
The separate geographic demo shows fictional patrols and delayed reports. The legacy referee runs toy
matches, native Hermes/OpenRouter experiments and autonomous local proposal/play/critique.
Forty-eight local batches completed 9,568 independently checked games and retained one
policy on the old single-objective benchmark, with zero provider charges. These
results do not evaluate regional play. Strategic-world campaigns, trained weights,
hosted play and validated balance remain future work.
The [private phase consumer](docs/REGIONAL_PHASE_USE.md) is fixture-qualified;
canonical candidate packets remain unused and no regional policy is retained.
An [isolated construction ledger](docs/CONSTRUCTION_LEDGER.md) now qualifies timed
auxiliary sites. The [shared production account](docs/SHARED_ECONOMY.md) is now
qualified headlessly. [Public production exports](docs/PRODUCTION_EXPORT.md) are
now qualified. The separate [Production lab client](docs/PRODUCTION_CLIENT.md)
is component-tested; browser review and pixel-app integration remain open.
Supervised native research is distinct from protected production WRE admission.

## Route Namespace

Declared future shell family: /f/layer_command, landing /f/layer_command and
app /f/layer_command/app. These are namespace reservations in the contract,
not deployed public routes. Current execution is loopback-only on port8768.

## App Mount

The future tenant mount is /f/layer_command/app. The current PC entry is
http://127.0.0.1:8768/frontend/region/. No pfMALL hosting adapter is installed.

## AI Capability Hooks

| Concept | Existing equivalent / remaining scope |
|---|---|
| get_status | GET /api/status reports legacy research counters, not model-server health |
| get_context | region.observe(state, team) supplies own-view game context internally |
| navigate | Local browser links to regional/legacy/atlas views; shell hook planned |
| launch_capability | Same-origin /api/region/next creates a bounded public game; no arbitrary tools |
| Shell handoff / return | Planned, not implemented; no external navigation authority |

## DAEmon Outputs

The existing hourly coordinator and model owners provide receipts rather than a
new permanent daemon. Health/error evidence comes from CLI/HTTP outcomes and
saved receipts; /api/status is not a model liveness check. Last action, queue,
usage, sources and next action are recorded in the regional receipt and ModLog.
Live workshop queues belong to the game. Source drift or invalid history fails
closed; a regional benchmark/retention owner is the next selected task.

## Data / Telemetry Namespace

foundup_id is layer_command; the declared future tenant namespace is
idb_layer_command. Current local traces stay in explicit outside-repository
Layer Command scratch roots, with isolated WRE research observations. Browser
cache/storage uses separate layer-command-region, layer-command-pixel and atlas
namespaces. No shared model prompts, research source paths or credentials are
served through the public showcase API. Hosted tenant isolation remains future.

## WSP References

Follow WSP 91 for observability and WSP 104 for route/data isolation, together
with the [FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md](../docs/FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md).
WSP 10/11/22/48/50/77/95/97 govern checkpoints, interfaces, evidence and local AI work.

## Product narrative

Read in architect order: [Outcome](docs/intake/OUTCOME.md) → [Solution](docs/intake/SOLUTION.md) → [Pain](docs/intake/PAIN.md). Solution contains the PoC → Prototype → MVP progression. Player demand, fun, willingness to pay, and agent effectiveness remain hypotheses.

The proposed game connects three systems: air control and observation; ground presence and support; command capacity and resource recovery. Air advantage changes choices, while ground movement stays legal without air superiority. All units, distances, probabilities, and costs are fictional game abstractions.

## Documentation

| Document | Purpose |
|---|---|
| [Regional prototype](docs/REGIONAL_PROTOTYPE.md) | Current districts, squad occupation, timed production and next evaluation gate |
| [Regional evaluation](docs/REGIONAL_EVALUATION.md) | Fixed public controls, paired sides, measured metrics and explicit no-retention boundary |
| [Private regional reservations](docs/REGIONAL_PRIVATE_SPLITS.md) | Source-bound fresh IDs, retirement-before-delivery and no execution/retention authority |
| [Local game PWA](docs/LOCAL_WEB_APP.md) | Blue/orange pixel spectator game, continuous matches, saved offline playback and local launch |
| [Research](docs/RESEARCH.md) | Primary sources, findings, alternatives, licenses, and limitations |
| [RSI laboratory](docs/RSI_LAB.md) | Run the headless engine, paired policy experiments, audit and isolated WRE memory |
| [Persistent campaign](docs/CAMPAIGN_RUNNER.md) | Native proposal/critique batches, fresh comparisons, retained policies and resume |
| [Offline policy diagnostics](docs/POLICY_DIAGNOSTICS.md) | Independently checked accepted trajectories across 22 public development policies |
| [Offline commander experiment](docs/COMMANDER_POLICY_LAB.md) | Bounded role ordering/scout grammar and scripted development comparisons |
| [Local replay room](docs/REPLAY_VIEWER.md) | Read-only 2D playback of a verified, single-perspective research match |
| [Commander replay adapter](docs/ARENA_REPLAY_ADAPTER.md) | Explicit ARENA5 projection and three selectable faction A recordings |
| [Staged model comparison](docs/MODEL_TASK_COMPARISON.md) | Public-only commander task and unfunded, source-bound future comparison |
| [Offline profile probes](docs/OFFLINE_PROFILE_QUALIFICATION.md) | Network-disabled public-Hermes mock transport and bounded negative evidence |
| [Native commander session](docs/NATIVE_COMMANDER_SESSION.md) | Existing runtime to commander policies, fixed-control games and durable failure accounting |
| [Recursive micro-skill loop](docs/RECURSIVE_MICROCYCLE.md) | AI strategy, one-field commander changes, independent game checks and measured WRE feedback |
| [Local PC workers](docs/LOCAL_WORKERS.md) | Current resident Qwen strategy/commander, schema-constrained output and zero cloud calls |
| [Internal worker probe](docs/INTERNAL_WORKER_PROBE.md) | Local role-priority generation, 96 verified games, optional Hermes review and checked numeric claims |
| [Priority admission](docs/PRIORITY_ADMISSION.md) | Local AI implementation/repair, pure adjacent-swap contract and exhaustive independent oracle |
| [Priority plan staging](docs/PRIORITY_PLAN.md) | Immutable derivation, preserved source/history joins and current unaccepted consumer boundary |
| [Autonomous local policy loop](docs/AUTONOMOUS_LOCAL_RUN.md) | Managed model loading, forty-eight executed batches, verified retention and local continuation |
| [Learning and production research](docs/LEARNING_AND_PRODUCTION_RESEARCH.md) | Fusion/AutoResearch roles, factory queues and levels, repeatable borders and scientific evaluation |
| [Native qualification](docs/NATIVE_QUALIFICATION.md) | Existing Hermes runtime, bounded OpenRouter route, actual generations and accounting |
| [Runtime integration](docs/RSI_RUNTIME_INTEGRATION.md) | OpenRouter/OpenClaw/Hermes owners, launch evidence and remaining admission |
| [Current conflict context](docs/CURRENT_CONFLICT_CONTEXT.md) | Six dated public sources; contested observation and resources, with evidence limits |
| [Systems expansion](docs/SYSTEMS_EXPANSION.md) | Total War-style campaign/battle direction, reserves, squads, report flow and game theory |
| [Local map demo](docs/MAP_DEMO.md) | Run the geographic view, seeded regional selection, controls and offline shell |
| [Earth map boundary](docs/EARTH_MAP_INTEGRATION.md) | Verified FoundUps Earth capabilities, pinned geographic data and future renderer adapter |
| [Game design](docs/GAME_DESIGN.md) | Turn resolution, layered unit roles, objectives, and mode backlog |
| [Balance](docs/BALANCE.md) | Untested unit values, probability rules, worked examples, and evaluation |
| [Architecture](docs/ARCHITECTURE.md) | Referee, agent observations, commands, replays, and staged adapters |
| [Interface](INTERFACE.md) | Proposed contracts and existing-owner boundaries |
| [Roadmap](ROADMAP.md) | Small gated slices and WSP 15 prioritization |
| [Validation and provenance](docs/VALIDATION.md) | Retrieval quality, repository evidence, validation, and publication state |
| [Intake source](docs/intake/INTAKE_SOURCE.md) | 012's concept, assumptions, and duplicate discovery |
| [PoC scope](docs/intake/POC_SCOPE.md) | Revised first encounter and spatial-contract acceptance |
| [Prototype gate](docs/intake/PROTOTYPE_GATE.md) | Evidence needed before expanding scope |
| [Skills map](docs/intake/SKILLS_MAP.md) | Existing procedures and future capabilities |
| [Manifest draft](docs/intake/FOUNDUP_MANIFEST_DRAFT.md) | Registry classification and readiness boundaries |
| [Manifest](foundup_manifest.json) | Declarative metadata; no executable build contract |
| [ModLog](ModLog.md) | Change history |

## Open the local game

Run scripts/start_local_game.cmd inside this module, or use the vetted PC runtime
from the repository root:

    O:/Foundups-Agent/.venv/Scripts/python.exe -B -m modules.foundups.layer_command.src.local_web --port 8768

Open http://127.0.0.1:8768/ for the regional pixel prototype. Two teams execute
local Qwen candidate plans, build units over time and establish district control.
Pause/playback controls and workshop queues are visible. After first load, the
last match remains playable offline. [App guide](docs/LOCAL_WEB_APP.md) explains
the PC service and limits. The old arena and Earth atlas remain linked under Rules.

## Local automatic map

The buildless **Signal Atlas** demo uses a pinned coarse geographic world map.
A seed selects a nation and surrounding footprint; fictional scout pieces move
freely. Switch faction views to inspect observation footprints, old contacts,
delayed orbital-style snapshots and finite replacements. Country outlines are
public background, separate from fictional scenario ownership. No combat or live
force feed is present.

From this checkout's root, serve the module (including its imported model):

```powershell
python -B -m http.server 8768 --bind 127.0.0.1 --directory modules/foundups/layer_command
```

Open `http://127.0.0.1:8768/frontend/`. [Demo guide](docs/MAP_DEMO.md) covers
controls, offline caching and verification. It is a separate information
experiment; the original combat proof below is still pending.

## First recursive game experiment

The [local replay room](frontend/replay/index.html) now makes an exported arena
match visible. Serve the module as above and open `/frontend/replay/` to play,
pause, step or scrub a public-development recording. The sample picker offers
the original reference, role priorities and observe-scout recordings, all from
Faction A's exported observations. This is a separate read-only research view;
the geographic map and complete-game prototype retain their own scope.

The implemented headless arena has armor, rover, scout and support pieces,
budget-limited drafts, continuous positions, simultaneous orders, partial
observations, finite repair material and a geometric objective. Armor costs
more than the other pieces. Its values are fictional and its rules are separate
from the broader air/ground/campaign design.

Run a bounded control from the repository root with a new output directory:

```powershell
python -B -m modules.foundups.layer_command.src.experiment --provider scripted --output C:/Temp/layer-command-run-001
```

The [laboratory guide](docs/RSI_LAB.md) explains paired sides, withheld tests,
replay and WRE research-event storage. The [persistent campaign](docs/CAMPAIGN_RUNNER.md)
now generates policy data through the existing native Hermes candidate and
OpenRouter/Venice, evaluates it and requests critiques. It records cumulative
budgets and can continue from a saved incumbent in a new process. Completed
native trials are recorded in [validation](docs/VALIDATION.md).

The earlier advisory adapter still preserves its signed topology gate and remains
unconfigured. Native research uses a separately qualified isolated runtime;
it does not forge capabilities, activate a production model, train weights or
demonstrate general autonomous software improvement. The existing system RSI
priorities and signed work-order owners retain their responsibilities.

## Repository fit

This is a new incubating FoundUp under [the FoundUps domain](../README.md), governed by [WSP 109](../../../WSP_framework/src/WSP_109_FoundUp_Onboarding_Intake_Protocol.md) and [the onboarding procedure](../docs/FOUNDUP_ONBOARDING_PROTOCOL_PHASE1.md). The [canonical registry](../foundup_registry.json) records a hidden `skeleton_candidate`; the classification preserves possible future FoundUp economics without selecting or issuing a token.

The existing [games module](../../gamification/games/README.md) owns chat
chess/checkers. [FoundUps Earth](https://github.com/FOUNDUPS/Foundups-Earth/blob/main/README.md)
is the geographic platform for the proposed consumer adapter. The current demo
shares its Natural Earth source lineage; the direct Cesium adapter is future
work, not a running dependency. The [exfoliation rule](../docs/FOUNDUP_EXFOLIATION_PROTOCOL.md)
remains internal PoC first, separate product repository at Proto after its gates.

Game score, material, and progression have no UPS/F_i denomination or redemption. Candidate contributor recognition and future revenue decisions remain subject to verified work, FoundUp governance, and WSP 26; gameplay wins do not establish economic benefit or token rights.
