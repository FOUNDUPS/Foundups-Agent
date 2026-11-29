# Layer Command spatial and game interfaces

`frontend/fleet/sim.mjs` exposes the Fleet Lab vehicle fitting, turn
transition, scripted plan, metrics and replay verifier. The browser and
`src/fleet_experiment.py` share that engine. The experiment records a
verified comparison in a new outside-repository WRE observation directory.
`resetDuel` and `stepDuel` provide local alternating turns, workshop credits
and score. Successful shared jobs credit the acting team once. `duelView`
projects detached vehicles and last-action text for the active team.
`quoteBuild` validates equipment and computes the build price. The camera
defaults to installed. The integer `bays` defaults to the legacy `bay`
flag's count. The optional `endurance` flag fits an endurance pack. The
`/frontend/fleet/#design` view uses that same quote for the active team's draft.
[Fleet Lab](docs/FLEET_LAB.md).

`terrain_economy` wraps the existing regional referee with finite stock on
authored terrain. `reset(seed)` returns a headless state. Submit existing
regional bundles to `step(state, bundles)`, using observations from
`state["match"]`. `terrain_view(state, perspective)` supplies scoped land
cover and stock. [Terrain contract](docs/TERRAIN_ECONOMY.md).

An explicit local coach server advertises `regional_coach` through
`/api/status`. Its existing regional new-match route accepts one team and
three integer settings in 0..2. The validated plan applies to that team for
one recording with `HUMAN_COACHED_PLAN` provenance. Standard sessions accept
the empty request. [Coach mode](docs/COACH_MODE.md).

The existing regional app now gates controls on admitted/painted recording
readiness, independently of online status. Initial HTML is disabled; delayed
or failed loads cannot issue early view/new-match/play commands. Offline saved
views admit playback with New match unavailable. No new API or storage key.
[Readiness contract](docs/STARTUP_READINESS.md).

historyLabelLayout(admitted_own_view, phase, ttl) supplies deterministic saved
anchors and caption boxes to the opt-in renderer, with margin/crowded flags.
It avoids known current geometry without future reads or state changes.
[Placement contract](docs/HISTORY_LABELS.md). No default/controller integration.

The regional renderer adds renderContactHistory(ctx, admitted_own_view, phase,
ttl) and optional render(..., {lastSeenTtl}) display-only output. The explicit
?contacts=last-seen lab enables an unchecked own-view option with isolated saved
storage and phase seek. Referee history is disabled/cleared. Default flow and
controllers retain current contacts. [Display contract](docs/LAST_SEEN_DISPLAY.md).

frontend/region/view.mjs additionally exports contactHistory(admitted_view,
phase, ttl): an explicit A/B-only, detached current/last-seen display query with
integer phase/TTL, prefix-only reads and exact expiry. Input must first pass
parse(packet). No referee scope, message delay, sensing or order authority;
not wired into current UI/controllers. [Dated-contact contract](docs/DATED_CONTACTS.md).

frontend/production/view.mjs adds parseProduction(data), readProductionFile(file)
and renderProduction(canvas_context, view, phase). The separate client imports
public views, preserves scope/account/clock/handoff boundaries and isolates local
storage. Component-tested; browser gate remains open. [Client contract](docs/PRODUCTION_CLIENT.md).

production_export adds project(record, perspective=...) and export(input_path,
new_output_path, perspective=...), with explicit A/B/spectator choice and public
namespace admission before owner verification. Portable replay.json contains
allowlisted production frames and software provenance; raw input/receipt/source
bindings remain host-only. New schema,0..72 phases,8MiB input/2MiB view, preserved
partial outputs and handoff-only auxiliary slots. No endpoint or current viewer
change. [Projection contract](docs/PRODUCTION_EXPORT.md).

shared_economy adds reset(seed), validate(state), observe(state, team),
step(state, both_team_orders), trace(seed, orders), verify(record). Each team's
unit/site actions reserve against one authoritative account and disjoint IDs;
all starts use pre-phase funds. Owner projections contain no independent stored
accounts. Ready events hand off a slot for the following phase without changing
base tier/queue or creating units. This is a production-only headless adapter,
separate from the current app/evaluator. [Shared contract](docs/SHARED_ECONOMY.md).

construction adds pure reset(), validate(state), observe(state, team),
step(state, both_team_orders), trace(orders) and verify(record). Two own sockets/
team reserve24 credits/site for6 processing intervals; cancellation refunds an
unfinished reservation once. Completion yields a ready slot with no unit output.
Strict conservation, source-bound traces and a72-phase cap are checked. This is
an isolated component; no balance or capacity is injected into the regional game.
[Construction contract](docs/CONSTRUCTION_LEDGER.md).

