# Layer Command component tests

For startup readiness select startup guard, last-seen display lab, last-seen
display is absent, or regional offline:10 Node cases (7 new startup,3 relevant
regressions). Deferred status/record responses, invalid/error loads, early events,
online-only status recovery and saved Orange normal/lab playback are checked.
[Contract](../docs/STARTUP_READINESS.md). No repeated query/layout qualification.

For caption placement select history label layout, team renderer, last-seen
display draws, or regional offline:6 Node cases. Three new cases cover known
caption clearance, deterministic saved anchors, a48-contact dense margin fixture,
prefix-only reads and expiry/referee boundaries. A rectangle/window host oracle
checks292 saved layouts/56 labels/20 default traces. [Contract](../docs/HISTORY_LABELS.md).

For this display slice select test names matching regional playback/parser/
offline, team renderer or last-seen display in regional_view.test.mjs:7 cases,
including3 new display/app cases. No repeat of completed query qualification.
Saved-public default command traces match at five phases; component offline
fallback is tested, while true disconnected-browser execution remains open.
[Display contract](../docs/LAST_SEEN_DISPLAY.md).

regional_view.test.mjs adds five dated-contact cases: current/stale/expiry clock,
re-detection, prefix-only reads, detachment, A/B scope and malformed/private
contact rejection. Alongside atlas and production client regressions:32 Node
cases. A backward-window host oracle checks876 saved-public prefixes without
new games. Component only; [contract](../docs/DATED_CONTACTS.md).

Current regional-v2 tests additionally check crew ownership/slots, standby and
funded replacement, local air detection boundaries, hidden-state noninterference,
simultaneous counter losses, exposed crew loss and A/B/referee projections.
The separate host algorithm audit checks replay frames and sensor math; it is
not independent reviewer approval. Current evidence: [audit](../docs/DRONE_SYSTEM_AUDIT.md).


Run production_client.test.mjs with regional_view.test.mjs for nine Node cases:
strict public admission, account/event timing, imports/races, isolated storage
and nonmutating renderer calls. Browser visual verification remains open; these
component mocks do not prove layout or rendering. [Client status](../docs/PRODUCTION_CLIENT.md).

test_production_export covers explicit A/B/spectator scopes, whole-own-view
noninterference, seed-free allowlists, detachment, public-only namespace, source/
JSON/size limits, exact completion/handoff boundaries,0/72-phase endpoints and
preserved partial outputs. Independent audit checks8 saved traces/24 views/
1,752 frames and three host exports. [Evidence](../docs/PRODUCTION_EXPORT.md).

test_shared_economy covers a single endowment, disjoint unit/site reservations,
pre-phase aggregate admission, refund/income timing, immutable two-team failure,
own-view detachment, once-only ready handoff, tier/unit isolation and source-bound
replay/horizon. Independent finite-job cash/queue oracle checks64 scenarios/
4,608 phases with385 rejected orders and50 aggregate conflicts. [Evidence](../docs/SHARED_ECONOMY.md).

test_construction covers authored own sockets, exact processing/completion timing,
single reservation/refund, fresh rebuild IDs, immutable atomic two-team admission,
own-view privacy, strict numeric state, finite horizon and source-bound replay.
An independent equation/lifetime oracle checks80 scenarios/5,760 shared phases.
This does not alter private evaluation or current battle funding. [Evidence](../docs/CONSTRUCTION_LEDGER.md).

test_regional_phase covers once-only canonical phase paths, durable pre-effect
intent, interruption/no retry, owned locks, source/decision/report joins, real
paired games, tie rejection and replay-bound validation-to-test gating. Saved
fixtures feed a separate controller/hash/job-lifetime/fitness/privacy oracle.
No canonical private inputs or model calls are consumed. [Phase evidence](../docs/REGIONAL_PHASE_USE.md).

## Regional prototype

test_regional_splits adds13 staging/retirement/privacy cases, including failed
delivery after reservation, unknown pending effects, tampering, allowlisted
public summaries and a real64-entry exhaustion check. No case invokes a model
or evaluates private game inputs. [Staging evidence](../docs/REGIONAL_PRIVATE_SPLITS.md).

test_regional_evaluation adds16 cases for immutable/canonical contract pins,
tamper refusal before execution, hand-derived resource/territory metrics,
real identical-policy comparison, no retention and output non-overwrite. Four
real production traces cover completion, upgrade capacity and cancellation
intervals; the original two failing cases are retained in correction evidence.
These checks and execution evidence belong to [regional evaluation](../docs/REGIONAL_EVALUATION.md).

test_region adds17 independent geometry/occupation/production/credit/upgrade/
rarity/privacy/controller/replay cases. regional_view.test.mjs adds strict recording
admission and offline API-bypass tests. Existing HTTP cases now cover regional
origin checks and the new default route. [Regional receipt](../docs/REGIONAL_RECEIPT_20261105.json)
records execution, further independent audits and remaining limits.

## Pixel spectator PWA

The default local app displays both teams through an explicit referee projection.
test_local_web checks the full replay against referee states while preserving the
legacy A-only API and local request guards. Run the four renderer/cache cases with
`node --test modules/foundups/layer_command/tests/pixel_game.test.mjs`.
Checks cover strict spectator input, clamped interpolation without source mutation,
offline assets/API bypass, and skipping only unchanged empty tails. Browser and
true offline playback evidence is in [the pixel receipt](../docs/PIXEL_GAME_RECEIPT_20261105.json).

## Managed local policy campaigns

