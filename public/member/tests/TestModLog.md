## 2026-12-17 — Remediation verification: real Chromium `MediaRecorder` WebM playback, canonical `/member/feedback`, and main login return

- Updated `public/member/tests/mall_tile_feedback_convergence_vm.mjs` (6 checks PASS) plus all 5 companion Node VM suites (`mall_wave_rooms_vm` 16, `mall_admission_preferences_vm` 25, `mall_projection_routing_vm` 27, `mall_approved_footer_vm` 7, `mall_discovery_pager_vm` 15): verified canonical `/member/feedback` WAVE room URI, `Log in` routing across join gate + non-loopback topbar `Guest · Log in` pill + `+` account sheet via main Clerk `signInUrl()` (`/?signin=required`) with `account`/`tile-comments` `returnPath` (`/f/` and `/f/classaction`), memory-only `window.Clerk.session.getToken()` Bearer sync, `recording_required` guard, WebM blob upload via `/pfmall/tile-feedback/media-upload` before `/attach`, and `<video class="fx-reply-video">` rendering (zero `<img>` placeholder).
- Re-executed live TCP HTTP + headless Chromium (`--headless=new --use-fake-ui-for-media-stream --use-fake-device-for-media-stream` at `390x844` phone and `1440x900` desktop): verified FoundUp-wide restricted child-tile filtering, real `MediaRecorder` `video/webm` recording + `<video>` decode (`readyState=4`, `640x480`), fresh-profile SQLite reload persistence, and sign-out `403` purge. Physical mobile camera hardware, live Clerk/checkout, AutoPost OAuth upload, and production deploy remain separate/unexecuted. WSP 22/50/97.

## 2026-12-17 — Exchange/HPC convergence & Freemium/Member Node VM + local headless Chromium QA

- Added `public/member/tests/mall_tile_feedback_convergence_vm.mjs` (5 checks) and extended `public/member/tests/mall_wave_rooms_vm.mjs` (16 checks): verified 7/7 Exchange tiles in HPC portrait grid + ONE bottom dock, 3x consecutive `Documents <-> Videos` free loops without login gate, floating clip target isolation, exact `Join the conversation` / `6-month minimum subscription` gate with zero leaked member/team records, writable WAVE rooms with room-scoped drafts & idempotent Send, `<=60s` video feedback lifecycle, and sign-out/revocation media Blob URL + draft purging.
- Executed local bounded FastAPI + SQLite + live TCP HTTP (`httpx`) and headless Chromium (`selenium`, Chrome `--headless=new` at `390x844` phone and `1440x900` desktop) across `/f/` and direct `/f/classaction` with fresh-session reload persistence and clean teardown. Live Clerk auth, real billing/checkout, AutoPost OAuth upload, physical mobile hardware, and production hosting remain separate/unexecuted. WSP 22/50/97.

## 2026-12-17 — Roster review (WSP 50, 97, 109)

The projection routing VM checks Exchange labels for ClassAction, housing and Shorts. The tile graph VM checks mixed title/name ordering in all three flat projections and reset.

## 2026-12-14 — Private member Mall creation & tenant isolation VM checks (`MALL-REDDOG-MEMBER-CREATE-20261208`)

- Added `public/member/tests/mall_reddog_member_create_vm.mjs` (8 deterministic Node VM checks with synthetic identities `usr_syn_w4_alpha_001` & `usr_syn_w4_beta_002`): verifies fail-closed guest/spoofed-owner guards, first-view spoken request + explicit confirm with `hpc` civic parent preservation, cross-reload persistence via shared backing storage, repeat-request create-exactly-once idempotency, strict unrelated-member tenant isolation, zero-mutation cancellation, return-to-caller across Flat Mall & Fractal Mall callers, and unchanged `hpc` catalog/registry state.
WSP 22/50/97.

## 2026-12-13 — Windows discovery LF parity, expanded dock clearance & 18-card TV check (`MALL-PLAY-MOBILE-20261210`)

- Reconciled `public/member/tests/mall_public_tv_browser.py` (`load_all_cards`) to the 18-card catalog (`total == 18`), added `test_expanded_play_grid_clears_bottom_dock` in `public/member/tests/test_mobile_blockers.py`, and verified `public/member/tests` pytest + `mall_public_tv_browser.py` + `mall_mobile_catalog_browser.py` after pinning `public/member/discovery/** text eol=lf` in `.gitattributes`.
WSP 22/50/97.

## 2026-12-11 — Opt-in reversible GotJunk 2 adapter VM & preview checks (`GOTJUNK-REFACTOR-20261211`)

- Added `public/member/tests/gotjunk_mall_adapter_vm.mjs`: verifies `foundup.html` integration preserves `/f/` route-truth guards, `gotjunk1_fallback` default stays unmounted, `?adapter=gotjunk2` mounts on `gotjunk_001` only with `44px` touch styles, filters synthetic categories, enforces owner/cross-FoundUp isolation, queues/deduplicates offline captures while preserving `got-junk-pwa`/`captured_items`, and restores `gotjunk1_fallback` cleanly on rollback click.
- Re-verified `public/member/tests/test_foundup_entry_shell.py`, `test_reddog_foundup_entry_alignment_phase7.py`, and `test_mobile_blockers.py` alongside bounded local HTTP preview and rollback drill. Synthetic fixtures only; no live cloud writes or production cutover. WSP 22/50/97.

## 2026-12-10 — Mobile 320/390/430/1440 px & catalog alias qualification (`MALL-PLAY-MOBILE-20261210`)

- Added `public/member/tests/mall_mobile_catalog_browser.py` covering `320x568`, `390x844`, `430x932` (Chromium Android Chrome mobile emulation & WebKit iOS Safari mobile emulation), and `1440x900` desktop across guest and separate `@devmember` authorized member views, verifying zero horizontal overflow, `>= 44x44px` touch targets, all 18 deduplicated cards with blocked/private exclusions, canonical/child search + `Clear search`, flip/quick-view/scoped Back navigation, deep links (`?foundup=antifafm_001`, `?foundup=science_swarm_hub`, `?foundup=nonexistent_tile_404`, `foundup.html?id=...`, `?enter=gotjunk_001`), and `?admission=resume`. Physical mobile devices and live Firebase/Clerk auth remain `UNEXECUTED`.
- Extended `public/member/tests/mall_property_listing_vm.mjs` with Node VM assertions for canonical ID & child-tag search (`antifafm_001`, `science_swarm_hub`, `storytime`, `sumophonics`, `oversight`, `yumori-me`), `.mall-empty-reset` recovery, and `mallPlanes.openFoundUpById` alias resolution.
WSP 22/50/97.

## 2026-12-10 - Settle the public collection before guest request checks

Job 148836770806 failed in the request snapshot, before the phone return test.
Wait for the collection mount and intercepted network to settle before each
disabled Add probe. Keep exact request-list equality including blob URLs and
check the entire guest interval for Clerk and Firebase requests. Public entry
passed at 390, 414, 402 and 1366 CSS pixels in Chromium and WebKit locally.

## 2026-12-10 - Floating phone caller setup (WSP 97)

CI job 148756141650 saw the Move2Japan tile above the field on WebKit 402x874.
Reproduced the geometry locally by scrolling the field until the tile cleared
its top. Establish a visible tile before taking the return-position snapshot.
Keep the actual touch, field bounds, focus, scroll and preference checks.
Chromium and WebKit passed at 402x874 and 414x896. The deliberately scrolled
WebKit case also passed at 402x874. These are browser fixtures only.

## 2026-12-05 — Retain the hosted provider-message obstruction

Both hosted481e6ad6 browser owners completed successfully across desktop and
three phone sizes. Independent pixels still held release: the visible primary
provider message crossed the image rail in Chromium and WebKit desktop. The
source link is clear. Preserve that counterevidence and require actual message
text bounds to avoid visible rail items and Dock controls on the successor.
Keep native-provider state changes and physical-device coverage separate from
functional/model passes. WSP50/71/97/99.

The successor advances the existing shell/cache/query generation to v30. Its
worker fixture includes v29 among obsolete member generations and keeps foreign,
poster and property caches. Fresh/warm browser and actual prior-worker upgrade
evidence remain separate gates; changing a cache label does not prove upgrade.

At e58ce989, stable visible-cue captures passed across both engines and all four
sizes, but the message moved the stage31px in every configuration. Preserve that
independent hold. Extend the existing Dock-loan VM for measured rail height,
resize-observer ownership and cleanup. Rendered acceptance must also compare
the actual viewer/stage before READY, after READY and after the saved capture;
positive message clearance alone is insufficient. The unreleased v30 generation
is retained; no successor browser pass or preview refresh is implied.

## 2026-12-05 — Retain the image visual hold before source-link repair

At9af68495, Chromium passed15 local cases, including four image sizes with three
cycles each. Independent pixels held acceptance because the canonical image
source intersected the rail. WebKit passed11 existing cases but its image cases
were blocked by the closed fixture's blob routing; a separate read-only request
diagnostic observed the same-origin blob image request being aborted. These are
counterevidence, not successor acceptance. Extend the factory source-order
assertion; current source and rendered visibility gates remain pending.
WSP50/71/91/97/99.

## 2026-12-05 — Verify the pinned-image owner and retain existing regressions

On the owned dirty overlay above e871c918, pinned Node v24.11.1 ran through the
existing finite Windows Job owner with complete bounded captures and unchanged
source/tool hashes. Five syntax checks passed. Stage57, About6, routing26,
admission/preferences25, scoped collections14, rooms14, product/worker30 and
member boot35 passed:207 VM checks total.

The13 added actual-function stage cases cover exact HPC image admission and
About default; duplicate/wrong scope/active object/pin/path negatives; distinct
cache identity; three image/Back node/query/scroll returns; singleton rail/search
and retained-video guards; image Chat context/unavailable/Back/stale purge;
late completion after another view/scope; latest-at-mount reading/query snapshot;
HUD-owned pause through a delayed provider acknowledgment and Video return;
Close/explicit-pause cancellation; truthful image grip label/restoration; real
public WebP byte hashing; wrong MIME/changed bytes/oversized stream cancellation;
and aborting a pending decode with Blob URL disposal. Existing44 stage cases,
including the playback-cue correction, were retained.

The fetch and image-decode DOM are adapters in these VM cases. No native image
decode, browser rendering, full-surface input, hosted preview, physical phone,
worker upgrade, Home Screen, Camera Return or continuous image pan/zoom claim is
made. Root retains exact-source security/browser/release gates. Private evidence:
`image-vm-final-e871-20261205/receipt.json` in the existing Wave5 output owner.
WSP00/50/71/91/97/99.

## 2026-12-05 — Qualify the three-view follow-up separately from the live release

The existing stage VM now executes the actual scoped startup, eligible tile
lookup, presentation decision and HUD/Fullscreen dispatcher. It checks saved
destinations, restored filtered anchors, empty results, preserved active media,
no manufactured tile gesture/autoplay/history step and content-aware controls.
The worker fixture advances with v29 and includes v28 in retired owned caches.
Legacy Theater API tests remain separate from the new canonical HPC entry.

Initial source-bound overlays passed36/25/25 and39/25/25 stage/routing/preference
checks respectively. The combined17-file overlay then passed42 stage,25 routing,
25 preference and30 product/worker cases (122 total), including selected-anchor
restore and persistent Mall return. The final18-file overlay passed42/26/25/30
(123 total), including the exact dated v29 preview family, existing public HPC
dispatch and admission/SSO/lookalike-host negatives.
The distinct legacy filtered-tile injection/close test remains explicit.

The exact957f63aa local335-file composition then passed all11 Chrome cases,
including three phone CSS sizes, saved views, resting Add geometry, fullscreen
reading and Back. Matched paused TV/Canvas frames agree; the initial31px
manual-play status cue is separate. WebKit passed saved views and document
fullscreen, but all six Add flows exposed an offscreen review close button.
Explicitly position the two existing review variants within the viewport and
repeat current-head checks. Prior failures remain evidence; they are not PASS.
These are controlled-provider results, with remote thumbnails blocked and no
SW/native playback, generic image Canvas, physical phone, hosted or new
production acceptance. WSP00/71/91/97/99.

After the review-dialog correction, exact597a483f passed519 selected source
checks,28 CI checks and both11-case controlled local runs. Its isolated build
passed eight actual HTTPS functional rows across Chromium/WebKit and desktop,
414x896,390x844 and402x874 CSS viewports. Each matched-state Video/Canvas
comparison, approved document Full screen/Back and same-preview worker delivery
passed. These worker responses do not establish offline cache hits, older-worker
upgrade or Home Screen persistence; native playback was a separate observation.

Independent pixel review still held release: all three Chromium manual-play
phone views showed overlapping player-ready and Dock-fallback notices in About
Full screen. Paused WebKit phone views did not reproduce it. The new repair
deduplicates those notices through the existing player owner. Its rendered
acceptance remains pending; prior functional PASS does not clear that visual gate.

## 2026-12-05 — Reconcile the exact current base and approved inventory edition

At12bafe88 all eight uninstrumented Chromium/WebKit core rows passed; failed
thumbnails stayed128x72 and Video/Canvas frames were identical on desktop and
414x896,390x844,402x874 viewports. Three visible state cycles passed per row.
Borrowed-root Dog remains unavailable and WebKit touch input is synthetic.

GitHub's event used base88d0 while its synthetic merge already used14a10e94,
so the merge-parent gate failed and dependent suites did not run. Normally merge
that new main; do not waive checks or rerun the stale event. Refresh only the
already approved mall-papers-index pin/blob and its root document projection.
The canonical producer and eight public-document tests passed; other four
records/missing_sources remain unchanged. New-head exact checks are required.
WSP00/71/91/97/99; no hosted or production success is inferred.

## 2026-12-05 — Reserve the existing rail thumbnail through image failure

Actual60081f2e native trace at390x844 identified the first image changing from
128x72 to128x128 when complete=true with natural dimensions0x0. Its item grew
98-to150px, track106-to158px, and rail122-to174px; the shared frame lost52px.
No keyboard, Dock or hidden control caused this change.

The existing rail image now fills a non-replaced16:9 span at the current card
width. Remove the disproven early-restore experiment and only its own temporary
sequence test; all prior21 actual-function cases remain byte-identical. Final
acceptance observes a genuinely failed visible thumbnail without overriding any
native rectangle method and retains strict1px frame and8px Back assertions.
Focused syntax/21VM checks passed; new rendered and hosted gates remain pending.
WSP00/71/91/97/99.

## 2026-12-05 — Narrow the52px consumer to the existing queue rail

Native89c39e5d trace at390x844 observed queuePanel122-to174px and frame702-to650px
before any slot variable was saved. Keyboard/viewport and floating Dock were
unchanged; search, internal Dock, topbar, status and manual controls were hidden.
Add only bounded rail/track/item/image dimensions and image readiness to the
same diagnostic. This is evidence collection, not a layout fix or release PASS.
WSP00/97/99.

## 2026-12-05 — Isolate native frame measurement before another layout edit

At64281350 all three WebKit phone root returns preserved the full card prefix,
but their first Video-to-Canvas frame still lost52px. The earlier measured-order
VM is not browser proof. Add a16-sample test-only trace around the existing
frame's native rectangle read; return its original DOMRect unchanged and record
geometry before extra style reads. This diagnostic can affect layout invalidation
and is explicitly not uninstrumented release acceptance.

The canonical HPC probe now waits for the existing presentation-ready marker
before checking startup playback. The gesture case seeds only previously unset
optional choices through actual Options controls to a declared explicit test
baseline, then strictly restores that baseline. Raw unset options are recorded,
not falsely reported restored; no preference reset API is added. WSP00/97/99.