regional_phase adds consume_phase(staged_output, ledger, phase) and read-only
verify_phase(staged_output, ledger, phase). The existing ledger owns one durable
use path per reserved phase;16 paired games, fixed positive/no-side-regression
rule and replay-bound validation-to-test gate. Unknown effects cannot retry;
completed calls verify without new games. Public/WRE outputs exclude private
IDs and scores. No retention or automatic admission. [Phase contract](docs/REGIONAL_PHASE_USE.md).

regional_splits adds create_ledger(new_path, base_contract), allocate(ledger,
new_output, candidate), verify_private(output, ledger) and public_summary(output,
ledger). Four private IDs retire before delivery in an immutable chained ledger;
failed outputs cannot retry and the cap remains64. Candidate/base-source/snapshot
joins and a public allowlist preserve feedback separation. Both execution and
retention flags remain false. [Private staging contract](docs/REGIONAL_PRIVATE_SPLITS.md).

regional_evaluation adds contract(namespace), assert_contract(value),
metrics(verified_frames, side, admitted_orders) and compare(new_output, candidate, contract).
Evaluator version3 preserves V2 processing integrals and adds drone/crew losses
and decision-boundary standby drone phases. V3 regional rules/scores are separate.
Version2 counts production processing intervals using admitted starts/
cancellations and pre-phase capacity. V1 end-boundary snapshots remain archived;
their production metrics must not be pooled with V2 interval metrics.
It pins a fixed public side-paired regional comparison with16 games and120s cap.
It writes source/replay/report/WRE evidence outside Git and never retains a
policy, calls a model or admits validation/test. [Evaluation contract](docs/REGIONAL_EVALUATION.md).

The default route opens /frontend/region/. GET /api/region returns a regional
Blue own-view recording. GET /api/region/A, /B and /regional_spectator
select explicit own/referee projections; hidden enemy accounts/queues/crew links
never enter team recordings. Same-origin bounded POST /api/region/next creates one
verified public match, capped at16 per session. region.py owns the versioned
reset/observe/controller/step/play/verify/project contract, plus derived
active(state,unit), capabilities(state,team) and detected(state,team,target).
Version2 adds drone_team production, two owned control slots per living crew,
standby/loss/replacement and range-limited detection. No district-wide reveal.
The --regional-root CLI option selects a new public ruleset session root while
--worker-root continues reading preserved legacy history; it grants no private
allocation or stale-plan qualification. See [audit](docs/DRONE_SYSTEM_AUDIT.md). Only squads occupy districts;
builds/upgrades reserve credits and slots until completion. A qualified outside-
repository regional-policy.json binds local Qwen plans to the exact region.py
hash. Stale qualification fails; absent plans use an explicitly labeled scripted
reference. The regional cache, traces and evaluation are separate from legacy RSI.
[Regional contract](docs/REGIONAL_PROTOTYPE.md) records rules and limits.

The earlier pixel route is /frontend/game/, a legacy arena spectator view.
GET /api/spectator returns a verified public-showcase referee projection with
both teams. Same-origin POST /api/spectator/next creates the next public match
and returns that perspective. Existing /api/showcase and /api/next still return
Faction A only. Both views reuse one source match and the existing exporter;
no endpoint exposes private research games or changes agent observations.
The pixel PWA has a separate cache/storage namespace. It animates verified
turns without modifying the referee, and safely skips only empty static tails.

local_web adds a loopback-only adapter, reusing the existing referee, experiment
and replay exporter. GET /api/status exposes whitelisted current research counters
and configured local model route; it is not a model-server health probe.
GET /api/showcase returns the current Faction A projection. Same-origin bounded
POST /api/next creates one public showcase, capped at64 per service session.
No endpoint submits research proposals, edits worker-state, invokes models or
selects policies. ResearchFeed validates completed local parent history through
the existing campaign owner. Showcase string seeds are outside experimental
integer seed namespaces. Static serving is an explicit asset allowlist.
The separate replay PWA scope caches shell assets only, never API responses;
browser storage retains one bounded Faction A view. Offline status is explicit.
[Local app contract](docs/LOCAL_WEB_APP.md) records execution and limits.