test_local_campaign covers two policy batches using the existing game/memory
owners, exact managed lease instance IDs, zero-cost evidence, loss rejection,
local history export/import, native-child refusal, tampered costs, completed
resume without inference and capacity/unknown-effect handling. Four tests pass
using injected local backend/lifecycle fixtures. Actual Qwen generations and
the independent 1,760-game audit are separate [execution evidence](../docs/AUTONOMOUS_LOCAL_RUN.md).
Shared backend/lifecycle tests run separately to avoid generic tests-package
collisions; their 55 passing cases include explicit installed-model load/release.

## Headless arena and bounded RSI laboratory

From the repository root, using the vetted owner interpreter:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
& 'O:/Foundups-Agent/.venv/Scripts/python.exe' -B -m pytest modules/foundups/layer_command/tests -q
```

The Python suites cover referee geometry/admission/privacy/resources/replay,
policy parsing/frozen pairing/splits, isolated WRE persistence, and the existing
advisory adapter using injected subprocess results. Adapter unit tests never
make paid calls. Any actual launch and native-runtime evidence is recorded
separately in [runtime integration](../docs/RSI_RUNTIME_INTEGRATION.md).
The arena/experiment author suites also run with stdlib unittest:

```powershell
python -B -m unittest modules.foundups.layer_command.tests.test_arena modules.foundups.layer_command.tests.test_experiment -q
```

These scopes overlap. Test counts are not model success or full-game readiness.

The [recursive micro-skill](../docs/RECURSIVE_MICROCYCLE.md) adds author and
independent suites covering immutable feedback staging, independently recomputed
controller/replay/fitness joins, one-field limits, actual WRE recall and valid
loss continuation. Recovery tests cover saved responses, committed memory before
checkpoint, false terminal state, source/evidence drift, unknown pending effects,
one bounded semantic successor and its fixed wall/allocation contract. Tests
use explicit CannedRuntime data; no test invokes a paid provider. Canonical
Git-tracked test registration uses the existing WRE registry generator.

The [native commander bridge](../docs/NATIVE_COMMANDER_SESSION.md) has separate
author and independent suites for staged-source expiry, exact runtime modes,
closed-owner refusal, durable pending/provider/parser failures, measured debit
settlement and the fixed legacy control. Tests inject data or use pure packet
validation; they never create a paid allocation or call a provider. OpenClaw's
fixture tests cover bounded local HTTP/SSE, malformed attempts and hard refusal
of a fourth request. Actual isolated public-CLI launches are separate evidence.

The offline [policy diagnostic](../docs/POLICY_DIAGNOSTICS.md) adds real-referee
cases for distinct JSON with identical accepted actions, changed actions with
the same winner, priority ordering without changed selection, replay rejection,
source drift and bounded input/output. These tests make no provider calls.

## Offline comparison staging

The [comparison task/plan](../docs/MODEL_TASK_COMPARISON.md) uses synthetic
untrusted-output cases and real referee-generated development fixtures with
explicit test-only audit bindings. Checks cover exact grammar, prompt privacy,
legacy-control identity, archive/report/source joins, refusal before writes,
actual prompt-byte hashes on Windows and the absence of execution authority.
Actual plan acceptance is recorded separately from those fixtures.

## Offline commander grammar

The [commander experiment](../docs/COMMANDER_POLICY_LAB.md) is covered by the
same Python suite: strict data grammar, private wish enumeration, original
budgets/bindings, scout movement/observation, material conservation, controller
and replay joins, timeout/source drift and run-local WRE persistence. Its
policy-independent arena replays intentionally differ from viewer input.
The explicit [arena replay adapter](../docs/ARENA_REPLAY_ADAPTER.md) now handles
that source format; the legacy six-field exporter still rejects it. Adapter
tests verify authoritative replay, terminal/format/input gates, exact existing
projection reuse, hidden-source noninterference and isolated WRE records.

## Read-only research replay

The [replay guide](../docs/REPLAY_VIEWER.md) covers verified one-perspective
exports and the separate browser viewer. Python tests cover tampering, bounds,
endpoint/observation joins and hidden-source noninterference. Node checks run
with `node --test modules/foundups/layer_command/tests/replay_view.test.mjs`.
`replay_browser_smoke.mjs` uses the same installed browser variables as the
atlas runner, plus `LAYER_COMMAND_REPLAY_QA` for retained export/QA artifacts.
It checks real A/B/referee imports, playback and responsive rendering without
downloading a browser or contacting a model provider.

## Geographic observation demo

The Node suite covers the geographic observation-only map demo, not the proposed
combat kernel. It loads the pinned Natural Earth GeoJSON from frontend/data.
Run from the repository root with Node's built-in runner; no installation needed:

```powershell
node --test modules/foundups/layer_command/tests/map_demo.test.mjs
```

Checks cover seeded nation/bounds selection, geometry eligibility, old-version
rejection, free-position Euclidean movement, immutable circular footprints,
private projections, delayed reports, negative-footprint/identity precedence,
finite reserves and termination. Country polygons are context, not sensor cells.
Seventeen tests pass after the geographic migration; see TestModLog for attribution
and the execution receipt. The retired grid model is not an available fallback.

Browser/service-worker visual and offline QA use a separate smoke runner. Start
the loopback server from [the demo guide](../docs/MAP_DEMO.md), then set
`LAYER_COMMAND_PLAYWRIGHT` to an already installed Playwright module and
`LAYER_COMMAND_CHROMIUM` to an existing Chromium executable. No browser is
downloaded by this runner:

```powershell
node modules/foundups/layer_command/tests/browser_smoke.mjs
```

It checks desktop and phone controls, pause/reset, keyboard focus, faction view,
report timing, overflow, service-worker scope and actual offline reload. It
creates a unique temporary QA folder with screenshots and a JSON receipt and
closes its browser contexts. See TestModLog for observed results and limits.