## 2026-12-05 — Preserve the already browsed root batches

Structured WebKit evidence at282ec289 isolates the root return failure:
context, HPC focus, selection and scroll were restored; the card IDs shrank
from18 to12. Capture the existing pager's rendered count in the ephemeral
player caller and materialize that same bounded catalog prefix before focus.
The ordinary Back/card-identity assertion remains unchanged. The first phone
entrance still measured702-to650px after the CSS-only change, so that result
remains FAIL pending the Dock-restoration measurement repair and replay.
WSP00/97/99; no second pager, navigation stack or renderer.

The retained WikiTube entrance now restores its existing modal Dock before
measuring the old media frame. An actual-function sequence regression passes
with the old queue/clip and paused provider retained; stage VM22/22 passes.
The borrowed root Dock has no inline Dog; its original root button remains
outside the modal boundary. Record those Dog paths UNEXECUTED/unavailable,
while preserving all implemented Canvas, Search-UP and context assertions.
This is distinct from the qualified HPC Dock and from the tested HUD Chat.

## 2026-12-05 — Strict WebKit slot and return diagnostics

At source8ad3e2d5 all31 GitHub checks and519 focused local checks passed.
The complete Chromium desktop workspace passed; all three phone rows reached
and passed their repeated workspace loops and Canvas pinch/presentation checks
before the probe used an HPC-trial-only Close selector on the ordinary modal.
Use that modal's actual accessible Close button without changing its waits.

The four WebKit public-origin journeys passed. Local iPhone12 and16Pro then
reported a52px Video-to-document stage reduction. Make the held Canvas slot
non-shrinking. A desktop root-return conjunction and iPhone11 pre-click scroll
comparison also failed; record individual public return fields and capture the
trusted ClassAction departure after normal click actionability scrolling.
Keep the same8px return tolerance and geometry/identity assertions. No hosted,
physical-device, native-provider or production acceptance is inferred.
WSP00/71/91/97/99; exact-source rendered replay remains required.

## 2026-12-05 — Canvas Full Screen and cross-engine replay correction

Sourcea7213562 passed the complete Chromium desktop workspace journey:
three visible Video/Canvas/Chat/Back loops, stable1366×758 stage, one provider
and Dock, paused/playing intent, document place, warm worker and wide alongside.
At414×896,390×844 and402×874 the same repeated loops also completed before
the gesture probe tried to click a rail intentionally hidden in Full Screen.
The probe now returns through its actual pinch-in before using that rail.

The phone image separately exposed a real unused full-screen band and stale
Canvas label. Full Video now fills its existing media panel; returning to
WikiTube restores the saved frame. Presentation changes refresh controls and
leave hidden paused media paused without generating a playback warning.
Actual-function stage checks pass21/21. The gesture probe measures real
available geometry, label/aria and playback counters on both selected documents.

A harmless two-context probe reproduced a Windows WebKit proxy interaction:
opening/closing the routed public context invalidated an earlier local context.
The public journey now finishes before the worker-enabled context is created;
closed-network denial and proxy settings are unchanged. The qualified finite
server helper is unchanged. Fresh exact-source/rendered qualification remains
required, including the previously blocked WebKit worker-warm path.

CI's remaining projection check identified the approved ClassAction skill's
missing generated Codex mirror. The canonical tooling producer regenerated it
without changing its source skill or main-required check.

## 2026-12-05 — Reborrow the shared Dock after retained document entry

Sourcecacb5547 passed519 focused checks and canonical security. Independent
public-navigation replay passed both engines at desktop and all three phone
viewports; the remaining402px gesture/theater cases also passed4/4.

The strict workspace replay confirmed the stage stays758px high, then found
the video rail intercepted the Dock plus after document → Video. Return to
tiles had restored the shared Dock to its root marker; the retained-document
reuse branch showed the modal without borrowing that same Dock again. The
branch now restores its existing WikiTube/theater presentation with autoplay
off before entering Canvas. Floating presentation remains floating.

Two actual-function checks cover presentation dispatch and three Dock
loan/restore cycles, retaining one node/host, listener ownership, query and
context. All19 stage checks pass. Ordinary hit-testing, full repeat loops,
source-bound scans and final rendered replay remain required; no z-index
workaround or assertion relaxation is used.

## 2026-12-05 — Preserve the measured stage and public phone overlay

The sourcecfaf8e4b replay passed public root, canonical HPC About/Video/Chat,
and fresh/worker-warm ClassAction document/Back journeys. Its ordinary
Watch in Mall → ClassAction document transition then measured a real stage
height change758→780px at1366×900. The existing desktop WikiTube flex rule
outranked the retained-frame rule. Two selector qualifications now give the
saved frame ownership; the strict one-pixel rendered assertion is unchanged.

CI also found the public phone field still reserved the legacy six-rem shell
footer. Public Play now uses the compact shell bottom padding at every width
and puts clearance at the scroll tail, allowing content behind the Dock.
The established media-path contract expects a poster string or absent field;
the four missing poster fields are therefore omitted rather than null. The
206-asset generation is rebuilt after verifying the prior owned generation
atcfaf8e4b before retirement. A full geometry diagnostic is captured on failure.

Stage17 mechanism checks pass. Exact-source scans, media-contract tests and
fresh rendered desktop/phone replay remain required for these repairs.

## 2026-12-05 — Exact-source public and phone replay checkpoint

Source7d9b26d5 passed469 focused Python checks and canonical tree/history
security scans. Its controlled public-origin desktop journey passed the root
and ClassAction document/rail/Back paths and both Papers queries, then found
that canonical HPC startup playback already hides the grid. The harness now
uses the existing visible Return to tiles before ordinary clip selection.

Independent Chromium/WebKit regression at414×896 passed14/14 selected cases.
At402×874,12 cases passed before the finite job deadline; WebKit clean-video
gestures and theater controls remain incomplete, with no app assertion failure.
All955 source hashes stayed unchanged and owned processes closed. These are
controlled browser results, not physical iPhone or native-provider evidence.
The combined ordinary-control loop and phone Canvas gesture replay remain open.

## 2026-12-05 — Visible retained media and isolated public test boundary

The source739c1ef7 desktop replay exercised all nine approved documents through
ordinary tiles, scoped rails and the repaired HUD Back. It then stopped because
the harness filled the Papers query without submitting the Dock form. The
harness now submits both Papers queries and clearing through Enter.

The existing HPC card-back queue action now provides Watch in Mall. A new
ordinary-control replay covers that entrance, retained Return to tiles,
ClassAction reading, three Video/Canvas/Chat loops and the visible alongside
control. Execution remains pending. Stage17, collections14 and preferences25
mechanism checks pass, including cached control labels and explicit Play after
closing the HUD dialog.

The broader CI run exposed a second canonical inline route script, stale
worker-version assumptions, missing graph-cache cleanup and insufficient
desktop scroll-tail clearance. The route dispatch now belongs to the sole
canonical script. Protected cache cleanup passes the existing state30 suite.
The route and catalog safety suites pass188 checks after the source repair.

ClassAction graph cases31/32 originated only in #2510, not the original merge
base or current main. Following the existing architecture disposition, their
behavior coverage now uses clearly marked isolated synthetic fixtures. All32
graph VM cases pass without skips; cases1–30 remain unchanged. Real editions,
dossiers and backend authorization remain held with #2510. The production
artifact must exclude all test files, those fixtures and held payloads.

## 2026-12-05 — Existing HUD Back and cached reading identity

The sourcee35c2b7c desktop journey passed the four document-rail hit targets,
then found that the shared viewer top-bar Back was hidden in clean HUD mode.
Canvas now exposes the existing HUD Back/Views controls and hides video-only
commands. The test follows that visible control instead of a hidden top bar.

A cached document also retained the prior document's playback label. The
reader now refreshes standalone document status before the cache-hit return;
retained video status, provider and time remain separate. The actual cached
branch passes13 context checks. Four existing workspace VM suites are now run
by the Python gate. Rendered replay remains required.

Mainc4869914 was merged normally after CI detected that its event base and
synthetic merge base differed. No protection was bypassed. Network evidence
now distinguishes blocked public font requests from authentication requests.

## 2026-12-05 — Rail clearance, approved Canvas and stage context follow-up

The second source58f8a0df Chromium desktop journey passed README, roadmap and
skill rail clicks, then the actual Dock bar covered the fourth document. The
follow-up moves the existing rail above the measured bar without changing the
stage footprint. Public document participation/editor controls are removed.

Actual pure-function checks also found a missing qualified About renderer,
missing root shell-kind metadata on document children, and three incorrect
stage Chat levels/revisions. The existing CEC About helper is reused; stage
context is now captured independently with each media/document owner. Root
Canvas retains its real Dock caller for Back. About/root-binding VM6 and
stage-context VM11 pass; ordinary rendered journeys remain required.

The browser harness now covers real root5 and ClassAction4 document tile/rail
paths, canonical HPC Video/About/Chat controls, an actual retained Videos/HUD
Canvas switch, context depths, public action absence and provider readiness.
Fresh source-bound scans and browser execution are still gates. A fresh
production HTTP read of the served member worker identified v18 at Hosting
version67515264566929ee; older previewv26 evidence is not live upgrade proof.

## 2026-12-05 — Public workspace qualification in the existing Wave 5 lane

Source `74341d8343080ab6841137dc0cc308bdf495d856` passed301 focused Python
checks and canonical tree/history secret scans after three exact, independently
reviewed public SDK binding renewals. Node routing25, state/worker30,
preferences25, room14 and collection14 checks passed separately.

The first actual Chromium desktop journey reached the ClassAction document
Canvas, then an ordinary document-rail click was blocked by the transparent
shared Dock host. The patch narrows input capture to the visible bar/dialogs
and makes its host an overlay at every breakpoint. Independent CI also found
132px of reserved root shell space from the adopted desktop navigation rule;
the patch removes that reservation while retaining grid tail clearance.
Rendered replay is required; no passing phone, hosted or physical result is
claimed. The test now captures the actual inner page before closing it.

CI Python assertions passed but its tracked test registry was stale. The
canonical producer adds exactly two tests (1945 total,263 quarantined unchanged).
The existing desktop menu test follows HUD Options to the playback command
menu. No geometry, queue, admission or protected-check assertions are waived.

## 2026-11-30 — Selected collection paging above the Dock

At the end of the selected EDUIT field, the center of Load more videos
initially hit the Dock in Chromium and WebKit at 390 × 844, 414 × 896 and
402 × 874. The same six offline cases passed after applying the existing
scroll-tail clearance. A normal tap loaded the next page of the EDUIT queue
and Back restored the card's focus.

The existing public TV browser suite passed 138 assertions across both
engines with offline transport, including a failed-page retry, explicit
Floating-to-theater transition and EDUIT scroll and focus restoration. The
theater test saves Floating before selection so it exercises that transition.
The existing desktop default suite covers a fresh WikiTube choice.

## 2026-11-28 — Desktop WikiTube selection and reachable controls

Extend the existing preference VM with actual capability combinations, legacy
v1 records, each explicit saved destination and blocked storage. The desktop
default requires >=900px, hover and a fine pointer; passive reads never persist
it. Preference25, worker/state30, routing21, static160, guest-entry and player
policy checks passed on the candidate's bound source snapshot.

Add existing-runner cases `desktop-default-wikitube`,
`desktop-native-wikitube` and `phone-default-floating`. Measure desktop1440x900,
1280x720,900x720 and1280x500, plus the899px boundary, saved choices after reload,
scoped queue/selection and actual return action/focus/positive scroll. Phone
414x896 and402x874 retain coarse/touch Floating. Native portrait assets are a
private fixture; an approved animation fallback is not a native-decode pass.

Retain the failed first run: the bounded desktop stage fit, but the queue
intercepted the overlay Dock's input and actions. Give the existing Dock host
its own layer above the queue. Separately correct the test oracle to use the
visible Return to Mall owner rather than a hidden top-bar Back or assuming
Escape Close has the same caller semantics. Exact final interaction and staged
preview results remain in the existing Wave5 receipt; no physical Safari,
universal canvas, module graph or AutoPost consumer acceptance follows from
these cases. CI runs these cases behind the existing security job.

The strong deep-entry case then reproduced an offscreen active queue tile.
Preserve its active-item hit test and repair the existing player presentation
owner to center the selected tile after its initial render/filter frame. Keep
guards for closed/hidden/changed presentation. A genuinely overflowing900x500
caller at clip30 replaces the earlier non-overflowing1440x900 setup; the positive
scroll assertion remains mandatory. The final working-snapshot run passed all
eight selected engine/viewport rows with stable public bytes, including exact
positive-scroll/focus return for all three saved destinations. Committed source,
generic staged media and any hosted test preview require their own bindings.

The exact LF-stage replay preserved two additional findings. Its desktop Pause
oracle referenced a nonexistent menu action; qualify the existing native Pause
control using the observed UI and advancing/stopped media time instead of
inventing an app action. Its strict overlay check correctly found the inherited
desktop block-navigator rule reserving132px outside the field. Extend the same
desktop-default case with full17-card root geometry at all four sizes:16px
shell gutter, content behind the Dock, real maximum scroll, last-card reach
above both overlays and hit testing. Preserve all strong deep-entry and phone
assertions. The public-only stylesheet repair moves clearance inside the tail;
private/member and dedicated HPC layouts retain their existing rules.

The revised desktop root checks passed both engines at all four sizes with
stable source. Natural paging observes actual append before retrying a pager
that the observer removed; a remaining manual pager still requires a real hit
and pointer activation. Record requested maximum, actual positive scroll and
computed native proximity snapping. Require the last card to be reachable and
hit-testable above both overlays, without forcing the browser to an exact snap
offset. The final desktop2 plus unchanged native/phone6 focus rows pass;
four existing app-grip gesture rows also pass at414/402. Preserve the current
main gesture grammar and13 transitions per row; this is neither the unmerged
HPC grammar nor full-surface canvas/native-provider/device qualification.

## 2026-11-27 — Explicit phone sizes, poster geometry and overlay dock

The existing phone runner accepts `--phone-size 414x896` and `402x874` as
explicit CSS mobile/touch fixtures. The public-entry selection also retains
390 ×844 and1366 ×900. Chromium uses context-offline; Windows WebKit1.57's
offline flag fails before route interception, so its fixture uses a closed
loopback proxy, a negative escape probe, unmatched-request aborts and WebSocket
blocking. These are anonymous emulated contexts, not physical Safari evidence.

Guest dock assertions require Add hidden, disabled and zero-sized, with no
synthetic-click request, navigation or admission intent. Visible controls keep
their 44px/hit-test checks; dedicated HPC contribution behavior remains covered.
The existing public-header case now checks themed poster cover/center/no-repeat,
the avatar-contain CSS state, no reserved shell dock block, field content behind
the dock, and positive scrolling that exposes the final tile above its overlay.
It exercises both full height and a500px reduced viewport without claiming a
physical keyboard or safe-area test. All four engine/phone-size rows passed;
the eight public-entry rows and160 existing static contracts passed separately.

Private paired renders preserve the older missing-poster and notice-overlap
findings and the first mistaken standalone-detail oracle. The actual expansion
owner is the in-page `mallPlanes` detail; public entry HTML is tested separately.
The separate full17-record diagnosis preserved a real existing focus-scroll
defect: plain tile focus on Close moved Chromium452→665 and437→644 on the
baseline, and452→677 and437→656 after the layout correction. The12-record
sample did not qualify that path. Extend this same public-header case with an
actual partly visible `kids_episodes` card, in-page expansion and Close, stable
wrapper geometry, article focus and scroll comparison after two animation
frames, with no forced scroll after setup. The reviewed `preventScroll` focus
fix passed all four engine/phone-size working-snapshot rows:452→452 at414 ×896
and437→437 at402 ×874 in Chromium and WebKit. Both close deltas were zero;
the original failing diagnosis remains retained. Final committed-source and
immutable-preview readbacks remain separate from these working-snapshot tests.
The final representative navigation rows verify real positive scroll/focus
return, decoded staged images, notice/header separation and the corrected dock
geometry. The controlled sample remains one silent five-second clip repeated
in six labeled queue slots, not six productions or a new canonical FoundUp.