LocalRuntime now has a version2 source-bound contract with profile
scout_microcycle or policy_campaign. The latter supports managed_load=True,
using the existing LM Studio lifecycle transaction and preserving its receipt.
It borrows matching resident instances or loads installed weights on an empty
node; it releases only owned instances. Old contracts and source snapshots are
retained; a changed profile/source starts a separately qualified trace root.

campaign.create_campaign(..., local_only=True, additional_retired=()) creates a
zero-provider-cost epoch. A validated native or local parent supplies incumbent,
development history and retired IDs; its financial/runtime identity stays in
parent lineage. The new local epoch accepts only LocalRuntime's managed policy
profile and explicit loopback/zero-cost evidence. It never creates a paid ledger.
Creation archives declared sources. export_history(path) writes an immutable
data-only export from a completed, archived checkpoint. A local parent requires
its exact completed trace root and can feed only another local-only epoch.

run_local_campaign adds --history/--history-runtime-root, --retired-inputs,
--warmup, --export-history, --resume and --status. Shared-node unavailability
waits before campaign allocation. Completed resume has no model entry.
Evaluation rows now include trajectory_digest; development context includes
changed-action counts. Held-out scores/IDs remain outside proposal context.
[Local execution](docs/AUTONOMOUS_LOCAL_RUN.md) owns measured scope and limits.

`priority_plan.stage(output, parent_plan_path, prior_session_path, decision_path,
additional_retired_ids=())` writes a new outside-repository priority plan using
the existing source-bound feedback inspector and adjacent-swap validator. It
preserves parent/prior bindings and retired inputs, snapshots seven base and
three derivation owners, and emits an unaccepted audit request. This grants no
execution or spending authority; the current commander consumer still refuses
this new derivation until its independent verifier/consumer branch is added.
[Priority-plan evidence](docs/PRIORITY_PLAN.md) records current qualification.

`priority_microchange.validate_priority_microchange(prior, candidate)` validates
both inputs through the existing commander grammar and permits exactly one
adjacent role_order swap. Version, base_policy and scout_action must remain
equal. No-op, nonadjacent/multiple swaps, malformed inputs or other-field changes
raise ValueError. Return data is detached and inputs remain unchanged. This pure
helper is not yet wired to recursive runner dispatch or feedback-plan admission.
[Priority admission evidence](docs/PRIORITY_ADMISSION.md) records its scope.

`review_metrics.expected_review(audit)` derives context counts, parent/control
gains and IMPROVED/UNCHANGED/WORSE from already verified public profile metrics.
`validate_review(text, audit)` accepts only the five exact numeric/outcome fields
and returns the derived values; contradictory, duplicate, extra, nonfinite or
wrongly typed claims reject. This data helper does not verify artifact sources,
invoke models, select policies or accept narrative. The registered prototype
role-priority skill is exercised separately from the scout-only recursive CLI.
[Internal probe](docs/INTERNAL_WORKER_PROBE.md) owns current scope and evidence.

Status: **geographic observation demo and research arena implemented; full game API specified**,
2026-11-02 JST. Fixed-board contracts have been superseded by continuous
positions and geographic regions. [Earth map boundary](docs/EARTH_MAP_INTEGRATION.md)
distinguishes the current data port from the future direct renderer adapter.

## Implemented research referee and RSI runner

The newer [persistent campaign](docs/CAMPAIGN_RUNNER.md) adds game-policy batches
and resume using the same referee. [NativeRuntime](src/native_runtime.py)
generates through the existing public Hermes AIAgent with an isolated, pinned
runtime and guarded OpenRouter/Venice transport. quote/ask retain durable
monetary/call reservations and separate conservative budget debits from actual
provider measurements. Native research does not consume or manufacture protected
production WRE capabilities. [Qualification](docs/NATIVE_QUALIFICATION.md) owns
runtime pins, configuration, request limits and actual-call evidence.

campaign_memory.persist_campaign_observation(path, state=None) writes one
idempotent research observation through existing run-local PatternMemory.
Historical calls validate the archived source/checkpoint/report join before DB
creation and mark BACKFILL; current finally-hook calls are distinct. Invalid
source/report joins reject without a DB write. Every connection closes; no
shared skill outcome, variation or promotion is emitted.

Python module src/arena.py exports reset(seed, config=None), validate_config,
config_hash, observe(state, team), step(state, orders_by_team), baseline_policy,
validate_parameters, audit_hash, export_replay and replay. All return detached
data; step admits both batches before changing a copied state. Invalid bindings,
foreign/hidden targets, malformed/nonfinite values and over-budget drafts/orders
raise ValueError. Terminal states reject further orders. Teams are A/B.

