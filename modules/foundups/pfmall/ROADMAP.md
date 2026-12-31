# p.fMALL Roadmap

The [Fractal Mall build guide](../../../WSP_knowledge/docs/Papers/Fractal_Mall.md#build) links the shared player, routing and navigation contracts that apply across these milestones.

## RedDog member learning preview — 2026-12-31 UTC

**TESTED_LOCAL.** The local RedDog search, authenticated WAVE direction,
portable public projection and member renderer work together with the three
FoundUps paper introductions and an unrelated two-object course. A direction
can be retried without opening another order. The shared host supplies reviewed
objects for each subject. [Interface and executable acceptance](INTERFACE.md#local-reddog-learning-preview)

**Next hosted acceptance.** The membership owner must qualify atomic invitation
redemption, active entitlement and revocation on every protected operation,
including delegated and cross-tenant requests. Then bind the same member app
to the admitted WAVE transport and verify browser/installed return and private
storage. Keep the portable engine in its own repository. The separate
[compute plan](../agent_market/docs/COMPUTE_ACCESS_PAYWALL_SPEC.md#reddog-member-compute)
requires durable accounting and measured workload costs before a commercial pilot.

## 2026-12-15 — Cloud Run WAVE Host Adapter, Clerk Auth Binding & Dual-Run Pilot (`FME-WAVE-HOSTED-PILOT-20261215`)

**Status:** In-process Cloud Run WAVE ASGI host (`wave_host.py`, `wave_host_routes.py`, `wave_host_kitchen.py`, `Dockerfile.wave`, `requirements-wave-host.txt`) and read-only Drive/Gmail dual-run harness (`modules/communication/moltbot_bridge/src/kitchen_wave_dual_run.py`) verified via synthetic FastAPI `TestClient` + RSA/Clerk JWT + `PostgresWaveStore` backup/failover tests. **Live Cloud Run deploy, Cloud SQL, DNS/TLS, production Clerk keys, physical devices, and Drive/Gmail cutover remain `HELD_EXTERNAL_GATES`** (recorded in `docs/audits/architecture/WAVE_HOSTED_PILOT_INFRA_AUDIT_20261215.md`).

## 2026-12-16 — Two-Tier Setup Architecture: Self-Hosted Wizard (P1) & Paid Managed Fractal Mall Control Plane (P2)

**Status:** `SPECIFIED_NOT_IMPLEMENTED` (approved architectural direction by `012` on `2026-12-16`; `P0` private staging under `FME-WAVE-HOSTED-PILOT-20261215` remains untouched and first in execution order).

- **Architecture Split (WordPress.org vs WordPress.com Model):** Separate host infrastructure setup from in-app workspace configuration so cloud secrets, database credentials, and billing keys are never exposed to browser clients.
- **`P1` — Self-Hosted First-Boot Setup Wizard (`FOUNDUPS/fractal-mall`) & Authenticated Owner Setup Dashboard (`Foundups-Agent`):**
  - **First-Boot Setup Wizard (self-hosters):** Token-locked (or localhost CLI) one-time initializer permanently disabled after initial run. Configures storage backend (`SQLite` local or `PostgreSQL` DSN), identity provider (`Clerk`/OIDC issuer + public key), allowed origin, and initial `owner` principal, emitting a fail-closed `WAVE_HOST_POLICY_FILE` and applying `V001`–`V003` migrations.
  - **Authenticated Owner Setup Dashboard (`wp-admin` model):** Gated behind Clerk + verified `owner` role over existing `wave.v1` endpoints (`open_room`, `/api/wave/grants`, `/api/wave/grants/revoke`, attachment quotas, and encrypted backup/restore export for zero vendor lock-in). Manages per-FoundUp manifests, contextual WAVE rooms, member/agent roles, and quota bounds without exposing cloud credentials.
- **`P2` — Paid Managed Fractal Mall Control Plane (`Play FoundUps`):**
  - Extends `2026-12-08 — My Mall addresses and name reservations` (`<handle>.foundups.com`, Patreon/Stripe/UPS candidate) without creating a duplicate registry or identity system.
  - Automates paid tenant provisioning on the shared Cloud Run + PostgreSQL runtime proved in `P0` (isolated tenant schemas or dedicated database on higher tiers), managed TLS/custom domains, billing-tied quota caps, and KMS-encrypted backups while running the unmodified `FOUNDUPS/fractal-mall` engine and keeping private Kitchen authority strictly isolated.

## 2026-12-15 — Portable WAVE Engine Capability & Swarm Integration (`FME-WAVE-MODULE-20261215`)

**Status:** Standalone `FOUNDUPS/fractal-mall` engine converged to `main` via PR #4 (`e70b9ca4e8ba`, B0–B7) and PR #5 (`a029658cd9a6`, `engine/wave/` + unified `WaveRoomStore`); `Foundups-Agent` Kitchen/Moshpit/contract integration verified locally. **Hosted/deployed WAVE service remains `UNEXECUTED / HELD_EXTERNAL_AUTHORITY`.**

- **Portable Engine Capability (`FOUNDUPS/fractal-mall`):** Added `engine/wave/` (`contracts.py`, `ot.py`, `model.py`, `store.py`, `access.py`, `service.py`, `kitchen.py`) and contextual DOM drawer (`engine/viewer/wave_panel.{js,css}`) consuming zero-tenant `wave.v1` contracts anchored to Apache Wave (`FOUNDUPS/incubator-retired-wave@e4cb87ffce3b7c65832ffefae22835c64724adbd`) source archaeology.
- **Boundary & Security Guarantees:** Canonical `wave://<tenant>/<resource>/<audience>/<thread>` isolation, TP1 OT convergence across humans + `0102` agents, full 256-bit SHA-256 `HashedVersion` playback/recovery, fail-closed `reference_only` cross-tenant access, immediate revocation + subscription eviction + draft wipe, zero-`innerHTML` rendering, and storage sink prefix checks (`denied_prefixes=("gotjunk_",)` passed by `kitchen_wave_adapter.py`).
- **Existing Member Shell Boundary Preserved:** `public/member/js/mall-wave-rooms.js` remains byte-identical on `origin/main`, refusing local adapter registration on `https://play.foundups.com/member/` (`14/14` `mall_wave_rooms_vm.mjs` + `4/4` `mall_wave_v1_contract_vm.mjs` PASS).

## 2026-12-08 — My Mall addresses and name reservations

**Specified for the engine.** Keep `play.foundups.com` as the shared entrance.
After sign-in, **My Mall** opens `<username>.foundups.com`. Resolve the
handle to a stable principal ID so renaming it preserves the Mall and its
tiles. Reserve platform and existing FoundUp names before issuing personal
handles. Resolve each visitor’s grants before showing tiles.

**Proposed premium membership benefit.** “Secure your Mall name” would let a
member reserve an available handle at signup. Patreon and Stripe are candidates.
Provider selection, reservation terms and rollout remain open.

**Acceptance.** Verify that a rename preserves the principal and tile IDs,
that two accounts cannot claim the same handle or a reserved name, and that
a visitor opening the same URL sees only the tiles they may access.

### Member-created FoundUps (design)

My Mall showcases the member’s creations. HPC is the reference for a
member-created community. The **+ tile in the Fractal Mall grid** opens a menu with three
proposed choices. **Add to this Mall** adds an item to the current Mall.
**Create a new Mall** starts a specialized Mall as a FoundUp. **Edit this Mall**
lets authorized editors change the Mall and select a tile to **Remove from this
Mall**. Removal preserves the source item and its appearances in other Malls.
The separate **+ on the Search HUD** opens contextual actions. Once creation succeeds, its tile appears on the owner’s page.
The host handles sign-in. The engine uses the verified account and current grants
to determine who can view, join, manage the community, or post in its WAVE room.

A shared address opens the FoundUp for its permitted audience. Eligible public
creations can appear in Play search and ranked collections. Support and
participation may affect rank. The FoundUp keeps its identity and depth as its
rank changes. Ranking signals and thresholds are open.

## 2026-12-05 — Consolidated public root, state and WAVE acceptance

**SPECIFIED_NOT_IMPLEMENTED / runtime acceptance open.** The
[master decisions FMA-01–08](../docs/FOUNDUPS_MASTER_ARCHITECTURE.md#fractal-mall-consolidation--5-december-2026)
and [acceptance FMA-T1–T4](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#15-fractal-mall-consolidation-acceptance--5-december-2026)
control overlapping older defaults. Specify foundups.com → Play, all approved
public FoundUps by default, root public-document collections, separate workspace
and floating-media state, typed reciprocal relationships and WAVE at every depth.
Public browsing and approved documentation do not require economic entitlement.

Sequence the existing owners: architecture/security documents and paper-readiness
review; one Wave 5 shared-file integration with ClassAction/Antigravity; then
independent exact-build replay and physical-device gates before any separately
authorized release. Keep P1–P4 open. Do not duplicate the research manuscript,
fractal-mall repository or active application lanes. Tap controls qualify first;
six-icon HUD, optional gestures, smaller rail and About continuity follow the
same shared ownership. Existing HTML/Markdown Canvas stays; Mirador remains a
later bounded scan-viewer trial. Documentation merge does not deploy any target.

## 2026-12-03 — Read documents and reply at the source

Planned for the shared Play experience. Enter a FoundUp through its ordinary tile. In Class Action, All shows cases alongside approved document tiles with Overview as the first document. Swipe up on the shared Search Dock to choose Documents or Cases in the same grid. Each approved document also appears in the sortable rail beneath the existing WikiTube Canvas. Returning from a reply restores the selected document, revision, passage and reading position, or the source video and playback position.

On a tap of the existing Search Dock camera, the Mall records the FoundUp and the selected target. For a document it records a stable ID, revision and optional passage. For a video it records the source ID and optional timestamp. The server issues a short-lived reply intent scoped to that person, target and action. It rechecks authorization and expiry when the reply is attached. Keep private source identifiers and locations out of public URLs and provider titles, descriptions and other metadata.

AutoPost handles one clip up to 60 seconds, lets the participant review it and obtains explicit consent to unlisted sharing before publication. Anyone with the unlisted link can watch and reshare it. AutoPost returns the confirmed provider video ID. The Mall attaches it once under the original source and shows eligible replies as Replies or Video tiles in the same WikiTube view. The Mall owns visibility, moderation and revocation. A revoked or moderated reply leaves the rail and search. A failed or uncertain save leaves the reply pending or failed. The companion camera work uses the existing Class Action reaction flow. [AutoPost review](https://github.com/FOUNDUPS/autopost/pull/16)

First proof uses a synthetic document passage, a synthetic video timestamp and a mocked save. Check the exact return position, one reply after a retry, and no published result after failure, expiry or loss of permission. Exercise the sortable rail with a harmless reading copy approved for public display. AI-assisted public research follows the same approval process as other public sources. Future attorney or team material requires the appropriate team grant and source permission. Keep private Drive originals and their URLs out of guest payloads, links and embeds.

### Shared Search Dock and return from AutoPost

Proposed for joint testing on HPC, Play and the AutoPost camera. Keep the floating Search Dock compact and translucent while idle. Give it a solid background when it receives focus, opens on an upward swipe or is actively used. Use the same placement and interactions on all three surfaces, with clearance for the camera shutter and recording controls.

For a camera launched from the Mall, the recommended Return action is visible and labeled. A single tap, keyboard activation or VoiceOver activation should invoke the established caller-return contract and restore the FoundUp, selected tile, document passage and revision or clip position, view and scroll. Continue to support the documented Dock Camera-as-Return action while comparing the designs. A Red Dog long-press for Return is an optional prototype. Leave its default binding open for future hold-to-talk. [Existing camera-return contract](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md)

Future voice interaction starts off. It would require deliberate activation and microphone permission, with release-to-stop or a visible Stop control and a bounded timeout. The choice between 10 and 30 seconds remains open. First assess HUD visibility and Return on the synthetic source journeys with keyboard and VoiceOver. Microphone use has a separate acceptance test.

## 2026-12-02 — Qualify one player across FoundUp entry points

The [shared-player contract](../docs/FOUNDUPS_MASTER_ARCHITECTURE.md#one-fractal-mall-player)
applies to Play, HPC, Vote, ClassAction and future FoundUps. The graph backend,
public projection and client landed in [#2462](https://github.com/FOUNDUPS/Foundups-Agent/pull/2462).
The shared HPC and Vote presentation work landed in [#2459](https://github.com/FOUNDUPS/Foundups-Agent/pull/2459).
The open integration is to connect tiles and their content to the same stage
on the ordinary hosted entries. Prove a scoped host and in-Mall entry reach
the same collection, a document and its related Video view round-trip to the
same source revision, and a second FoundUp can use the contract through its
manifest and adapter. Record actual hosted and physical-device results.

## 2026-11-27 — Wave 5 public Play and shared BYOF stage acceptance

**SPECIFIED_NOT_IMPLEMENTED.** The existing
[navigation contract section 14](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#140b-wave-5-public-play-and-byof-stage-acceptance--2026-11-27)
now records the compact overlay dock, dock-origin scoped Mall/Canvas–Video–Podcast
picker, same-footprint app-owned canvas/video swap, full-surface canvas gestures
and caller/queue/scroll restoration. Reuse the existing shared owners, with HPC
as the testbed. Keep the public homepage/guest-routing patch independent of
unmerged #2439 and the full stage; no HPC branch or acceptance claim is imported.

Qualify public Play discovery and apex protected-FoundUp admission separately
from universal-stage delivery. Extend existing geometry, gesture, scope, return
and admission fixtures, record actual stage/queue/dock rectangles at the shared
breakpoints, then qualify the exact signed-out isolated expiring preview.
Canvas parity, Podcast behavior and physical Safari/Home Screen acceptance remain
open until measured. No production, DNS, new access or advocacy publication
follows from this planning update. Preserve the existing private BYOF brief and
all dated owner/source/provider evidence.

**2026-11-28 continuation:** fresh deliberate video selection on a wide
desktop with hover and a fine pointer now targets WikiTube; phone/coarse input
continues to target Floating and explicit saved choices take precedence. The
Wave 5 candidate changes the existing preference owner and bounds desktop
WikiTube's portrait media area, keeping its queue and compact overlay Dock
reachable. Exact-source browser qualification and any new test delivery remain
separate from the unchanged earlier phone preview.

The same existing acceptance now requires actual permitted component navigation
within a FoundUp and AutoPost's shared Dock Camera action to return to the
validated caller, separate from its capture shutter. Shared gestures, card flip,
Fullscreen, module composition and camera return must be qualified through their
existing owners. The graph client remains unmounted; cross-links are not proof
of component ownership, and the admitted graph/source-file API cannot be exposed
anonymously. AutoPost's existing draft owner must supply the shared search and
caller adapter. These are pending implementation/verification, not new stages or
results inferred from the desktop preference change.

Phone-test comparison uses the full Mall merged by #2459 on 2026-11-26 (core UI
at main f67), separately from the three-card entry smoke and the private floating
prototype. The representative Wave 5 fixture uses public posters and labeled
controlled sample art/media, retaining source identity and guest admission.
The entry candidate repairs inherited poster theme resets and the public Play
phone field's reserved dock block in the existing shared stylesheet. These
bounded fixes do not implement the universal canvas/player swap, dock type
picker or Podcast. Keep exact baseline/candidate, viewport measurements, retained
failures and physical-phone status in the existing Wave 5/BYOF record; do not
promote prototype or emulated-browser evidence to a public/device acceptance.

## 2026-11-25 — VOTE typed-media integration

**IMPLEMENTED_CANDIDATE / combined release open.** Port the reviewed two-card
payload into current B26 owners. Keep shared player geometry and source/queue
lifecycle; optional native/image presentation must not fork the Mall or relax
YouTube requirements. Acceptance includes two records, readable text/44px
targets at 320/390px and desktop, decoded MP4 time where supported, explicit
image fallback motion/pause where native error4 occurs, initial/live reduced
motion, search, expansion and return. Focused six engine rows passed. Final
exact-head regression, independent review, delivery and physical iPhone remain
separate. The owning VOTE Sites entry is released only after shared collection
verification; no Sites publication is performed by this runtime integration.

## 2026-11-25 — Shared dock/Home and selection-only hidden queue

**IMPLEMENTED_CANDIDATE / acceptance open.** Extend the existing dock loan for
matching scoped desktop theater; no second search surface. HPC explicit Home
returns to its own grid, preserving the global Mall destination separately.
Store explicit presentation in existing scoped tab state rather than widening
camera/auth URL allowlists. Extend the validated tucked action with next-hidden
and bounded catalog-only continuation. Avoid treating repeated visibility Pause
observations as new intent after the provider is already stopped. Native
provider visibility/playback enforcement remains mandatory. Follow the
[current interaction contract](../../../public/member/INTERFACE.md#2026-11-25--scoped-home-shared-theater-dock-and-hidden-selection)
and qualify controls, filtering, delayed callbacks, upgrade and device behavior
independently before release. Other FoundUps and protected entry retain owners.

## 2026-11-23 — Clean video gestures and local DAEmon candidate

**IMPLEMENTED_CANDIDATE / acceptance open.** Continue #2439 at source62;
qualify clean app surfaces, configurable Full Video next and tucked next/reveal,
full-height external grip, and opt-in current-tab DAEmon through the [shared member interaction contract](../../../public/member/INTERFACE.md#2026-11-23--clean-video-gestures-and-local-daemon-candidate).
No hidden YouTube audio, Voice/model delivery or lifecycle-stage promotion.
Independent exact-source and phone evidence remain required.

## 2026-11-22 — Shared floating control continuation

**IMPLEMENTED_PENDING_VERIFICATION / 15-P1.** Reuse #2439 and the current shared
player/state/dock owners for the [HPC phone feedback](../hpc/ROADMAP.md#2026-11-22--floating-controls-and-camera-continuation).
The next acceptance layer adds bounded dragging and permanent surrounding
gesture surfaces, a full-height tuck/restore rail, independent validated gesture
choices, menu-based accessible playback actions and the existing AutoPost camera
destination. Native provider input and hidden-playback restrictions remain.

Red Dog stays in the same browsing context, including when the canonical
conversation service is not configured. This UI recovery does not mount the
backend or qualify a speech/model runtime. The real browser-model benchmark
candidate is SmolLM2-360M through WebLLM, pending pinned artifacts, explicit
download/Cancel/Unload and physical iPhone measurements; no model is loaded by
startup or represented as approved. AutoPost's companion footer uses its own
existing capture/navigation owner; shared search/AI transport integration is
still open. Preserve all dated source and device receipts.

## Shared Search Dock and video preferences — 2026-11-21

**PFDOCK-20261121 / CHANGES_POC_ACCEPTANCE / SPECIFIED_NOT_IMPLEMENTED.**
The floating Search Dock and its menu/settings belong to **all FoundUps and
all fractal views**, including the public Mall at `https://play.foundups.com`.
HPC qualifies the same shared implementation first; it must not become an
HPC-only component copied into other skins later. The
[navigation contract section 14](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#14-shared-search-dock-and-video-preferences)
owns the behavior matrix; [HPC H1H](../hpc/ROADMAP.md#h1h--shared-dock-and-configurable-video-behavior--2026-11-21)
owns the first acceptance surface. This supersedes the earlier deferred
cross-FoundUp dock scope and fixed video-gesture assumptions where they conflict.

The `+` menu orders the **AI list first**, **Video** next, then existing
functional scope actions. Video is a visible top-level choice within thumb
reach. Deliberate tile tap offers Floating / WikiTube / Fullscreen, with
the responsive default reconciled2026-12-05: WikiTube at width≥900px with
hover and a fine pointer, Floating otherwise; valid saved tile choices win.
Separate preferences control pinch-out
(WikiTube or direct Fullscreen), pinch-in from Fullscreen (WikiTube or Mall
tiles), and swipe-up on the video (WikiTube or Mall tiles). No forced WikiTube
intermediate is required when Fullscreen is selected. Pinch/collapse defaults
remain undecided. The designated type-selector gesture and trailing
contribution `+` remain separate from the dock menu and player gestures;
ordinary grid scrolling keeps its existing owner.

Floating portrait playback changes to landscape Fullscreen on rotation, then
returns to Floating on portrait restoration unless a newer deliberate action
changed the intended mode. Rotation lock remains an open idea. Preserve the
existing player and dock owners, right-swipe tuck/restore, native provider
controls, compact app chrome, blocked-play recovery and view state. Qualify
native fullscreen independently of app Full Video; fully hidden YouTube
playback pauses. Local preferences do not grant editor, contribution, agent
execution or membership authority. They remain origin-local until a separate
cross-origin synchronization mechanism is qualified.

### Ordered delivery in the existing shared owner

1. **Reconcile the contract and current lane.** Documentation allocation:
   C2, I4, D4, Impact4 = **14/P1**. It prevents repeated drift, is affordable
   within existing documents, and precedes the next behavior change. Pin main
   and the retained v26 lane before edits. PR #2439 at
   `5be6f3b7bd9eb3c24c39210e74fada8e773a97c7` is an unmerged partial candidate:
   two frame destinations, one collapse choice, fixed pinch/queue gestures and
   a 41-byte WASM fixture. It is not the requested configurable matrix or a
   qualified AI model list.
2. **Extend shared preferences and input owners.** Reuse
   `mall-state-restore.js`, `mall-video-projection.js`, `mall-tile-field.js`
   and `mall-video-player.js`; preserve versioned validation, stored-choice
   migration, one media instance, scoped search and accessible gesture
   equivalents. All skins consume the same contract and defaults. Keep AI
   startup thin; list only eligible browser-supported choices with truthful
   qualification state, download size, explicit confirmation and Cancel/Unload.
   Model loading remains explicit under its existing admission; this requirement
   adds no automatic model download or hosted fallback.
3. **Qualify and promote the same implementation.** Extend existing tests for
   all tap destinations, independent pinch/swipe choices, right tuck/restore,
   rotation and intervening intent, one dock, provider visibility, focus and
   state. Exercise HPC, public Play, an admitted Mall view and another FoundUp
   with fractal drill-down/Back. Prove ordinary non-video/product routes and
   contribution gates still work. Physical iPhone Safari/PWA, desktop and
   source/deployment receipts remain distinct; no universal composition or
   native fullscreen pass follows from emulated layout tests.

Implementation cost and platform-specific acceptance must be rescored by the
existing owner. This roadmap update changes no runtime, model installation,
authentication, public route or production deployment.

## iPhone 12 review correction — 012 feedback, 2026-11-19

**CHANGES_POC_ACCEPTANCE / SPECIFIED_NOT_IMPLEMENTED.** The opened review
preview still wraps the app header, displays Member Portal on a separate row,
and places All/A–Z/Readiness/Category/Videos/Apps/Shop above narrow tiles.
[HPC H1G](../hpc/ROADMAP.md#h1g--iphone-12-preview-feedback--012-2026-11-19)
owns the ordered shared-shell correction and acceptance: one compact FoundUPS
header, remove the visible portal label while preserving account access, move
existing filters into the existing `+` sheet, fit tiles/video to the available
phone viewport, and preserve one bottom search/dictation/Red Dog dock. HPC
continues as the first qualification surface; verify ordinary Mall and PC too.

The preview's `+` dialog reports Build v24; pushed native
`feat/hpc-floating-wikitube-v20` remains `75c838b6` / v23.
The served receipt identifies that base plus a v24 overlay, but reports its
hosting version as unverified. Recover the owner's complete overlay and verify
deployment parity before runtime mutation. A docs merge or a tile-only responsive
test does not close the actual header, keyboard, full-shell or iPhone checks.

**Deferred AutoPost TODO:** bottom-right icon near camera-flip controls and
bottom search, as requested by 012. The precise icon action still needs
definition in the existing AutoPost owner. Retain the current Mall camera
link and [capture handoff](AUTOPOST_ITEM_CAPTURE_HANDOFF.md); no external
capture rewrite, new search engine or AutoPost implementation in this slice.
Keep preview approval and production publication separate.

## Fractal tile graph and agent work navigation

**Specified, 2026-11-19; census first.** The website build cube is the intended
visual entrance to a FoundUp's work. The Mall, Simulator and 0102 should resolve
the same component identity across spatial, catalog and conversational views.
The [master architecture](../docs/FOUNDUPS_MASTER_ARCHITECTURE.md#fractal-views-of-the-same-work)
owns identity and scope; the [navigation contract](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#13-fractal-work-navigation)
owns drill-down and return. This sequence supersedes the earlier immediate
build plan and its verified-wiring admission gate.

**Research baseline, 2026-11-23.** [From a Mall tile to its source](https://github.com/FOUNDUPS/fractal-mall/blob/main/paper/fractal-mall.md)
([PDF](https://github.com/FOUNDUPS/fractal-mall/blob/main/paper/fractal-mall.pdf))
and its [public source-recovery experiment](https://github.com/FOUNDUPS/fractal-mall/tree/main/cases/source-recovery)
test historical evidence recovery, shared component identity and caller return
in a small offline fixture. Use this evidence when planning Sprint 2 navigation
and Sprint 4 evidence closure. The paper's dated product observations leave
ordinary exact-source navigation and production qualification open; the fixture
does not complete those product milestones.

1. **Sprint 1 — Census and parallel auditor samples.** Inventory accessible
   FoundUps, modules, cubes, tools, artifacts, sockets and publications once,
   including immature, unwired, archived and proposed candidates. Preserve
   inaccessible leads and exclusions. Pin each repository and relevant overlay,
   record its coverage denominator, retain existing stable IDs, and mark missing
   identity or ownership as unknown. Record functionality and integration
   independently; neither is required to appear in the census. Use existing
   registries and matching evidence, then scan the delta. The original graph
   counts remain unresolved until their ID sets and exclusion reasons are available.
2. **Parallel bounded sampler within Sprint 1.** Select up to three eligible
   packets: discovery, dependency tracing, and duplicate review or integration.
   Run the existing incumbent first on each selected packet, then eligible
   workers independently before sharing answers. Freeze each packet's source,
   question, tool access and budget across runs. Reuse admitted dispatch and
   compatible held-out harness/evaluator contracts; record exact runtime/model,
   input digest, tools, retries, verifier, anchors, recovered/missed links,
   unsupported claims, elapsed time and observed resource use. Unavailable
   metrics are `UNKNOWN`. An admitted local Nemotron route may propose
   candidates with acceptance/rejection reasons. Missing dispatch, model or
   adapter access does not halt independent census lanes or permit routing
   changes. Results qualify only the sampled tasks.
3. **Sprint 2 — Mall graph visualization.** Reuse the existing Fractal Tile
   Graph schema, projector, viewer and navigation test once recovered. A shared
   component has one ID across views. Qualify a Tools → Benchmark → harness or
   evaluator → supported module/model → run receipt → test or source path using
   real IDs and pinned evidence. Graph snapshot revision and source revision
   remain distinct. Qualify a builder → work reference → component → artifact
   path separately, including unresolved, stale, simulated and restricted cases.
   Back restores caller, lens and selection; direct entry uses permitted
   ancestors. If rendering needs a code change outside the approved slice,
   deliver the graph query and expected path with visual acceptance pending.
4. **Sprint 3 — Historical lifecycle and economics.** Keep historical diagrams,
   venture lifecycle gates and the Simulator's equations under their separate
   canonical owners. Reconcile evidence before connecting their graph views.
   A visual transition establishes neither economic execution nor settlement.
5. **Sprint 4 — Evidence closure.** Reconcile canonical documentation and ModLogs
   with attributed receipts and unresolved gaps. This current documentation-only
   reconciliation is authorized separately; it does not execute the later
   slices or replace Carbon's audit receipts.

Use [WSP_15](../../../WSP_framework/src/WSP_15_Module_Prioritization_Scoring_System.md)
for work priority independently of venture maturity, functionality, integration,
completeness and the separate Mall rescue score. Distinguish installed,
configured, callable, tested, observed running, fixture-only, inaccessible and
proposed evidence. Publication requires its own evidence; census inclusion does
not imply public exposure. Keep private PC references and receipts in architect
scope. Authenticated, revision-checked co-build mutation remains a later,
separately admitted capability.

The [documentation audit](https://github.com/FOUNDUPS/Foundups-Agent/blob/dc7c34aa6444aa1fc37de1217f99f0e75e4d2f0b/docs/audits/architecture/PFMALL_FRACTAL_DOCUMENTATION_AUDIT_20261119.md)
pins inspected main at `7432d31e5a68544d2bbab6715f02f64b0b5b6f85`. The local
`121c5066687c5ab7571ef52382e5d9c68494cc36` graph and HPC → AutoPost → Back result
are reported evidence, not independently recovered or rerun here. Live playback,
live Simulator wiring and the full Tools branch remain unproven by this edit.

## Single floating bottom dock — 012 clarification, 2026-11-18

**Scope update, 2026-11-21:** PFDOCK-20261121 and navigation contract section 14
now govern the dock across all FoundUps/fractal views and its Video preferences.
The layout requirements below remain; HPC-first qualification is sequencing,
not a restriction of the shared component to HPC.

**CHANGES_POC_ACCEPTANCE / SPECIFIED_NOT_IMPLEMENTED by this documentation slice.**
The current target is **main video -> video thumbnails/queue -> one floating
bottom search dock**, not search between the player and thumbnails. The dock
is anchored to the visible app viewport with safe-area/edge clearance; it is
not another row inside the scrolling queue. HPC qualifies the shared behavior
first in an isolated preview before promotion to other Mall consumers.

Reuse the existing dock, state, search, player and option-sheet owners. In one
floating item, retain left `+`, editable scoped search, and right microphone /
Red Dog controls. Exactly one search surface may be visible and focusable in
the active view. Transfer query and focus between browse/viewer without duplicate
docks or a new media session. Keep typing, dictation and open-menu controls
visible; input grows upward, and the dock clears the on-screen keyboard and
returns to its safe-area position when the keyboard closes. Reconcile existing
scroll visibility in its owner rather than adding a second controller.

The queue must be scrollable clear of the dock, including its last item. Keep
provider controls unobscured and modal dialogs above the dock. Test bottom
anchoring during scroll, narrow/rotated layouts, keyboard and transcript growth,
one-dock visibility, Back, query/selection and one-player continuity. Native
resident speech is not admitted by a Red Dog button or its placement.

The retained layout detail is [HPC H1F](../hpc/ROADMAP.md#h1f--single-floating-bottom-dock--012-clarification-2026-11-18);
current scope and behavior are owned by
[shared navigation section 14](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#14-shared-search-dock-and-video-preferences).
This supersedes earlier above-rail placement in PFWD-1B and the November 14
viewer reference. It does not revert the separately owned top-anchored phone
player, alter other FoundUps' admission, create a separate HPC runtime, waive
security checks, or claim a live deployment. Keep current runtime descriptions
in INTERFACE distinct from this planned acceptance change; reconcile them with
the actual implementation. Existing WSP 15 scoped-search planning remains 13/P1;
implementation and verification cost must be revalidated in its owned slice.

## HPC return navigation and deferred shared dock — 012 direction 2026-11-16

**Historical deferral:** PFDOCK-20261121 now supersedes the shared-dock deferral
in this dated slice. Preserve its separate return-navigation work and evidence.

**Vote/Contact navigation source candidate in PR #2411; release/device acceptance open.** The separate player-layout and new-artwork requirements remain specified. Reconcile [HPC H1](../hpc/ROADMAP.md#2026-11-16--return-navigation-concise-hpc-identity-and-changed-phone-acceptance) and the [navigation matrix](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#47-hpc-vote-and-contact-congress-return-navigation--012-request-2026-11-16) before the next owner slice. Main source inspected: `72a3182c70974f0523be91d5ce4bd32808d824bc`; existing probe draft [#2405](https://github.com/FOUNDUPS/Foundups-Agent/pull/2405) remains a separate playback baseline, not implementation of this navigation.

- Immediate: preserve the HPC -> existing Vote/Contact routes and add one whole top HPC banner link on **both** Vote and Call Your Congressperson returning to `https://hpc.foundups.com`. The animated portrait sits inside the same accessible anchor; no nested links. Distinct existing Red Dog navigation icons return to `https://play.foundups.com`.
- Reuse the existing illustrated Hasan portrait and Red Dog asset. Keep concise HPC identity, satire/non-affiliation disclosure, comfortable touch targets, keyboard focus, reduced-motion static fallback and no motion while hidden. Crown of thorns/optional halo adaptation requires actual reference inspection; it is not a completed asset.
- Preserve existing PWA/tile architecture, Vote/Contact source and Sites mirror owners, admission, forms and service-worker behavior. No conventional replacement page or Voice tenant. Extend existing route/browser fixtures for both complete return loops; source links alone do not verify live navigation.
- Existing playback slice: one shared top-anchored floating phone video above an independently scrolling grid, one deliberate selection tap, WikiTube transitions/queue and truthful provider failure states. This explicitly changes the earlier selected-tile placement acceptance without rebuilding the shell.
- Deferred in this historical slice, now required by PFDOCK-20261121: shared floating Red Dog and bottom FoundUps search dock across existing surfaces. Reuse the existing anchors/search/state owner, keep current controls usable, and avoid duplicate search or concierge controls. `https://play.foundups.com` is the intended public Mall; **144 FoundUps is a product target, not a measured current catalog**.

No production deployment, security change or merge authority is created by this specification. Owner delivery, source implementation, automated checks, staging/device navigation and release require separate receipts.

### Retained phone-lane checkpoints

The following dated records are preserved from source `2a65e7983acb489084cecf1229fcfd582f68f19b`.
Their source counts, earlier admission routes and earlier shared-dock deferrals
are historical observations. Current shared acceptance above and the v26
source/service boundaries govern where they differ; no Fractal runtime or
new member/editor authority follows from this content reconciliation.

## 2026-11-21 - v26 phone subset and deferred service phases

The v26 working candidate starts from `9b85e9cbb874b3720e453d3e3d3a3974dca53504`.
Preserve v25 as the frozen comparison. Historical v23-v25 results remain tied
to their recorded source; combined v26 tests, publication and device acceptance
are not closed by this documentation.

Reuse the existing catalog, player, state and bottom dock. Leading `+` exposes
Video Options and lazy Browse AI; trailing `+` retains contribution review.
Compact Play chrome, Hasan's `https://hasan4speaker.com/` banner link and a
separate Play Mall return are source changes awaiting combined qualification.
Require one visible dock, unobscured native controls, fully hidden playback
pause, scroll clearance, orientation/return and desktop regression checks.
The [member roadmap](../../../public/member/ROADMAP.md) owns the phone details.

Browse AI is a separate phase: explicit confirmation of one pinned 41-byte
WASM addition test. Approved AI model/runtime choices remain empty. No model
preload, reload or cloud fallback; API detection does not qualify WebGPU or a
physical Safari/PWA environment.

Graph revision `22374b` is not integrated. Existing public discovery and
sign-in/invite checks are not a graph-depth ACL or writer. Depth-specific
access and new writer actions stay unavailable/fail closed until the backend
verifies membership, editor scope and resource. Add FoundUp/Add Video currently
restore review and safe return only, with submission unavailable.

Paid access/usage is proposed. An enabled service requires real entitlement,
payment/settlement, delivery, expiry/refund and operational cost evidence; no
price, charge flow or subscription grant is introduced here. Next: independent
combined-source/CI checks, isolated HTTPS/worker parity, then real-provider and
physical iPhone Safari/installed-PWA tests on Wi-Fi and cellular.

## v23 source qualification checkpoint

Root-shell preservation repair: obsolete root caches now retire within their
numeric namespace (v2); the absent legacy sign-in opener is optional. Existing
Member state and player sources are retained. The added cache/gateway controls
pass 29 VM cases; 201 affected pytest cases pass, including that wrapper. Local
source evidence does not clear the separate publication or physical-device gates.

The combined implementation now passes 278 targeted pytest cases (one native
junction case skipped), 15 pager and 26 cache/state Node scenarios, 92 public
TV assertions across Chromium/WebKit, 18 delayed-queue/gesture cases, four HPC
policy groups, four card/entity/OSP groups including 144-card far restoration,
and two entry groups. Suites overlap; do not sum these as unique tests. Source
hashes are in the run receipts. Push, draft PR, preview parity and hosted CI
are separate release receipts; physical Safari/PWA remains a human gate.


## 2026-11-16 - Current native/local reconciliation; combined qualification pending

This current reconciliation supersedes conflicting counts, uncommitted-slice
descriptions and hidden-audio expectations in the dated history below. Preserve
local commits `fe9e9afe4fd94e23ce027e7ae125ced075b53ba6`,
`bfcd7d0de721288260fafcadc9fd71bcc1bb0485`,
`ae13094dece4d8f88bf8b4d903a0148d9f035979`,
`fec27dfd7878c32ff76a7886b54f339c9230263d` and
`773e9a23deb7ea9400fa0e2450f0dcd390e4092e`. Native source advanced separately
to `155a89c281c06d84776a7f5f6ea718bd382f0395`; its owner reports a published
Build v22 preview, with delivered-asset/service-worker parity still unverified.
Merge checkpoint `a12414e0b478aa40de7e7c8ad64561fd2b3c78b8` retains parents
`773e9a2...` and `155a89c...`. TV/pinch and pager changes continue in the working
tree; Build v23 is intended, pending final combined-source tests and parity.

The combined catalog has **17 metadata records: 14 canonical mappings, two
source records and one House project candidate** (native 16 plus retained
House candidate). This is not a finalized FoundUp count. Earlier 16-record
fixtures and the intermediate 20-card source are historical. The 144 target
remains capacity only. Preserve stable source/video IDs, approved canonical
aliases and truthful readiness. Vote/Ballots (`voteballots`), Trade (`trade`),
MAGADOOM (`magadoom_001`) and native `kids_episodes` reconciliation do not claim
launched applications. Canonical entry retains the existing Member Portal,
sign-in/invite-code doorway; sources and candidates have no fabricated entry.

Retain the whole HPC banner/build/Voice behavior, native FoundUps logo/LN badge,
accessible OSP/About/Back card faces and dismissal/focus restoration, phone
portrait patch-loading, one shared visible player, hidden/tucked pause and late
provider-event guards. Scoped-TV/pinch, bounded network metadata/video paging,
generated-page parity and their combined state/cache integration are in progress,
not qualified by earlier selected browser, pytest or Node passes. Keep the
actual before/after obligations and new acceptance in the
[regression matrix](../docs/PFMALL_V22_REGRESSION_MATRIX.md); extend existing
test owners and bind final results to the exact combined head.

FoundUps House remains a discoverable PROJECT CANDIDATE with null canonical
identity and the pinned [public opportunity model](../docs/PFMALL_OPPORTUNITY_INSTANCE_MODEL.md).
No first-House public record or disclosure permission was verified. Do not add
address, location or availability, alias it to Move2Japan, or claim working
Join/add-House publishing. Recover the existing owner's approved public record;
generic account admission does not create a house.

The verified refresh -> channel-puller -> YouTube `search.list`/500-related
limitation is an investigation lead, not a diagnosis of the current catalog.
Inspect the actual selected source, endpoint, arguments and pagination evidence
before changing it. The registry blob `c69d0c4eb8e2e2afdcadd251dd7b81927f92d5db`
is unchanged between base `72a3182...` and native `155a89c...`; its 14 public
entries among 21 typed records is a different classification from this metadata
catalog and does not finalize ecosystem inventory.

Separate read-only Opus audit `fc022313-7249-4b5d-a400-8a45b76624d6` has a launch
receipt, actual `Orchestrator(Carbon)` selection, a three-worker maximum and a
20-minute initial phase. Launch is not an inventory result or verified native
worker dispatch. Mall continuation owner `6afa1ef7-5690-8191-8b7e-4e268558d037`
retains implementation; JHR owner `6afafaaa-ffd4-8191-9609-617214655009` retains
research/publication. The launch receipt's parent relay packets are prepared;
delivery/acknowledgment and JHR's current canonical publication revision are not
verified here. See the matrix for source revisions and hold boundaries.

Final combined QA, preview parity, push/draft-PR/CI and production delivery are
separate gates. No production deployment or main merge is established here.
Structured physical iPhone Safari/installed-PWA QA remains incomplete; retain
012's reported VPN-on challenge and VPN-off playback without inventing numeric
media-time telemetry or attributing provider authentication to Clerk.

## 2026-11-16 - Build v22 direct continuation and policy qualification

012 explicitly authorized the existing v21 continuation through tests, push,
draft PR and isolated preview. WSP 110 section 2.1 principal handoff records
previous owner `pfmall-truth-author`, accepting direct Codex continuation,
expected native head `1b5b77323325b855faf25d4a04ba3e671462084e`, and preserved
header/entity commits `fe9e9afe4fd94e23ce027e7ae125ced075b53ba6` and
`bfcd7d0de721288260fafcadc9fd71bcc1bb0485`. No exclusive lease or native-agent
ACK is invented. Recheck head and all working state before ff-only native
integration and use a guarded same-branch push. No production deploy or merge.

The v21 hidden-player release defect described below is repaired in the v22
source candidate: tuck/dismiss/document hide pause playback and cancel loading,
start and recovery timers. Closed/tucked/hidden/offscreen stages cannot start;
late READY/PLAYING/ENDED/error/recovery callbacks enforce that boundary. Untuck
keeps the same iframe paused for explicit visible Play. Scripted playback
retains the 200 x 200 stage and more-than-half-visible gate; continuous partial
visibility is not redefined as a universal 50-percent pause rule. One stage
observer reuses the central pause helper; chrome timers remain separate.
Generic third-party iframe and opacity-only hiding are outside this YouTube fix.

Build label, shell cache and versioned assets move together to v22. Existing
browser fixtures now reject hidden audio rather than certifying it. Controlled
Chromium/WebKit player-policy and header/entity runners pass, including pending
WikiTube recovery cancellation, same-frame manual return, provider error
taxonomy, rotation and exact far-scroll restoration. Targeted pytest: 209 pass;
direct Node state/cache VM: 24 pass (overlaps its pytest wrapper). These are
source/fixture results, not real YouTube or physical iPhone acceptance.

See [before/after regression matrix](../docs/PFMALL_V22_REGRESSION_MATRIX.md)
for preserved routes, actions, gestures and explicit acceptance changes.
Native integration, remote push/PR/checks and fresh preview parity are separate
receipts. Physical Safari/PWA on Wi-Fi/cellular remains unexecuted as a structured
matrix. Principal-reported VPN-off playback is retained without invented numeric
telemetry. WSP 22, 50, 71, 91, 97 and 110 apply.

## 2026-11-16 - Bounded public portrait/entity loading sprint

FITS_POC for public discovery; CHANGES_POC_ACCEPTANCE for portrait entity
layout and the separately specified visible top-floating player. Start with
the [HPC banner and Vote reconciliation](../hpc/ROADMAP.md), then the small
public grid candidate. Do not rewrite the shell or create a parallel page.

- `play.foundups.com` remains the intended public Mall; browsing is public,
  then FoundUp entry uses the existing `foundups.com` Clerk + invite-code
  admission and return path. No account authority comes from the grid.
- Reuse HPC-style portrait tiles with the real FoundUp name centered. The
  source catalog currently contains 16 records. 144 is the product capacity
  target, not present inventory, 144 invented entities or 144 videos.
- The candidate opts only the public top-level entity grid into the
  existing six-item IntersectionObserver / manual Load More mechanism.
  Append DOM and thumbnail requests near the viewport; preserve stable IDs,
  search/reset, saved scroll and expanded-lane return. Ordinary category
  rows, grouped products and expanded video fields retain their own modes.
- This is incremental append, not full virtualization. The existing small
  metadata catalog is still fetched once; generic `loadTileContent()` alone
  is only a quality-state hook. Do not claim server catalog pagination or
  measured live performance from its presence.
- Evaluate later adaptive batches with viewport demand, actual render time,
  DOM/request/byte counts and device/data-saving signals. Network ping alone
  does not establish usable capacity. 144-entry automated capacity fixtures
  must remain test-only, with bounded local thumbnails and no admission.
- Keep roadmap, ModLog, source revision and test receipts together. Native
  owner integration, cache-generation promotion, independent exact-head
  review and authorized release remain separate from a local candidate.

Historical release blocker on native v21: it fully hid the tucked YouTube player while
audio continues and `canStartYouTube()` bypasses visibility when tucked.
The existing player owner must pause fully hidden/dismissed playback and
remove that bypass before release. See [HPC acceptance](../hpc/ROADMAP.md).
Public player/search/queue changes and tests of other creators follow as
separate focused slices. The shared-dock deferral in this historical record is
superseded by PFDOCK-20261121 above. Physical iPhone Safari/PWA and network
gates remain explicit.

<!-- Native 155a89c historical record; reconciled acceptance and fresh checks supersede conflicting counts, ticker and hidden-playback claims. -->
## Canonical Catalog, OSP Tile Flip & Phone Patch-Load (Build v22) — 2026-11-16

- Added `"trading"` to `VALID_CATEGORIES`, consolidated `linkedin_*` pseudo-tiles into header/About/`linkedin_url` links, reconciled `voteballots`, `trade`, `magadoom_001`, and `kids_episodes` from `foundup_registry.json`, grounded `foundups.com` `#foundupTicker` in real catalog length, added WSP 109 `Outcome · Solution · Pain` tile turn-over on hover-hold / long-press, and enabled phone viewport DOM + poster patch-loading under `Build v22` (`pfmall-member-v22`).

## Manifest & Catalog Truth Reconciliation (Build v19) — 2026-11-16

- Repaired all four previously invalid `foundup_manifest.json` declarations (`detect_ai`, `eduit`, `shield`, `holoindex_prod_01`), added `"infrastructure"` to `VALID_CATEGORIES`, and hardened null-coalescing in `load_manifest()` so `PfmallShell().boot()` loads 12/12 workspace manifests with zero warnings.
- Registered `eduit` in `foundup_registry.json`, unified `autopost` URLs, added `esingularity_001` to `mall-video-catalog.json`, reconciled `gotjunk_001` and `holoindex_prod_01`, normalized video durations/timestamps, and reconciled all 752 `pfmall` and 1531 `public/member` Python test cases plus 6 Node VM suites under `Build v19` (`pfmall-member-v19`).

## Real HTTP serving qualification — 2026-10-26

Allocate a minimal optional Uvicorn profile and three test-first actual-process
loopback cases around the existing factory/verifier. No custom launcher. Preserve
all814 ASGI/mapper cases; pin and inspect the separately resolved inventory before
promotion. Resource flags and process cleanup do not prove OS limits or graceful
shutdown. Next qualify a minimal Linux container with real import/static closure,
then cloud policy/limits, actual member identity and browser wiring. The six existing
Node functions and shared ignored source remain outside this serving change.

## Isolated proposal host bootstrap candidate — 2026-10-26

The source candidate supplies a separate ASGI factory around the existing draft
handler and verifier, with explicit bounded server policy loading and per-app
policy. Only proposal and minimal health routes are exposed. Local814 cases pass,
including all786 originals and28 test-first host cases; independent/publication
review remains required. This is not a deployed host or live Clerk qualification.
Next serving layer: package/qualify the actual server and minimal source closure,
then administer policy/cloud limits and prove a real session before browser wiring.
Keep the existing six Node functions and shared ignored source untouched.

## Authenticated member draft component — 2026-10-26

Locally implemented under15/P1 allocation: explicitly configured Clerk bearer
verification at `POST /pfmall/proposals`, delegated to the existing genesis
preflight/mapper. Default503; no client flags/cookies/UID authority. Qualification
and publication are tracked in tests/TestModLog and the dedicated PR. This is
not a deployed public claim host or durable project admission.

Next: bind independently administered provider/issuer/origin/public key and prove
one real member session in the selected deployed host; define current-session/
revocation and abuse policy. Then issue a fresh repository challenge and persist
its consumption plus immutable receipt atomically in the selected intake owner.
Preserve draft versus membership/claim/issuer/work/token authority separation.
Do not attach an inactive browser form or infer live authority from offline RSA.

## FX1 public discovery — 2026-10-25

- Implemented locally: homepage FX navigation to the existing public `/f/`
  renderer, explicit declared-ticker framing and optional symbol search. No
  registry, member catalog, router or trading surface is created.
- Existing route/gateway test owners pass; details and limits are in
  [tests/TestModLog.md](tests/TestModLog.md). Browser/deployment acceptance,
  external project admission/claims, token confirmation and venue/liquidity
  remain independent future layers.

## Current baseline

- Implemented: manifest discovery/validation, catalog and tile projection,
  route resolution, optional advisory overlays, a read-only Python/FastAPI
  surface, static shell UI, member catalog export, presentation policy, and
  verification-gap guarding.
- Implemented in `public/member/`: admitted-member PWA, video Mall,
  shell-local FAQ concierge, and bounded browser control dispatcher.
- Not implemented: authenticated resident RedDog conversation adapter,
  browser-to-OpenClaw policy admission, or browser-to-Hermes execution.
- Specified only (updated 2026-10-18): AutoPost Live mode, general creator
  live-session adapter and provider-confirmed live catalog projection. External
  AutoPost already implements browser capture/recorded-file upload; continuous
  streaming and durable live control remain unimplemented.

## Private item capture — 2026-10-23

012's current goal is AutoPost clothing photographs grouped into items inside
the shared Mall. Public Shop presentation remains undecided; the default is
private local capture followed by an authenticated, scoped attachment. Read
[AUTOPOST_ITEM_CAPTURE_HANDOFF.md](AUTOPOST_ITEM_CAPTURE_HANDOFF.md) and the
[external AutoPost roadmap](https://github.com/FOUNDUPS/autopost/blob/main/ROADMAP.md).

- [x] C0: inspect current owners, specify local item-photo types and private
  handoff, correct stale AutoPost status, attach documentation/navigation.
- [x] Repair bounded request-prefix/clothing aliases in the existing member
  matcher; retain unsupported constraints and grouped-domain command refusal.
- [ ] C1: implement AutoPost's item grouping/review and draft persistence using
  its existing media repository; prove two items, reload, missing/duplicate
  originals, temporary fallback and late/disabled AI behavior.
- [ ] C2: implement the authenticated shared media/private item adapter with
  verified principal/FoundUp scope, remote-byte checks, idempotent revisions,
  conflict handling and truthful durable acknowledgment.
- [ ] C3: connect permitted garment records to the existing grouped Mall field;
  prove cross-owner denial, media access, revocation and navigation parity.
- [ ] C4: decide public/invited-vendor visibility separately, then prove the
  corresponding authorization, review and media-cache boundaries.
- [ ] C5: independently implement sourcing/quote/order/fulfillment/settlement.

C0 is a contract and discovery repair, not working capture-to-Mall delivery.
GetK #802 remains an unmerged comparison source with a public-listing default;
do not merge or publish it as a shortcut. No new camera, identity/blob store,
Shop website, public catalog entry or WRE execution service is needed for C1.
Existing public GotJunk discovery remains unchanged. Runtime/provider choice,
deployment and physical-phone acceptance require their own evidence.

## P1 — Mobile creator studio: evidence before implementation

**WSP 15 documentation slice score:** complexity 2 + importance 4 + deferability
4 + impact 4 = **14 / P1**. This is a bounded planning priority, not a runtime
allocation or a reprioritization of the existing P0 repair.

Goal: one authorized creator selects Live in AutoPost, starts a YouTube show, appears in
Play from provider-confirmed evidence, recovers from tested interruptions, ends
explicitly and starts a later event with the same valid input. The next agent
must consume the [contract](../docs/mobile_studio/PFMALL_MOBILE_STUDIO_CONTRACT.md),
[API register](../docs/mobile_studio/PFMALL_CREATOR_LIVE_API_CONSTRAINTS.md) and
[machine outcome](../docs/mobile_studio/mobile_studio_outcome.v1.json).

| Slice | Work and promotion evidence | Status |
|---|---|---|
| MS0 | Research source/API constraints and AutoPost ownership; record pain, reuse, obstacles and AC01–AC11 | Documentation delivered; 2026-10-18 external-owner correction |
| MS1 | Scope creator/channel OAuth; create/bind/start/end and reusable-input adapter; prove AC01–AC04 | Planned; actual project/channel checks and admission required |
| MS2 | AutoPost media adapter: MS2A foreground WebRTC/relay proof (AC10–AC11); MS2B measured continuity and browser/native choice (AC05–AC06) | Planned; phone, control profile, relay, codec and lifecycle evidence required |
| MS3 | Project fresh permitted live state into Play; test embed/watch fallback and AC07–AC08 | Planned; depends on secure service and mobile spike |
| MS4 | Production OAuth/quota, data retention, reconnect/runbook and AC09 | Planned; release and operational evidence required |
| MS5 | Second OS, richer scenes, OBS integration, multistream, guests and independent paid services | Deferred; each needs its own measured case and contract |

The [external AutoPost Phase 4B](https://github.com/FOUNDUPS/autopost/blob/main/ROADMAP.md#phase-4b--autopost-live-mode-planned)
owns the product increments. MS2A proves one foreground camera/mic route for
10 minutes with AI disabled and A/V observed in remote YouTube playback. It may
be separately admitted after MS0 and verified attended-control, exact destination
and relay-admission checks, before durable MS1 completion. Integrated MS2
promotion requires completed MS1, MS2A and MS2B; MS3 retains its MS1/MS2 gates.
The current browser OAuth can support that bounded proof, but durable
machine-to-machine recovery still needs the shared service.
Preserve ordinary capture gestures and four primary Options tabs. Basic Live
does not depend on Lick enrollment, receipt accounting or memberships.

Start with a separately admitted MS1 control slice or MS2A attended feasibility
slice after rechecking current main, related PRs and the selected prerequisites.
Documentation completion is not live-streaming, device, deployment,
membership or payout evidence. Each implementation PR updates the affected
README, INTERFACE, ROADMAP and ModLog before promotion. Keep unrelated roadmap
priorities and active member-runtime PRs intact.

## P0 — Tier-0 retrieval repair

- [x] Add root `README.md` and `INTERFACE.md` with current authority truth.
- [x] Add a real-repository Holo regression for the registered PFMall module.
- [ ] After merge, rebuild and activate one exact-main Holo generation, then
  prove an owner query is `CURRENT`, gap-free, read-only, and digest-stable.

## P1 — Resident RedDog adapter

- [ ] Bind the Mall client to the authenticated resident conversation ingress;
  do not treat `pfmall-control-dispatcher.js` as that transport.
- [ ] Define durable replay/idempotency and new-conversation creation before
  any mutation-bearing request is admitted.
- [ ] Translate only bounded, authenticated RedDog projections into existing
  Mall presentation commands.
- [ ] Preserve OpenClaw as policy/control supervisor, WRE as execution and
  verification authority, and Hermes as a bounded admitted leaf worker; none
  of those authorities belongs in the browser.

## P1 — Runtime convergence and deployment hardening

- [ ] Resolve the inherited original pre-rebase `f06ca1f` module-suite
  baseline: 19 failing node IDs / 588 passing. The failures cover catalog
  enum/projection drift, stale member-entry/concierge expectations, a
  hard-coded `O:` fixture, and absent tracked media directories. This Tier-0
  slice reproduced all 19 at that baseline and does not repair or quarantine
  them. Its exact post-#1538 Git parent is `69b7f073`.
- [ ] Reconcile the Python catalog projection and `public/member/` catalog
  generation so one canonical source owns each field.
- [ ] Put authentication/rate limits in front of the FastAPI surface before any
  production exposure containing non-public data.
- [ ] Convert aspirational isolation/sentinel clauses into implemented,
  evidence-backed gates one bounded layer at a time.

## P2 — Structural remediation

- [ ] Plan a separate, import-compatible migration from flat root Python files
  to `src/` per WSP 49.
- [ ] Add module-local dependency and memory contracts per WSP 12/60.
- [ ] Run FMAS and complete dependency/import analysis before any move. No
  deletion or broad restructuring is part of the Tier-0 repair.


## Shared responsive discovery — 2026-10-18

- Implemented in this PR: responsive category tracks, vertical category browsing,
  horizontal touch/drag/button navigation, local row position restore, and one
  catalog query API shared by RedDog text controls and the existing dispatcher.
- Preserve the common shell for creator, housing, vehicle, clothing and other
  catalog projections. Add real metadata/adapters under existing catalog ownership;
  no independent per-FoundUp browsing app is required.
- Next: paged catalog provider and DOM virtualization with measured large-catalog
  performance; current rows render the loaded catalog and are not infinite ingestion.
- Next: authenticated resident RedDog conversation/voice adapter (existing admission
  plan above), calling the same bounded search/projection APIs.
- Next: explicit, revocable principal-scoped preferences and transparent ranking;
  `creator === '012'` personal scope is not digital mapping or recommendation.
- Next: device Safari/pinch/accessibility verification, provider-confirmed live tiles,
  independent supporter benefits/follow persistence and controlled muted previews.
  Six simultaneous autoplay streams are not required for responsive browsing.

## Responsive HPC PoC — shared WikiTube theater and phone grid (2026-11-11; acceptance open)

012's clarified PoC requires **one shared Mall with two responsive presentations**.
The current dock target is a centered desktop main video, a horizontal thumbnail
queue beneath it, and one viewport-bottom floating search dock below the queue.
Phone keeps its compact grid and one thumb-accessible floating dock. This is not
permission to build another HPC shell, change every FoundUp's layout, or call a
density-only patch complete. The detailed contract and planning allocation are in
[HPC H1](../hpc/ROADMAP.md#h1--responsive-wikitube-style-discovery-and-shared-thumb-dock-specified-012-request-2026-11-11);
H1F explicitly supersedes the former above-queue search order.

### Required planning gate

Before another product/build mutation, reconcile the current root/module roadmaps,
owning INTERFACE, actual code, tests and active PRs with the request. Record its
stage, owner, fit/drift decision, superseded requirement, acceptance and recovery
path. Apply the existing [strategic diligence skill](../../ai_intelligence/ai_overseer/skillz/strategic_diligence_gate/SKILLz.md)
for cross-module/high-impact decisions; do not create a duplicate build skill.

WSP 97 section 1.2.1 asks **Do I need it? Can I afford it? Can I live without it
now?** These questions project WSP 15's C + I + D + Impact scoring. WSP 30, not
WSP 15 alone, supplies staged build orchestration. Record scores and verification
cost before implementation; no unauthenticated planning record grants execution
or merge authority. H1 records documentation 14/P1, responsive repair 17/P0, and
scoped search 13/P1, with rationale. These are task-scoped planning priorities,
not reprioritization of unrelated system work.

### Reuse and current gaps

- Inspect `public/member/` field, player, existing theater/queue rendering,
  scoped catalog, query and state APIs before proposing markup or another player.
  WikiTube TV source/history remains a retrieval target, not a verified current
  integration. Do not repeat an unsourced historical deployment address.
- PR #2357 used three columns at every width. The original CSS-only #2359
  draft reproduced a six-column display with three-column player placement.
  The merged #2359 repair mounts the existing stage and queue as a desktop
  theater and preserves the phone layout and shared media session.
- Desktop requests first-video startup playback and sequential queue advancement.
  Preserve provider controls, one active player, and truthful blocked-autoplay
  recovery. A thumbnail, iframe load or API availability flag is not playback.
- CHANGES_POC_ACCEPTANCE (012, 2026-11-16): phone tile selection requests playback
  in one top-anchored floating player above the independently scrolling grid.
  This supersedes selected-tile/original-row placement. Preserve the existing
  media session, WikiTube transitions/queue, query, scroll, focus and close/back
  recovery; measure actual media-time advancement and keep controls outside the
  provider rectangle. Current selected-tile runtime is not acceptance of this target.
- Scoped search repopulates the existing queue/field. It supersedes hidden-search
  presentation only within the active permitted catalog; global/remote search is
  later work and never bypasses authorization.

### Ordered slices and acceptance

| Slice | Stage / work | Promotion evidence |
| --- | --- | --- |
| PFWD-0 | Reconcile current owners, source history and acceptance | Roadmap/contract references, source SHAs, existing-test inventory and bounded recovery plan; documentation is not runtime success. |
| PFWD-1A | PoC: desktop theater plus top-anchored phone player/grid | Correct desktop and revised phone composition, one-tap selection into one iframe/audio session, independently scrolling grid, advancing media time, WikiTube queue/transitions, close/back/original-ID return, resize/rotation and other-FoundUp regressions. |
| PFWD-1B | PoC: single floating bottom search dock | Main video, thumbnails, then one viewport-bottom dock; phone thumb access, scoped install identity and optional local dictation. Verify exactly one visible/focusable dock, bottom anchoring on scroll, keyboard/safe-area clearance, query retention, no results, queue advancement and standalone launch. |
| PFWD-1C | PoC entry and membership | Dedicated public HPC host, invited FoundUps member access and scoped sign-in return. Verify each entry independently. |
| PFWD-2 | Prototype: resident speech and agent controls | Red Dog hold-to-talk via authenticated resident ingress, admitted device-compatible selection, cancellation, permission denial and bounded action receipts. |
| PFWD-3 | Prototype: AutoPost handoff | Existing capture owner, explicit permission, approved route/origin and return state; no copied camera stack. |
| PFWD-4 | MVP hardening | Measured large-catalog performance, privacy/abuse review, provider/device recovery and release evidence beyond the PoC acceptance matrix. |

Do not defer ordinary desktop/phone playback verification to PFWD-4: it is a
PFWD-1 PoC acceptance gate. Extend the existing browser fixtures; phone emulation
is not physical iPhone standalone evidence. Preserve shared search, channel
expansion, protected operations and other projections.

HPC is the first scoped phone dock consumer. The left `+` opens Home,
disclosure and device-model availability. The search mic supports local
recognition when available or opens the input for keyboard dictation. The
right Red Dog button opens the public briefing in the inspected runtime. The
2026-11-16 adjacent-surface return icon instead targets the Mall; do not change
ordinary Mall concierge semantics globally. Resident hold-to-talk and
actual model loading belong to PFWD-2. AutoPost capture belongs to PFWD-3.

The existing [media incident](MEDIA_PLAYBACK_INCIDENT_HPC.md) owns provider-error,
bot-challenge, origin/referrer and availability evidence. Fix application defects
without inventing authentication bypasses or claiming an unobserved iPhone pass.
Report commit, qualified merge, main verification, deployment and PC sync as
separate outcomes. This roadmap/skill update changes no runtime or live site.

## Desktop poster browsing PoC

012's desktop reference calls for a dense wall of mixed FoundUp cards and
a full viewer with WikiTube-style playback. This section covers the
ordinary invited Mall. HPC's scoped desktop theater and phone grid use
[H1 acceptance](../hpc/ROADMAP.md).

The [navigation contract](../docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#46-desktop-poster-browsing)
maps the member entry, tile field, state, quick view and full player owners.

1. **Implemented.** Use the existing grid on fresh wide fine-pointer entry.
   Restore saved layout and position through the existing state owner.
   Video lanes, app cards, repositories and services use the same catalog.
2. **Implemented.** Open the shared full player from video posters. Keep
   one active player with the selected lane's queue and provider controls.
   Close returns to the selected tile. Card selection opens quick view and
   listings use their detail view.
3. **Specified.** Qualify muted hover for a rights-cleared first-party clip in a separate
   test. Start with one preview and measure playback requests and bytes.
   The [media contract](../docs/PFMALL_MEDIA_DELIVERY_CONTRACT.md#84-desktop-previews-and-bandwidth)
   defines the provider viewport and preview constraints.

The desktop browse slice is WSP 15 priority 13/P1 (C2, I4, D3, Impact4).
The [member browser test](../../../public/member/tests/README.md#member-poster-grid)
covers fresh and saved layout, mixed card selection, keyboard and Ctrl+wheel
navigation, one active player, focus and scroll return, and provider dimensions.
Release qualification requires a real invited session and a deployed asset match.

### WikiTube search and Play hostname

The [WikiTube archive](https://docs.google.com/document/d/1XzJDkZWsXbHHaDAsNT3zhFo-Nu3t579PE1niPQ9kEzw/edit)
describes putting search by the queue, keeping a playing video, and starting
the first result when idle. The [2010 mockups](https://drive.google.com/open?id=0B5a_mx1oJTbONDg3NWZhNDYtZWIwMy00MTQwLTk0M2YtZmNiYjYzN2M3ZWFl)
show the main player and thumbnail rail. The 2026-11-14 request placed search
above the rail; that placement is historical and is now superseded by the
2026-11-18 single floating bottom dock below the thumbnails. Preserve the
existing invited Mall scope and shared search/queue implementation.

| Slice | WSP 15 | Owner and acceptance |
| --- | --- | --- |
| PoC dock | 14/P1 (C3, I4, D3, Impact4) | Use the existing catalog and queue matching with the current single floating bottom-dock order. Check search without reloading active media, local dictation fallback, menu dismissal, Red Dog and AutoPost handoff, and no overlap with provider controls. |
| PoC tile playback | 15/P1 (C4, I4, D3, Impact4) | Play in the selected desktop tile using the shared player. Keep the separate full-view action, one iframe, provider dimensions, and original-card return. Use fixture and real-provider evidence. |
| Play entry | 13/P1 (C3, I4, D3, Impact3) | Bind `play.foundups.com` to the existing Hosting site as the open guest p.fMALL discovery landing for all FoundUps (mirroring `hpc.foundups.com` without auth gates for browsing/playback). Entering any FoundUp passes through the `foundups.com` Member Portal (`https://foundups.com/member/?enter={foundup_id}` -> Clerk + invite + `@username`). Qualify DNS, TLS, open guest browse, and member portal handoff independently. |
| PFWD-2/3 | Later stage | Device model selection needs an admitted runtime and measured device support. Plan mode and plugins need an authorized Red Dog contract. AutoPost keeps capture and private attachment ownership. |

The options menu opens the deployed AutoPost app listed on its
[repository](https://github.com/FOUNDUPS/autopost). The existing public
directory has no AutoPost record. The custom AutoPost hostname timed out
in the release check, while the owner-listed app returned HTTP 200.

The PoC supersedes desktop poster click-to-fullscreen. Click requests in-tile
playback and the separate fullscreen action opens the WikiTube-style viewer.
Hover retains the poster affordance. A first-party muted hover clip still
requires media and bandwidth evidence. Roll back the scoped shell changes as
one slice if the browser or admission gates regress. The apex member path
remains available during domain qualification.

#### Phone viewer and foreground input

012's November 14 follow-up extended PFWD-1B to the phone's expanded viewer.
The current target order is video, horizontally scrollable queue, then the
single floating bottom dock. Keep it anchored to the visible viewport rather
than scrolling with the queue. Search changes the queue while the active clip
continues. Outside the viewer, preserve the existing selected-card behavior
and the separately owned top-anchored HPC player work. The expand control
keeps the same player mounted. HPC retains its grid and registered scope.

| Slice | WSP 15 | Decision and acceptance |
| --- | --- | --- |
| PFWD-1B phone viewer | 15/P1 (C4, I4, D3, Impact4) | Extend the shared player and tests from `510079b91`. Check one iframe, horizontal touch scrolling, query and keyboard behavior, tile return, the minimum provider viewport, and existing product routes. |
| PFWD-1B foreground dictation | 13/P1 (C3, I4, D3, Impact3) | Reuse local browser dictation on the mic or a deliberate Red Dog hold. Release or the square finishes the current utterance. Cancel on navigation or loss of visibility. Keep the transcript editable in the current search. The plus button or an upward swipe on it opens options. |
| PFWD-1B phone reference refinement | 13/P1 (C3, I4, D3, Impact3) | One viewport-bottom floating dock in scoped browse, invited browse and the expanded viewer, below any video queue. Plus opens upward; longer text grows upward; Stop uses the existing Red Dog slot during dictation. Test one visible/focusable dock, query retention, keyboard/safe-area clearance, dismissal, scroll, rotation and provider continuity. |
| PFWD-1B build identification | 12/P2 (C2, I4, D3, Impact3) | Show the loaded build beside the scoped topic and in the shared plus menu. Check the phone and desktop labels against the service worker generation during release testing. |
| PFWD-2 resident speech and browser AI | Later stage | Admit the resident conversation transport and use AI Gateway capability results for model choice. Verify a phone's support and resource use before offering a download or an available model. A visible foreground recording session, Stop, and review before sharing are separate acceptance criteria. |

Chrome's [built-in model requirements](https://developer.chrome.com/docs/ai/get-started#required-hardware)
currently exclude Android and iOS for its foundation-model APIs. A browser
model picker remains pending an admitted runtime and a measured mobile
option. A PWA can capture foreground audio with permission, but the
[Red Dog contract](../../../public/member/RED_DOG_DIGITAL_TWIN_CONTRACT.md)
has no resident voice transport. Leave ambient listening and automatic
learning out of the PoC. A later foreground hands-free session needs
explicit start, visible listening state, a stop action, an expiry, and
no implicit recording retention. AutoPost remains the capture owner.
Camera and photos open AutoPost where that handoff is offered. Files,
plugins and Plan mode from the November 14 reference remain PFWD-2/3
work with their existing owners.

The regression fixture checks the shared phone and desktop compositions.
Physical Safari, Home Screen playback and keyboard behavior, and live
invited admission remain separate release gates. Roll back the shared
dock, tile presentation and matching service-worker generation together.


## Discovery-first follow-up - current 012 direction; count remains unresolved

Do not equate video/source lanes with independently constituted FoundUps.
Canonical typed registry records, public project cards, creator/source channels,
components and artifacts are distinct. Personal LinkedIn channels do not add
FoundUps. Keep 144 as target capacity and use truthful stage labels; final
classification may follow public discovery. No hidden record is exposed by
this direction. Approved current additions are the existing public records
Vote (`voteballots`), Trade (`trade`) and MAGADOOM (`magadoom_001`). Preserve
the existing Member Portal/sign-in/code doorway and unfinished-stage disclosure.
Investigate Vote/Ballots/Voice/Action/linked HPC relationships rather than minting
five entities. EDUIT is the confirmed spelling.

012 also explicitly requests a discoverable FoundUps House project. The existing
opportunity model describes it but does not register or implement it; no first
House public record or publisher endpoint has been verified. Do not alias it
to Move2Japan or a Fukui listing. A candidate card can explain the intended
find-houses/Join-to-add-House experience with canonical identity unresolved,
no address/availability/private details and no functional Join claim. Recover
012's first-House owner record and approved public projection before listing it.

Publishing is 012's FoundUp concept for a shared automated publishing/social
engine serving THA, Books of Un/Dao/Du, papers and future cartoons. Investigate
and reuse existing publishing/AutoPost owners before claiming capability or
registering outputs as separate entities. Foundups-Earth is a repository-backed
foundation/extraction candidate; its alias to 'Geo World' is unproved. Do not
confuse it with GEOZE or publish that alias as established.

Next coherent interaction slice: selecting a video-backed project replaces the
all-Mall field with that project's videos and scoped sequential queue. Reuse
the current field/player/theater and gesture owners: phone player floats above
the grid; desktop retains theater/rail; pinch out enters the selected view and
pinch in/accessible Back returns to Mall with state. Preserve browser zoom and
native YouTube controls. Popular sorting requires actual recorded metrics;
otherwise label the order honestly. Bounded viewport NETWORK fetching as well
as DOM rendering is required: current complete nested video-catalog download
does not satisfy that new acceptance. Qualify queue continuation across pages.

Deferred opus/investor artifact discovery uses this Mall, not a second archive,
site, swarm or new public category system. First inventory and permission-classify
existing ventures, components, papers, publications and demos separately from
parent FoundUp and lifecycle. Each record needs canonical source/revision,
provenance, verified public URL or private/unverified access, approval/publication
status, owner and verification time; deduplicate aliases and editions. Use a
public allowlist only: no raw Brain/Memex, private drafts or contacts.

Second project only verified public metadata into existing portrait cards and
loaded-catalog search. Later authenticated retrieval requires tenant isolation,
revocation and negative tests. Authenticated resident RedDog ingress is not
implemented; public HoloIndex is distinct from internal retrieval infrastructure.
Do not claim deployed voice search or memory access. The existing JHR owner
`6afafaaa-ffd4-8191-9609-617214655009` owns publication archive/orchestration;
link its canonical records instead of duplicating them. Existing Carbon video
lane `6afaa791-cdfc-8191-9da3-cb1f22384019` has a physical Escape stop and
unconfirmed native state; resolve it before any new Carbon swarm. This section
records deferred acceptance, not completed artifact ingestion or publication.


## Ingestion completeness versus viewport delivery - verified research boundary

At base `72a3182c70974f0523be91d5ce4bd32808d824bc`, unchanged
`channel_puller.py` blob `b5098b7ee1fea2a47bcd828fa8c01a22ae1e5f8b`
implements `fetch_channel_videos()` using `search.list(channelId,type=video,
order=date,maxResults=50,pageToken)` without the ownership filters. The existing
refresh utility imports and calls it for delta/full acquisition; scheduler/CLI
paths also produce reviewed ingest deltas. Continuation tokens remain local
to the call, and returned records omit video popularity statistics.

Google documents a 500-video maximum for that query without the relevant owner
filters: [official search.list](https://developers.google.com/youtube/data/reference/rest/v3/search/list).
This is an applicable completeness limitation of that utility, NOT established
proof that it populated/truncated the present catalog (Move2Japan already has
594 approved records). Browser boot and offline viewport-page generation read
the committed reviewed catalog and do not invoke that API path.

For a future separately qualified ingestion slice, reuse the existing scoped
audit's channels.contentDetails uploads-playlist lookup and playlistItems
pagination before creating another pipeline. Persist resumable progress and
refresh verified video statistics separately if popularity is offered; preserve
existing review deltas, indexing/cache ownership and provider limits. No API
calls, OAuth expansion, ingestion/index/cache mutation or complete-channel claim
is made here. Current per-video metadata has no popularity values, so present
Catalog order only. The current viewport slice addresses bounded delivery and
queue continuation independently of full-channel acquisition completeness.