Actual Chromium native decoding, media time/frames, observed native Pause,
Next cleanup and positive-scroll return are separate from mocked YouTube tests.
The inherited unchanged player warms the public YouTube API script; private
offline checks record and abort that exact request and the exact font CSS,
while retaining the earlier overstrict zero-attempt failure. They still forbid
actual YouTube API/iframe/mock, unexpected foreign media, auth and protected
requests. Windows WebKit reports actual codec error4 with no decoded frames;
it is unsupported, not a native playback pass. Physical Safari/Home Screen,
audio, live provider gestures, canvas, dock type picker and Podcast remain
unexecuted or unimplemented. No production or held HPC promotion is certified.

## 2026-11-27 — Independent public entry and guest boundaries

Extended the existing routing VM and scoped-browser fixture with
`mall_scoped_video_browser.py --public-entry`. Existing legacy cases remain.
Checks cover the CTA's exact destination and placement, actual44px-minimum
target/keyboard navigation at390 ×844 and1366 ×900, guest boot without account
requests, hidden/disabled contribution controls, synthetic-click no effects,
Play-scoped versus dedicated HPC, public detail deep links, explicit admission
fail-closed behavior and the exact dated preview family. Browser routes/provider
events are controlled; no live identity or backend authorization is certified.

Local source-bound results: routing21, member boot35, preferences21, targeted
static contracts160 and four engine/viewport public-entry rows passed. Actual
CTA dimensions are196.45 ×57.59px in Chromium and196.45 ×57px in WebKit. Full
canvas/video same-footprint swaps, dock-origin content selection, Podcast,
physical Safari/Home Screen and production remain unimplemented or unqualified;
do not substitute these entry tests for those acceptance gates.

Added an independent `public-play-entry` job to the existing shared CI workflow,
after its security gate, using the existing pinned Playwright1.62 profile.
Exact source, logs, runtime versions and stable file hashes are retained. Local
workflow parsing and40 existing pipeline contracts passed; hosted execution is
separate from the local Playwright1.57 results. The HPC branch workflow is untouched.

The broader `--entry-regressions` selection fails on both unchanged mainf67 and
this candidate at the same old VOTE quick-view expectation (apex admission versus
the existing Browse Shorts link). Its assertion is preserved. Later cases in that
selection remain unexecuted; the focused new entry, six player-policy and six
shared-stage rows passed separately. Existing controlled gestures verify the
app-owned YouTube surround, not full-surface canvas or native embed gestures.

## 2026-11-25 — Tucked tap without compatibility click

The29a full hosted run caught both floating-frame-controls and the hidden-policy
manual Play case: the global400ms tap fence blocked a distinct grip click. Scope
the new echo fence to the rail. Direct tap replaces the settling helper so the
click-suppressed case now exercises immediate menu/Play; no assertion is removed.

Extend tucked-next-stays-hidden in the existing phone browser fixture: suppress
compatibility click, deliver a hit-tested direct tap and require
paused restoration of the selected ID with no hidden provider work. The new
assertion failed in Chromium and WebKit on df91 runtime, while the other ten
focused rows passed. This controlled case complements the independent real
HTTPS touch reproduction; it does not establish physical iPhone behavior.

## 2026-11-25 — VOTE typed native/image media regression

CI3137:2 failed/1892 passed because Python VM wrappers retained the prior34/29
totals, while actual boot/state VMs passed35/30. Correct exact totals and assert
the added public-collection/protected-boundary case names. Independent3137
browser/VM acceptance passed10 rows/105 groups; its Dispatch contrast finding
is corrected in the scoped resource style, with visual recheck still required.

Extend existing phone-browser fixtures with six engine/case rows for two-card
tiles, 320/390px and desktop geometry, common-stage containment, native decoding
and time, one-source replacement, keyboard expansion/Escape return, submitted
search and initial/live reduced motion. Native error4 fallback must expose its
image provider, null time, changing frames and stable paused still. Minimal
native URL/blob controls distinguish Windows WebKit's source rejection from
Mall behavior. Add state/boot public-selector and protected-boundary checks;
reuse VOTE worker and canonical catalog owner tests. Focused six rows passed;
final combined exact-head results remain in the release receipt. WSP5/22/97.

## 2026-11-25 — Home/dock and selection-only tucked Next

Extend the current phone/browser, queue and preference owners rather than add
a test framework. New acceptance covers one shared desktop dock below the app
queue, explicit HPC Home with reload/resize persistence, actions-plus versus
gated grid contribution, repeated hidden Next, no hidden provider work and
paused restoration. Delayed-page checks exposed redundant geometry Pause
callbacks invalidating catalog intent; regression retains native pause and
force-playing enforcement. Fixture/device/real-media/source/release outcomes
remain distinct; commands/results belong to the exact-head receipt. WSP5/22/97.

## 2026-11-23 — Clean app video gestures and opt-in local activity

The shared #2439 continuation removes app title/back/expand/play chrome from
Floating, WikiTube and app Full Video, preserving provider controls and ordinary
desktop theater. A full-height external grip and accessible Video menu replace
app chrome. Confirmed defaults: Full Video right selects Next; tucked rail right
selects Next and reveals; floating right tucks. Explicit queue gestures request
visible playback independently of natural autoplay. Hidden YouTube pauses.
The menu groups defaults/actions, retains source/Save/Share/Enter owners, and
adds opt-in memory-only local activity with preview diagnostics nested beneath.

Independent frozen overlay:62/62 browser rows (Chromium/WebKit),18 queue
callbacks,19 preference groups,6 local-activity cases and7 probe cases passed.
Existing player-policy, public-TV and guest suites,160 targeted Python cases,
worker29, routing19, member boot34, compatibility16, pager15, metadata10 and
other shared account/property/dispatcher/entry VMs passed. Controlled provider
fixtures do not establish real YouTube or physical iPhone/Home Screen success.

Verification corrected an inflexible floating stage overflowing side grips,
a delayed menu-close focus steal, filtered manual Next/Previous crossing their
queue, and omitted canonical diagnostic states. Legacy policy selectors now
use the relocated visible actions; CI adds the local-activity gate and retains
all existing gates. Product/security source review found no remaining blocker.
Source62 was the parent baseline; these passes bind the later file hashes.
Source merge, new-preview publication/asset checks, physical phone acceptance
and production remain separate gates. See the shared incident for the durable
record. WSP00/10/15/22/30/50/71/91/97 apply; semantic freshness and Brain admission
are not claimed.

## 2026-11-22 — Floating controls and camera follow-through

Baseline a3ea8260 passed 16 preference cases, 29 worker/state groups and six
selected Chromium/WebKit phone cases. The continuation adds independent gesture
preferences (17 groups), bounded camera/preview routing (19), external drag and
restore targets, direct app Full Video recovery and in-page dog availability.

Independent source review found and corrected the Full Video recovery timer's
remaining WikiTube-only guard, hidden floating focus targets, and first-drag
desktop width drift. The broader desktop unready-return case exposed a hidden
dock whose settings were inaccessible; the same dialog is now temporarily moved
and returned, without cloning a dock or reparenting media. Independent Chromium
and WebKit then passed four focused phone/dog/camera cases and four wide-floating
cases, with stable source hashes and fixture media time advancing above 0.3s.

Local VM/admission/boot/property/legacy/compatibility checks and 160 targeted
Python cases passed. Queue callback coverage passed 18/18; the six controlled
playback-policy groups and public-TV suite passed at their recorded source.
The larger phone fixture initially retained old chrome/Mall-link interactions;
move them to the actual shared menu, preserve every lifecycle/state assertion,
and use click on desktop rather than enabling touch. Final-head CI and the full
source-bound phone run qualify the final composition separately. Historical
failures and receipts are retained in the existing work record.

Final full-fixture qualification also exposed an outdated expected case count
after adding two cases per engine, and a keyboard race with the native options
dialog's queued close/focus restoration. The fixture now requires all 58
defensive cases and waits for that actual close event before tile activation;
it additionally asserts the saved tile destination before activation. Provider,
state, focus and lifecycle assertions remain in place. These are test repairs,
not evidence of physical-device playback.

The new geometry guard fixture explicitly overrides its new CSS minimum/flex
constraints to measure 199px, then retains the original refusal assertions.
No provider-input shield, missing-geometry bypass, weakened timeout, reduced
collection or ignored failure is introduced. Real YouTube, physical Safari/PWA,
microphone/model execution and actual AutoPost return remain UNEXECUTED.

## 2026-11-22 - Final v26 URL assertion and completed-query fixture readiness

- Exact input `a0fb0f026bf0ef10b0306358f8c8a18ead3af457` passed all five protected contexts and broader CI. HPC qualification retained 13 passing gates; phone UI was 53/54 because the fixture measured a detached tile during asynchronous query hydration. The preserved traceback identifies geometry access, with no page error. CodeQL separately flagged a weak catalog-test URL substring assertion, not a production sanitization finding.
- Replace that one predicate with parsed HTTPS, exact GitHub hostname and absent-userinfo assertions; the existing 25-case test passes. The canonical registry honestly adds its conservative `network` import capability while preserving process, all entries, owners, shards and quarantine state. No network call is introduced by parsing.
- The borrowed-query fixture now waits for the actual submitted query and exact metadata hydration total before its original genuine pointer input. Every queue/query, same-dock, playback and return assertion remains; no sleep, retry, missing-geometry bypass or timeout relaxation. Immediate tapping during hydration is a separate unqualified interaction, not established by this completed-query case.
- Both source-bound changes were independently proposed and reviewed before adoption. Application/provider source, all backend manifest members, security approval/rule sets and CI gates are unchanged. Fresh local Chromium/WebKit and hosted exact-head checks remain required; no alert dismissal, release or physical-device pass is claimed.

## 2026-11-22 — Catalog test dependency manifest alignment

- Source `6dc81d8358b8c66c131172e5b1094d4ae740e1b6` passed all fourteen hosted HPC gates. Required broader CI then found two manifest self-consistency assertions: the manifest still pinned the catalog truth test's earlier source digest.
- The existing deterministic generator changes exactly that one digest. Runtime membership, schema, executable/bridge lists and all other source bindings remain unchanged. Exact independent review checks all 1,494 digests and the 39 known checksum metadata bindings; all previous approvals and checks are retained.
- The consumer constant and strict test digest pin both update to the independently verified canonical manifest digest; all budgets, validators and exact assertions remain. Focused manifest/compatibility tests, actual tree/history scans and fresh final-head CI are required. Application behavior, discovery data, registry source, preview publication and physical-device acceptance remain unchanged.

## 2026-11-22 — Composed v26 full Mall contract reconciliation

- Required broader CI at `4b43712e378d0dc09906dc97ee1740702474f30c` reached the Mall truth selection after the registry repair. The local Mall slice reproduced its 13 failures with 1,819 passes; unchanged simulator/stream suites remain hosted CI coverage because the local simulator dependency is unavailable.
- Restored the geographic search owner's synchronous refusal before asynchronous catalog paging. The real dispatcher now refuses incompatible searches without a state-change event; original geographic assertions remain, with added dispatcher and clear-in-flight regression coverage.
- Removed six false tenant-binding fields from Vote, Trade and MAGADOOM while preserving canonical identity, discovery stages and Enter. FoundUps House stays an unregistered planning candidate, checked through a source-bound contract with one positive and sixteen negative cases; tenant enums are unchanged.
- Rebuilt the existing offline discovery projection as generation `289330d09ab87e3b5aef3cc2f60d9bef68f3dec77005058d7e7cf85c4d8c4f47`: 206 assets, with all 410 older-generation Git entries retained. No entity, house, address, video or launch was invented.
- Replaced two stale routing-string checks with eight actual-owner recommendation/Enter groups and kept the exact 34-case boot check. Their two new process capabilities are recorded through the canonical generator. All twelve prior HPC gates remain, with property/navigation and entry-action gates added.
- The shared member document no longer requests a preview-only probe file; the existing guard now rejects such a loader. Only a qualified preview exporter may copy the canonical fixtures and inject the loader. The unchanged public client SDK line receives exact-file review, without changing client configuration, scanner rules or prior approvals.
- Composed source must pass frozen local QA, the canonical registry check, actual tree/history scans and fresh exact-head hosted CI. No new preview, main merge, production change, real YouTube/sound or physical iPhone result is claimed here.

## 2026-11-22 — Composed v26 canonical registry refresh

- Exact merge candidate `cd472b1654b088036ea41210990550411c22b5f3` passed the hosted HPC security and browser gates. The broader required `test (3.12)` stopped at the canonical registry check.
- Independently generated the deterministic registry and reconciled only the existing product-state wrapper description with its module docstring. All 1,852 entries, 260 quarantines, owners, capabilities, shards and execution boundaries remain unchanged; no test, classification or CI gate was disabled.
- The generated-byte check and fresh follow-up-head hosted CI remain required. This correction does not publish a preview or claim real YouTube or physical iPhone acceptance.

## 2026-11-22 - composed main and v26 reconciliation candidate

Source inputs: `2a65e7983acb489084cecf1229fcfd582f68f19b` plus current main
`dc7c34aa6444aa1fc37de1217f99f0e75e4d2f0b`. Resolve the actual checkout's
17 conflicts (the object-only preview reported 16; security README also needed
preserving both histories). Keep exact tested v26 runtime conflict owners while
retaining main admission/conversation intent. Main's additional worker precache
assertions remain. This entry does not claim acceptance from conflict removal.

Remove the three committed public playback-probe artifacts. The no-public-path
guard and exact existing six-case probe VM now run in the static gate alongside
the retained 29 owner cases (those 29 overlap the direct worker gate). The stale
v25 deployment JSON moves byte-for-byte to a test fixture; the unchanged metadata
factory still rejects it in all ten groups. The workflow records canonical
fixture/wrapper hashes explicitly and retains all previous gates, pins and
deadlines. No test was skipped or weakened to compose this candidate.

Preserve both historical security sets (4,869 IDs) and the 39 independently
reviewed exact backend-manifest renewals (4,908 total). All 1,494 source bindings
match the candidate generator's LF policy. New source hashes must pass actual
tree/history scans and exact-head hosted CI; metadata review is not scanner,
browser, deployment or physical-phone proof. Current head tests and private
35+10 proof are historical inputs, not qualification of this composition.

## 2026-11-22 - selective v26 return qualification

Hosted follow-up on9327ad18: run44975930482 stopped on one tracked-tree public
Clerk SDK metadata binding; introduced-history findings were zero. Independent
review and root verification confirmed exact unchanged line/SDK bytes. Renew
only that whole-file binding and preserve all4,625 previous records, scanner
rules and scope. CodeQL320 identifies the remaining history image URL sink;
validate schemes/userinfo before assigning its source and use the existing
placeholder on rejection. Actual-source VM covers local loopback HTTP; both
browser engines cover rejected URLs and HTTPS/relative images. A fresh hosted
head must qualify these changes; no prior check or empty alert-list result is
treated as clearance, and no alert is dismissed.
Local security regressions passed 52 cases; their unchanged Bash-specific
GotJunk fixture could not run successfully through this Windows environment's
unconfigured WSL launcher. No assertion or test was skipped or weakened. The
existing Linux hosted security job must supply the full 53-case qualification.