The common snapshot admits one order per owned living piece and three non-WAIT
commands by default. Observation contains public rules excluding private enemy
drafts, own pieces/material, visible contacts and public score/turn. It excludes
the referee seed, replay/audit and enemy private reserves/material. Its version
hash binds only the projection; full config/replay hashes stay referee-side.

The research spatial contract uses point pieces, [0,1] coordinates, Euclidean
movement, 12-decimal destination rounding, crossing/overlap allowed and circular
range/objective tests. See [RSI laboratory](docs/RSI_LAB.md) for phases and toy
stats. It is layer-command-arena-1, distinct from both geographic-map-demo-2
and the earlier full-game proposal.

src/experiment.py exports validate_policy, validate_proposal, play,
verify_replay, evaluate, paired_gain and run(output, runtime=None,
generations=2, wall_seconds=300). run requires a new output directory, freezes
source/config/evaluation contracts, writes replay evidence, performs at most
two proposal generations and one final evaluation, and records a research
observation using existing WRE PatternMemory with a run-local path. An expired
run is incomplete and cannot select a policy. The CLI exits 2 on a blocked or
incomplete launch; a valid negative experimental result exits 0.

AdvisoryRuntime(model, max_calls=3).ask(prompt, role) consumes only the existing
scripts/advisory_model_once.py owner via bounded JSON stdin. It returns ok,
reason, redacted content and content-free provider evidence. It has no retry
or fallback of its own; owner HTTP retries remain explicitly counted. Missing
signed topology, malformed evidence or unknown effects stop further calls.
This direct advisory route does not establish native OpenClaw/Hermes execution.
See [runtime integration](docs/RSI_RUNTIME_INTEGRATION.md).

## Implemented offline policy diagnostic (development only)

`src/policy_diagnostics.py` exports `run(output, policies=None,
development_seeds=None, wall_seconds=300, config=None)`, `default_probes()`,
`canonical_trajectory(record)` and `first_difference(left, right)`. It accepts
1–32 validated policies and 1–16 explicit public development seeds, requires a
new outside-repository output directory and a 1–300-second wall bound, and uses
the existing referee/replay verifier. It compares canonical joint accepted-order
trajectories against the first supplied policy, with outcome agreement recorded
separately. Source/config/suite bindings, replay artifacts and run-local WRE
research observations remain distinct from native campaigns and their budgets.
No provider is called and no policy is selected or promoted. Exact equality is
restricted to the recorded suite. The observed 22-policy public development run
completed 1408 matches and passed independent replay/trajectory auditing. See
[policy diagnostics](docs/POLICY_DIAGNOSTICS.md) for defaults, report fields and
the measured distinction between matching fitness and matching trajectories.

## Implemented offline commander grammar

`commander_policy.validate_policy` accepts exactly version, base_policy,
role_order and scout_action; `orders(observation, policy)` returns a bundle
bound to the original own observation. A private eight-command copy enumerates
baseline wishes; final selection enforces the original command/material limits.
It does not change the referee or the legacy policy contract.

`commander_lab.run(output, profiles=None, development_seeds=None,
wall_seconds=300)` requires a new outside-repository output and compares
1–32 declared legacy/commander profiles on 1–16 public development seeds.
It freezes five source files, validates each policy-independent arena replay,
records observed action groups and an isolated WRE research event, and selects
no policy. [Commander experiment](docs/COMMANDER_POLICY_LAB.md) owns the schema,
limits and measured result. Its five-key arena replays now use the explicit
arena adapter below; the legacy six-key exporter retains its strict contract.

## Implemented offline model-task staging

`commander_task.parse_proposal(text)` validates bounded data-only commander
output; `public_context` and `proposal_prompt` accept exact public development
aggregates, alias IDs and exclude private/evaluation/provider/budget fields.
The fixed control remains legacy INITIAL; a starter template is unselected.

`model_comparison_plan.stage(output, development_path, profiles=None)` validates
archived development/report/audit/replay and closed-allocation lineage before
creating a new outside-repository plan. It writes a shared prompt, schema,
fixtures, snapshots and private retired-seed sidecar. Model profiles are exactly
two metadata-only id/model rows. The artifact is PLAN_ONLY, NOT_ADMITTED and
UNFUNDED with zero authorized calls/spend. There is no inference/admission API
or native-ledger creation. [Comparison staging](docs/MODEL_TASK_COMPARISON.md)
owns exact prerequisites and dated catalog evidence.