Input is exact #2439 head `5e0f87e1d4faad4de8748e83c71d02953640cb40`.
The private ZIP is SHA-256
`f0df165781afdb6bf8129564f413dfcdd104cc19af567ed694c2012220f5574d`;
the independent four-file defensive patch is
`84ed50177e6360c1b73a598bb730879265a213e69fc7a80a944ada2c03467e8c`.
Neither aggregate was adopted wholesale. The producer's initial 54/56 FAIL
and later aggregate 56/56 PASS remain historical, separate receipts.

Selective composition excludes four prototype cases (two graph/lens and
nonvideo-face families across two engines) as NOT_APPLICABLE. It retains two
actual-source hostile-history cases and adds two selected-lane Close/reopen
pagination cases, for 54 controlled UI cases. The new paging regression failed
in both engines before repair at the natural next-clip boundary. Keeping the
existing field pager owner fixes it without weakening closed-player/frame,
hidden-pause or queue-generation assertions. The pending-page Close receipt
distinguishes field completion from forbidden playback resurrection.

Root source-bound local qualification: 54/54 Chromium/WebKit UI cases, routing
17, concierge 28, preferences 16, worker/state 29 and catalog 35 pass. The first
private fixture export lacked unchanged root worker/registry dependencies;
restoring their exact base blobs resolved those fixture-only failures. A root
card-tail setup was made atomic to avoid racing the real observer; caller,
scroll, focus and retained-session assertions are preserved. Existing player
policy passes all six engine groups and delayed queue callbacks pass 18/18.
The broader public-TV suite passes 138/138, strengthening its old destructive
Back assertions to require a paused retained provider, queue, caller and stable
media time. Explicit Close and pending cancellation stay destructive. Desktop
tile entry uses the confirmed Floating default; the existing theater mode is
tested explicitly through its public API. All request, paging, retry, filter,
orientation and far-scroll checks remain. Targeted static contracts pass 159.
The existing workflow now includes the two defensive history cases through
`mall_phone_ui_browser.py --include-defensive`; runtime pins/gates are preserved.
Hosted CodeQL resolution is never inferred from these local results.

The first committed-head rerun caught a ready desktop-theater return defect
before push: the paused retained player kept its theater class, and the old
scoped theater CSS hid the caller grid even while the player was Mall-hidden.
The earlier passing setup had returned before provider READY and exercised
disposal instead. The desktop test now explicitly waits for playing/READY,
requires the same retained frame, and then requires the actual grid visible.
Scoped theater selectors exclude only the Mall-hidden state; active theater
layout remains intact. The failing receipt is retained, and final exact-head
qualification is recorded separately from that superseded candidate.
The now-deterministic case also caught a two-engine scroll regression when
selecting a different clip from a retained desktop theater: caller capture ran
after resuming the old mode and measured its reflow. Capture the visible new
selection before resume, retaining explicit callers and same-clip/history
semantics. Both failing engine receipts remain evidence; the original two-pixel
scroll/focus assertions are unchanged.

Browsers use the existing synthetic official-API fixture and intercepted files;
all runs bind source hashes before/after. No actual YouTube, physical iPhone,
member authorization, new HTTPS deployment or production acceptance is claimed.
The canonical terminal receipt binds the final commit/tree and each test output.

## 2026-11-21 — frozen v26 diagnostic metadata discrepancy

At 09:45:18 UTC, two anonymous HTTPS GETs confirmed the frozen v26 preview serves
runtime `mallBuild = 'v26'` alongside `/member/playback-probe/deployment.json`
containing `mall_build: v25`, `channel_id: play-v25-iphone`,
`hosting_version: unpublished`, and null source/app-source SHAs. Both byte streams
match the existing frozen manifest; the JSON response is `Cache-Control: no-cache`.
This is server-served release-metadata drift, not evidence that a phone cached v25.
Physical browser/PWA/cache state remains unverified.

The already delivered preview remains pinned to source
`9aabf2e97545d8c1c64d2834285a18fc4a0ce618`, Hosting version
`3288e5d7bf410758` and release `1795252849853000` under `play-v26-iphone`.
Those historical values are not defaults for future candidates. The stale JSON
was inherited unchanged from the v25 baseline; byte hashing alone did not verify
its semantic consistency. No newer fix was found in this branch or current main.

The next-candidate metadata contract is `scripts/hpc_preview_metadata.cjs`, with
Node regressions in `scripts/tests/hpc_preview_metadata_vm.cjs`. A staged metadata
record must be generated outside Git from the resolved source commit, target
channel and actual runtime/catalog/probe bytes, including when the tracked JSON
has no source diff. Missing Hosting identity stays explicitly `unverified`;
requiring Hosting verification rejects it until a separately supplied real
allocation is checked. Metadata validation is not proof of publication or device
acceptance. The current preview, v25 and production are not changed by this fix.

## 2026-11-21 — CodeQL 319 test-fixture hardening

Replace the routing VM's permissive HTML regex with a fail-closed extractor for
its fixed repository script owners. It accepts only the two literal opening
tags used by those fixtures, rejects ambiguous/duplicate markers, external or
quoted-attribute tags, comments, nested scripts and missing/noncanonical closing
tags. It is not a general HTML sanitizer. All 15 routing groups and explicit
malformed-fixture rejection checks pass locally. Hosted analysis and alert
resolution must be observed separately; no alert is dismissed.

This test-only change does not alter the frozen v26 preview's runtime payload.
No new publication is included in the hardening handoff.

## 2026-11-21 — v26 continuation qualification (candidate)

Preserve the v25 source/preview as the comparison. New source tests execute typed
single-use admission returns, persistence failures, same-host OAuth/callback
exclusions, public metadata entry, and Video Options. The WASM fixture tests an
explicit 41-byte compatibility download, not a model. Physical iPhone v26 and
real-provider continuous playback remain NOT_RUN. Hosted exact-head and assembled
preview receipts are required before publication; local fixture checks do not
substitute for them.

The initial static run passed 157 cases but hit a Windows long-path temp failure;
a short Temp root rerun passed 158, with one platform-specific skip. The broader
legacy suite exposed an old Kosei ready claim inconsistent with the frozen
phone catalog's conditional stage and an obsolete literal member-redirect test.
The catalog was preserved; assertions now retain conditional readiness and
execute the shared auth-completion owner instead of requiring a hard-coded path.

## 2026-11-21 JST — final v25 qualification receipt and release preparation

Run `44689762799`, attempt 1, passed on `bd0510c5c2e333d07b1bb02340ca91b291420164`,
tree `695a78cd700ba2571592c1040a5967cc92f341ef`. Artifact ZIP SHA-256
`6be42b0adfdce1535d851c290e54645a59d419ec46da59ee47d436da488e6fb9`
matched GitHub's digest. All five gate exits were zero. Security passed 53
regressions with zero unreviewed findings. Player policy passed all six result
groups, queue callbacks 18/18, public TV 100/100 with stable source, worker/state
29 and static contracts 159. The five original 90 ms WebKit rotation cycles
and the subsequent desktop, navigation and paging cases passed.
[Run](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44689762799) ·
[Qualification artifact](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44689762799/artifacts/14608356242)

Release preparation matched all 243 source-file hashes. Following the discovery
root reached three catalog pages with 17 records and 203 video pages with
1,205 videos, including all 86 pages under `videos/undaodu/`. The source
worker names `pfmall-member-v25` and all four entry points reference v25 assets.
Public v24 probe readback returned HTTP 200, `mall_build=v24` and
`hosting_version=unverified`. The publisher's channel-list check failed
authentication before baseline enumeration or allocation of a v25 version.

Real YouTube time progression on v25, iPhone 12 Safari, installed Home Screen
and live desktop WikiTube are unexecuted. For the phone run, use the Mall for
`DDAfdpJeUP0`, `OTTz58wPi24` and `urXOSlVgPdk`. The existing probe also
accepts `R7xm4MZ9N4w`, `TppBUj_7lC0`, `qNFSBWXhZSY` and `B0P1Zci5Pxo` as
diagnostic-only selections. Record the release, device/mode, ID, initial tap,
two observed media times, muted retry and any provider error for each actual run.

## 2026-11-20 - Integrated v25 automated qualification PASS; publication pending

Current controlled runtime qualification: PASS on
`472e3977d0cfc6948662b85de5161993eeb4faf4`. The source-bound result below
supersedes the failed rotation controls; it is not delivered-version, real
YouTube or physical iPhone acceptance. The final documentation-head run passed
as recorded above.

Source base: `75c838b6eab19807487ee02c4b2f9367e580547e` plus the bounded
player/CSS repair. The existing `mall_scoped_video_browser.py --player-policy`
runner now includes `verify_phone_muted_autoplay_retry()` at 390 x 844.

Passing native-source assertions cover one tile tap with unmuted rejection then muted
success; two total requests when both starts are blocked; genuine error 150;
late blocked callbacks preserving playing, paused and provider-error states;
computed scroll padding matching floating clearance; scrolling a lower tile
below a stationary player; same iframe across selection/ended queue continuation;
and clearance/start guards after tuck and close. Controlled provider events
must not be reported as live YouTube or physical-device evidence.

Executed and passed for the native repair: `node --check public/member/js/mall-video-player.js`,
Python AST parsing of the fixture, and `git diff --check`. A separate reviewer
reproduced the late-callback status overwrite using the actual handler in a
Node VM, which prompted the early pending-start guard. That focused review is
not a browser-suite pass.

Hosted browser result: PASS on exact commit
`a882d6d40302a1f682b82d372575b20108ce9ef2`, tree
`b659c4e40e00e162765f133b97562efc1ae0819a`, in
[run 44666808469](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44666808469).
The unchanged existing security gate passed before browser execution.

| Controlled fixture | Chromium | WebKit |
| --- | --- | --- |
| 390px one-tap muted retry, bounded rejection and provider-error preservation | PASS | PASS |
| Floating-player clearance, independent scrolling and same iframe | PASS | PASS |
| Retained 375px floating player, gestures and WikiTube sequential recovery | PASS | PASS |
| Hidden/tucked pause, restore and stale callback policy | PASS | PASS |
| Delayed queue continuation/cancellation | 9 cases PASS | 9 cases PASS |

These suites overlap; their groups are not a unique aggregate assertion count.
The [retained artifact](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44666808469/artifacts/14598316306)
contains the exact source receipt, dependency versions, outcomes and browser logs.
Verified runtime SHA-256 values for that native-source run:

- Player: `eff7e52547c1d56b498f3adfa9b3348bd84c01c68a62bed1ee603a67480b2ba5`.
- Tile CSS: `671a580fe6d46aa3e2bed771aa963c8dc9f2ab1a77ddf6b547924899c40391fa`.

The isolated branch uses the official prepared Playwright Python 1.62.0 Noble
container pinned to digest
`sha256:aa81288e738725378becba5b3e06cb0f3a7f012a610e87e8d767a090ea3f740d`
and the matching Python package. It has read-only repository permissions and no
deployment credentials. Receipt Git reads trust only this command's exact owned
checkout and still verify the expected commit/tree. Existing security rules,
scanner coverage and gate ordering remain intact. The metadata-review renewal
is documented in `.github/security/reviewed-hpc-phone-evidence.json`.

Earlier local Chromium socket denial/missing WebKit libraries, hosted OS-package
download timeout and mounted-checkout ownership failures all occurred before
application assertions. They are environment/setup history, not application
failures. The successful hosted run supersedes the browser-execution block.
No local security restriction was removed or private browser profile used.

**v24 recovery and integrated v25 candidate:** all 206 JSON assets reachable
from the observed discovery root were downloaded with no missing or unreachable
references. The existing exporter plus the inferred `hero_label` allowlist
addition reproduces all 206 files byte for byte from the observed catalog:
17 metadata records, 1,205 videos, generation
`253f25242968fe4e826671a8c654bddbd87deb8da2ff2ce737010ec0d14a078d`.
Only `python -B scripts/refresh_mall_catalog.py --public-pages-only --apply`
was run for reconstruction; no source/API refresh was used. This is completed
artifact-parity evidence, not an integrated browser-suite result. Original
ephemeral staging is no longer needed for this Mall/HPC asset scope; historical
overlay authorship and the complete old Hosting manifest remain unverified.

The initial integration assembled on `dba56a6f20efd932971683ece710cba7e1921488`
retained the recovered v24 shell/data/probe and qualified player. Its v25 label,
versioned references and member cache are coordinated, including the shared
projection's root/directory/detail consumers. That initial player's hash was
the qualified value above. Combined tile CSS, which preserves the additional v24
styles and the clearance repair, is
`379cc77a236643da69b4c5b6547a97e224c28beb150815bc0feb8dfd1680ffac`.
The diagnostic probe/reference retain source
`313d8168205178cf5387e1912bd5e462d1dafaa9`.

Local integrated verification is logged: 159 targeted pytest checks and 29
direct cases executing the actual worker code in its VM passed. These separate
receipts are not a unique aggregate assertion count; their browser/network
environment is controlled. The full 222-path recovery/integration hash manifest
passed before the later player rotation repair. This remains historical bundle
parity, not a receipt for all current source or physical-phone success.
The two exact public SDK source bindings were independently reviewed, applied
by the release owner and confirmed by a third review. Source-linked review
renewal is complete.
Current-build fixture expectations move to v25, cache retirement covers
v2-v24, and foreign-root cache sentinels remain unchanged. Retain all playback,
queue, visibility, admission and public-field exclusion assertions when running
the existing suites on the final combined commit. The native-source PASS and
derived-file parity do not replace that integrated result.

**Initial integrated result: FAIL (historical).**
[Run 44684325801](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44684325801)
tested exact commit `58627755e4942f72852367fb7be68790dca706e8`, tree
`485b265ad119f66fe6287bbaba99d27f891b58d8`. Security passed. Its outcome receipt
records player policy, queue callbacks, worker/state VM and static contracts
with exit 0, and public TV with exit 1. Chromium's public-TV portion passed;
WebKit's first 390 x 844 portrait and 844 x 390 landscape checks passed, but
the return to portrait failed. No aggregate integrated PASS is claimed.

The retained geometry identifies stale responsive offsets: the returning
portrait iframe was 372 x 210.59375px and fully visible, while player top stayed
at 132px instead of the initial portrait 165px. Its bottom was 395.375px; the
first tile began at the wrapper's 277.578125px with scrollTop 0, leaving
117.797px overlap. The Member Portal control also intersected the player.
The compact-landscape zero clearance and header-derived top survived the final
portrait reflow. The snapshot established stale JS-owned geometry; callback
delivery required further diagnosis.

The follow-up repair adds one `ResizeObserver` in `ensureDOM()`, observing only
the existing header and player. While open in floating/theater mode it calls
the existing `syncFloatingGeometry()`. Grid padding remains an output; no
playback request, iframe replacement or timer is added, and the immediate
resize/pause guards remain. The existing public-TV portrait clearance check is
strengthened to reject header overlap too. Its 90ms wait, minimum dimensions,
visibility, tile-clearance and same-iframe requirements are unchanged.
Historical observer-candidate player SHA-256:
`d2e1d6f9553e2d4e486644201bb7298ee679462be91b010cac7812bc24ac1db2`.
Combined tile CSS remains
`379cc77a236643da69b4c5b6547a97e224c28beb150815bc0feb8dfd1680ffac`.
Retest [44685419171](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44685419171)
on `9161711822556f3648968191348d30e053ef02f3` repeated the same WebKit rotation
failure with unchanged measured geometry. Security and the other four gates
passed. Its [artifact](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44685419171/artifacts/14606332302)
retains the source-bound failure. Subsequent diagnostic instrumentation recorded
viewport values and passive resize events, with later geometry and explicit
geometry sync only after preserving the original 90ms failure. Those
observations could not convert the failed acceptance result into a pass.

With that same runtime, instrumented public-TV checks passed 92/92 on
`a818ac1c6440560c07458f2c38f0bf043d39664b` in
[44686567252](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44686567252),
then 100/100 with five WebKit cycles on
`c7de04bf0a9e46972d1c1294780734d7c7ebacd4` in
[44687274822](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44687274822).
Those passes included startup viewport listeners and additional success-path
layout reads. Plain control `ba11b0b4f48355be50a2924c40a32ae99d0a4e3d` in
[44687859449](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44687859449)
restored the original geometry read order and removed those listeners, keeping
five cycles and all 90ms assertions. It FAILED the first portrait return.

After the frozen failure, JS/client/visual viewport measurements all showed
390 x 844, the compact media query was false and header bottom was 159.1875px.
Stored player top was still 132px and clearance 0; about 207ms later these
corrected automatically to 165px and 159px, before manual synchronization.
This establishes delayed geometry updating, not its precise cause. Detailed
diagnostics now run only after failure and cannot rescue the original result.

The current candidate adds one live media-query owner in `ensureDOM()` using
the exact CSS predicate `(orientation: landscape) and (max-height: 500px)`.
Its change listener calls `syncFloatingGeometry()` only while open in
floating/theater mode; the geometry function uses that same query's `.matches`
instead of duplicated viewport dimensions. Existing ResizeObserver,
resize/pause guards and media behavior are unchanged; no timer is added.
Current player SHA-256:
`743f821c08bc32120bac8b1ea1e7cd708d3d883ae64028f228369a3022e1fd7a`.
Final controlled qualification PASS:
[run 44688858246](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44688858246)
on exact source `472e3977d0cfc6948662b85de5161993eeb4faf4`, with
[artifact 14607274280](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44688858246/artifacts/14607274280).
All five qualification exit codes are 0; security passed with 53 regression tests and
zero unreviewed. Public TV passed 100/100, including all five plain WebKit
portrait returns at the original 90ms limit: player top 165px, bottom 428.375px,
first tile top 436.578125px and no header overlap. Subsequent WebKit paging and
desktop cases completed. Queue callbacks passed 18/18, worker/state VM 29 and
static contracts 159. These are separate receipts, not a unique aggregate count.

Compared with failed plain control `ba11b0b4`, only the player differs among
the recorded source hashes. The unchanged plain public-TV fixture SHA-256 is
`d41890b61ba7cdecdf6335f1148f2075d32ea45df432de2b96dcdc389348a94e`.
It adds no startup diagnostic listeners or success-path viewport probes; later
diagnostics remain failure-only and cannot rescue a failed check. The result
qualifies the media-query fix under this controlled fixture, without asserting
the browser engine's precise cause or physical iPhone playback. Historical
native/observer hashes and failed controls remain evidence, not current status.

At handoff the publishing CLI required authentication. The staged v25 deployment
receipt remains unpublished with no final source/Hosting binding. The next
publisher must authenticate to existing project `gen-lang-client-0061781628`,
site `foundupscom`; read the old immutable release/configuration/manifest and
preserve unchanged assets; publish only `play-v25-iphone`; then stamp the
qualified source/actual release receipt and verify delivered hashes, cache and
Build v25 before returning the `/member/?foundup=hpc` phone URL. Original
ephemeral staging is no longer needed for the recovered Mall/HPC scope.
Publication,
delivered asset/cache/version parity, real YouTube advancing time and physical
Safari/Home Screen acceptance remain UNEXECUTED. The next phone check requires
Build v25, a stationary floating player, tiles scrolling beneath it, one-tap
startup with bounded muted recovery, queue continuation and correct return.
Retained desktop WikiTube presentation and playback must also be checked.
The existing public v24 URL is not proof that the repair has been delivered.

## 2026-11-16 - v23 root cache ownership and optional gateway opener

Confirmed against clean `1b2551b69babd6e5d0eadcccaf033087c4f1520d` after the
read-only PR #2196 reuse audit. Root-worker activation could delete Mall and
other owners' caches, and the absent legacy sign-in opener stopped subsequent
listener initialization. This is a focused repair, not a merge of #2196.

`public/sw.js` now uses root generation v2 and retires only obsolete numeric
`foundups-root-vN` entries. Foreign cache names and sentinel bytes survive.
The gateway guards only the optional opener; existing Close, Back, Google and
LinkedIn handlers remain. Routes, admission policy, user storage and member
worker/player sources are unchanged.

Regression controls reproduced foreign-cache deletion first, then the actual
missing-button TypeError after the SW repair. Final VM: 29 passed; affected
existing gateway/PWA/state pytest: 201 passed (includes the VM wrapper).
Independent source review accepted the narrow repair. These are local controlled
checks, not live authentication, physical PWA or production verification.
No #2196 security disposition, merge, preview or production publication follows.

## 2026-11-16 - Build v23 bounded public TV continuation

Preserved native v22 commit `155a89c281c06d84776a7f5f6ea718bd382f0395`
and the tested continuation through `773e9a23deb7ea9400fa0e2450f0dcd390e4092e`
in feature-integration checkpoint `a12414e0b478aa40de7e7c8ad64561fd2b3c78b8`.
This is not a main/PR merge. Native logo/LinkedIn/OSP and Kids metadata remain;
whole left HPC banner, build above, Voice CTA and hidden-player pause remain.

Public browse now requests six allowlisted metadata records (11,449 bytes),
then six-item pages on demand. Selecting a video-backed card enters only that
source's videos through the existing tile, shared player and WikiTube owners.
The offline refresh owner produces 206 derived pages for 17 metadata cards and
1,205 existing video records; no ingestion/API, registry visibility, sign-in
policy or public-directory projection changed. Four LinkedIn pseudo-cards
remain retired; 14 canonical mappings, two sources and one House candidate are
not a finalized entity count. 144 is capacity. House Join and first-house public
record remain unverified; no private property details or functional Join claim.

Shared queue continuation appends one page at the loaded boundary; Pause,
hide/tuck, close, query and selection changes invalidate delayed playback.
Fully hidden YouTube playback pauses; native controls and browser zoom outside
explicit app gesture targets remain available. Portrait floats above the grid;
compact landscape preserves the player with a clear left browsing/header region.
Selected logo/Back return to Mall and restore ordinary Member Portal semantics.
Only Catalog order is offered; actual popularity statistics are unavailable.

Current controlled evidence: 278 targeted pytest passed, one native-junction test
skipped (simulated redirect guard passes); pager 15 Node scenarios; cache/state 26
Node scenarios; 18 delayed-queue/gesture cases across Chromium/WebKit; scoped HPC
policy 4 groups across both engines. These suites overlap and are not a unique
aggregate total. The public TV/network suite passes 92 assertions in Chromium/WebKit; retained
card/entity/OSP and 144-capacity restoration pass four groups, entry passes two
groups, with controlled accounts/providers. Final commit/push/preview parity and
hosted CI are separate release receipts. Physical Safari/PWA Wi-Fi and
cellular remain unexecuted as a structured matrix; prior VPN-off playback is
principal-reported, not independently captured time telemetry. No production
publication, account/security change, merge or stopped native UI resumption.

See `modules/foundups/docs/PFMALL_V22_REGRESSION_MATRIX.md` and the current
Mall roadmap for source ownership, retained actions and deferred artifact audit.

## 2026-11-16 — Build v22 brand chrome, canonical catalog, OSP tile flip, and phone patch-load verification

- Updated `mall_product_state_vm.mjs` (`24 passed`, `pfmall-member-v22` + `/logo-foundups.svg` precache + obsolete `v21` retirement), `test_mall_tile_field.py` (`?v=22`), and `mall_scoped_video_browser.py` (`Build v22`).
- Extended `mall_scoped_video_browser.py` across Chromium + WebKit to verify `/logo-foundups.svg` + `a.mall-brand-ln` (`https://www.linkedin.com/company/foundups/`) in top-left chrome, removal of `linkedin_*` pseudo-tiles, presence of reconciled registry FoundUps (`voteballots`, `trade`, `magadoom_001`, `kids_episodes`), desktop mouse hover-hold (`pointerenter` -> `.is-flipped` Outcome/Solution/Pain -> `pointerleave` unflip), mobile touch press-hold OSP flip, and phone viewport DOM patch-loading on expanded `move2japan` (`9 <= rendered < 594` + `Load more videos`).

## 2026-11-16 — Build v21 open Mall (`play.foundups.com`) & `foundups.com` Member Portal handoff verification

- Extended `mall_product_state_vm.mjs` (`24 passed`), `member_product_boot_vm.mjs` (`28 passed`), `test_mall_product_state.py`, `test_localhost_dev_harness.py`, `test_mall_tile_field.py`, and `mall_scoped_video_browser.py` for `Build v21` / `pfmall-member-v21`.
- Verified open guest p.fMALL discovery on `https://play.foundups.com/` -> `/member/` (all 16 catalog FoundUps rendered with zero Clerk SDK or Firebase/Firestore imports), non-video quick-view `Enter FoundUp · Member Portal ↗` (`gotjunk_001`), Floating Player `Enter FoundUp` (`move2japan`), and direct `/member/foundup.html?id=autopost` routing through `https://foundups.com/member/?enter={foundup_id}` -> `https://foundups.com/?signin=required` (`pfmall_product_return_v1`) -> `#inviteGate` -> admitted `/member/foundup.html?id={foundup_id}`.
- Full verification: `C:\Python312\python.exe -B public/member/tests/mall_scoped_video_browser.py` (`EXIT=0`, Chromium + WebKit green), all 6 Node VM suites (`EXIT=0`), and combined `pytest` (`2,290 passed, 0 failed`).

## 2026-11-16 — Build v20 floating player, edge tuck/restore, pinch transitions, and Chromium + WebKit verification

- Updated `mall_scoped_video_browser.py`, `mall_product_state_vm.mjs`, and `test_mall_tile_field.py` for `Build v20` / `pfmall-member-v20` (`?v=20` shell assets, top-anchored `Floating video player`, `WikiTube video player`, and warm `YT.Player` `loadVideoById` / `cueVideoById` reuse).
- Added `verify_floating_and_wikitube_gestures(browser_type)` and executed across **both Chromium and WebKit (iPhone Safari `375x812` and `844x390`)**: verified `375px` 3-column tile width `>= 120px` one-tap playback, top-anchored floating positioning while scrolling and selecting lower tiles, swipe-right edge tuck with continuous audio + `.video-player-tuck-handle` swipe-left/tap restore, accessible `Tuck player` / `Restore player` / `Open WikiTube` / `Floating player` / `Close player` / `Back` controls, intentional 2-finger pinch-out (`-> WikiTube` with immediate play attempt) and pinch-in (`-> Grid`) disambiguated from `<26px` jitter and horizontal rail scrolling, and bounded WikiTube sequential auto-advance + per-clip error skipping (`100`, `150`) + `MAX_CONSECUTIVE_AUTO_SKIPS = 5` halt (`queueHalted = true`) + truthful `autoplay-blocked` manual `Play video` button.
- Verification: `C:\Python312\python.exe -B public/member/tests/mall_scoped_video_browser.py` (`EXIT=0`, all Chromium + WebKit suites green), all 6 Node VM suites (`EXIT=0`, including `mall_product_state_vm.mjs` 23 passed), and combined `pytest -q -p no:cacheprovider public/member/tests modules/foundups/pfmall/tests` (`2,288 passed, 0 failed`). Physical iPhone Safari/PWA verification on staged preview remains a separate gate.

## 2026-11-22 — HPC Voice link selects the Vote skin

- Updated the scoped browser fixture's expected Voice link to `/contact#hpc`.
- Vote's 136 targeted Node tests passed, including canonical/public projection equality for this link. The full projection matches generator output.
- A live Chrome click from HPC v25 at 390px selected the HPC skin automatically. The broader player browser fixture was not rerun; no physical-device or player qualification is claimed.

## 2026-11-16 — Isolated iPhone YouTube baseline probe parameterization and Build v19 browser alignment

- Extended `modules/foundups/pfmall/tests/fixtures/hpc_iphone_playback_{probe.js,reference.html}` with allowlisted `?v=` (8 admitted HPC Shorts + 4 diagnostic-only Shorts) and `?host=youtube|nocookie` official-host comparison, bidirectional `Mall <-> official embed` selection retention, controls strictly below `#hpc-probe-embed`, sanitized `deployment.json` + `SW controller` provenance receipt, and explicit separation of IFrame `101/150` from screen-observed `LOGIN_REQUIRED` prompts.
- Reconciled remaining `"Build v18"` -> `"Build v19"` modal expectations in `mall_scoped_video_browser.py` (`lines 338, 506`). Physical iPhone Safari and Home Screen PWA gates across Wi-Fi and cellular remain `UNEXECUTED` pending real-device receipts from `012`.

## 2026-11-16 — Build v19 truth gates, activeVideo continuity, and test reconciliation

- Updated `mall_product_state_vm.mjs` (23 passed: `pfmall-member-v19` cache migration, ordinary `/member/` `activeVideo` persistence/validation, and HPC `sessionStorage` isolation) and `test_mall_product_state.py`.
- Extended `mall_property_listing_vm.mjs` with VM behavioral assertions for ordinary `/member/` `hpc` tile routing to `/member/?foundup=hpc`, `openDesktopVideo` `queueQuery` inheritance, and `restoreActiveVideo` (`autoplay: false`).
- Reconciled `mall_scoped_video_browser.py` (`Build v19`), `test_non_video_action_surfaces.py` (`internal_app`), and `test_navigation_planes.py` (`foundup_id`-based `Enter FoundUp` handoff and concierge-first gesture hint contract).
- Full member verification: `pytest -q -p no:cacheprovider public/member/tests` (`1531 passed, 0 failed`) and all 6 Node VM suites (`EXIT=0`).

## 2026-11-15 — Build v18 discovery filters, internal_app quick-view, and viewport verification

- Updated `mall_product_state_vm.mjs` (22 passed including `pfmall-member-v18` cache upgrade and `localStorage` `source_group` round-trip), `mall_scoped_video_browser.py` (`Build v18`), and `test_non_video_quickview_actions.py` (`internal_app`).
- Verified `1440x900`, `390x844`, `844x390`, and `320x700` member viewports via Python Playwright against an ephemeral localhost server (`verify_sprint6_viewports.py`): zero horizontal overflow, dynamic `Videos`/`Apps`/`HPC` pills, `gotjunk_001` `Open App` CTA, and state reload persistence.

## 2026-11-14 · Mall build identification

The scoped browser fixture checks the build next to #SchumerOUT at desktop
and phone widths, including space beside the civic action at 320 px. The
HPC and member plus menus display the same build. The worker fixture checks
that the label matches the installed v17 cache and that v16 is retired.

## 2026-11-14 · Shared dock phone reference

The existing Chromium and WebKit browser fixtures check the shared dock at
320/390/430 px portrait and 844 × 390 landscape. The updated tests exercise
the anchored plus panel, backdrop dismissal, the square in Red Dog's slot,
pointer release and cancellation, and a multiline transcript that can be
edited while the same provider frame plays. Independent review caught a
Stop button that could not be tapped after starting dictation from the
member mode sheet. The regression covers that entry separately from a
held pointer. The state fixture checks v16
installation, v15 retirement and retention of unrelated caches.