## Implemented offline profile qualification

`offline_profile_qualification` validates strict profile/transcript data and
writes isolated offline receipts without constructing a transport or admitting
execution. `offline_hermes_fixture.py` is a container-only public-native mock
entry. [Offline qualification](docs/OFFLINE_PROFILE_QUALIFICATION.md) distinguishes
wire-shape evidence, synthetic reasoning flags and live admission. Version2
explicitly supports bounded text blocks and ephemeral cache metadata; both
fresh native conversations complete with canned responses. Qwen passes its
offline profile; Sonnet still needs live reasoning/cache-cost qualification.

## Commander runtime/game bridge

`commander_session.run(output, runtime, plan_path, development_seeds,
max_calls=2, wall_seconds=300, mode='OFFLINE_FIXTURE')` binds the accepted staged
directory to at most two independent proposals and one existing commander league.
It requires a fresh outside-repository output, rejects retired/known sealed
seeds and preserves the legacy INITIAL control. LIVE_NATIVE accepts an existing
exact NativeRuntime; OFFLINE_FIXTURE accepts only explicit CannedRuntime data.
It creates no client or paid ledger and performs no automatic retry or resume.
Pending effects and content-free provider evidence are durable before parsing.
The outer origin record establishes response provenance separately from the
unchanged inner evaluator's historical attribution. See the
[session contract](docs/NATIVE_COMMANDER_SESSION.md).

## Recursive micro-skill interfaces

Current execution uses `LOCAL_NATIVE` and `LocalRuntime(campaign_root=...)` over
the already-resident LM Studio qwen3.5-4b instance. `quote/ask` retain bounded
local trace/call/usage evidence without a paid ledger. JSON-schema-constrained
strategy/commander replies reuse LMStudioBackend; no model/server load or cloud
fallback occurs. The CLI's default is local and --budget-root is refused under
the latest012direction. See [local workers](docs/LOCAL_WORKERS.md). Historical
LIVE_NATIVE APIs/receipts remain available as data and are not current permission
for additional cloud work.

`feedback_plan.stage(output, parent_plan_path, prior_session_path,
feedback_path=None, decision_path=None, additional_retired_ids=())` stages a new
immutable plan with bounded regenerated public metrics, a strict one-field
scout contract and a private union of exposed inputs. It grants no calls and
writes an unaccepted audit request. Its base prompt is preserved so feedback
does not grow without bound. `public_summary` excludes private paths, seeds,
provider and budget identifiers. `validate_microchange` enforces the exact delta.

The separately authored `feedback_plan_verifier.verify_plan(path)` and
`verify_session(path)` rederive input/source/metric/controller/replay/accounting
joins before writing idempotent unsigned research acceptance. These are local
evidence checks, with no production admission or spending authority.

`recursive_microcycle.run(output, runtime, parent_plan_path, prior_session_path,
development_seed_sets, cycles=2, wall_seconds=900, mode='LIVE_NATIVE', resume=False,
offline_responses=None, parent_loop_path=None)` performs up to four tiny cycles. Each uses a strategy
and commander entry into the existing owner, the actual WRE-loaded prototype
skill, independent plan/session verification and existing game evaluation.
Measured LOSS/TIE/GAIN feeds the next strategy through actual WRE recall.
Completed phases reuse saved responses; uncertain effects do not retry.
`OFFLINE_FIXTURE` uses explicit role data with no live runtime. The CLI requires
an existing budget file and cannot create a new allocation from a path typo.
The [loop guide](docs/RECURSIVE_MICROCYCLE.md) owns run/resume and role scope.
`continue_rejected` creates one immutable successor for a settled invalid
strategy choice, preserving rejected data and importing actual parent WRE
events/visited actions. The CLI invokes this once automatically; unknown effects
and a second repair chain are refused. Existing successor resume retains its
original wall contract, allocation digest and exact ledger path.

## Implemented read-only research replay

`src/replay_export.py` exports `export(input_path, output_path, perspective='A')`.
It validates a bounded experiment replay with the existing owner before writing
to a new outside-repository directory. A/B exports use only `arena.observe`;
referee exports are explicitly omniscient. Portable A/B provenance withholds
the private input fingerprint; source/input bindings remain in audit sidecars.
Every export uses the existing run-local WRE research observation owner.