The broader targeted Python run had 601 passes and the same three existing
navigation assertions on the candidate and base `ebfce5717`.
`TestFoundUpHandoff` expects `fv-open-link` and `routing_prefix` and
`TestGestureHints` expects the former tap-to-play/pause hint. These are
outside the dock change. Browser fixtures use controlled provider and
speech events. They leave physical iPhone and real dictation verification open.

## 2026-11-14 · Phone WikiTube viewer

The base `510079b91` passed the existing scoped and desktop cases. The
phone regression uses the real member shell with controlled admission,
media and local speech. It checks in-card playback, the same iframe
through expansion and queue search, 320/390/430 px portrait and 844 × 390
landscape, native horizontal touch scrolling in Chromium, plus menu swipe,
foreground dictation with Stop and pointer cancellation, focus and scroll
return, and one provider frame. The worker fixture covers v14 to v15
upgrade and unrelated-cache retention. Physical devices and provider
playback are separate verification.

## 2026-11-14 · Member WikiTube controls

The controlled Chromium and WebKit member cases cover the Play root route,
guest sign-in, admitted grid and rows, inline dimensions, iframe continuity
into full view, queue search and keyboard return, plus and Red Dog actions.
The existing Chromium HPC cases cover the public route, responsive theater
and phone layout. The v14 fixture covers the cache upgrade.

Real YouTube in Chromium 143 played `JFp2l1fnf_4` inside a 512.5 × 240
CSS px selected slot. The same provider window advanced from 0.52 to
1.06 seconds while the clip expanded and an active queue search was
submitted. Closing left zero iframes. This run used the local Mall harness.

## 2026-11-13 · Invited desktop poster grid

The new browser case reproduced category rows on fresh desktop entry at
base `09da53549`. The candidate opened 15 mixed cards in eight columns at
1440 × 900 CSS px. The controlled player kept one provider iframe, retained
it on resize, and advanced the queue after both autoplay and manual Play.
The new desktop rail thumbnails meet the 120 × 70 CSS px minimum.
WebKit exposed a scroll snap that moved the originating tile out of view.
Explicit scroll restoration returned to the focused tile. A close at 680 px
after opening at 1440 px restored the same tile in its new row. Enter FoundUp
went to `/f/move2japan` after the player closed. The saved rows, wide touch,
card quick view and scoped HPC cases passed in the Chromium suite.

In a separate Windows Chromium 143 localhost dev-harness run, real YouTube
clip `JFp2l1fnf_4` advanced from about 0.41 s to 1.02 s in a 1440 × 694
CSS px iframe. The diagnostic saw
zero provider document or media requests before tile selection and zero
remaining player frames after closing. Live invited admission, deployment
and physical iPhone playback remain separate gates. The v13 cache fixture
passed 21 cases. The 600-case Python comparison had the same three inherited
assertions in `test_navigation_planes.py` as the base.

## 2026-11-13 · Public HPC and admitted member entry

The controlled Chromium fixture follows the real member shell through
sign-in redirect, invitation denial, return after admission and the HPC
theater. It also checks the registry link to the dedicated public host.
The actual boot fixture passes 26 cases and the state and service-worker
fixture passes 21. The latter checks v12 route assets, obsolete Mall cache
retirement and unrelated cache retention. Physical iPhone playback and
production member admission remain separate verification gates.

## 2026-11-12 · In-place phone video playback

The scoped browser fixture verifies that the selected thumbnail disappears
and the player occupies its original row for left, middle and right clips.
Close restores the card, focus and scroll position. The fixture verifies
landscape playback, toolbar pinch-out, filtered tiles, the same provider
frame across expansion and desktop resize, and the neutral 101/150 message.
The focused member suite passed 432 checks and the boot fixture passed 21.
Service-worker tests cover retiring v10 and installing v11.

## 2026-11-12 · HPC phone install and dock

The Chromium scoped fixture passed a manifest read, three-column phone
layout, dictation fallback and simulated local speech, search, disclosure,
and return from Vote and the public Red Dog briefing. It also checked
filtered playback continuity and immersive resize. Independent WebKit
checks covered the phone layout and install metadata, stable filter return
and the existing desktop theater. The focused member suite passed 432 tests,
the HPC catalog tests passed two, and the boot fixture passed 21. Physical
iPhone Home Screen installation and real device speech remain open.

## 2026-11-12 · Desktop search submission

Chromium and WebKit verified the 584 × 52 CSS px form, placement below the
video, Enter and magnifier playback, the no-result path, and continuity
through the phone layout. Actual YouTube in the candidate browser advanced
on desktop startup, Enter and magnifier selection, and 390 px inline play.
The focused player and field suites passed 251 checks, and the state/SW
fixture passed 20 with cache v9.

## 2026-11-12 · Desktop theater and breakpoint continuity

The scoped fixture passed desktop and phone behavior in Chromium. Independent
desktop verification in Chromium and WebKit confirmed queue search, startup
recovery, Voice return and the same iframe browsing context across resize.
The ordinary four-width browser fixture, property runtime, 21 admission cases,
and 20 state/service-worker checks passed. A warm Chromium upgrade cached
exact v8 bytes, retired v7, retained a separate cache and reopened HPC offline.

The broader media and PWA check reported 333 passes and six failures at both
990e320 and the candidate. The failures concern three absent empty media
directories and three older service-worker source expressions.

## 2026-11-11 · Scoped playback recovery

The independent Chromium fixture verified a 31-record collection, three
columns, pinned chrome, one inline player, in-place immersive expansion,
focus/Back/scroll restoration, and provider status recovery. The 320 px
manual Play fixture now checks host focus and Escape after playback.
The shared state/SW VM passed all 20 checks with v7, including explicit public
precache paths, reload on install and no credentials on those requests. A
Chromium upgrade probe confirmed v7 replaces a warm HTTP response, retires
the old Mall cache, preserves an unrelated app cache and reopens offline.
The broad member/catalog pass returned 1,540 passed with 11 failures that
also fail at the base (legacy global catalog shape and navigation copy).
The 12 catalog refresh safety checks also passed separately.
The [incident](../../../modules/foundups/pfmall/MEDIA_PLAYBACK_INCIDENT_HPC.md)
separates real provider playback from mocked events and physical iOS.

## 2026-11-11 · HPC scoped video and state

The shared product-state and service-worker VM covers exact hostname/query
selection, tab-local scroll data, catalog separation and declared asset versions.
The registry and catalog suites verify the Vote parent reference and reproducible
public projection. Mobile Chromium preview checks the grid, disclosure, shared
player, official YouTube embed, Vote handoff and sign-in boundary.

## 2026-10-25 | FX1 public directory and actual filter events

Independent closeout: the same 300 cases passed again in 6.63s, with two inherited
config warnings and zero Python socket/DNS attempts. Exact executed IDs and
warnings were captured in host scratch
`foundups-fx1-independent-20261025-efwm62i1/results.json`; original worker red/green
runs have session output, not a separate machine receipt. Parent browser checks
confirmed root FX navigation, five public cards, `$junk` search, empty results
and readiness filtering. Source and docs also received independent review with
no material findings. These are local results; hosting deployment is pending.

Base checkout: `8b2fccf64251097b647b7fc5a45dad75706a9192`. Read member/PFMall
README, INTERFACE, ROADMAP, ModLog and test inventories before authoring. Holo
owner retrieval failed `HOLOINDEX_AUTHORITY_ROOT_HEAD_MISMATCH` with UNKNOWN
freshness/index gap; exact current owner reads supplied the missing evidence.
WSP 15 pre-authoring allocation: C3/I4/D4/Impact4 = 15/P1.

Added the missing tests README first. Extended the existing
`test_route_contract_bridge.py` Node VM to retain actual listeners and invoke
bounded input/change actions, taking grid snapshots after each event. Reused the
existing inline owner, DOM/fetch guard and route tests. Added no test file,
framework, catalog record, network provider or model dependency.

Coverage: canonical ID/name/summary/ticker (including `$` and case/spacing),
missing/null/blank/non-string symbols, independent readiness/query interaction,
clear and empty recovery, escaped ticker text, discovery wording, failed catalog
and Return to Mall. Gateway navigation coverage extends the existing
`test_gateway_roc_shell.py`; its existing admission tests remain included.

Before the product change, `-k fx` produced **5 failed, 13 passed, 282 deselected**:
missing ticker matches, resulting filter recovery, and missing homepage FX link.
After the change, the two complete existing owners produced **300 passed,
0 failed, 0 skipped**, with two inherited unknown asyncio-configuration warnings.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
O:/Foundups-Agent/.venv/Scripts/python.exe -B -m pytest public/member/tests/test_route_contract_bridge.py modules/foundups/pfmall/tests/test_gateway_roc_shell.py --import-mode=importlib -o addopts= -p no:cacheprovider --basetemp <outside-checkout-scratch> -q
```

Fresh green scratch: `C:/Users/user/AppData/Local/Temp/foundups-fx1-green-524d67c6f19d48ff93cf2ada2a739b3f`.
Node runs with controlled I/O and a scratch working
directory. These tests verify source behavior and escaped output bytes; the VM
does not parse browser HTML or prove real browser layout, deployed routing,
provider authentication, claim verification, chain assets, liquidity or trading.
No previous aggregate pass count is presented as this run's evidence.

## 2026-10-23 | Bounded request normalization in the existing Mall field

Source baseline: `a048c24071e1a651b161025ba3342f14f3047280`; existing field blob
`966e59f748422a5aed2cf24694d01c6fe6636626` and property harness blob
`7cd57d0dcab2682906c20e6da4d2b5611ecb7622`. Read the module interface, roadmap,
this test inventory and the existing actual-field harness before extending it.
No test file, external dependency or separate search runtime was added.

Release-cache follow-up verified current main
`f2e9408ba950a80fe549887db39289e6aff04f27`: member worker blob
`89393c6f0ef95b6150873d819bb6ce5f45cc2be4` is unchanged from the baseline.
The matcher is a precached, cache-first shell asset, so advance only its existing
shell cache from v4 to v5. The existing product state/service-worker harness now
expects v5 installation and retirement of v4 while retaining poster/property
cache generations. Its original blob is
`a7efa398b9a34c27f0acdca2144ac75ef029bbbb`; only version-bound assertions changed.

The unchanged property harness passed first. The added “I'm looking for clothing”
regression then failed on unchanged source with zero results instead of the three
synthetic clothing records. After the bounded matcher repair, the same harness
passes straight/curly contractions, case/spacing, addressed request prefixes,
reciprocal clothing aliases, retained red/dog qualifiers, original query retention,
and literal unsupported negation/budget/size terms. The grouped-product cases
also refuse the new phrases without changing their declared projection.

Fresh Node v24.19.0 execution:

- `node public/member/tests/mall_property_listing_vm.mjs`: exit 0, all checks pass.
- `node public/member/tests/pfmall_control_dispatcher_vm.mjs`: exit 0, all checks pass.
- `node public/member/tests/public_discovery_concierge_vm.mjs`: 21 passed, 0 failed,
  0 skipped.
- `node public/member/tests/mall_product_state_vm.mjs`: 17 passed; this was the
  only harness rerun for the subsequent cache-generation change.

The first two harnesses do not emit numeric test totals. Existing navigation,
grouping, video compatibility and domain-isolation assertions were retained.
These receipts prove offline source behavior with bounded DOM fixtures, not
browser layout, deployed inventory, semantic shopping filters, speech, uploads,
payments or public release. Synthetic clothing records remain test data only.

## 2026-10-21 | CodeQL fixture repair and main reconciliation

Existing property VM now rejects raw script/image markup case-insensitively and
exercises lower-, upper- and mixed-case payloads through the real field/detail
owners. Leaf text reads decode escaped text without regex tag stripping; the
fixture explicitly rejects unsupported non-leaf reads. No production sanitizer,
scanner policy or suppression changed. The existing domain alias test extracts
its trusted inline script case-insensitively with tag boundaries.

Research: CodeQL `js/bad-tag-filter` and
`js/incomplete-multi-character-sanitization` query documentation; existing
module test inventories and the shared field/plane implementations.
WSP 00 canonical attempt failed because torch is absent; tracker check passes,
but no detector witness is claimed. WSP 97 lexical retrieval is bound to
`c1a4a7eb16afc4f0e51d20797ad3ac88589a7812`, freshness UNKNOWN/index gap true.
Missing semantic retrieval was supplemented by exact owner reads.

WSP 15 allocation: C2/I4/D4/Impact3 = 13 (P1), bounded CI repair. Execution
plane is repository maintenance; no WRE service or runtime activation.
Verification starts with both existing Node fixtures, expands to shared member,
projector, registry and security-gate tests, then requires exact-head CI.
Main `1c277a3c0d0524e450ed1dd56d2373480d640ebd` conflicts were limited to
security records and the generated test registry. Preserve the union of reviewed
bindings; regenerate the registry with its existing owner. No new exception.
Deployment and browser interaction remain separate, unverified gates.

Integrated replay (Python 3.12, pytest 9.1.1, plugin auto-load disabled,
`--import-mode=importlib`): **1673 passed, 3 failed, 0 skipped** across member,
property wrapper, projector, registry-schema and security-gate suites. The three
failure IDs are `TestFoundUpHandoff::test_open_link_exists`,
`TestFoundUpHandoff::test_routing_prefix_surfaced` and
`TestGestureHints::test_hint_items_present` in `test_navigation_planes.py`.
All three also fail on exact main `1c277a3c` in the same environment (41 other
navigation checks pass). No xfail/exclusion added. Initial collection without
importlib collided on test package names; initial dependency-limited replay had
missing-jsonschema failures/skips. Installing the declared test dependency and
using isolated imports removed those coverage gaps. Registry: 1740 tracked test
files, 270 quarantined; these are inventory counts, not executed test counts.

## 2026-10-18 | Recovered actual Mall product integration

Fresh final recovered-source command:

```bash
/tmp/move2japan-tests/bin/python -B -m pytest --import-mode=importlib \
  public/member/tests modules/foundups/move2japan/tests \
  modules/foundups/public_catalog_projector/tests/test_projector.py \
  modules/foundups/tests/test_foundup_registry_schema.py -q
```

Result: **1698 passed, 4 failed, 0 skipped in 11.52 seconds**. The four failures
are unchanged baseline expectations: navigation's `fv-open-link`,
`routing_prefix`, obsolete `Tap to play/pause`, and BC0 intent classification of
“is it expensive to live there”. The original tests and BC0 handler remain
unchanged from main. No suppression or unrelated repair was added.

Actual source VM receipts (counts overlap with Python wrappers):

- `member_product_boot_vm.mjs`: 21 checks, complete `memberRuntime` inline script
  with only dynamic imports routed to controlled test modules. Guest startup,
  Clerk failure/timeout, actual stored admission, no public account writes,
  missing invite status, sign-out and reversed account reads, same-account
  generation races, ordinary gate, account return and explicit video entry.
  Executed from the existing `test_localhost_dev_harness.py` owner.
- `public_discovery_concierge_vm.mjs`: 21 checks against the actual member plane
  and product template, real concierge and gestures. Includes visible shared
  briefing/recommendations, invite action, focus/profile handoff, strict guest
  revocation, captured callbacks and independent product filters.
- `mall_product_state_vm.mjs`: 17 checks on actual state/SW source. Separate
  namespaces, loading captures, bounded returns, deferred video restoration,
  explicit public caching, network fallback and HTML rejection.
- `mall_property_listing_vm.mjs`: actual field/plane/gesture behavior, both axes,
  stable listing identity, empty filters, source safety, modal scroll/focus,
  restored offsets and preserved ordinary category/grid behavior.
- Dispatcher VM and independent actual-field/dispatcher composition: geography
  refuses populated/empty global queries without mutation or success event;
  shared density and ordinary queries remain functional.
- Domain `property_search.cjs`: 28 factual catalog, geography, land, price, route
  and alias checks.

Independent reviewers replayed the field/state, concierge, boot and dispatcher
boundaries and found no remaining material blocker. The restored field is exact
blob `966e59f748422a5aed2cf24694d01c6fe6636626`; regenerated harness/account segments
have fresh receipts, not claims of identical lost bytes. Canonical registry:
1722 test files, 270 quarantined; generator output matches the previously uploaded
blob `1af2a9330d932d9d121331152f0d1ac3ddc1e03c`. No registry gate is weakened.

Browser layout, production auth, source availability, payments, live playback and
real offline browser operation remain outside these VM receipts. The historical
records below retain their original stage/source scope.

## 2026-10-18 | Responsive shared Mall discovery

Validation on the proposed branch:
- 251 passed across test_video_mall_field_runtime.py, test_search_mall_concierge_wiring_phase1.py and test_mobile_blockers.py. Two environment config warnings for unavailable asyncio plugin options.
- Existing pfmall_control_dispatcher_vm.mjs passed.
- New mall_responsive_browse.mjs passed in headless Chromium: 390/768/1024/1440 viewport widths, both scroll axes, stable grouped indexes, desktop card dragging, query aliases/location, truthful empty results, search during expansion, vertical collapse restoration, saved horizontal position, dispatcher payload validation and legacy grid switching.
- JavaScript syntax and git diff whitespace checks passed. Independent read-only review found no remaining material regressions after stable-index, category attribute and vertical restoration fixes.

Browser fixture uses 60 synthetic channels and intercepts network requests. This does not establish real authentication, provider playback, Safari/iPad hardware behavior, voice conversation, or personalized ranking. Runtime-owned browser dependencies were used; repository dependencies unchanged.

## 2026-10-17 | Property tiles and shared quick-view runtime

Extended `test_non_video_quickview_actions.py` with a Node runtime check using
`mall_property_listing_vm.mjs`. Existing dispatcher VM tests stub the render
APIs and cannot cover this seam; the new fixture executes the actual shared
gesture/tile/plane scripts with a bounded DOM. It requires only Node built-ins.

Covered: two properties under one FoundUp; separate selection/focus keys;
wrong-tenant/missing/duplicate identity rejection; tap/Enter/Space/pinch detail;
arrow navigation; repeated filter/reorder/empty updates without added page
listeners; inert state and Tab wrapping; HTTPS/no-userinfo source URLs; escaped
hostile text; ignored property video/token/poster fields; and retained video
Enter/fullscreen dispatch. Source checks and existing quick-view fixtures are
retained. First adversarial execution failed on raw angle brackets in an
attribute; escaping was fixed and the complete runtime replay passed.

Independent review exposed detached focus after detail replacement and vertical
scroll gestures closing long property details. The DOM fixture now models focus
loss when innerHTML removes its target; that regression failed before the repair.
Real gesture-engine touch events verify property scrolling remains open, lateral
navigation still works, and non-property swipe-up still closes. Outside-dialog
Tab/Shift-Tab recovery and the property-specific hint are checked as well.

Command: `node public/member/tests/mall_property_listing_vm.mjs`.
Focused pytest replay: **277 passed** across `test_non_video_quickview_actions.py`
(including the Node runtime), `test_video_mall_field_runtime.py`,
`test_tile_keyboard_a11y.py`, and `test_non_video_action_surfaces.py`.
Two initial source-window regressions were resolved by keeping Enter on the
existing fullscreen dispatch function and putting preview cleanup first;
the original assertions were retained.
Scope: local JavaScript behavior, no network, browser layout, live listings,
authentication, payment, production deployment or media permission proof.

## 2026-09-21 | Optional public discovery alias behavior (local and independent replay passed)

Extend test_route_contract_bridge.py with the actual inline JavaScript in an isolated Node VM,
synthetic Promise-based catalog responses and ordered history/render/context observations.
Final author replay:128 passed; exact base HTML:62 failed/66 passed, with zero forbidden effects.
The 48 existing cases remain intact;80 new cases cover aliases, paths, ambiguity, eligibility,
failed history/catalog and membership-before-fetch. Pending/rejected discovery exports a null
identity; successful canonical identity is preserved. Independent three-owner replay passed271overlapping cases, including these128; CI remains separate.
No real browser/authentication, external scripts, network, provider or tenant runtime is exercised.

# TestModLog — public/member/tests/

## 2026-09-21 | Public discovery / participation route contract reconciliation

`test_route_contract_bridge.py`: 34 passed / 11 failed on main `f7307291`;
the final corrected suite has 48 passing tests, no skips (three parser cases added). Retain canonical
identity, Firebase rewrite ordering, transitional member entry and tenant
catalog checks. Replace retired public iframe/entry_url/deep-link launch
expectations with the existing `/member/` participation handoff, scope-free
public catalog, sanitized projection and safe public-link contracts.
Inline-script checks exclude full-line comments and retired CSS, which had
made member-catalog and launch checks pass without testing executable code.
All HTML, JavaScript, catalogs and auth behavior remain byte-identical to main.
Initial replay:45 pass. Hosted CodeQL rejected regex extraction of uppercase
SCRIPT tags; replaced it with stdlib HTMLParser and three casing/attribute
controls. Final independent replay:48 pass. All11 in-memory mutations rejected; mocked
Node VM:6 route controls and4 mutations pass. These overlap the same contract;
no real browser, sign-in or tenant execution. Registry generator updates only
this module description;1651 entries/269 quarantined, classification unchanged.
Exact-head CI remains separate. Evidence: canonical RSI backlog. WSP 15/22/97/104.

Test evolution log for the p.fMALL member shell test suite.

---

## 2026-04-13 | Kosei entry_url Restored (WSP 104/97)

**File**: `test_route_contract_bridge.py` (modified)
**Tests**: 2 updated | **Class**: `TestKoseiTenantBinding` | **Result**: 45 passed
**Worker**: BX5

Updated tests after BX4 verified iframe embeddability:

| Test | What it checks |
|------|----------------|
| `test_kosei_has_entry_url` | entry_url is set to deployed app URL |
| `test_kosei_launch_readiness_is_ready` | Kosei is ready |

**Key context**: BX4 (PR #337) verified Kosei app renders inside FoundUps shell iframe. entry_url now truthfully set.

---

## 2026-04-12 | Kosei Tenant Binding Tests (WSP 104/97)

**File**: `test_route_contract_bridge.py` (extended)
**Tests**: 5 added | **Class**: `TestKoseiTenantBinding` | **Result**: 45 passed
**Worker**: BU

Validates Kosei as second canonical shell-bound FoundUp:

| Test | What it checks |
|------|----------------|
| `test_kosei_in_catalog` | Kosei exists in mall-video-catalog.json |
| `test_kosei_has_routing_prefix` | Catalog has `/f/kosei` routing |
| `test_kosei_has_data_namespace` | Catalog has `idb_kosei` namespace |
| `test_kosei_has_entry_url` | entry_url is set (after BX5) |
| `test_kosei_launch_readiness_is_ready` | Kosei is ready (after BX5) |

**Key context**: Kosei is bound to canonical shell routes with verified embeddable runtime. Landing at `/f/kosei`, app mount at `/f/kosei/app` embeds the deployed app.

---

## 2026-04-11 | GotJunk Frame-Compatibility Guard Test (WSP 104/97)

**File**: `test_route_contract_bridge.py` (modified)
**Tests**: 1 updated | **Class**: `TestGotJunkTenantBinding` | **Result**: 40 passed
**Worker**: BS

Updated test to guard against premature `entry_url` binding:

| Test | What it checks |
|------|----------------|
| `test_gotjunk_no_entry_url_until_frame_compatible` | entry_url absent until Cloud Run X-Frame-Options fixed |

**Key context**: Cloud Run returns `X-Frame-Options: SAMEORIGIN` which blocks iframe embed. Test enforces truthful readiness by asserting no entry_url until deployment allows framing.

---

## 2026-04-11 | Lane Autoplay and Enter FoundUp Tests (WSP 15/97/104)

**File**: `test_video_mall_field_runtime.py` (extended)
**Tests**: 25 new/updated | **Classes**: 2 | **Result**: 182 passed total
**Worker**: BL

Validates Shorts-style lane autoplay and Enter FoundUp button:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestEnterFoundUpButton | 11 | Button in tile HTML, navigateToFoundUp function, stable ID routing, canonical /f/ route, click handler, CSS exists, visible on preview, **fullscreen Enter button**, **fullscreen handler**, **expanded mode parent routing**, **expanded mode ID resolution** |
| TestLaneAutoplay | 14 | Lane state variables, startLanePreview, advanceToNextInLane, loop policy, YouTube onStateChange, HTML5 ended event, togglePlay uses lane, stop resets state, API exposed, no double-tap entry, keyboard Enter opens fullscreen, **lane state survives preview startup** |

**Key behaviors verified**:
- Lane autoplay tracks `currentLaneFoundupIndex` and `laneVideoIndex`
- Video end detected via YouTube `onStateChange` (data === 0) and HTML5 `ended` event
- Queue end policy: loop to start (Shorts-style)
- `navigateToFoundUp(foundupId)` uses stable identity from `data-foundup-id`
- Navigation routes to `/f/{foundup_id}` (WSP 104 canonical)
- Double-tap entry removed from tile click handler
- Keyboard Enter opens fullscreen (not enterFoundUp)
- `stopInlinePreview()` resets lane state
- **Lane state set AFTER stopInlinePreview** (survives startup)
- **Fullscreen player has Enter FoundUp button** with `data-action="enter"`
- **Expanded mode routes to parent FoundUp ID** via `mallCatalog[expandedFoundUp]`

---

## 2026-04-11 | FoundUp App Mount Tests (WSP 104/97)

**File**: `test_route_contract_bridge.py` (extended)
**Tests**: 18 new | **Classes**: 6 new | **Result**: 37-40 passed (3 skipped if firebase.json absent)
**Worker**: BN

Validates `/f/{foundup_id}/app` canonical app mount per WSP 104:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestFirebaseRouting | 3 | Skipped if firebase.json not tracked (deployment config) |
| TestAppMountRoute | 6 | App detection, container CSS, entry_url handoff, back link, sandbox, error state |
| TestAppMountDeepLinks | 2 | Deep path capture, path forwarding to iframe |
| TestLaunchAppCTA | 4 | CTA exists, links to /app route, conditional on entry_url, recommendation added |
| TestGotJunkTenantBinding | 4 | Catalog entry, routing_prefix, data_namespace, no entry_url yet |
| TestCatalogArrayHandling | 2 | Array.isArray check, /foundups/ URL resolution |

**Key implementation verified**:
- `/f/{id}/app` detected via `isAppMount` flag
- App container renders with sandboxed iframe
- `entry_url` from catalog determines app entry point (fully resolved)
- Missing `entry_url` shows "App Not Ready" error (GotJunk current state)
- Deep paths forwarded as `?path=` param
- Launch App CTA on landing (conditional on entry_url)
- Red Dog recommendation "Launch App" added
- GotJunk catalog entry exists (routing_prefix, data_namespace) but no entry_url yet
- Catalog array format handled correctly
- Relative URLs resolve to `/foundups/{id}/` not routing_prefix
- TestFirebaseRouting uses pytest.mark.skipif for clean checkout compatibility

---

## 2026-04-10 | Route Contract Bridge Tests (WSP 104/97)

**File**: `test_route_contract_bridge.py` (rewritten)
**Tests**: 22 | **Classes**: 7 | **Result**: 22 passed
**Worker**: BM

Validates WSP 104 canonical landing route cutover from redirect bridge to direct render:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestCanonicalRouteExists | 3 | Landing HTML exists, parses foundup_id, fetches catalog |
| TestFirebaseRouting | 3 | firebase.json has /f/** rewrite before catchall |
| TestCanonicalRouteBehavior | 4 | Missing ID error, invalid ID, mall fallback, subpath capture |
| TestCanonicalRouteRendering | 3 | No redirect, renders entry content directly, marks canonical |
| TestWsp104Compliance | 3 | Canonical route displayed, no transitional redirect, path-based identity |
| TestSubpathForwardCompatibility | 3 | Subpath captured, info displayed, /app mount comment |
| TestTransitionalFallbackPreserved | 3 | foundup.html still exists and accepts id param |

**Key changes**:
- Tests verify `/f/{foundup_id}` renders content directly (no `location.replace`)
- Tests verify identity from `window.location.pathname`, not query params
- Tests verify subpath capture for future `/f/{id}/app` mount
- Transitional fallback (`/member/foundup.html?id=`) preserved for backward compat

---

## 2026-04-10 | Portrait Tile Geometry Tests (WSP 15/97)

**File**: `test_video_mall_field_runtime.py` (extended)
**Tests**: 5 new | **Class**: `TestPortraitTileGeometry` | **Result**: 159 passed total
**Worker**: BJ

Validates portrait-first 9:16 tile geometry for Shorts-style video wall:

| Test | What it covers |
|------|----------------|
| test_tiles_are_portrait_aspect | `aspect-ratio: 9 / 16` in CSS |
| test_default_columns_is_three | `--field-columns: 3` default for mobile-first |
| test_tile_radius_is_minimal | `border-radius: var(--tile-radius, 0.4rem)` for low chrome |
| test_gap_is_tight | `gap: var(--tile-gap, 0.2rem)` for dense wall |
| test_js_default_density_is_3x5 | `currentDensity = '3x5'` in JS |

**Updated tests**:
- `test_density_preset_classes`: Updated from `2x3/3x4/3x5/5x8` to `3x4/3x5/4x6/5x8`
- `test_touch_padding_value`: Updated from `2.4rem` to `1.5rem` for low-chrome layout

---

## 2026-04-10 | Preview Resource Hardening Tests (WSP 15/97)

**File**: `test_video_mall_field_runtime.py` (extended)
**Tests**: 13 new | **Class**: `TestPreviewResourceHardening` | **Result**: 154 passed total
**Worker**: BD

Validates inline preview resource discipline for mobile/PWA:

| Test | What it covers |
|------|----------------|
| test_stale_callback_guard_increment_first | `previewGeneration++` happens FIRST in teardown |
| test_html5_video_load_called | `video.load()` releases media buffers |
| test_html5_video_removed_from_dom | Video element removed from parent on teardown |
| test_html5_video_onerror_cleared | `onerror` handler cleared to prevent stale callback |
| test_visibility_handler_bound | `bindVisibilityHandler()` exists and called |
| test_visibility_change_pauses_preview | `visibilitychange` pauses preview when hidden |
| test_invalid_url_failsafe | URL validated before preview attempt |
| test_youtube_error_callback_guarded | YT `onError` checks generation guard |
| test_html5_video_error_handler | `video.onerror` fails quietly |
| test_fullscreen_handoff_cleanup | `openFullscreenFromTile` stops preview first |
| test_expand_cleanup | `expandFoundUp` stops preview first |
| test_collapse_cleanup | `collapseFoundUp` stops preview first |
| test_visibility_bound_guard | Handler has double-bind guard |

**Updated test**:
- `test_one_active_preview_rule`: Updated to check for defensive cleanup comment

---

## 2026-04-09 | Tile Keyboard Accessibility Tests (WSP 15/97)

**File**: `test_tile_keyboard_a11y.py` (new)
**Tests**: 27 | **Classes**: 6 | **Result**: 27 passed
**Worker**: BC

Validates WCAG 2.1 Level AA keyboard accessibility for Mall tiles:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestTileFocusVisibility | 5 | tabindex, aria-label, focus-visible ring, hover/focus separation |
| TestKeyboardActivation | 4 | keydown handler, Space/Enter/Escape key behavior |
| TestControlAccessibility | 7 | Audio/expand button aria-labels, titles, focus-visible CSS |
| TestFocusReturn | 5 | returnFocusId tracking, focus restore by stable identity |
| TestMallPlanesFocusStyles | 4 | Close button, CTA, secondary link focus styles |
| TestARIASemantics | 2 | Article element, mall-planes keyboard handler |

**Key A11y improvements verified**:
- Tiles have visible purple focus ring (`box-shadow: 0 0 0 3px rgba(141, 113, 255, 0.35)`)
- Keyboard Enter/Space parity with pointer interactions
- Focus returns to originating tile by `foundup_id` (stable across projection/filter changes)
- Control buttons (audio/expand) focusable with proper labels
- `test_focus_return_uses_stable_identity` validates closeView queries by `data-foundup-id`, not `data-index`

---

## 2026-04-09 | Non-Video Action Surface Phase 2 Tests (WSP 15/97)

**File**: `test_non_video_quickview_actions.py` (extended)
**Tests**: 17 new/updated | **Classes**: `TestQuickViewActionSurface`, `TestOverlayActionSurface`, `TestQuickViewActionCSS`, `TestOverlayActionCSS` | **Result**: 42 passed total
**Worker**: BB

Validates dominant primary CTA and demoted secondary path:

| Test | What it covers |
|------|----------------|
| test_renders_primary_cta_class | `.fv-primary-cta` used for source action |
| test_renders_secondary_link_class | `.fv-secondary-link` for demoted entry path |
| test_renders_source_context | `.fv-source-context` shows type + domain |
| test_extract_domain_helper | `extractDomain()` for destination context |
| test_secondary_link_says_more_about | "More about {name}" text |
| test_overlay_renders_primary_cta_class | Overlay uses `.foundup-overlay-primary-cta` |
| test_overlay_renders_secondary_link_class | Overlay uses `.foundup-overlay-secondary-link` |
| test_overlay_renders_source_context | Overlay context with domain |
| test_overlay_has_actions_container | `.foundup-overlay-actions` container |
| test_overlay_extract_domain_helper | Overlay `extractDomain()` helper |
| test_video_primary_cta_is_open_foundup | Video entries retain Open FoundUp |
| test_overlay_video_primary_cta_is_open_foundup | Overlay video entries unchanged |
| test_primary_cta_styles (CSS) | `.fv-primary-cta` styled dominant |
| test_secondary_link_styles (CSS) | `.fv-secondary-link` styled demoted |
| test_source_context_styles (CSS) | `.fv-source-context` styled subtle |
| test_overlay_primary_cta_styles (CSS) | Overlay primary CTA styled |
| test_overlay_actions_container (CSS) | Overlay actions container styled |

---

## 2026-04-09 | Mall Locomotion and Gesture Polish Tests (WSP 97)

**File**: `test_video_mall_field_runtime.py` (extended)
**Tests**: 18 new | **Class**: `TestMallLocomotionAndGestures` | **Result**: 141 passed total
**Worker**: AP

Validates desktop drag-to-scroll, tap guard, and scroll edge shadows:

| Test | What it covers |
|------|----------------|
| test_drag_scroll_instance_variable | `dragScrollInstance` handler tracking |
| test_tap_guard_active_variable | `tapGuardActive` prevents drag→tap race |
| test_bind_drag_scroll_function | `bindDragScroll()` exists |
| test_bind_scroll_state_function | `bindScrollState()` for edge shadows |
| test_tap_guard_in_click_handler | Guard check in click handler |
| test_is_dragging_class_applied | `.is-dragging` added during drag |
| test_is_dragging_class_removed | `.is-dragging` removed after drag |
| test_tap_guard_cleared_with_delay | 100ms delay before clearing guard |
| test_wrapper_cursor_grab_css | `cursor: grab` affordance |
| test_is_dragging_cursor_grabbing_css | `cursor: grabbing` during drag |
| test_touch_action_pan_css | `touch-action: pan-x pan-y` clarity |
| test_scroll_edge_shadow_elements | `::before`/`::after` shadow elements |
| test_can_scroll_up_class | `.can-scroll-up` shadow visibility |
| test_can_scroll_down_class | `.can-scroll-down` shadow visibility |
| test_scroll_state_updated_on_scroll | Scroll event updates classes |
| test_drag_moved_threshold | 5px threshold before guard activates |
| test_interactive_elements_excluded_from_drag | Buttons excluded from drag |
| test_two_dimensional_scroll | X and Y scroll support |

---

## 2026-04-09 | Inline Preview AR Tests (WSP 97)

**File**: `test_video_mall_field_runtime.py` (extended)
**Tests**: +40 new, -4 removed | **Result**: 123 passed total
**Worker**: AR

Removed `TestTapPlayPause` (4 tests — asserted stale fullscreen-on-tap behavior).
Added 6 AR test classes:

| Class | Tests | Covers |
|-------|-------|--------|
| TestTapInlinePreviewAR | 12 | Preview lifecycle, generation guard, YouTube/HTML5 paths |
| TestPreviewControlsAR | 7 | Audio/expand buttons, public API exposure |
| TestInlinePreviewAudioStatesAR | 8 | 4 CSS states, SVG paths, innerHTML swap |
| TestPausedPreviewIndicatorAR | 4 | Paused state visibility, touch override |
| TestMediaFieldMappingAR | 5 | `embed_url`/`source_url` canonical fields, priority order |
| TestAudioButtonAccessibilityAR | 4 | `aria-label`/`title` update per mute state |

---

## 2026-04-08 | Expanded Video Field Animation Tests (WSP 97)

**File**: `test_video_mall_field_runtime.py` (extended)
**Tests**: 13 new | **Class**: `TestExpandCollapseAnimation` | **Result**: 82 passed total
**Worker**: AK

Validates FLIP animation for expand/collapse transitions:

| Test | What it covers |
|------|----------------|
| test_flip_layer_class_exists | `.mall-flip-layer` in CSS |
| test_flip_animating_transition_class | `.flip-animating` class in CSS and JS |
| test_flip_collapsing_transition_class | `.flip-collapsing` class in CSS and JS |
| test_geometry_transition_properties | left/top/width/height 280ms/250ms transitions |
| test_reduced_motion_bypass | `prefers-reduced-motion: reduce` media query |
| test_prefers_reduced_motion_function | `prefersReducedMotion()` helper |
| test_create_flip_layer_function | `createFlipLayer()` helper |
| test_cleanup_flip_layer_function | `cleanupFlipLayer()` helper |
| test_expand_source_index_tracked | `expandSourceIndex` state |
| test_expand_source_visual_stored | `expandSourceVisual` for collapse continuity |
| test_flip_layer_positioned_fixed | `position: fixed` on layer |
| test_animation_cleanup_happens | `cleanupFlipLayer(flipLayer)` called |
| test_will_change_optimization | `will-change:` GPU hint |

---

## 2026-04-03 | Shell Bridge Interceptor Tests (WSP 97)

**File**: `test_shell_bridge_interceptor.py`
**Tests**: 37 | **Classes**: 9 | **Result**: 37 passed
**Worker**: F

Validates postMessage interceptor per `EXTERNAL_FOUNDUP_BRIDGE_CONTRACT.md`:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestInterceptorExists | 4 | File exists, IIFE wrapper, init function, message listener |
| TestMessageTypeHandling | 3 | agent_request type check, non-object rejection, handleMessage |
| TestRouteHandling | 4 | openclaw_search route, handlers object, dispatchRequest, unknown_route error |
| TestActionHandlers | 6 | semantic_search, wsp_lookup, unknown_action error, query/limit/protocol_number extraction |
| TestResponseFormat | 5 | agent_response type, status field, data field, results array, quantum_coherence |
| TestOriginValidation | 4 | Origin check, allowedOrigins list, same-origin allowed, disallowed rejected |
| TestStubMode | 4 | Stub indicator, setTimeout delay, shellBridgeBackend hookpoint |
| TestPublicAPI | 4 | window.shellBridgeInterceptor, addAllowedOrigin, setBackend, getConfig |
| TestHTMLIntegration | 3 | Included in index.html, foundup.html, loaded before concierge |

**Contract compliance**: Section 2.1 (semantic_search), 2.2 (wsp_lookup), 3.1 (response format)

---

## 2026-04-02 | Search Mall Concierge Wiring Phase 1 (WSP 97)

**File**: `test_search_mall_concierge_wiring_phase1.py`
**Tests**: 45 | **Classes**: 8 | **Result**: 45 passed
**Worker**: C

Validates concierge search surface wired to B's real field-scope API:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestCreatorSearchPill | 4 | Pill exists, emits command, injects channels, opens search input |
| TestSearchMallButton | 3 | Button exists, emits command, opens search input |
| TestSearchInputWiring | 10 | Input calls searchByCreator, clears on empty, Escape, clear button |
| TestTypeofGuards | 2 | typeof guards on searchByCreator and clearFieldScope |
| TestPublicAPISearch | 8 | openSearchMall/searchByCreator/clearSearch on window.redDog |
| TestBSearchAPIExists | 5 | B's real APIs exist: searchByCreator/filterByCategory/Tag/clear/get |
| TestSearchCSS | 6 | Container, input 44px, clear 44px, placeholder styling |
| TestNoRegression | 7 | Personal Mall, channel attachment, AI tools, briefing, modes |

**Key design decisions**:
- Creator search pill and Search Mall button both open the same search input
- Search input calls `mallTileField.searchByCreator(query)` on every keystroke
- Clear resets input, hides container, and calls `mallTileField.clearFieldScope()`
- `setProjection('search')` is NOT used — confirmed not a valid projection value

---

## 2026-04-02 | Concierge Channel Attachment Phase 1 (WSP 97)

**File**: `test_concierge_channel_attachment_phase1.py`
**Tests**: 66 | **Classes**: 8 | **Result**: 66 passed
**Worker**: C

Validates channel/account attachment surface and Mall projection hooks:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestChannelsModeAction | 6 | 'channels' mode in mode sheet, opens plane, injects section, scrolls |
| TestChannelListRendering | 13 | CHANNEL_PLATFORMS (4 types), catalog reader, row markup, video count |
| TestAttachDetachToggle | 6 | toggleChannelAttach, attach/detach commands, attached class, state |
| TestMallProjectionHooks | 9 | Populate/Personal/Search Mall buttons, commands, setProjection, typeof |
| TestRedDogAPIChannels | 6 | openChannels/getChannels/toggleChannel/populateMyMall/openPersonalMall/openSearchMall |
| TestChannelCSS | 10 | Section/row/icon/info/name/meta/toggle/actions classes, phone 44px |
| TestTruthfulHooks | 3 | No fake AI, no fetch, all commands use emitRedDogCommand |
| TestNoRegression | 13 | window.redDog, AI tools, briefing, recs, modes, CSS preserved |

**Key design decisions**:
- Channel data sourced from `window._mallVideoCatalog` (B's catalog)
- Attach/detach uses local state + `reddog:command` events (no backend)
- Mall projection hooks emit commands + call `setProjection()` with typeof guards
- All interactive elements 44px minimum on phone (WCAG)

---

## 2026-04-02 | Red Dog Mall Controls Phase 1 (WSP 97)

**File**: `test_reddog_mall_controls_phase1.py`
**Tests**: 81 | **Classes**: 9 | **Result**: 81 passed
**Worker**: C

Validates Red Dog AI tools controls for Mall projection:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestAIToolsModeAction | 6 | 'tools' mode in mode sheet, opens plane, injects section |
| TestCategoryProjection | 13 | 6 categories, setCategory, typeof guards, default 'all' |
| TestCreatorEntityHook | 2 | Creator search button, command emission |
| TestDensityPresets | 10 | 4 presets (2x3/3x4/3x5/5x8), setDensity, API guard |
| TestMotionMode | 7 | Snap/Glide toggle, default snap, API guard, command event |
| TestTruthfulHooks | 9 | No fake AI, no fetch, CustomEvent dispatch, briefing state |
| TestRedDogAPIExtensions | 7 | openTools/set/getCategory/Density/MotionMode on window.redDog |
| TestAIToolsCSS | 10 | Pills, active state, mono font, 44px phone targets |
| TestNoRegression | 17 | All prior Red Dog behaviors preserved |

**Key design decisions**:
- All controls emit `reddog:command` CustomEvent for B to wire
- typeof guards on all `mallTileField` API calls
- No backend calls, no fake AI responses
- Briefing reflects current category/density/motion when non-default

---

## 2026-04-02 | Red Dog FoundUp Entry Alignment Phase 7

**File**: `test_reddog_foundup_entry_alignment_phase7.py`
**Tests**: 65 | **Classes**: 7 | **Result**: 65 passed
**Worker**: C

Validates entry-page Red Dog alignment with Mall Red Dog:

| Class | Count | What it covers |
|-------|-------|----------------|
| TestDigitalTwinIdentity | 4 | "Your digital twin" subtitle, logo, aria-label |
| TestEntryBriefing | 12 | Briefing container, 6 data fields, CSS, populate hook |
| TestEntryRecommendations | 16 | 4 local actions, pills, smooth scroll, clipboard, no backend |
| TestFABAlignment | 6 | State ring, active class, WCAG 44px, safe area, gradient |
| TestEntryRedDogAPI | 8 | window.entryRedDog: open/close/toggle/isOpen/getContext |
| TestConciergeTopicsUpdated | 4 | "Who is Red Dog?" digital-twin topic, 4 entry topics |
| TestNoRegression | 15 | Entry shell, Mall Red Dog, concierge.js all preserved |

---

## 2026-04-02 | Red Dog Mobile Ergonomics Phase 6

**File**: `test_reddog_mobile_ergonomics_phase6.py`
**Tests**: 43 | **Classes**: 5 | **Result**: 43 passed
**Worker**: C

| Class | Count | What it covers |
|-------|-------|----------------|
| TestAvatarTouchTarget | 4 | 44px WCAG minimum on avatar/trigger/img/placeholder |
| TestMobileSpacing | 10 | 480px query, safe-area, dvh, option/invite 44px targets |
| TestModeSheetPhone | 5 | Mode action 44px, sheet wider, briefing/rec phone styles |
| TestInteractionGrammar | 10 | Tap/double-tap/hold, pointer guards, swipe, escape, scrim |
| TestNoRegression | 14 | Briefing/recs/invites/options/mode sheet/desktop query |

---

## 2026-04-02 | Red Dog Recommended Actions Phase 5

**File**: `test_reddog_recommended_actions_phase5.py`
**Tests**: 63 | **Classes**: 6 | **Result**: 63 passed
**Worker**: C

---

## 2026-04-02 | Red Dog Context Briefing Phase 4

**File**: `test_reddog_context_briefing_phase4.py`
**Tests**: 48 | **Classes**: 6 | **Result**: 48 passed
**Worker**: C

---

## Suite Summary

| File | Tests | Worker | Phase |
|------|-------|--------|-------|
| test_video_mall_field_runtime.py | 182 | AK/AP/BL | Animation + Locomotion + Lane Autoplay |
| test_concierge_channel_attachment_phase1.py | 66 | C | Channel attachment |
| test_reddog_mall_controls_phase1.py | 81 | C | WSP 97 controls |
| test_reddog_foundup_entry_alignment_phase7.py | 65 | C | Entry alignment |
| test_reddog_mobile_ergonomics_phase6.py | 43 | C | Phone ergonomics |
| test_reddog_recommended_actions_phase5.py | 63 | C | Recommended actions |
| test_reddog_context_briefing_phase4.py | 48 | C | Context briefing |
| (other member tests) | ~446 | B/mixed | Mall shell, tiles, etc. |
| **Total** | **994** | | |