`src/arena_replay_export.py` exposes the same `export` signature for exact
five-key arena records. It verifies terminal `arena.replay` results and reuses
the existing frame projection, with four-source bindings and private input
digests. It does not authenticate which policy produced those legal orders.
Both exporters emit the unchanged portable viewer version. The viewer's three
constant sample paths include two A-only commander recordings; asynchronous
sample loads and file imports share a latest-request token. See the
[arena adapter](docs/ARENA_REPLAY_ADAPTER.md) for exact integration evidence.

`src/replay_view.mjs` structurally validates the portable
`layer-command-replay-view-1` format and supplies bounded frame navigation.
`frontend/replay/` renders its recorded frames without issuing orders or
re-running the referee. Imported metadata is not browser authentication.
[Replay guide](docs/REPLAY_VIEWER.md) owns limits, launch and verification.

## Implemented local geographic module

Source: [src/map_demo.mjs](src/map_demo.mjs), version geographic-map-demo-2.

| Export | Actual contract |
|---|---|
| reset(seed, geography) | Requires a GeoJSON FeatureCollection; chooses a seeded eligible country and padded surrounding bounds, initializes turn 0 |
| step(state) | New immutable state after one scripted observation turn; stops at 60 |
| observe(state, team) | Detached A/B projection of public region, own status, current footprints and delivered history |
| scoutPolicy(observation) | One continuous Euclidean patrol displacement using only own projection |
| countryInfo(feature) | Polygon/MultiPolygon identity/name/bounds extraction for this coarse data source |
| contains(footprint, point) | Circle or rectangle membership in normalized scenario coordinates |
| VERSION, LIMIT, SPEED | Current version, 60-turn cap and illustrative maximum displacement 0.045 per observation turn |

Unsupported old states are rejected by step/observe. There is no old-state import
or automatic conversion. Missing/unusable geography throws; no lattice fallback
or hidden generated board is supplied.

The public region has id, name, geographic bounds and geography_version. Bounds
use west/east/south/north longitude/latitude. The browser stamps the pinned
Natural Earth source version; source bytes/hash are in
[the dataset receipt](frontend/data/README.md). Direct callers must bind their
own input content/version when reproducing a run.

Simulation positions are real-valued normalized x/y in [0,1]. Positive y maps
southward in the selected footprint. Render transforms/zoom/pan remain frontend
state and cannot advance turns or change observations. Movement and sensing
values are game-only normalized values, not physical distance or speed.

## Observation and delayed report contract

A delivered record has source, immutable footprints, observed_at and
delivered_at, plus captured contact positions when present. Local footprints
are circles; the orbital-style toy snapshot covers the selected scenario
rectangle. Age is current turn minus original observation turn.

A newer report can retire a last-known position only if its actual footprint
covers that position and the contact is absent. Country/province identity alone
does not confer knowledge of its entire extent. Retiring a position is not a
death report or knowledge of the hidden new position.

Private evidence and identity watermarks preserve the first accepted record
at exact time/source ties, prefer local to orbital at equal observation time,
and stop older packets from restoring identities after later clearing.
Projection includes delivered footprint history but excludes seed, pending
packets, enemy private resources/schedules and private identity metadata.

Browser developer tools can still inspect a client-local scenario. These
projection checks are not an adversarial anti-cheat or remote sandbox.

## Proposed complete encounter API

The broader game's LAYER_COMMAND_SPATIAL_CONTRACT_PHASE1 must freeze coordinate
precision, movement/path conflicts, footprints, range, spawns and geometric
objective membership. Only then implement reset/observe/legal_actions,
admit_orders, resolve and replay under a separately versioned combat ruleset.

Orders bind match/team/ruleset/turn/observation version and one owned unit.
Proposed actions remain WAIT, MOVE, ATTACK and REPAIR. MOVE references a
continuous destination/path. Unknown/nonfinite geometry, stale versions,
foreign units, hidden targets and over-budget orders fail closed.

The referee alone mutates game state, charges resources, samples outcomes and
scores objectives. Both batches close before a shared resolution. Replay pins
source/scenario/rules hashes, numeric geometry representation, PRNG and accepted
orders; unsupported old spatial records yield an explicit compatibility error.

[Game design](docs/GAME_DESIGN.md), [architecture](docs/ARCHITECTURE.md) and
[PoC scope](docs/intake/POC_SCOPE.md) own acceptance. These are not implemented
full-game exports. The separate arena above implements its own smaller contract.
WRE, FAM and Earth retain their platform responsibilities;
no new scheduler, economic authority or hosted API is created.
