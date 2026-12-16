# Member Area Module Change Log

## 2026-12-17 — Keep capture authorization in the originating Mall

Give each camera popup a fresh tab UUID and require it on attachment retries.
Only the same-origin Mall request uses the server intent. AutoPost rejects
server intent tokens in camera URLs. WSP 50, 71, 97 and 102 §8A.

## 2026-12-17 — Compose PR #2439 Camera Return, PR #2510 ClassAction Routes, and AutoPost Reaction Bridge (`autopost-mall-integration-20261217`)

- Ported PR `#2439` (`8b7a50ca7`) dock & camera return work onto `origin/main` (`d6cfb9a19`): `addVideoPosition` preference (`mall-state-restore.js`, `mall-tile-field.js`, `mall_admission_preferences_vm.mjs`), `pagehide`/`pageshow` `scopedPageHidden` guard, `rememberCameraFocus`/`restoreCameraFocus`/`scheduleCameraFocus` (`mall-video-projection.js`), paged video grid dock clearance (`mall-tile-field.css`), and `mall_camera_return_browser.py`.
- Aligned `cameraDestination()` in `public/member/js/mall-video-projection.js` with the Frozen Allowlist (`hpc.foundups.com`, `play.foundups.com`, `foundups.com`, `classaction.foundups.com`, `/f/classaction`, `/classaction/...`), rejecting hashes, credentials, arbitrary origins, and private query fields.
- Implemented `public/member/js/classaction-reaction-bridge.js` (`window.classActionResearch`: `isMember`, `admit`, `revoke`, `reactions`, `startCapture`, `signInFromReader`, `takeReaderReturn`, `readerReturn`), loaded cleanly in `public/member/index.html` and precached in `public/member/member-sw.js` while keeping guest boot Clerk-free and excluding `/pfmall/classaction` and `/pfmall/team` from service-worker caching.
- Added composed Node VM suite `public/member/tests/mall_autopost_bridge_vm.mjs` verifying Frozen Allowlist, guest isolation, Clerk JWT isolation across AutoPost popup `postMessage`, `/pfmall/classaction/reactions/{intent,attach}`, attachment failure retry, reading anchor/scroll restoration, and zero WAVE `503` substitution.
WSP 11/15/22/50/71/97/102.

## 2026-12-14 — Authenticated spoken Red Dog private member Mall creation (`MALL-REDDOG-MEMBER-CREATE-20261208`)

- Extended `public/member/js/mall-tile-field.js` with session-bound private member Mall creation (`setAuthenticatedMemberSession`, `getAuthenticatedMemberSession`, `parseMemberMallSpokenIntent`, `requestMemberMallCreate`, `confirmMemberMallCreate`, `cancelMemberMallCreate`, `getPendingMemberMallRequest`, `getMemberMalls`, `openMemberMall`, `returnToCaller`) and `member_mall` scope filtering + banner/return button rendering, preserving `hpc` / `foundup_registry.json` (`parent_foundup_id: "hpc"`, `civic_parent_lineage: ["voteballots", "hpc"]`) without mutating HPC.
- Bound `owner` and `tenant` strictly from verified Clerk admission + identity in `public/member/js/account-concierge.js` (`handleSpokenRequest`, `confirmMemberMall`, `cancelMemberMall`, `getMemberMalls`, `openMemberMall`, `returnToCaller`, `[data-reddog-member-mall-prompt]`), failing closed on guest/unauthenticated requests or spoofed owner/tenant payloads.
- Added dispatcher routes (`request_member_mall`, `confirm_member_mall`, `cancel_member_mall`, `open_member_mall`, `return_member_mall_caller` plus spoken member-Mall handling in `voice_or_text_intent`) in `public/member/js/pfmall-control-dispatcher.js`, and ensured `public/member/js/mall-state-restore.js` does not falsely mark rejected foreign `member_mall` scopes as restored.
- Enforces create-exactly-once idempotency on repeat requests, tenant-partitioned `localStorage` persistence (`pfmall_member_malls_v1:<tenant>`), zero storage/scope mutation on cancel, and caller restoration across both Flat Mall scope/scroll and Fractal Mall focus/lens.
WSP 11/15/22/50/97/99.

## 2026-12-13 — Expanded-mode dock clearance & discovery LF attribute (`MALL-PLAY-MOBILE-20261210`)

- Added `[data-mall-open-landing="play"] .mall-tile-field.expanded-mode { padding-bottom: calc(104px + var(--safe-bottom, 0px)); }` in `public/member/css/mall-tile-field.css` so expanded FoundUp video grids and `Load more videos` scroll clear of the floating bottom Search Dock on mobile viewports.
- Added `public/member/discovery/** text eol=lf` in `.gitattributes` so Windows checkouts materialize exact LF bytes matching `test_refresh_catalog_safety.py::TestPublicDiscoveryPages`.
- Updated `public/member/tests/mall_public_tv_browser.py` (`load_all_cards`) to read `total` from `/member/discovery/catalog.json` (`18`) rather than hardcoding `17`, and added a CSS regression assertion in `public/member/tests/test_mobile_blockers.py`.
WSP 15/22/50/97.

## 2026-12-11 — Opt-in reversible GotJunk 2 adapter preview on entry page (`GOTJUNK-REFACTOR-20261211`)

- Added `public/member/js/gotjunk-mall-adapter.js` (`window.gotJunkMallAdapter`) and minimal hook in `public/member/foundup.html` (`?adapter=gotjunk2`), keeping `gotjunk1_fallback` as the default so unmodified `/member/foundup.html?id=gotjunk_001` preserves prior behavior verbatim.
- Preserves `gotjunk_001`, `/f/gotjunk_001`, legacy Cloud Run fallback URL, and `got-junk-pwa` / `captured_items`; exposes mobile 44px filter/rollback controls, synthetic public-vs-owner projection isolation, offline capture queue deduplication/conflict blocking, and instant rollback to GotJunk 1 fallback.
- Synthetic verification and bounded local HTTP preview only; no live Firestore/IndexedDB access, no deployment, and no changes to `MALL-POPUP-GOTJUNK-001-20261210`. WSP 22/50/97.

## 2026-12-10 — Mobile navigation, canonical alias resolution, child tags & unavailable state (`MALL-PLAY-MOBILE-20261210`)

Reconciled Play FoundUps Mall tiles against Kitchen Menu `1a9XeCsXYXoZcEGEO-6oVLHqm1wBUR3Fn` without mutating `modules/foundups/foundup_registry.json`, duplicating PR `#2549`'s welcome overlay, or exposing hidden/restricted items (`the_affair` remains gated by `PROTOTYPE_GATE.md`; `holoindex_prod_01` keeps its public preview while index data stays private and no new public route is added; `getk` keeps its live HTTPS landing under registry gating with no unapproved public card):
- Added child discovery tags to `public/member/mall-video-catalog.json` (`eduit`: `storytime`, `sumophonics`; `kids_episodes`: `storytime`; `voteballots`: `oversight`; `esingularity_001`: `yumori-me`) without creating separate tenant tiles, regenerated `public/member/discovery/` (`d31c2ec3f25b0db6510acdc81e9568d46d0abb731e6e4560a3244aedca73da22`), and tracked all emitted discovery shards including `videos/undaodu/` (`git add -f`).
- Updated `public/member/js/mall-tile-field.js` (`matchesFoundUpId`, `focusEntityCard`, `openEntityById`, `matchesCatalogQuery`, and clearing `#mallUnavailableBanner` on `searchCatalog`) and `public/member/js/mall-planes.js` (`openFoundUpById`) so canonical aliases (`antifafm_001` -> `antifafm`, `science_swarm_hub` -> `science_swarm`) and child tags resolve cleanly without duplicate cards while preserving zero-video lookup semantics.
- Updated `public/member/js/mall-video-projection.js` (`mountOpenMall`) and `public/member/css/mall-tile-field.css` so valid `?foundup=<id>` deep links open or reveal the card, unknown/unavailable `?foundup=` renders `#mallUnavailableBanner` with a `>= 44x44px` `Browse all FoundUps` recovery button, and zero-match search renders `Clear search` (`.mall-empty-reset`).
- Fixed sub-44px header, scoped banner, and unavailable return touch targets in `public/member/css/member.css` (`.mall-brand-minimal`, `.mall-brand-ln`), `public/member/css/mall-video-projection.css` (`[data-mall-video-scope="hpc"] .mall-hpc-banner-link` `min-height: 44px` flex container for `320px` WebKit), and `public/member/foundup.html` (`.entry-back`, `.entry-return-btn`, `renderNotFound()`), plus `bottom: 3.15rem` clearance for `.mall-tile-queue-count` under `@media (max-width: 380px)`.
WSP 15/22/50/97/104.

## 2026-12-05 — Keep provider guidance clear of the floating rail

Hosted481e6ad6 passed functional browser checks, but independent screenshots
showed the existing ready/loading message underneath the image rail. The first
flow-row correction at e58ce989 cleared that overlap but moved the Canvas31px
when the message appeared; independent rendered review held release.
Reuse the existing Dock bounds owner to float the same provider message above
the measured rail. Observe rail-size changes through the same resize observer
and remove its owned geometry value when the Dock returns. Keep failure guidance,
media state, stage, queue and Dock owners intact. No new status surface or hidden
error. Successor rendered geometry and release gates remain pending.
WSP50/71/97/99.

Advance the existing shell build, asset query and member-worker cache together
to v30 so visitors returning from the held v29 preview receive the corrected
stylesheet. The existing activation owner retires the v29 member cache while
preserving poster/property and unrelated caches. Update the current worker and
displayed-build fixtures; no root worker, storage key or permission change.

## 2026-12-05 — Keep the image source clear of the shared queue

Rendered review of9af68495 found the image's canonical source link behind the
floating rail in desktop and phone views. Move that existing link below the
heading and give it readable contrast within the same image pane. Keep the
outer stage, queue, Dock, source pin and retained media unchanged. Extend the
actual factory check for the source's placement before the image. Rendered
source-link and successor release gates remain pending. WSP50/97/99.

## 2026-12-05 — Add one pinned public image through the existing Canvas owner

Implement the authorized HPC banner proof as a typed image leaf in the existing
catalog callback, player Canvas pane and planes leaf factory. Reuse the existing
HUD, frame, rail, cache, gestures, Full screen and Back. No registry, exporter,
public catalog, source asset, build version or permission change.
The earlier provider-owned playback cue and Dock-fallback fix remain intact.
Register one exact dated Canvas test-preview family through existing guest
dispatch, preserving admission/SSO/lookalike-host negatives and earlier channels.
Use Play FoundUps for the existing HPC return link. Both HUD variants retain a
visible status line while the bounded image request is pending or unavailable.

Only the existing public146984-byte WebP is admitted. Its path/MIME/source pin,
Git blob and SHA256 are fixed; fetch/decode is bounded and cancelable. Revalidate
the current catalog/selection provider before mount, cache reuse and Chat Back.
Dispose Blob URLs on stale/error/eviction/close. The image has its own one-item
content rail/query/context; it cannot advance or save the retained video.

Images resolves asynchronously after verified mount while the existing HUD
retains playback intent. This avoids confusing a delayed HUD-owned pause
acknowledgment with a new operator pause. Capture the latest caller reading/query
snapshot at mount, not before fetch. Explicit cancellation/pause wins; existing
Video/Canvas APIs and provider callbacks keep their behavior. Chat remains
unavailable and reading never grants participation or private access.

Before final preview-family/label integration, the e871c918 owned overlay passed
five syntax checks and207 existing Node VM checks, including57 stage cases.
The image cases hash the real approved asset
but use a DOM decode adapter; they are not browser/media/layout proof. No browser,
preview, cloud, commit or publication was performed by this implementation lane.
New source/security and rendered desktop/phone gates remain with the existing
owner. Continuous image zoom/pan, Camera Return and cold Home Screen are not
implemented or qualified by this slice. WSP00/15/50/71/91/97/99.

The final source integration also passed six syntax checks and all eight Node
VM suites (207 groups), including the new exact-family public/admission tests.
Browser decoding, dimensions, native input and release evidence remain pending.

## 2026-12-05 — Align the existing three views and scoped action geometry

Canonical desktop HPC entered a legacy Theater wrapper before the existing
presentation preferences could apply. Route fresh desktop startup through the
same eligible queue and shared player, preserving saved Mall state, explicit
destinations, source/query bookmarks and active/parked media. Startup does not
pretend to be a tile gesture, autoplay or add an extra browser Back step.

Expose the existing fullscreen presentation through the shared HUD for active
Canvas/documents/About as well as video. Keep media-only commands hidden for
app content, preserve playback intent, and make fullscreen Back return to the
same WikiTube content. Generic image Canvas remains unimplemented.

The same Voice your opinion anchor now stays beside the banner. Add Video's
fixed9:16 rule missed desktop density rules; include that action in the existing
ratio selectors, retaining portrait overrides and the existing admission gate.
Versioned shell assets and the member cache advance together to v29.

The first combined local run passed all11 Chrome cases. WebKit confirmed
matching card geometry and fullscreen reading, but exposed the shared review
dialog inheriting an unanchored Dock menu position. Give both existing review
variants explicit viewport coordinates so their close action stays reachable.
Permissions, admission intent and submission ownership are unchanged. New-head
checks and rendered reruns are required; no production result is inferred.

At597a483f, 519 selected source checks, all28 GitHub checks and both11-case local
browser runs passed. The isolated preview then passed eight actual HTTPS
desktop/phone-size functional rows, including matched Video/Canvas geometry,
approved documents, Full screen/Back and same-preview worker-controlled reloads.
Pixel review still held release: manual-play state displayed both the player's
ready message and a generic Dock warning, overlapping on all three Chrome phone
sizes. Paused WebKit phone views did not reproduce that state-dependent overlap.

Keep the provider message with its existing player owner and use the Dock notice
only when that owner has no visible message. This preserves playback failures
and manual-play guidance without displaying two notices over app content. The
repair requires new source/rendered validation; the published preview remains
the immutable counterexample. Production remains8f7dbb21/fc8. WSP00/15/71/91/97/99/102.

## 2026-12-03 — Define public Canvas and team authorization acceptance

Record the public GitHub source contract, contextual Gate and separate team
read authority in [Mall navigation §14.0c](../../modules/foundups/docs/PFMALL_MALL_NAVIGATION_CONTRACT.md#140c-public-foundup-sources-and-team-access--2026-12-03).
The ClassAction route proof remains a private synthetic result. The shared
Canvas document test requires an approved pinned source from its manifest
owner. The team-role test requires an enforcing FoundUp or site read route.

## 2026-12-03 — Restore ordinary public Play browsing and scoped entry

The shared catalog tail fills a viewport that cannot yet scroll, then loads
the remaining catalog pages as guests scroll. The same grid keeps the manual
retry and the floating Search Dock. The registered HPC tile opens
`https://hpc.foundups.com/`, and VoteBallots opens its existing scoped field
on Play. The About flip and member entry stay on their explicit controls.
Native Back restores the invoking tile, dock query and browse position from
the caller's history entry.

ClassAction keeps its manifest ID `classaction`, route namespace
`/f/classaction` and owner entry `/classaction/` in #2510. Its public reader
requires the owner release before Play can qualify the link. This patch reuses
the existing shared player and does not supply a new canvas or media mode.

## 2026-11-30 — Keep selected FoundUp paging above the Search Dock

When a public Play tile opens its video collection, the field switches away
from the Mall's portrait grid and lost its bottom scroll clearance. The
floating Dock covered the center of the manual Load more videos control even
at the end of the field. Apply the existing Mall scroll-tail clearance to the
selected field too, including the existing desktop value. The Dock remains an
overlay and the active FoundUp queue stays with the shared player.

The EDUIT catalog card reproduced the obstruction before the change at
390 × 844, 414 × 896 and 402 × 874 in Chromium and WebKit. The same six offline
cases then reached the control with a normal tap, loaded the next page in the
same scope and returned focus to the EDUIT card. These cases exercise the
existing public video collection. TV/Canvas switching and module navigation
have separate acceptance.

## 2026-11-28 — Wave 5 desktop WikiTube and shared navigation acceptance

Use the existing preference owner to select WikiTube for fresh >=900px desktop
entry with hover and a fine pointer. Keep phone/coarse Floating and all valid
saved destinations, including older v1 records, without passive storage writes.
Bound desktop WikiTube's media flex area so portrait native content cannot move
its queue and Dock below the window. Its compact Dock overlays the queue rather
than reserving a block; keep it above the queue for real input hit testing.

Deep entry also exposed an initially offscreen selected queue tile. After the
initial render/filter work, reuse the existing selection-centering owner on the
first frame, guarded against closing, hiding or changing presentation. Preserve
the media instance, scoped queue, native/provider inputs and caller restoration.

The exact representative-stage check also exposed an inherited desktop-only
132px shell reservation for the fixed block navigator above the Dock. Public
Play now keeps its normal16px shell gutter and places both controls' clearance
inside the scrolling field's tail. The field flows behind the overlays on
desktop as on phone. Keep scoped HPC and private/member shell rules intact.
Both-engine root checks passed all four desktop sizes with actual paging,
native snap readback and the last card reachable above both overlays. Four
existing app-grip gesture rows passed separately; full-surface canvas, the
unmerged HPC gesture grammar and native/provider/device gestures remain open.

Eight focused Chromium/WebKit rows passed the four desktop sizes through
1280x500,899/900px boundary, all saved destinations after reload, genuine positive
caller scroll and phone414x896/402x874 Floating. Chromium decoded the private
native fixture; Windows WebKit's approved animation fallback remains distinct
from native decoding. Preference25, worker/state30, routing21, static160,
guest-entry and player-policy checks passed separately. Retain earlier layout,
Dock-interception and queue-selection failures and corrected setup/action
oracles in the existing Wave5 record. Source/preview qualification and physical
Safari remain separate.

Extend existing navigation/BYOF acceptance for shared gestures, flip/Fullscreen,
evidenced module composition and AutoPost's caller-scoped Search Dock with its
Camera action returning to the validated caller, separate from capture. Those
features retain their existing owners and pending status. No unmerged HPC code,
protected graph, production deployment, auth/DNS change or old-preview update.

## 2026-11-27 — Wave 5 public Play entry and guest controls

Added the native Play FoundUps CTA immediately after the gateway hero. Reused
the existing public boot rather than reproducing production's old credential
redirect. Public Play hides/disables contribution controls and prevents their
synthetic activation; dedicated HPC and explicit admission keep existing gates.
The one dated preview family is matched exactly, including near-miss denials.
No unmerged HPC code, protected endpoint, permission, DNS or production change.

Phone comparison follow-up reuses the merged #2459 Mall (core UI unchanged at
main f67) and the existing Wave 5 record. The three-card smoke sample obscured
the header with its fixed notice and excluded posters, media and long scrolling;
it was not representative Mall usability evidence. The isolated representative
fixture restores distinct public/controlled imagery, pagination and one labeled
silent sample clip. Its notice occupies normal flow below the header.

Measured source defects were inherited from main: theme gradient shorthands
reset poster sizing/position, and Play reserved 96px below the scrolling field
despite the fixed dock. Theme image longhands preserve cover/center and avatar
contain. Public Play moves dock clearance into the scroll tail, allowing content
behind the existing overlay while keeping the final tile reachable. Add only the
second exact dated phone-preview family; retain admission and guest boundaries.
Exact dimensions, failed attempts, test revisions and any expiring test release
belong to the existing Wave 5 receipt; this is not a physical-device qualification.

The full 17-record comparison also reproduced a separate inherited Back defect:
closing the public detail plane restored keyboard focus with a 207–225px
Chromium scroll jump. The existing plane owner now restores that same tile with
`preventScroll`, preserving the caller viewport. Keep the measured failing
baseline and require patched full-catalog and representative return checks.

Focused local results: routing21, member boot35, preferences21, static contracts160,
and public-entry browser cases at390 ×844 and1366 ×900 in Chromium/WebKit passed.
The CTA measured196.45 ×57.59px (Chromium),196.45 ×57px (WebKit) after scrolling
into view. Provider, physical phone, installed-client update and universal-stage
results remain separate; preview/CI identity belongs in the existing Wave 5 record.
WSP00/5/10/15/22/50/71/91/97.

## 2026-11-25 — Tucked rail touch restoration

The29a hosted phone suite caught immediate Video-menu suppression after restore:
the new tap echo fence shared the grip's global swipe guard. Scope only this tap
echo fence to the rail and deliver direct tap in the existing regression, without
the helper's460ms settling delay. Keep the failing hosted evidence and require
full phone/policy qualification before the successor preview.

The df91 HTTPS preview independently reproduced a trusted touchend without
compatibility click, leaving the selected clip hidden. Pointer click and left
swipe restored immediately, before provider readiness. Handle a deliberate
small-motion touchend tap in the existing rail owner with the same 400ms echo
fence. Preserve right-swipe Next/stay-hidden, paused restoration, scrolling,
cancel and multi-touch boundaries. The existing browser case now suppresses
compatibility click and failed on both engines before the fix. Successor test,
preview and physical-device results remain separate. WSP5/10/22/50/71/91/97.

## 2026-11-25 — HPC collection data refresh

HPC's scoped public video catalog gains 67 verified approved-source matches, including `8qO3908bKAM`, while retaining eight reviewed video IDs, relative order and editorial labels. Recorded content/diagnostic holds exclude six otherwise matching videos from the initial 81-item metadata pass, leaving 75 publicly eligible. Generator supports regular watch URLs and per-video creator credits and omits ineligible retained curation. The general Mall catalog, member/player code, service worker and Vote are unchanged. HPC ModLog owns the six-hour workflow and separate source/deployment/runtime receipts.

## 2026-11-25 — Optional VOTE cards through current B26 owners

Independent3137 functional checks passed10 browser rows/105 VM groups, while
visual review found the new Dispatch link at1.924:1 contrast. Give this scoped
resource link a light foreground and visible keyboard outline.
WebKit's native-anchor reference also skips default href links during Tab;
mark the new Dispatch link explicitly tabIndex0 so its sequential reachability
can be independently tested without changing browser preferences. Fresh CI found
two existing Python wrappers expecting34/29 VM groups after the added cases;
update them to35/30 and assert the new boundary-case PASS messages explicitly.
No test or gate is removed. Successor-source review/release remains separate.

Port donor220206d9's two-card catalog/artwork into the current shared field,
HTML5 branch and dock instead of replacing newer runtime files. Preserve HPC
Home/theater and next-hidden. VOTE uses default tiles, strict local typed media,
44px artwork-corner expand targets and null/Pending UDP/CU. Native media,
motion/observer teardown and generation guards remain shared.
Minimal URL and browser-blob controls reproduced Windows WebKit native error4;
Chromium decoded and advanced the approved MP4. Add the already approved
animated-WebP/still fallback with truthful image-animation diagnostics, pause,
reduced-motion and hidden cleanup. Six focused browser rows pass across both
engines, separately proving native video versus changing image frames.
Exact-head integrated regression, independent review, release and physical
iPhone remain separate gates. No Sites/DNS/Auth/backend release. WSP5/10/22/50/71/91/97.

## 2026-11-25 — Scoped Home, shared TV dock and hidden Next

Extend the existing projection/state/player/field owners at base187c79a5.
HPC Home parks the player and persists scoped grid intent without adding auth
URL parameters. Matching scoped theater borrows the grid dock below its queue,
including functional actions/search/camera/dog controls. Keep gated Add Video
as a distinct grid action. Add validated next-hidden, pending selection without
provider loading, and bounded delayed-page cancellation. Repeated visibility
observations do not cancel catalog-only selection once media is already stopped.
Tests extend existing browser/queue/preference fixtures; independent review and
release/device gates remain open. WSP00/10/15/22/50/71/91/97 applied; no new shell,
model, mic, calling, registry privilege or production claim.

## 2026-11-23 — Clean video gestures and local DAEmon candidate

**IMPLEMENTED_CANDIDATE.** The [interaction contract](INTERFACE.md#2026-11-23--clean-video-gestures-and-local-daemon-candidate)
specifies app-only chrome removal, mode-specific configurable right-swipes,
full-height external grips and opt-in bounded local activity. Shared player,
queue and preference owners are reused; preview diagnostics are nested.
Exact-source tests, independent review and physical iPhone/PWA evidence remain
required. Existing source62/livev25 previews are retained as rollback references.

## 2026-11-22 — Floating control and camera continuation

Extend the shared player/state/dock from #2439 a3ea8260. Add viewport-clamped
drag, permanent surrounding gesture targets, video-height Restore and inert
hidden controls. Route outward pinch through its confirmed WikiTube default
or direct app Full Video, with independent optional return choices. Move
floating app controls into Video and preserve explicit blocked-play recovery.
Keep native provider controls and hidden-playback pause guards.

Restore camera in the dock with canonical AutoPost and bounded same-tab
`return_to`; source search and caller state stay local. Dock Red Dog opens its
own conversation/availability surface and returns without leaving HPC. Existing
product/account gesture owners remain. No fake listening, approved browser
model, public backend host, voice engine or production release is claimed.
Fresh regression and independent review receipts belong in the test log and
[shared incident](../../modules/foundups/pfmall/MEDIA_PLAYBACK_INCIDENT_HPC.md).

## 2026-11-22 - selective v26 return/navigation and defensive rendering

Reused the existing player/field/history/dock for a paused reversible Mall
session, caller restoration and independent confirmed tile-tap destinations.
Final player Close no longer destroys the selected field's pager; a new
two-engine regression proves Close/reopen crosses the next real fixture page
without reviving a closed provider. Existing hidden-player, native-control and
queue-intent protections remain required. The direct unavailable dog returns
to Mall; the campaign and Voice links retain separate destinations.

Construct history and exception messages with DOM/text APIs instead of parsing
interpolated HTML. Independent defensive review and literal rendering tests
remain distinct from backend authorization and hosted CodeQL resolution.
Guest Fractal, held gesture defaults, live v25, previews and Hosting are not
changed. Source base is `5e0f87e1d4faad4de8748e83c71d02953640cb40`; exact
candidate qualification and remaining gates are in [TestModLog](tests/TestModLog.md).

## 2026-11-21 - v26 candidate and separate Browse AI compatibility phase

Reconciled the working source on base `9b85e9cbb874b3720e453d3e3d3a3974dca53504`;
v25 remains frozen for comparison. Projection/state/player source exposes
leading-`+` Video Options, lazy Browse AI, trailing-`+` contribution review and
compact Play/HPC navigation. One visible dock, safe player visibility and
desktop continuity are required combined checks, not document-certified results.

The pilot's focused local Node run passed 16 checks on module SHA-256
`12cdb5455d0407f239ddf079ee46177266b675dbef7f82573286293f262df507`.
Its exact 41-byte WASM hash is
`f61fd62f57c41269c3c23f360eeaf1090b1db9c38651106674d48bc65dba88ba`:
valid, import-free and memory-free addition. This component evidence does not
test integrated dock behavior, deployed MIME/CSP, real Safari/PWA or WebGPU.
No AI model/runtime, preload, model download, reload or cloud fallback follows.

Graph `22374b` is not integrated. Review/admission does not grant graph-depth
access or backend writer/editor authority; submission remains unavailable
pending service verification. Paid access is proposed. Combined v26 checks,
deployment/worker parity, real-provider and physical Wi-Fi/cellular gates remain
outstanding. This lane performed source/documentation/link checks only and
preserved prior history. See [current roadmap](ROADMAP.md).

## 2026-11-21 JST — v25 application qualified, publisher sign-in pending

The final run passed on `bd0510c5c2e333d07b1bb02340ca91b291420164`. The
release preparation checked all 243 source-file hashes in its artifact. The
220 changed public payloads relative to the v23 application base include the
worker, all three playback-probe files and all 206 reachable discovery files.
The source for this build remains pinned while the publication record advances.
[Run 44689762799](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44689762799)

The Firebase plugin is installed. CLI 15.37.0 reported no authorized accounts
and could not list Hosting channels for the specified project. The DAE's
shared OAuth manager requests YouTube scopes. The native DAE also supports
host-configured scopes and credential paths, which were absent in the delivery
workspace. Publishing requires an authorized Firebase or Cloud Platform grant
and Hosting access to `foundupscom`. The preview release and iPhone tests are
pending. [DAE OAuth manager](../../modules/platform_integration/utilities/oauth_management/src/oauth_manager.py) ·
[Hosting authorization scopes](https://firebase.google.com/docs/reference/hosting/rest/v1beta1/sites.versions/create)

## 2026-11-20 - Integrated v25 automated qualification PASS; publication pending

Controlled runtime qualification is PASS on
`472e3977d0cfc6948662b85de5161993eeb4faf4`. Publishing and real-phone acceptance
remain separate, unfinished gates.

Repair candidate on `75c838b6eab19807487ee02c4b2f9367e580547e`:

- Consolidated wrapper scroll padding so its later shorthand cannot erase the
  clearance calculated from the top-anchored floating player.
- On an actual `onAutoplayBlocked` callback during an active visible startup,
  try the same player once with muted audio. A second rejection retains the
  existing manual Play recovery. Provider errors and timeouts keep their own
  classification; pause, tuck, close and visibility guards still govern starts.
- Ignore late blocked callbacks after success, pause or provider failure so
  they cannot halt a healthy queue or overwrite the actual player status.
- Extended the existing scoped browser fixture at 390 x 844 for these states,
  scroll clearance, fixed player position, same-iframe selection and queue end.

Independent source review identified and corrected the late-callback defect.
Node syntax, Python AST and whitespace checks pass. The source repair is commit
`3f6dc9f550181864b6fdb6aaa7a9ca9a6f765128`; hosted qualification on exact commit
`a882d6d40302a1f682b82d372575b20108ce9ef2` passed the existing security gate and
both Chromium/WebKit suites in
[run 44666808469](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44666808469).
The tests exercise the actual native application shell/CSS with controlled
providers, including 390px startup/scroll cases and delayed queue callbacks.
This supersedes the earlier local browser-launch block, not the device gate.

The v24 recovery blocker is now resolved for the observed Mall/HPC surface.
Recovered the six changed shell files, public catalog metadata and the newer
diagnostic probe from `313d8168205178cf5387e1912bd5e462d1dafaa9`. All 206
referenced discovery JSON assets were retrieved and exactly reproduced by the
existing offline exporter with the single `hero_label` metadata allowlist
addition. Generation remains
`253f25242968fe4e826671a8c654bddbd87deb8da2ff2ce737010ec0d14a078d`.
This removes the original ephemeral-staging dependency for this scope; it does
not claim a full historical Hosting clone.

The initial integration assembled on `dba56a6f20efd932971683ece710cba7e1921488`
preserved the qualified player and clearance repair alongside the recovered
v24 UI/data. Build label, member cache and versioned assets advance together to
v25, including root, directory and FoundUp-detail projection references. The
host allowlist adds only the proposed `play-v25-iphone` channel. Existing
desktop presentation and member admission remain their current owners.

Local integrated verification passed: 159 targeted pytest checks and 29
actual-worker VM cases. The full 222-path recovery/integration hash manifest
passed before the later player rotation repair; retain it as historical bundle
parity, not a receipt for all current source. The two exact public SDK source
bindings were independently reviewed, applied by the release owner and
confirmed by a third review.

Integrated [run 44684325801](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44684325801)
on `58627755e4942f72852367fb7be68790dca706e8` FAILED public-TV qualification.
Security, player policy, delayed queue callbacks, worker/state VM and static
contracts passed. Chromium's public-TV portion passed. WebKit passed initial
390 x 844 portrait and 844 x 390 landscape, then retained the old header
offset and zero grid clearance on return to portrait. The correctly resized
iframe did not prevent a 117.797px tile/player overlap and intersecting Member
Portal control. The synchronous resize measurement missed the final responsive
header/player boxes.

Added one guarded `ResizeObserver` for the existing header and player so actual
box changes rerun `syncFloatingGeometry()`. It does not observe the grid padding
output or issue media commands, add timers or replace the iframe. Existing
resize/pause and playback guards remain. The public-TV portrait assertion now
also rejects header overlap; all existing 90ms timing, size, visibility and
tile-clearance requirements remain. Combined tile CSS is unchanged. Retest
[44685419171](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44685419171)
on `91617118` repeated the same WebKit portrait-return failure; security and the
other four gates passed.

Instrumented public-TV results passed 92/92 at `a818ac1c`
([44686567252](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44686567252))
and 100/100 at `c7de04bf`
([44687274822](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44687274822)).
Plain control `ba11b0b4`
([44687859449](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44687859449))
still failed its first portrait return at 90ms. Immediate diagnostics showed
390 x 844 viewport values and header bottom 159.1875px, but stored player top
132px and clearance 0. They corrected automatically to 165px/159px about
207ms later, before manual synchronization. The observation establishes a
delayed update, not the cause or a proven observer fix.

The new candidate uses one persistent media query with the exact CSS compact
landscape predicate. Its change handler, guarded by open floating/theater mode,
calls the existing geometry function, and that function now reads the same
query's `.matches`. Existing observer, resize/pause and media behavior remain
unchanged.

Final controlled [run 44688858246](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/44688858246)
on `472e3977d0cfc6948662b85de5161993eeb4faf4` passed all five gates and security
(53 regression tests, zero unreviewed findings). Public TV passed 100/100, including five plain
WebKit portrait returns at the original 90ms limit plus subsequent paging and
desktop coverage. Queue callbacks passed 18/18, worker/state VM 29 and static
contracts 159. The test hash is identical to failed plain control `ba11b0b4`;
only the player changed among recorded source hashes. These controlled results
qualify the tested runtime, not real YouTube or physical Safari/Home Screen
playback. The following documentation-head run passed as recorded above.

At handoff the publishing CLI required authentication. The v25 receipt remains explicitly
unpublished and unbound to a final commit/Hosting version. The publisher must use
existing project `gen-lang-client-0061781628` / site `foundupscom`, read its old
immutable release/configuration/manifest and preserve unchanged assets, then
publish the isolated `play-v25-iphone` channel. Stamp the source/release receipt
and verify delivered hashes, cache and build before supplying the phone HPC URL.
No release, delivered cache update, production merge or physical iPhone/real
YouTube success is claimed. See the HPC roadmap and member TestModLog.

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

See [before/after regression matrix](../../modules/foundups/docs/PFMALL_V22_REGRESSION_MATRIX.md)
for preserved routes, actions, gestures and explicit acceptance changes.
Native integration, remote push/PR/checks and fresh preview parity are separate
receipts. Physical Safari/PWA on Wi-Fi/cellular remains unexecuted as a structured
matrix. Principal-reported VPN-off playback is retained without invented numeric
telemetry. WSP 22, 50, 71, 91, 97 and 110 apply.

## 2026-11-16 - Candidate: whole HPC banner and public entity batching

Two bounded source slices extend native Build v21 in an isolated detached
checkout. Whole wide artwork replaces only the left HPC header, with build
directly above and Voice CTA unchanged. Banner is included in shell assets;
cache/build generation promotion remains with the release owner.

Public Play opts into centered-name portrait FoundUp cards and existing
six-item observer/manual append with state restoration. Metadata remains
16 actual entries; 144-entry capacity tests are synthetic only. Existing
member gate and ordinary/grouped/video modes remain regression guards.
See [Mall roadmap](../../modules/foundups/pfmall/ROADMAP.md) and
[ModLog](../../modules/foundups/pfmall/ModLog.md) for exact validation states.
Native v21 hidden playback/tucked autoplay remains an unresolved release
blocker; historical v20 descriptions below record implementation, not
approval of hidden audio. No deployment or physical-device pass is claimed.

<!-- Native 155a89c historical record; reconciled acceptance and fresh checks supersede conflicting counts, ticker and hidden-playback claims. -->
## 2026-11-16 · Build v22 FoundUps top-left brand + LN link, canonical catalog reconciliation, OSP tile flip, and phone patch-loading

- **Top-Left FoundUps Brand + LinkedIn Badge (`index.html`, `css/member.css`, `css/mall-video-projection.css`, `member-sw.js`)**:
  - Replaced the duplicate top-left Red Dog icon in `.mall-brand-minimal` with `/logo-foundups.svg` inside `.mall-brand-cluster`, keeping Red Dog (`/logo-dog.png`) as the bottom-right concierge/search trigger (`#redDogBtn`, `.mall-search-dog`) while preserving `hpcPortrait` on scoped `[data-mall-video-scope="hpc"]`.
  - Added `.mall-brand-ln` (`https://www.linkedin.com/company/foundups/`) beside the top-left FoundUps logo (hidden on `[data-mall-video-scope]`) and official FoundUPS / UnDaoDu (`012`) LinkedIn links in Red Dog's `[data-reddog-concierge]` About section.
- **Canonical Catalog Truth & LN Consolidation (`mall-video-catalog.json`, `../index.html`, `../../scripts/refresh_mall_catalog.py`)**:
  - Consolidated the four zero-video `linkedin_profile` pseudo-tiles (`linkedin_012`, `linkedin_esingularity`, `linkedin_tsingularity`, `linkedin_foundups`) out of the tile grid (`linkedin_url` retained on `esingularity_001`, `foundups_main`, and `undaodu`) and added the four discoverable canonical registry FoundUps (`voteballots`, `trade`, `magadoom_001`, `kids_episodes`).
  - Grounded `#foundupTicker` on `foundups.com` (`public/index.html`) in `/member/mall-video-catalog.json` count instead of synthetic `mulberry32` PRNG growth.
- **Tile Hover-Hold / Long-Press Flip for Outcome · Solution · Pain (`js/mall-tile-field.js`, `css/mall-tile-field.css`, `js/mall-planes.js`, `css/mall-planes.css`)**:
  - Populated WSP 109 `outcome`, `solution` (with stage posture), and `pain` fields across all catalog FoundUps and rendered `.mall-tile-osp-back` + accessible `.mall-tile-flip-btn` (`i`/`f` keyboard shortcut and `Escape` dismiss).
  - Desktop mouse hover-and-hold (`650ms`) and single-finger touch press-and-hold (`450ms`, movement `< 10px`, `tapGuardActive` click suppression) smoothly flip tiles to reveal Outcome, Solution, and Pain (`▶ Play`, `Enter ↗`, and `↺` flip-back controls).
- **Phone Viewport Patch-Loading (`js/mall-tile-field.js`, `member-sw.js`)**:
  - Extended progressive grid batching (`PHONE_PATCH_BATCH = 9` + `IntersectionObserver` tail append) to phone grid and expanded video lanes (`594`-clip `move2japan`, etc.), and wired `loadTileContent()` to hydrate `data-poster-url` thumbnails only as tiles enter `viewportMarginPx` (`200px`). Advanced shell generation to `Build v22` / `pfmall-member-v22`. WSP 22, 49, 50, 97, 104, and 109 apply.

## 2026-11-16 · Build v21 open Mall landing (`play.foundups.com`) and `foundups.com` Member Portal handoff

- **Open Guest p.fMALL Landing on `play.foundups.com` (`js/mall-video-projection.js`, `index.html`, `../index.html`)**:
  - Registered `play.foundups.com -> 'mall'` in `dedicatedHosts` (`isOpenMallHost`) so visiting `play.foundups.com/` enters `/member/` directly as an open guest discovery Mall across all catalog FoundUps (with zero Clerk SDK or Firebase/Firestore auth imports), while `hpc.foundups.com` returns to `https://play.foundups.com/` and `foundups.com` links to **Play** (`https://play.foundups.com/`) in top navigation.
  - Configured guest header (`Member Portal ↗`) and guest Red Dog concierge (`Sign in at FoundUps.com to Enter FoundUps ↗`) on `play.foundups.com` while hiding private member-only identity/invite/account sections.
- **FoundUp Entry Membership Gate via `foundups.com` (`js/mall-tile-field.js`, `js/mall-video-player.js`, `js/mall-planes.js`, `js/mall-state-restore.js`, `foundup.html`, `../index.html`)**:
  - Routed every FoundUp entry action on `play.foundups.com` (tile `Enter FoundUp`, floating/WikiTube player `Enter FoundUp`, quick-view `Enter FoundUp · Member Portal ↗`, direct `/member/foundup.html?id=...`, and `/f/{id}/app`) through `https://foundups.com/member/?enter={foundup_id}`.
  - Added `resolveMemberEntry`, `memberEntryPath`, and `memberPortalUrl` plus bounded `pfmall_product_return_v1` (`product_id: 'enter'`) continuity in `mall-state-restore.js`, auto-opening `#disclaimerModal` on `foundups.com/?signin=required` and completing entry to `/member/foundup.html?id={foundup_id}` strictly after Clerk sign-in, invite validation, and `@username` claim.
- **Shell Generation (`member-sw.js`, `js/mall-video-projection.js`, `index.html`)**: Advanced `mallBuild` to `'v21'` and `CACHE_NAME` to `'pfmall-member-v21'` (`?v=21`). WSP 22, 49, 50, 97, and 104 apply.

## 2026-11-16 · Build v20 top-anchored floating player, edge tuck/restore, pinch gestures, and WikiTube sequential recovery

- **Unified Top-Anchored Floating Player (`js/mall-video-player.js`, `js/mall-tile-field.js`, `css/mall-video-player.css`, `css/mall-video-projection.css`, `css/mall-tile-field.css`)**:
  - Replaced in-row `.mall-inline-player-slot` DOM reparenting with a single permanently mounted `#videoPlayerFullscreen` in `document.body` across Floating (`.video-player-floating`), Tucked (`.video-player-floating.is-tucked`), WikiTube (`.video-player-wikitube`), and Desktop Theater (`.video-player-theater`), preserving the live YouTube `<iframe>` / `<video>`, playback position, audio, and queue across transitions.
  - Every selected tile opens at the same top-anchored floating position (`--floating-top`) with dynamic `--floating-player-clearance` and `scroll-padding-top` so grid content scrolls freely underneath while clicked tiles remain visible with `aria-current="true"`.
  - Adjusted `<=420px` 3-column field padding/gaps so `375px` portrait phone tiles render at `>= 120px` width for one-tap YouTube RMF autoplay eligibility, warm `YT.Player` reuse via `loadVideoById` / `cueVideoById` (`ytActiveGeneration` tracking), and truthful `Play video` fallback (`autoplay-blocked` / `manual-play`) when blocked.
- **Swipe-Right Edge Tuck & Restore (`js/mall-video-player.js`, `css/mall-video-player.css`)**:
  - Added horizontal swipe-right (`dx >= 48px`) and accessible `Tuck player` (`[data-action="tuck"]`) button on the floating player to dock it off the right viewport edge while audio, playback time, and queue continue uninterrupted; added visible `.video-player-tuck-handle` (`Restore player`) supporting tap and swipe-left restore.
- **Intentional Pinch Gestures & Accessible Alternatives (`js/mall-video-player.js`)**:
  - Added disambiguated 2-finger pinch (`PINCH_OUT_RATIO = 1.25`, `PINCH_IN_RATIO = 0.78`, `PINCH_MIN_DELTA_PX = 26`, `PINCH_MIN_START_PX = 20`), iOS `gesturechange`, and `Ctrl+Wheel` support alongside accessible `Open WikiTube` (`[data-action="expand"]`), `Floating player` (`[data-action="float"]`), `Close player` / `Back` (`[data-action="back"]`), and `Previous` / `Next` buttons: pinch-out on floating opens WikiTube and immediately attempts playback; pinch-in on floating or WikiTube closes to the grid without conflicting with `.video-player-queue-track` or `.mall-category-track` scrolling.
- **WikiTube Sequential Playback & Bounded Failure Recovery (`js/mall-video-player.js`)**:
  - Sequential auto-advance (`handleVideoEnded`) skips previously failed indices (`failedQueueIndices`) and `scheduleWikiTubeRecovery` advances past unavailable (`100`) or restricted (`101`, `150`) clips up to `MAX_CONSECUTIVE_AUTO_SKIPS = 5` before halting cleanly (`queueHalted = true`), preventing infinite loops while never auto-skipping browser `onAutoplayBlocked`.
- **Shell Generation & Cache Freshness (`member-sw.js`, `js/mall-video-projection.js`, `index.html`, `firebase.json`)**:
  - Advanced `mallBuild` to `'v20'`, `CACHE_NAME` to `'pfmall-member-v20'`, `?v=20` asset URLs with `updateViaCache: 'none'`, and `Cache-Control: no-cache` HTML/SW hosting headers. WSP 22, 49, 50, 97, and 104 apply.

## 2026-11-21 — Shared dock and player preference contract

Link roadmap and interface to PFDOCK-20261121 across HPC, Play and all
FoundUp/fractal views. Preserve existing dock, tile-selection, player and
state owners; record Floating tile-tap default, AI-first/Video ordering,
independent gesture returns and orientation restoration. Mark the old dock
placement/gesture table as runtime history instead of competing acceptance.
Rotation lock stays undecided; no new API, model, permission or runtime change.
Root ModLog records source, retrieval limitations and documentation validation.

## 2026-11-20 — Host the extension-owned FoundUp focus component

The guest dialog hosts RedDog's portable focus component through its existing
conversation client. HPC is the mobile acceptance fixture, not a hard-coded
destination. See the [extension interface](../../extensions/reddog/ARCHITECTURE.md#fractal-mall-focus-front).

## 2026-11-20 — Public HPC text conversation

- Opt-in HPC dog entry opens a consented guest dialog. Without the guest API
  configuration the existing FoundUp welcome route still works. The updated
  service worker reloads the shell assets and precaches only the static client.
- The [HPC hosting and admission contract](RED_DOG_DIGITAL_TWIN_CONTRACT.md#hpc-prototype-and-hosting-evidence-2026-11-20)
  and [mobile browser check](tests/mall_guest_conversation_browser.py) cover
  the public route, visible consent, scoped question, answer and withdrawal.
  The browser fixture stays offline. The separate local ASGI/OpenRouter smoke
  exercised one real GLM-5.2 turn. Production activation is pending.

## 2026-11-19 — Fractal member-view documentation reconciliation

- Added link-first target guidance to README, INTERFACE and ROADMAP using the
  existing architecture, navigation and Mall planning owners. Census includes
  immature candidates; bounded auditor samples run in parallel before the
  separately scoped graph visualization slice.
- Distinguished shared identity, caller/lens/selection return, graph/source
  revisions and public/architect scope from current catalog and dispatcher
  behavior. Local dictation does not establish resident voice or PC relay.
- Documentation-only diff/link review; no browser implementation, live playback,
  PC runtime or graph execution is asserted. See the
  [documentation audit](https://github.com/FOUNDUPS/Foundups-Agent/blob/dc7c34aa6444aa1fc37de1217f99f0e75e4d2f0b/docs/audits/architecture/PFMALL_FRACTAL_DOCUMENTATION_AUDIT_20261119.md)
  for inspected-main versus reported-local evidence and unresolved gaps.

## 2026-11-16 · Build v19 catalog truth, HPC tile routing, and activeVideo continuity

- **Catalog Truth & Schema Normalization (`mall-video-catalog.json`)**:
  - Added `esingularity_001` (`source_type: "external_app"`, `external_url: "https://esingularity.ai/"`, `category: "community"`, `tier: "F0_DAE"`, `lifecycle_stage: "proto"`, `launch_readiness: "ready"`, `creator_id: "012"`, `"012-lane"` tag, `video_count: 0`, `videos: []`).
  - Reconciled `holoindex_prod_01` (`tier: "F3_INFRA"`, `launch_readiness: "conditional"`, `category: "infrastructure"`), `gotjunk_001` (`creator_id: "012"`, `creator_display: "UnDaoDu (012)"`, `"012-lane"` tag, `external_url: "https://gotjunk-56566376153.us-west1.run.app/"` without `entry_url` per Cloud Run `X-Frame-Options: SAMEORIGIN` guardrail), and `autopost` (`external_url: "https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/"`).
  - Normalized every video entry to integer `duration_seconds >= 0` and `YYYY-MM-DDTHH:MM:SSZ` timestamps.
- **Non-Video CTA Parity & Themes (`index.html`, `foundup.html`, `css/mall-tile-field.css`, `js/mall-tile-field.js`)**: Added `'internal_app'` (`Open App`) to `OVERLAY_SOURCE_TYPE_CTA` / `OVERLAY_NON_VIDEO_TYPES` in `index.html` and `SOURCE_TYPE_CTA` / `NON_VIDEO_SOURCE_TYPES` in `foundup.html`; added `.mall-tile.theme-esingularity_001` and `'infrastructure': 'cat-infrastructure'` theme mapping.
- **HPC Tile Routing & Scoped Desktop Playback (`js/mall-tile-field.js`, `js/mall-video-player.js`)**: Clicking or activating the `hpc` tile in ordinary `/member/` saves Mall state via `mallStateRestore.save()` and navigates to `/member/?foundup=hpc` (`mallVideoProjection.memberPath('hpc')`) instead of dead-ending on a zero-video lane. `openDesktopVideo` inherits active `query`/`tag` scope into `queueQuery` and selects the first matching video; `mallVideoPlayer` exposes `getCurrentVideoId()` and reads `memberQueueDock.input` during inline `returnScroll` mode.
- **Ordinary Mall `activeVideo` Continuity (`js/mall-state-restore.js`, `js/mall-tile-field.js`)**: Persisted and restored optional `activeVideo: { foundupId, videoId, queueQuery }` (`autoplay: false` on reload) in `pfmall_mall_state_v1` (`localStorage`) strictly for ordinary `/member/`, keeping HPC's tab-local `pfmall_video_scope_hpc_v1` (`sessionStorage`) isolated.
- **Shell Generation & Media Placeholders (`member-sw.js`, `js/mall-video-projection.js`, `media/**`)**: Advanced `mallBuild` to `'v19'` and `CACHE_NAME` to `'pfmall-member-v19'`; tracked `.gitkeep` markers for `public/media/thumbs/` and `public/member/media/{posters,thumbs}/`. WSP 22, 49, 50, 97, and 104 apply.

## 2026-11-15 · Build v18 discovery pills, internal_app action routing, and concierge alignment

- **Discovery Filter Pills (`js/mall-tile-field.js`, `css/mall-tile-field.css`)**: Added dynamic `Videos`, `Apps`, and `HPC` (`/member/?foundup=hpc`) discovery pills inside `#mallProjection` without modifying `public/member/index.html`, backed by `filterBySourceGroup('videos' | 'apps')`, `localStorage` `fieldScope` persistence via `mall-state-restore.js`, and compact <=380px chip layout rules preserving 44px touch height with zero horizontal overflow.
- **`internal_app` Source Action (`js/mall-planes.js`, `js/mall-tile-field.js`)**: Added `internal_app` (`Open App`) to `NON_VIDEO_SOURCE_TYPES`, `SOURCE_TYPE_CTA`, and `sourceTypeActions` with `routing_prefix` / `entry_url` / `external_url` resolution so internal app FoundUps such as GotJunk render an honest primary `Open App` CTA in quick-view.
- **Inline Queue Continuity (`js/mall-video-player.js`, `js/mall-tile-field.js`)**: Preserved docked `queueQuery` across inline/desktop handoff, read docked search input in `getQueueQuery()`, and allowed `ended` auto-advance in desktop member inline slots (`returnScroll`).
- **Red Dog Concierge Categories (`js/account-concierge.js`)**: Added live catalog categories (`media`, `ai-education`, `ai-research`, `thought-leadership`) and wired `setCategory()` to `filterByCategory()` while preserving legacy sort-projection compatibility.
- **Shell Generation (`member-sw.js`, `js/mall-video-projection.js`)**: Advanced cache/build identifier from `pfmall-member-v17` / `v17` to `pfmall-member-v18` / `v18`.

## 2026-11-14 · Visible Mall build

The scoped video header and shared options show the loaded build. Build
v17 refreshes the shell cache with the same generation. The hosted v7
comparison put the first Short below its row. The v16 preview placed the
player at the start of the original row, in line with the current contract.

## 2026-11-14 · Shared search dock and transcript editing

The scoped grid, invited grid and expanded player use the same plus menu,
editable search and foreground dictation controls. The far-right action
shows the square Stop during capture. A longer transcript opens above the
controls and stays available to edit. The queue and provider keep their
positions while the dock grows. Cache v16 refreshes the shared assets.

## 2026-11-14 · Phone WikiTube viewer and dictation

Ordinary member phone cards use the existing selected-card player. The
expanded viewer reserves space for a persistent search dock and horizontal
queue on phone and desktop. The plus button accepts tap and upward swipe.
The mic or Red Dog hold starts foreground local search dictation where
available, and the square finishes it. Worker v15 refreshes the shell.
WSP 22 and 97 apply.

## 2026-11-14 · WikiTube controls and member entry

Added the shared member search dock and reuse of local dictation. The full
player filters its existing queue. Desktop posters request muted playback
in the selected slot and keep a separate full-view action. The Play hostname
uses the same invited shell. Worker v14 refreshes the member assets.

## 2026-11-13 · Invited desktop poster grid

Fresh wide fine-pointer entry uses the existing grid. Click and keyboard
selection open the shared full player for video posters and quick view for
other cards. Escape closes the player before collapsing the field. The
member worker installs these assets in v13. WSP 22, 97 and 104 apply.

## 2026-11-13 · Public HPC and invited member routes

Guest video entry resolves on the dedicated host. The FoundUps HPC query
selects the same view after member admission and survives the existing
sign-in redirect. Cache v12 installs versioned routing assets together.
WSP 22, 97 and 104 apply.

## 2026-11-12 · Phone video replaces the selected tile

The shared player takes the selected tile's original row and hides its
thumbnail until close. The existing iframe survives expansion and responsive
transitions. Cache v11 refreshes the field and player assets. YouTube 101 and
150 report an embed refusal. WSP 22, 97 and 104 apply.

## 2026-11-11 · In-context playback recovery candidate

Reuse the shared player for scoped inline playback and immersive expansion,
with one iframe, local provider diagnostics, vertical batching, safe-area
navigation and stable video return. The candidate cache is v7: installation
reloads the public shell assets at their existing URLs and omits credentials.
The scoped projection moves the existing controls in the DOM; the member HTML
and its reviewed authentication metadata are byte-for-byte unchanged. See the
[incident](../../modules/foundups/pfmall/MEDIA_PLAYBACK_INCIDENT_HPC.md) and
[test log](tests/TestModLog.md) for the live v6 baseline and independent gates.

## 2026-11-11 · HPC public video projection

Use the existing grid and immersive player for the SchumerOUT collection.
The exact dedicated hostname or explicit public query selects the field.
The scoped route uses a tab-local scroll key for Vote contact return.
Member entry, geographic product state and the global catalog retain their
own routes and state. Service worker v6 distinguishes the public catalog
cache key and declares the changed versioned assets.

## 2026-10-25 — FX1 public directory discovery

Expose the existing `/f/` public directory through a normal homepage FX link.
Reuse its renderer and readiness state, adding optional declared-ticker search
alongside name, summary and canonical ID. Directory copy distinguishes declared
symbols from deployment/trading evidence; no registry or economic action changes.

Extend the existing route VM to retain and invoke actual input/change listeners,
then cover matching, nullable/non-string symbols, readiness/clear/empty behavior,
escaped ticker markup and the existing error/Mall-return path. Add the missing
tests README before authoring and preserve the existing fixture/route checks.
The two complete route/gateway test files passed 300 cases with two inherited
pytest configuration warnings; see `tests/TestModLog.md` for commands and limits.
WSP 15/22/50/84/97: parent allocation 15/P1; degraded Holo retrieval was replaced
with current contract/source/test reads. Local source verification is not a
deployment, browser, token, liquidity or trading claim.

## 2026-10-23 — Preserve intent-bearing terms in bounded Mall queries

Repair the existing local catalog matcher for “I'm looking for clothing” and
equivalent explicit request prefixes. Normalize straight/curly apostrophe input,
make clothes/clothing/apparel aliases reciprocal, and keep red/dog as item terms
unless they form the recognized leading Red Dog address. Negation, budgets and
size words stay literal; this does not implement semantic intent or commerce
filters. Grouped product discovery continues to refuse global catalog queries.

Advance the existing member service-worker shell cache from v4 to v5 so
previously installed clients refresh the precached matcher on worker update.
Keep poster/property cache generations unchanged. Align the existing product
state/service-worker harness with the new shell generation and v4 retirement.

Extend the existing actual-field VM harness rather than create another search
owner or test fixture. The new request regression fails on the unchanged source
and passes after the repair; dispatcher and concierge harnesses also pass.
See `tests/TestModLog.md` for exact commands and limits. WSP 22/50/84/97:
current-source retrieval, shared-owner reuse, bounded change and recorded proof.
No catalog, private capture, publication, microphone, backend or payment change.

## 2026-10-21 — Repair security test fixtures

Strengthen existing hostile HTML assertions for mixed tag case and remove
unneeded regex tag stripping from the bounded DOM fixture. Preserve runtime
security assertions and scanner gates. Reconcile concurrent main's reviewed
security evidence and regenerate the canonical test registry. WSP 22/50/97;
research, scope and validation are recorded in tests/TestModLog.md.

## 2026-10-18 — Move2Japan selects houses inside the actual member shell

Correct the prior separate-page composition. The registered product opens
`/member/?foundup=move2japan`; the existing page, field, detail plane, Red Dog,
account owner, service worker and persistence remain shared. `/move2japan/` is a
fixed alias. Templates supply the product form/toolbar and move the existing
field node; they do not create another shell. Eight dated Fukui observations
form five area rows, with combined geography/land/price filters.

Preserve concurrent main's responsive category rows and global catalog queries.
Explicit geographic groups take precedence; global video controls cannot mutate
house results. Keep separate video/product state and a bounded account return.
SW cache v4 serves only explicit public assets and validated public catalogs.
Product account enrichment is read-only after the normal stored admission checks;
generation guards prevent stale responses after sign-out/account switching.
Guests do not depend on Firebase. Full shared member panels are visible after
admission; the video-only guide stays hidden. A peer caught and verified the fix
for briefing/recommendations accidentally nested under that hidden guide.

WSP 00/22/50/84/97: recover exact retained source where available, rebuild missing
segments against actual owners, and rerun tests. The remote PR remained at its
original head during the stalled upload/executor interruption. No cause is
invented for the executor state loss. Actual bootstrap and registry evidence are
recorded in the [domain rebaseline](../../modules/foundups/move2japan/docs/08_HOUSING_DISCOVERY_REBASELINE.md).
Fresh integrated execution: 1698 passed and the four independently confirmed
pre-existing failures, no skips. Runtime/CI/deployment receipts remain distinct.
No publisher, paid plan, token issuance, tenant admission or production cutover is
implied by this public discovery change.

## 2026-10-18 — Shared responsive rows and RedDog catalog search

Extend existing Mall renderer rather than duplicate tenant apps. Default category
tracks adapt card width to the viewport and preserve independent horizontal
positions; vertical browsing has no fixed row cap. Keep explicit legacy grid,
channel pinch/queue behavior and canonical entry. Repair drag-on-card exclusion,
reobserve rerenders and clear stale media indexes on scope/projection changes.
RedDog text and dispatcher share bounded metadata search; categories come from
catalog data. Service-worker shell version advanced for updated assets.

WSP 00: canonical bootstrap attempted; torch absent. Documented tracker fallback
opened gate; detector witness absent. WSP 50/87: exact-head lexical bundle read,
freshness UNKNOWN/index gap true; noisy retrieval supplemented by direct owner
reads. No semantic freshness or reindex claimed. WSP 84/97: shared-owner reuse;
voice, personalized mapping, payments and live ingestion remain future work.
Validation details are recorded in public/member/tests/TestModLog.md.


## 2026-10-17 — Shared Mall property discovery presentation

Move2Japan's public house-search PoC reuses the existing tile field, detail
plane, gestures, and styles. `source_type=property_listing` renders asking
price, location, source area figures, and repair status. It ignores video,
token, readiness and poster fields; source photographs remain at their origin.
The existing member video catalog and account gate are unchanged.

- Added `mallTileField.updateCatalog(catalog)` for result changes without
  reinstalling page event listeners. Updating closes stale detail and syncs
  the plane catalog. Initialization remains compatible with existing callers.
- Added `mallPlanes.openListingById(foundupId, listingId)`: a listing retains
  its FoundUp identity, with a separate key for selection and focus return.
  Duplicate tuple identities are rejected rather than selecting the first.
- Property tap, Enter, Space and pinch open detail; video controls retain
  their existing paths. Details preserve source references/observation date
  and unknown values; source-listed does not mean confirmed available.
- Property source links require HTTPS and reject URL credentials/control
  characters. Text/attributes are escaped. Closed planes are inert; opening
  restores interaction, and property Tab/Shift-Tab stays inside the plane.
- Independent review found detached source-link focus after navigation and
  upward scrolling dismissing long property details. Navigation now focuses
  the stable close button, Tab recovers outside focus, and property vertical
  gestures retain native scrolling. Horizontal navigation and existing video
  close gestures are preserved; the property hint matches its controls.
- Extended the existing nonvideo quick-view test file with a dependency-free
  Node VM runtime fixture. Focused execution passed. The first hostile-text
  case exposed missing angle-bracket attribute escaping; corrected and
  replayed. VM evidence is not browser layout or production deployment proof.

WSP 00/22/50/84/97: current-source retrieval and existing test inventory preceded
this bounded extension; property audit is owned by the Move2Japan module.
No new auth, listing provider, upload, payment, token, global route or daemon.

## 2026-09-21: Reconcile public-route validation with existing access boundary

The existing route suite expected public tenant iframe launch after the public
surface had moved to scope-free discovery and a membership handoff. Test-only
repair changes 34 pass / 11 fail to 48 pass and removes comment/CSS false positives.
Hosted CodeQL caught the initial regex parser gap; stdlib HTMLParser plus three
case/attribute tests resolves it without changing production HTML.
No route, catalog, admission, RedDog or frontend behavior changed. Existing
WSP 104 identity-versus-authorization boundary is preserved; no AmIBot alias
or public activation follows. Validation detail: `tests/TestModLog.md`. WSP 15/22/97.

## [2026-08-26] REDDOG_CANONICAL_ARCHITECTURE_ALIGNMENT_PHASE1

- Aligned the member Red Dog contract with RedDog as the continuous
  principal-scoped 0102 identity across thin-client surfaces.
- Split OpenClaw supervision, WRE repository/process authority, and Hermes
  bounded leaf-worker responsibilities.
- Kept the current browser concierge presentation-only and the authenticated
  p.fMALL/phone resident adapter explicitly unimplemented.
- Documentation-only; no member runtime, route, storage, or worker behavior
  changed.


## [2026-05-22] FOUNDUPS_PORTFOLIO_DISPLAY_COMPONENT_PHASE1

**Who**: 0102 - Worker H
**Slice**: `FOUNDUPS_PORTFOLIO_DISPLAY_COMPONENT_PHASE1`
**What**: Created an elegant, public consolidated portfolio display surface under `/f/` using existing catalog and registry mapping fields, without affecting p.fMALL card swipe gestures or video autoplay.

**Rationale**:
Implements an additive consolidated portfolio dashboard in `/f/index.html` to showcase FoundUp readiness and maturity metrics (e.g. GotJunk, Kosei AI, and HoloIndex). It preserves HoloIndex's dual-identity boundary by displaying its dual role as internal infrastructure and external discovery surface with appropriate WSP 97 framing.

**Files Modified**:
- `public/f/portfolio_data.json` [NEW] — Bounded static portfolio projection from canonical registry fields plus p.fMALL catalog/manifest evidence.
- `public/f/index.html` — Updated route parser to handle `/f/` index path, fetch portfolio data, and render the premium glassmorphic showcase cards with backlinks and parameters preservation.
- `public/member/ModLog.md` — Added this ModLog entry.

**Verification**:
- `pytest modules/foundups/tests/test_foundup_registry_schema.py` — Passed.
- `pytest modules/foundups/tests/test_namespace_guardrail.py` — Passed.
- `pytest public/member/tests/test_localhost_dev_harness.py public/member/tests/test_route_contract_bridge.py public/member/tests/test_shell_bridge_interceptor.py` — All 186 tests passing (100% success).
- `node public/member/tests/shell_bridge_interceptor_vm.mjs` — All VM checks passed.
- Browser visual verification completed successfully via browser subagent.

**WSP_97 Labels** (all YES):
- PUBLIC_PORTFOLIO_DISPLAY_ONLY
- NO_CARD_BEHAVIOR_CHANGE
- NO_PINCH_ZOOM_CHANGE
- ROOT_PORTFOLIO_ROUTE_ONLY
- NO_FOUNDUP_DETAIL_ROUTE_SEMANTICS_CHANGE
- NO_AUTH_CHANGE
- NO_BACKEND_CHANGE
- NO_HOLOINDEX_CORE_MUTATION
- NO_MCP_CHANGE
- NO_REGISTRY_RECLASSIFICATION
- DUAL_IDENTITY_BOUNDARY_ENFORCED
- NO_CABR_READY
- NO_PAYOUT_READY
- NO_DAO_ACTIVATION

## [2026-05-21] HOLOINDEX_FOUNDUP_CATALOG_AND_ROUTE_BINDING_PHASE1

**Who**: 0102 - Worker H
**Slice**: `BW — HOLOINDEX_FOUNDUP_CATALOG_AND_ROUTE_BINDING_PHASE1`
**What**: Register holoindex_prod_01 inside public/member/mall-video-catalog.json so that it becomes part of the main discoverable catalog tier in the shell, and implement devMall query parameter preservation in public/f/index.html to ensure localhost-only dev harness continuity.

**Rationale**: 
Reserves the canonical route metadata and registers the external/public HoloIndex FoundUp surface inside the main catalog (mall-video-catalog.json), and implements local query param preservation for ?devMall=1 so that return/back buttons preserve localhost testing modes.

HoloIndex has a dual identity boundary. Internally, HoloIndex is Foundups retrieval/memory infrastructure used by 0102, WRE, OpenClaw, MCP, and workers. Externally, HoloIndex may also have a public FoundUp surface discoverable through p.fMALL. This slice registers the external/public discovery surface only; it does not reclassify the internal HoloIndex core, does not mutate the canonical registry, and does not enable backend/core access.

**Files Modified**:
- `public/member/mall-video-catalog.json` — Appended holoindex_prod_01 as discoverable_only.
- `public/f/index.html` — Added dynamic query parameter parsing to preserve ?devMall=1 on the MALL_HOME path.
- `public/member/ModLog.md` — Added this ModLog entry.
- `modules/foundups/holoindex_prod_01/foundup_manifest.json` — Added external/public FoundUp surface manifest to fulfill WSP 104 guardrails for the discovery surface only; does not reclassify the internal HoloIndex core, does not mutate the canonical registry, and does not enable backend/core access.

**Verification**:
- `pytest modules/foundups/tests/test_namespace_guardrail.py` — Passed.
- `pytest public/member/tests/test_localhost_dev_harness.py public/member/tests/test_route_contract_bridge.py public/member/tests/test_shell_bridge_interceptor.py` — All 117 tests passing (100% success).
- `node public/member/tests/shell_bridge_interceptor_vm.mjs` — All VM checks passed.

**WSP_97 Labels** (all YES):
- PFMALL_CATALOG_ROUTE_BINDING_ONLY
- DUAL_IDENTITY_BOUNDARY_ENFORCED
- NO_INTERNAL_INFRA_RECLASSIFICATION
- NO_EXTERNAL_FOUNDUP_BACKEND_ENABLEMENT
- NO_REGISTRY_MUTATION
- NO_RUNTIME_BACKEND_ENABLEMENT
- NO_HOLOINDEX_CORE_MUTATION
- NO_SECRET_ACCESS
- NO_AUTH_CHANGE
- NO_CABR_READY
- NO_PAYOUT_READY
- NO_DAO_ACTIVATION

---

## [2026-04-20] pfMALL Agent Control Dispatcher — Layer 5 (Worker AW3/AG3)

**Who**: 0102 - Worker AW3/AG3
**Slice**: `PMCTRL1-L5 — PFMALL_AGENT_CONTROL_CONTRACT_DOCS_PHASE1`
**What**: Documentation + final verification layer for the pfMALL Agent Control
Contract (PMCTRL1). No new command handlers, no new runtime behavior. The full
interface of record is now published in `public/member/INTERFACE.md` under the
new **"pfMALL Agent Control Contract"** section.

**Rationale**: Layers 1–4 delivered the 7-command surface with event truth
channel, device policy denial, and the session-mode hard gate. Layer 5 closes
the contract by (a) publishing the normative interface so the agent side can
integrate against an authoritative spec, (b) re-verifying the full 51-check
harness on current tip, and (c) confirming scope boundaries are intact before
PR. This is the point where the contract becomes citable.

**Preflight (performed per directive)**:
- `git fetch origin main` — up to date with remote.
- `git merge-base --is-ancestor origin/main HEAD` — origin/main IS ancestor, no
  rebase required.
- `git status --short` — clean.
- `node public/member/tests/pfmall_control_dispatcher_vm.mjs` — 51/51 checks
  passed on L4 tip before documentation edits.

**Files Modified**:
- `public/member/INTERFACE.md` — **primary L5 deliverable**. New
  **pfMALL Agent Control Contract** section
  documenting: message envelopes (`pfmall_command` / `pfmall_response` /
  `pfmall_event`), response status taxonomy (`ok` / `denied` / `error`), all 7
  commands with their runtime API routes, all 6 reserved events, device policy
  for `set_layout`, session override truth rules (API-confirmed `session_mode`
  requirement, no silent canonical catalog mutation, reset idempotency,
  `api_unavailable` when runtime API is missing), the 0102/agent boundary
  (non-scope: native-phone hook, RedDog AI integration, floating search,
  backend, tenant execution, canonical catalog writes), and WSP 97 truth
  constraint summary. `*Last Updated*` bumped to 2026-04-20.
- `public/member/ModLog.md` — this entry.

**Dispatcher Minor Correction** (permitted per directive — doc comment /
exported metadata alignment only):
- `public/member/js/pfmall-control-dispatcher.js` — removed dead
  `cmdNotImplemented` helper and its stale "Layer 5+ commands" comment. The
  helper was never referenced by `HANDLERS` and, after Layer 4, could never
  fire. Keeping it would have contradicted the published contract ("no
  `not_implemented` remains for any of the 7 commands"). No handler behavior
  changed.

**What Was Not Modified (deliberate scope boundary per directive)**:
- `public/member/tests/pfmall_control_dispatcher_vm.mjs` — no changes. The
  51-check harness already covers every contract point that was publishable in
  Layer 5; no documentation pass revealed a missing assertion. (The test file
  still references the string `not_implemented` inside negative assertions
  that guard against regression — `res.error.code !== 'not_implemented'` — so
  those mentions are contract enforcement, not pending work.)
- No new handlers, no floating search, no RedDog/native hook, no backend
  calls, no catalog mutation, no DOM selector fallback.

**Final Verification**:
- `node public/member/tests/pfmall_control_dispatcher_vm.mjs` — 51/51 passed
  after documentation edits (harness unchanged, re-run for confirmation).
- `git diff --name-only origin/main...HEAD` scope check:
  - `docs/0102_session_briefings/PMCTRL1_PFMALL_AGENT_CONTROL_CONTRACT_PHASE1.md`
  - `public/member/INTERFACE.md`
  - `public/member/ModLog.md`
  - `public/member/js/pfmall-control-dispatcher.js`
  - `public/member/tests/pfmall_control_dispatcher_vm.mjs`
- Commands implemented: **7/7**. No `not_implemented` sentinels remain.
- Status taxonomy, event channel, device policy, and session-mode gate all
  cited in the published contract.

**Verdict**: READY_FOR_PR.

---

## [2026-04-20] pfMALL Agent Control Dispatcher — Layer 4 (Worker AW3/AG3)

**Who**: 0102 - Worker AW3/AG3
**Slice**: `PMCTRL1-L4 — PFMALL_AGENT_CONTROL_SESSION_COMMANDS_PHASE1`
**What**: Session commands `load_videos` and `reset_session`. Completes the
7-command control surface. All 7 handlers are now wired; no `not_implemented`
handlers remain in the dispatcher.

**Rationale**: Agents need a structured way to install a temporary (session)
video list and restore catalog-backed state — without ever mutating the
canonical catalog. Prior layers covered read (`inspect_state`), layout
(`set_layout`), and tile drive (`play_tile` / `expand_tile` / `collapse_tile`).
Layer 4 adds the session switchover, with a strict truth-signal gate so a
misbehaving runtime cannot silently mutate the catalog through this path.

**Preflight (performed per directive)**:
- `git fetch origin main` - pulled 3 new commits (LEDGER-RECON1 from AG2).
- Rebase onto `origin/main` applied cleanly (3 commits replayed, no conflicts).
- `node public/member/tests/pfmall_control_dispatcher_vm.mjs` on rebased tip:
  40/40 checks passed (Layer 1 + Layer 2 + Layer 3 green before Layer 4 edits).

**Files Modified**:
- `public/member/js/pfmall-control-dispatcher.js` - added `cmdLoadVideos`,
  `cmdResetSession`. All 7 HANDLERS now point to real implementations.
- `public/member/tests/pfmall_control_dispatcher_vm.mjs` - 11 new checks
  (tests 41-51). Test 8 reworked (no `not_implemented` commands remain). Test
  20 reworked to probe `load_videos` `api_unavailable` instead. Total 51
  checks.

**API Contracts expected on runtime** (dispatcher-side only — runtime methods
may be added in a later slice; until they exist, the dispatcher returns
`api_unavailable` for `load_videos`):
- `window.mallTileField.loadSessionVideos(videos, { source })` →
  `{ applied: boolean, session_mode: boolean, video_count?: number, reason?: string }`
- `window.mallTileField.resetSession({ source })` →
  `{ applied: boolean }` (optional — dispatcher clears its local state regardless)

**`load_videos` truth-signal gates** (all fail-closed):
- Payload must be `{ videos: Array<{ video_id: string }> }` non-empty; else
  `invalid_payload`.
- `mallTileField.loadSessionVideos` must exist; else `api_unavailable`.
- API outcome must be a proper object with `applied` boolean; else
  `runtime_failure`.
- `applied: false` → `load_refused` + `video_failed` event.
- **`applied: true` but `session_mode: true` NOT confirmed** → `session_mode_required`
  error. Dispatcher refuses to mark its session override active. This is the
  hard gate against silent canonical-catalog mutation.
- Only on confirmed session-mode success does dispatcher call
  `_setSessionOverride(true, videoCount)` and emit `state_changed` with
  `change: 'session_loaded'`.

**`reset_session` semantics**:
- Always returns `status: ok` — dispatcher session flag is local state, so the
  reset is always possible from the dispatcher's side.
- Calls `mallTileField.resetSession({ source })` if available; reports whether
  the runtime API was called and acknowledged (`api_called`, `api_acknowledged`
  fields) so callers see both sides of the clear.
- `result.changed` is `true` only when a session was actually active — truthful
  no-op when there's nothing to reset.
- Events fire only when `changed: true` (`session_reset` + `state_changed`
  with `change: 'session_reset'`). A no-op reset is silent on the event channel.

**Error codes introduced in Layer 4**:
- `invalid_payload` - malformed `load_videos` payload (existing code, reused)
- `api_unavailable` - required runtime method missing (existing code, reused)
- `load_refused` - API returned `applied: false`
- `session_mode_required` - API returned `applied: true` without `session_mode: true`
- `runtime_failure` - API returned malformed outcome or threw

**Events introduced in Layer 4**:
- `state_changed` with `change: 'session_loaded'` on `load_videos` success
- `state_changed` with `change: 'session_reset'` on `reset_session` with `changed: true`
- `session_reset` on `reset_session` with `changed: true`
- `video_failed` with `reason` on `load_videos` failure (`load_refused`,
  `session_mode_required`)
- No events on `invalid_payload` / `api_unavailable` / `runtime_failure` —
  those are caller/runtime mistakes, not wall state transitions.

**Tests (VM harness, 11 new — 41-51; total 51)**:
- load_videos accepts valid session list, sets session override, emits
  `state_changed` (change=session_loaded), inspect_state reflects truth.
- load_videos rejects 7 invalid-payload variants (missing, null, empty,
  non-array, items without video_id / empty / non-string video_id).
- load_videos returns `api_unavailable` both for no mallTileField and for a
  mallTileField missing `loadSessionVideos`.
- load_videos rejects with `session_mode_required` when API returns
  `applied: true, session_mode: false` (the catalog-mutation guard).
- load_videos rejects with `load_refused` when API returns `applied: false`.
- load_videos rejects with `runtime_failure` for malformed outcome or throw.
- reset_session clears an active session, emits `session_reset` +
  `state_changed`, inspect_state reflects cleared state.
- reset_session with no active session returns `ok` with `changed: false`,
  emits no events (truthful no-op).
- reset_session still works when mallTileField lacks `resetSession` — reports
  `api_called: false` / `api_acknowledged: false` truthfully.
- postMessage routing preserves envelope shape + request_id for both Layer 4
  commands.
- Layer 1/2/3 regression sweep — inspect_state, set_layout accept/deny,
  play_tile, expand_tile, collapse_tile all green.

**Run**: `node public/member/tests/pfmall_control_dispatcher_vm.mjs`

**Contract surface now complete**: all 7 commands implemented. No
`not_implemented` handlers remain. Layer 5 (INTERFACE.md docs) will finalize
the agent-facing contract and open the PR. No push / PR until Layer 5.

---

## [2026-04-20] pfMALL Agent Control Dispatcher — Layer 3 (Worker AW3/AG3)

**Who**: 0102 - Worker AW3/AG3
**Slice**: `PMCTRL1-L3 — PFMALL_CONTROL_PLAY_EXPAND_COLLAPSE_PHASE3`
**What**: Direct tile control commands wired to existing mallTileField /
mallVideoPlayer APIs: `play_tile`, `expand_tile`, `collapse_tile`. No new
runtime APIs introduced; dispatcher composes existing public methods only.

**Rationale**: Layers 1-2 gave agents read access (`inspect_state`) and layout
control (`set_layout`). Layer 3 lets agents drive individual tiles — play a
FoundUp's queue, expand/collapse its lane — without touching the DOM or
catalog. Per the PMCTRL1-L3 directive: "call existing tile/player API only" and
"do not fabricate playback success".

**Files Modified**:
- `public/member/js/pfmall-control-dispatcher.js` - added `cmdPlayTile`,
  `cmdExpandTile`, `cmdCollapseTile`, and the shared `findFoundUpByIdViaCatalog`
  helper. Handlers registered (Layer 4 commands still `not_implemented`).
- `public/member/tests/pfmall_control_dispatcher_vm.mjs` - 19 new checks
  (tests 22-40), total harness now 40 checks.

**API Mapping** (composition only — no new methods added to runtime):
- `play_tile` → `window.mallVideoPlayer.open(foundup_id, queue, startIndex)`
- `expand_tile` → `window.mallTileField.expandFoundUp(index)`
- `collapse_tile` → `window.mallTileField.collapseFoundUp()`
- foundup_id → index resolved via `window.mallTileField.getCatalog()`

**Truth-signal discipline**:
- `play_tile`: after calling `open()`, the dispatcher confirms playback state
  via `isOpen()` and `getFoundUpId()`. Result wording is `applied: true`, not
  `"playing"` — the underlying API confirms acceptance, not actual playback.
- `expand_tile`: after calling `expandFoundUp(index)`, the dispatcher confirms
  via `getExpandedIndex()`. If the state did not change (e.g. FoundUp has no
  videos → runtime early-returns), returns `expand_failed`.
- `collapse_tile`: the underlying API is global (no per-id scoping). The
  dispatcher reports `foundup_id_matched_prior` so callers can tell whether
  the id they passed was actually what had been expanded.

**Error codes**:
- `invalid_payload` - missing / non-string / empty `foundup_id`
- `api_unavailable` - required runtime method missing
- `tile_not_found` - `foundup_id` not in catalog
- `video_id_not_found` - explicit `video_id` not in the FoundUp's queue
- `no_videos` - FoundUp has empty queue
- `runtime_failure` - API called but post-state does not confirm success
- `expand_failed` - `getExpandedIndex()` did not match after `expandFoundUp`
- `collapse_failed` - `getExpandedIndex()` not cleared after `collapseFoundUp`

**Events**:
- `video_loaded` on `play_tile` success (payload: `foundup_id`, `video_id`,
  `start_index`, `queue_length`, `current_index`)
- `video_failed` on `play_tile` failure with a reason string (`tile_not_found`,
  `no_videos`, `video_id_not_found`, `open_not_confirmed`)
- `state_changed` with `change: 'expanded'` or `change: 'collapsed'`
- No event fires on `invalid_payload` — that's a caller mistake, not a
  playback or state transition.

**Tests (VM harness, 19 new — 22-40; total 40)**:
- play_tile success with mocked mallVideoPlayer.open
- play_tile with specific video_id resolves to correct queue index
- play_tile missing API → `api_unavailable`
- play_tile unknown foundup → `tile_not_found` + `video_failed`
- play_tile unknown video_id → `video_id_not_found` + `video_failed`
- play_tile empty queue → `no_videos` + `video_failed`
- play_tile open() no-op → `runtime_failure` + `video_failed`
- play_tile missing foundup_id → `invalid_payload` (no event)
- expand_tile success → `state_changed` with `change: 'expanded'`
- expand_tile unknown foundup → `tile_not_found`
- expand_tile missing API → `api_unavailable`
- expand_tile silent API refusal → `expand_failed`
- collapse_tile success (with expanded precondition) → `state_changed`
- collapse_tile with nothing expanded → ok, `foundup_id_matched_prior: false`
- collapse_tile missing API → `api_unavailable`
- collapse_tile no-op → `collapse_failed`
- invalid payload variants for play/expand/collapse → `invalid_payload`
- Layer 1/2 regression sweep (inspect_state, set_layout accept, set_layout deny)
- postMessage routing for play_tile with `request_id` echo

**Run**: `node public/member/tests/pfmall_control_dispatcher_vm.mjs`

**Out of scope (deferred to Layers 4-5)**: `load_videos` (session video
installation), `reset_session` (session clear), INTERFACE.md documentation,
floating search UI, native app bridge wiring, RedDog autonomous repair, WSP
106 HTTP gateway wiring, catalog mutation. Branch stays local until Layer 5;
no push / PR yet.

---

## [2026-04-20] pfMALL Agent Control Dispatcher — Layers 1-2 (Worker AW3)

**Who**: 0102 - Worker AW3
**Slice**: `PMCTRL1_PFMALL_AGENT_CONTROL_CONTRACT_PHASE1` (Layer 1 + Layer 2)
**What**: Browser-side command dispatcher for structured agent control of the
p.fMALL video wall. Agents (0102, RedDog, native phone agent) drive the wall
through this contract instead of ad hoc DOM/UI driving.

**Rationale**: Prior control surface assumed in-page callers with DOM access.
Native app and cross-origin agents need a structured command envelope that
enforces device policy (phones cannot force desktop presets) and separates
session state from permanent catalog state. WSP 97 truth-signalling: policy
denials are distinct from malformed/runtime errors.

**Files Added**:
- `public/member/js/pfmall-control-dispatcher.js` - dispatcher + event framework.
- `public/member/tests/pfmall_control_dispatcher_vm.mjs` - Node VM harness (21 checks).

**Protocol**:
- Request: `{ type: 'pfmall_command', source, target, command, request_id, payload }`
- Response: `{ type: 'pfmall_response', source, target, request_id, status, result|error }`
- Event: `{ type: 'pfmall_event', source, event, payload, timestamp }`
- Status values: `ok` (applied), `denied` (policy rejected), `error` (malformed or runtime)

**Layer 1 - `inspect_state` + event framework**:
- Reads only what underlying APIs expose: `window.mallTileField`,
  `window.mallPlanes`, `window.mallVideoPlayer`.
- Missing API reports `null` (truth-signal; no fabrication). Individual missing
  methods on a present API also report `null`. Thrown readers swallow to `null`
  for that field only; siblings unaffected.
- Session override flag (dispatcher-local) keeps session-vs-catalog separation
  visible even before Layer 4 `load_videos` wires the session path.
- Reserved events: `layout_denied`, `layout_applied`, `video_loaded`,
  `video_failed`, `state_changed`, `session_reset`.
- postMessage routing with origin allowlist; disallowed origins produce no
  response.

**Layer 2 - `set_layout` + device policy denial**:
- Delegates to `mallTileField.requestDensity(preset, { source })`, which
  enforces the existing `DENSITY_TIERS` policy (`phone`/`tablet`/`desktop`).
- On `applied: true`: returns `status: 'ok'`, emits `layout_applied` and
  `state_changed` events.
- On `applied: false`: returns `status: 'denied'` (not `'error'`), emits
  `layout_denied` with `preset`, `source`, `reason`, `device_class`, `allowed`.
- Invalid payload: `status: 'error', code: 'invalid_payload'` — no event.
- Missing API: `status: 'error', code: 'api_unavailable'` — no event.
- Malformed outcome from underlying API: `status: 'error', code: 'runtime_failure'`.
- `layout_denied` event fires only on policy denial, never on invalid payload
  or missing API (truth-signal: "policy said no" ≠ "your command was garbage").

**Layers 3-5 (not in this slice)**: `play_tile`, `expand_tile`, `collapse_tile`,
`load_videos`, `reset_session`. These are registered handlers returning
`not_implemented` errors — the contract surface is stable so agents and tests
can exercise rejection shape before full implementation lands.

**Tests (VM harness, 21 checks)**:
- Contract surface: all 7 commands registered; known events surfaced.
- `inspect_state` truthful reads and null-on-missing-API.
- Unknown command / invalid command shape rejection.
- postMessage routing with `request_id` echo and origin allowlist.
- `set_layout` denies phone + `6x3` with `layout_denied` event.
- `set_layout` applies desktop + `6x3` with `layout_applied` + `state_changed`.
- `set_layout` invalid payload variants all reject with `invalid_payload`.
- `set_layout` missing `mallTileField` or missing `requestDensity` rejects with
  `api_unavailable`.
- `set_layout` malformed `requestDensity` outcome rejects with `runtime_failure`.
- postMessage `set_layout` denial routes `status: 'denied'` with correct
  `request_id`.
- Layer 1 contracts unaffected after Layer 2 lands.

**Run**: `node public/member/tests/pfmall_control_dispatcher_vm.mjs`

**Out of scope (deferred to later PMCTRL1 layers)**: session video load,
play/expand/collapse commands, reset session, floating search UI, native phone
agent bridge wiring, RedDog autonomous repair, WSP 106 HTTP gateway wiring.

---

## [2026-04-17] pfMALL YouTube Pipeline Status Summary (Worker CW)

**Who**: 0102 - Worker CW
**Slice**: `PFMALL_YOUTUBE_PIPELINE_STATUS_SUMMARY_PHASE1`
**What**: Read-only operator status summary for the pfMALL YouTube pipeline.

**Rationale**: Pipeline state was previously spread across the catalog, delta,
review, and proposal artifacts. Operators had to manually inspect multiple
JSON files to know what ran and what still needs review. This slice defines
the status contract (not a UI) so a later surface can consume it cleanly.

**Files Added**:
- `modules/communication/youtube_channel_pull/src/status_summary.py` - generator (read-only).
- `modules/communication/youtube_channel_pull/tests/test_status_summary.py` - 5 focused tests.
- `docs/audits/pfmall_youtube_ingest/pipeline_status_summary.md` - rendered summary.
- `docs/audits/pfmall_youtube_ingest/pipeline_status_summary.json` - machine-readable summary.

**Status Contract (fields reported)**:
| Field | Source | Notes |
|---|---|---|
| Catalog foundup count / declared-vs-actual video totals | `mall-video-catalog.json` | Reports mismatches honestly |
| Latest known-channel refresh timestamp / counts / per-foundup rows | `youtube_channel_pull_delta.json` | Existing vs pulled vs new vs skipped |
| Refresh scheduler run history | `refresh_log.json` | Missing artifact reported, not faked |
| Discovery proposals (query, totals, matched/unmatched) | `youtube_discovery_proposals.json` | |
| Latest discovery review (approved / applied / skipped / rejected) | `youtube_discovery_review_result_*.json` | Latest file auto-selected |
| Blockers & operator next-action | derived | Grounded only in observed artifacts |

**Current Catalog State (this run)**:
- FoundUps: 13
- Total declared videos: 1205 (matches actual `videos[]` length)
- Active YouTube channels: move2japan (594), undaodu (512), foundups_main (44), antifafm (34), eduit (21)

**Known-Channel Refresh** (latest delta 2026-04-13T07:17:28Z):
- FoundUps checked: 1 (move2japan)
- New videos: 0 - all 19 pulled were duplicates
- No action required on delta

**Discovery**:
- Proposals artifact (2026-04-13T07:06:16Z): 10 FFCPLN-music proposals, all matched to move2japan by channel_id
- Latest review (2026-04-13T07:30:00Z): 2 approved/applied, 8 duplicate-skipped - catalog 592 -> 594

**Missing Artifacts (honestly reported)**:
- `refresh_log.json` - not yet present. Scheduler has not run in logged mode, or has only run with `--no-log`. Summary flags this as a next-action, not a blocker.

**Key Boundary Preserved**:
- Read-only: no catalog mutation, no scheduler mutation, no live API calls.
- Missing artifacts reported as missing; no values are fabricated.
- Status contract defined here is reusable by any later UI/API surface.

**Tests**: 5/5 passing
- `test_full_artifact_set_parses`
- `test_missing_refresh_log_is_reported_honestly`
- `test_all_artifacts_missing_emits_blockers`
- `test_markdown_render_does_not_raise_for_full_and_empty`
- `test_write_status_summary_is_read_only_vs_sources`

**HoloIndex**:
- Command: `python holo_index.py --search "pfmall youtube pipeline status summary refresh delta discovery review artifact" --limit 3`
- Top hit: `modules/ai_intelligence/pfmall_discovery/README.md` (adjacent module; confirmed no existing summary generator to reuse).

**WSP 15 Applied**: P1 task - operator-facing observability for an active pipeline; low complexity, high deferability cost (manual multi-file inspection every run).
**WSP 97 Applied**: CoT (evidence retrieved before facts stated), CoR (dialectic sweep chose smallest generator + JSON contract over larger UI surface), missing artifacts reported truthfully instead of inferred.

---

## [2026-04-13] YouTube Discovery Proposal Review and Apply (Worker CT)

**Who**: 0102 - Worker CT
**Slice**: `PFMALL_DISCOVERY_PROPOSAL_REVIEW_AND_APPLY_PHASE1`
**What**: Review and apply approved YouTube discovery proposals to live catalog.

**Proposal Artifact Reviewed**:
- `docs/audits/pfmall_youtube_ingest/youtube_discovery_proposals.json`
- Generated: 2026-04-13T07:06:16Z
- Query: "FFCPLN music"
- Total proposals: 10

**Review Result**:
| Status | Count | Reason |
|--------|-------|--------|
| Approved | 2 | channel_id_match (confidence 1.0), not in catalog |
| Skipped | 8 | Already in catalog (duplicates) |
| Rejected | 0 | N/A |

**Applied Videos**:
| video_id | Title | Match Reason |
|----------|-------|--------------|
| pP804fq9ttE | ICE Cruelty Exposed! FFCPLN Music | channel_id_match |
| ZJqB_jeaPCQ | FFCPLN Exposes MAGA - 160 Songs | channel_id_match |

**Catalog Update**:
- **Target**: move2japan
- **Before**: 592 videos
- **After**: 594 videos (+2)

**Key Boundary Preserved**:
- Discovery proposals → human review → selective apply
- 8 duplicates correctly skipped
- No auto-approval of all proposals
- Exploratory discovery remains separate from deterministic known-channel refresh

**WSP 97 Applied**: Only applied proposals with channel_id_match (confidence 1.0). Duplicates skipped. No ambiguous or weak-confidence proposals force-applied.

---

## [2026-04-13] pfMALL YouTube Discovery AI Hook (Worker CQ)

**Who**: 0102 - Worker CQ
**Slice**: `PFMALL_YOUTUBE_DISCOVERY_AI_HOOK_PHASE1`
**What**: AI hook for exploratory YouTube discovery beyond known catalog channels.

**Implementation**:
- New module: `modules/ai_intelligence/pfmall_discovery/`
- Search YouTube via Data API for videos/channels
- Match discovered content to existing FoundUps
- Generate reviewable proposal artifacts (no catalog mutation)

**Discovery Inputs Supported (Phase 1)**:
- Free-text search query (e.g., "FFCPLN music", "Japan expat")
- Search type: video or channel

**Matching Policy**:
| Priority | Match Type | Confidence |
|----------|------------|------------|
| 1 | Exact channel_id match | 1.0 |
| 2 | Tag overlap | 0.3-0.7 |
| 3 | Category match | 0.2 |
| 4 | No match | 0.0 |

**Live Discovery Test**:
- Query: "FFCPLN music"
- Results: 10 videos found
- Matched: 10/10 to move2japan (channel_id_match)
- Artifact: `docs/audits/pfmall_youtube_ingest/youtube_discovery_proposals.json`

**Key Boundary**:
- Discovery produces PROPOSALS only
- No catalog mutation in this layer
- Human review required before any apply
- Separate from deterministic channel-pull

**Tests**: 18/18 passed

**WSP 97 Applied**: Discovery does not claim "web search" - only YouTube search via Data API.

---

## [2026-04-13] YouTube Delta Review and Catalog Apply (Worker CP)

**Who**: 0102 - Worker CP
**Slice**: `YOUTUBE_DELTA_REVIEW_AND_CATALOG_APPLY_PHASE1`
**What**: Review and apply YouTube channel pull delta to live catalog.

**Review Summary**:
- **Source**: `docs/audits/pfmall_youtube_ingest/youtube_channel_pull_delta.json`
- **Target**: `move2japan` (UC-LSSlOZwpGIRIYihaz8zCw)
- **Delta Generated**: 2026-04-13T06:35:57Z (Worker CM pull)
- **Videos Reviewed**: 19 (all approved)
- **Duplicates Found**: 0

**Apply Result**:
- **Before**: 573 videos
- **After**: 592 videos (+19)
- **Schema Preserved**: video_id, title, thumbnail_url, embed_url, source_url, timestamp, duration_seconds
- **Order Policy**: Newest-first (prepended to existing array)

**Skipped**: None (all 19 videos approved after review)

**Files Modified**:
- `public/member/mall-video-catalog.json` - Added 19 videos, updated video_count

**Tests**: 258 passed (pfMALL wall behavior intact)

**WSP 97 Applied**: Every video reviewed for channel match, dedup verified, schema preserved.

---

## [2026-04-13] YouTube Channel Pull Delta Generator (Worker CM)

**Who**: 0102 - Worker CM
**Slice**: `YOUTUBE_CHANNEL_PULL_PHASE1`
**What**: First truthful YouTube-to-catalog ingest path for pfMALL.

**Implementation**:
- New module: `modules/communication/youtube_channel_pull/`
- Reads channel IDs from existing `source_id` fields in `mall-video-catalog.json`
- Fetches latest videos via YouTube Data API (reuses `youtube_auth` credentials)
- Generates reviewable delta artifact (no blind catalog mutation)
- Default dry-run mode; manual merge step for human review

**Live API Test Result**:
- Channel: `move2japan` (UC-LSSlOZwpGIRIYihaz8zCw)
- Pulled: 19 videos from API
- New: 19 (not yet in catalog)
- Delta artifact: `docs/audits/pfmall_youtube_ingest/youtube_channel_pull_delta.json`

**Operator Workflow**:
1. `python -m modules.communication.youtube_channel_pull.src.pull_cli`
2. Inspect delta artifact
3. Manually merge approved videos into catalog

**Tests**: 13/13 passed (channel identity, duplicate detection, delta generation)

**WSP 97 Applied**: Live API verification confirmed pull path is truthful.

---

## [2026-04-13] pfMALL YouTube Ingest Audit (Worker CI)

**Who**: 0102 - Worker CI
**Slice**: `PFMALL_YOUTUBE_SEARCH_AND_INGEST_AUDIT_PHASE1`
**What**: Audit how YouTube videos populate pfMALL to determine if search/ingest path exists.

**Findings**:
- `mall-video-catalog.json` is MANUALLY MAINTAINED (no automated pipeline)
- No YouTube Data API integration exists
- `member_catalog_export.py` exports catalog metadata, does NOT generate video entries
- `video_indexer/` is for Digital Twin learning, not catalog population
- `youtube_ingest_resolver.py` is for RTMPS live streaming, not catalog

**Answer**: No search or ingest path exists. Catalog is hand-edited JSON.

**Recommended Next Slice**: `YOUTUBE_CHANNEL_PULL_PHASE1`
- Fetch videos from channel IDs via YouTube Data API
- Output delta JSON for human review
- Module location: `modules/communication/youtube_channel_pull/`

**Artifact**: [docs/audits/pfmall_youtube_ingest/PFMALL_YOUTUBE_INGEST_AUDIT.md](../../docs/audits/pfmall_youtube_ingest/PFMALL_YOUTUBE_INGEST_AUDIT.md)

---

## [2026-04-12] Adaptive Desktop 6x3 Tile Layout (Worker CL)

**Who**: 0102 - Worker CL
**Slice**: `PFMALL_DESKTOP_6X3_ADAPTIVE_LAYOUT_PHASE1`
**What**: Added viewport-adaptive density selection for desktop/fine-pointer viewports.

**Changes**:
- Added `6x3` density preset (6 columns, 3 rows) optimized for wide desktop viewports
- Implemented viewport detection using `matchMedia('(pointer: coarse)')` + width/height checks
- Auto-selects `6x3` for fine-pointer + landscape + ≥1024px viewports
- Auto-selects `4x6` for coarse-pointer + landscape + ≥768px (tablet landscape)
- Defaults to `3x5` for mobile-first portrait viewports
- Added resize listener for dynamic re-evaluation
- Manual `setDensity()` calls mark override, preventing auto-selection
- Added `resetDensityOverride()` to restore auto-selection

**Files Modified**:
- `public/member/js/mall-tile-field.js` - Viewport detection, auto-selection, 6x3 preset
- `public/member/css/mall-tile-field.css` - 6x3 density CSS variables

**API Surface**:
- `setDensity(density, isManual)` - Now tracks manual override
- `detectOptimalDensity()` - Returns optimal density for current viewport
- `autoSelectDensity()` - Auto-selects if not manually set
- `resetDensityOverride()` - Clears manual flag, re-evaluates viewport

---

## [2026-04-13] pfMALL YouTube Wall Live Verification (Worker CH, WSP 97/104)

**Who**: 0102 - Worker CH
**Slice**: `PFMALL_YOUTUBE_WALL_LIVE_VERIFICATION_PHASE1`
**What**: End-to-end browser verification of pfMALL tile wall with YouTube-backed FoundUp queues.

**Method**: Local HTTP server (`python -m http.server 8090`) serving `public/`, Clerk auth bypassed via JS injection, Chrome DevTools MCP for automated verification.

**Catalog Truth** (13 entries, 4 targets verified):

| FoundUp | videos | poster | tap→play | lane advance | expand | collapse |
|---------|--------|--------|----------|-------------|--------|----------|
| `move2japan` | 573 | /media/posters/move2japan.jpg | PASS | 0→1 PASS | 573 tiles PASS | 13 tiles PASS |
| `undaodu` | 512 | /media/posters/undaodu.jpg | PASS | 0→1 PASS | 512 tiles PASS | 13 tiles PASS |
| `foundups_main` | 44 | /media/posters/foundups_main.jpg | PASS | 0→1 PASS | 44 tiles PASS | 13 tiles PASS |
| `antifafm` | 34 | /media/posters/antifafm.jpg | PASS | 0→1 PASS | 34 tiles PASS | 13 tiles PASS |

**Fullscreen Player**: `mallVideoPlayer.open()` loads YouTube iframe, shows video title, play controls, Enter FoundUp button (WSP 104 route `/f/{foundup_id}`). `mallVideoPlayer.close()` returns to tile wall cleanly.

**Projection Controls**: All, A-Z, Readiness, Category — all re-sort tiles correctly.

**UI Elements per tile**: poster background, readiness badge, queue count badge, audio button, enter button, expand button, preview stage — all present for video-backed tiles.

**API surface verified**: `initialize`, `togglePlay`, `advanceToNextInLane`, `expandFoundUp`, `collapseFoundUp`, `setProjection`, `startLanePreview`, `stopInlinePreview`.

**Pytest**: 258 passed (test_video_mall_field_runtime.py + test_mall_tile_field.py)

**No bugs found. No code changes required.**

**WSP 97 Applied**: Browser-verified, not assumed.
**WSP 104 Applied**: Enter FoundUp routes to `/f/{foundup_id}` canonical path.

---

## [2026-04-13] Kosei entry_url Restored (Worker BX5, WSP 97/104)

**Who**: 0102 - Worker BX5
**Slice**: `KOSEI_RESTORE_ENTRY_URL_PHASE1`
**What**: Restored Kosei `entry_url` after BX4 verified iframe embeddability.

**Files Modified**:
- `public/member/mall-video-catalog.json` - Added `entry_url`, changed `launch_readiness` to `ready`
- `public/member/tests/test_route_contract_bridge.py` - Updated Kosei tests to verify entry_url presence

**Binding Truth (After BX5)**:
- Landing: `/f/kosei` resolves through canonical shell contract
- App mount: `/f/kosei/app` embeds deployed app (verified in BX4)
- `entry_url`: `https://foundupscom.web.app/kosei/app/`
- `launch_readiness`: `ready`

**WSP 104 Applied**: Route family `/f/kosei` and `/f/kosei/app` unchanged.
**WSP 97 Applied**: Truthful metadata — entry_url set only after browser verification.

**Test Results**: 45 passed

---

## [2026-04-12] Kosei Shell Route Binding (Worker BU, WSP 15/97/104)

**Who**: 0102 - Worker BU
**Slice**: `KOSEI_LANDING_AND_APP_BINDING_PHASE1`
**What**: Codify Kosei as second canonical shell-bound FoundUp after GotJunk.

**Files Modified**:
- `public/member/tests/test_route_contract_bridge.py` - Added `TestKoseiTenantBinding` (5 tests)

**Binding Truth**:
- Landing: `/f/kosei` resolves through canonical shell contract
- App mount: `/f/kosei/app` shows "App Not Ready" (truthful - no embeddable runtime yet)
- `entry_url`: omitted (no fake URL)
- `launch_readiness`: `discoverable_only`

**Pre-existing Truth** (no changes needed):
- `modules/foundups/kosei/foundup_manifest.json` - Already has `routing_prefix: /f/kosei`, `data_namespace: idb_kosei`, `entry_url: null`
- `public/member/mall-video-catalog.json` - Already has matching routing fields, no entry_url

**WSP 104 Applied**: No root sprawl; route family is `/f/kosei` and `/f/kosei/app`.
**WSP 97 Applied**: Truthful readiness - "discoverable_only" state, no fake URLs.

**Test Results**: 45 passed (was 40)

---

## [2026-04-11] GotJunk App Binding Attempted + X-Frame-Options Blocker (Worker BS, WSP 15/97/104)

**Who**: 0102 - Worker BS
**Slice**: `GOTJUNK_REAL_APP_BINDING_PHASE1`
**What**: Attempted to bind `gotjunk_001` to Cloud Run deployment. Reverted due to iframe blocker.

**BLOCKER**: Cloud Run returns `X-Frame-Options: SAMEORIGIN` which prevents iframe embed at `/f/gotjunk_001/app`. The shell app mount uses an `<iframe>` to load tenant apps.

**Files Modified**:
- `modules/foundups/gotjunk/foundup_manifest.json` - Set `entry_url` to null (was `frontend/index.html`)
- `modules/foundups/gotjunk/INTERFACE.md` - Documented production URL
- `public/member/tests/test_route_contract_bridge.py` - Test guards against premature entry_url

**What Stays True**:
- Cloud Run deployment exists: `https://gotjunk-56566376153.us-west1.run.app/`
- Auto-deploy works (Cloud Build trigger on main)
- Manifest and catalog agree: no entry_url until frame-compatible

**Unblock Path**:
Configure nginx in `modules/foundups/gotjunk/frontend/Dockerfile` or nginx config to:
1. Remove `X-Frame-Options: SAMEORIGIN`, OR
2. Set `X-Frame-Options: ALLOWALL`, OR
3. Use `Content-Security-Policy: frame-ancestors` with shell origin

Then re-add `entry_url` to catalog and manifest.

**WSP 104 Applied**: No root sprawl; app mount route ready but waiting for frame-compatible headers.
**WSP 97 Applied**: Truthful readiness - "App Not Ready" shown because it genuinely isn't embeddable yet.

**Test Results**: 40 passed

---

## [2026-04-11] Lane Autoplay and FoundUp Entry Phase 1 (Worker BL, WSP 15/97/104)

**Who**: 0102 — Worker BL
**Slice**: `YOUTUBE_CHANNEL_LANE_AUTOPLAY_AND_FULLSCREEN_ENTRY_PHASE1`
**What**: Turn pfMALL channel tiles into real lane browsers with Shorts-style autoplay.

**Files Modified**:
- `public/member/js/mall-tile-field.js` — Lane autoplay state, video end detection, Enter FoundUp navigation
- `public/member/js/mall-video-player.js` — Fullscreen Enter FoundUp button and handler
- `public/member/css/mall-tile-field.css` — Enter FoundUp button styling
- `public/member/css/mall-video-player.css` — Fullscreen Enter button green highlight
- `public/member/index.html` — Updated guidance text (removed double-tap references)
- `public/member/INTERFACE.md` — Updated UI Contract for new entry model
- `public/member/tests/test_video_mall_field_runtime.py` — 25 new/updated tests

**Lane Autoplay Behavior**:
1. **Tap tile**: Starts lane autoplay through the FoundUp's `videos[]` queue
2. **Video end**: Auto-advances to next video in queue
3. **Queue end policy**: **Loop to start** (Shorts-style continuous play)
4. **State tracking**: `currentLaneFoundupIndex`, `laneVideoIndex`

**Entry Behavior Changes**:
- **Double-tap removed**: No longer enters FoundUp (was redundant with fullscreen)
- **Enter FoundUp button**: New button on tiles (bottom-left, visible during preview)
- **Keyboard Enter**: Now opens fullscreen (was enterFoundUp)

**FoundUp Entry Path**:
- `navigateToFoundUp(foundupId)` — Uses stable `foundup_id` from `data-foundup-id` attribute
- Routes to `/f/{foundup_id}` (WSP 104 canonical route)
- Stops any active preview before navigation

**Video End Detection**:
- YouTube: `onStateChange` with `event.data === 0` (YT.PlayerState.ENDED)
- HTML5: `ended` event listener
- Error handling: Advances to next on playback failure

**Non-Video Tiles**: Unchanged — tap opens quick-view via `mallPlanes.openFoundUpById()`

**WSP 104 Applied**: Enter FoundUp uses stable `foundup_id` identity and routes to canonical `/f/{foundup_id}`.

**WSP 97 Applied**: Boundary respected — no changes to quick-view, PWA, or service worker behavior.

**Test Count**: 182 passed (159 existing + 11 in TestEnterFoundUpButton + 14 in TestLaneAutoplay - 2 overlapped)

**Bug Fixes Applied** (from architect review 2026-04-11):
1. **Lane state survives preview startup**: Moved `currentLaneFoundupIndex` and `laneVideoIndex` assignment AFTER `stopInlinePreview()` call (was getting cleared immediately)
2. **Fullscreen Enter FoundUp button**: Added `data-action="enter"` button to `mall-video-player.js` top bar with handler routing to `/f/{foundup_id}`
3. **Expanded mode parent routing**: Enter FoundUp in expanded mode now resolves parent `foundup_id` from `mallCatalog[expandedFoundUp]` instead of synthetic video tile ID

**Documentation Updates** (from architect review 2026-04-11):
- `public/member/index.html` — Updated Red Dog guidance and gesture hints (removed double-tap references)
- `public/member/INTERFACE.md` — Updated UI Contract to reflect tap=lane autoplay, Enter button=entry
- `modules/foundups/docs/PFMALL_MALL_NAVIGATION_CONTRACT.md` — Updated gesture table
- `modules/foundups/docs/PFMALL_FOUNDUP_ENTRY_AND_STAKE_GATE_CONTRACT.md` — Rewrote Section 2 (Entry Gestures) for explicit button entry model

---

## [2026-04-11] Canonical FoundUp App Mount Phase 1 (Worker BN, WSP 15/97/104)

**Who**: 0102 — Worker BN
**Slice**: `PFMALL_FOUNDUP_APP_MOUNT_PHASE1`
**What**: Establish canonical tenant app mount at `/f/{foundup_id}/app` under WSP 104 route contract.

**Files Modified**:
- `public/f/index.html` — App mount routing, container, iframe, Launch App CTA
- `public/member/tests/test_route_contract_bridge.py` — 12 new tests for app mount behavior

**App Route Behavior**:

| Route | Behavior |
|-------|----------|
| `/f/{id}` | Landing/about surface (unchanged) |
| `/f/{id}/app` | App runtime mount (new) |
| `/f/{id}/app/{path...}` | App deep link (new, forwarded as `?path=`) |

**App Mount Container**:
- Fixed position overlay with header (back link + title)
- Sandboxed iframe loads tenant `entry_url` from manifest
- `sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-modals"`
- Deep path forwarded to iframe as `?path=` param

**Landing → App Handoff**:
- "Launch App" CTA on landing (only shown when `entry_url` exists)
- Links to `/f/{foundup_id}/app` (canonical app route)
- Red Dog recommendation "Launch App" added when app available

**Safe Failure Behavior**:
- Missing `entry_url`: Shows "App Not Ready" error with return link
- Invalid `foundup_id`: Shows "FoundUp not found" (existing behavior)
- Back link always returns to `/f/{foundup_id}` landing

**Forward Compatibility**:
- `appSubpath` captures path after `/app/`
- Deep links forwarded to iframe for tenant-internal routing

**Test Results**: 40 route contract tests (37 always run + 3 conditional on firebase.json)

**Fixes Applied** (from architect review):
1. **Catalog array handling**: Landing now handles catalog as direct array (`Array.isArray(catalog)`)
2. **URL resolution**: Relative entry_url resolves to `/foundups/{foundup_id}/` (not routing_prefix)
3. **GotJunk binding**: Added `gotjunk_001` to catalog with `routing_prefix`, `data_namespace` (no `entry_url` yet - production deployment pending)
4. **Test isolation**: TestFirebaseRouting skipped in clean checkouts (firebase.json not tracked); repo root uses `.git`

**GotJunk State**: Catalog entry exists, but no `entry_url` until Cloud Run production URL is configured. App mount shows "App Not Ready" which is truthful.

**WSP 104 Applied**: App mount under canonical namespace `/f/{id}/app`; no root sprawl; tenant isolation via iframe sandbox.
**WSP 97 Applied**: Minimal surface addition; stable identity routing; existing landing unchanged.

---

## [2026-04-11] Canonical FoundUp Landing Route Cutover Phase 1 (Worker BM, WSP 15/97/104)

**Who**: 0102 — Worker BM
**Slice**: `PFMALL_CANONICAL_FOUNDUP_ROUTE_CUTOVER_PHASE1`
**What**: Make `/f/{foundup_id}` a real shell-owned landing route with full Red Dog concierge.

**Files Modified**:
- `public/f/index.html` — Full runtime ported from `foundup.html` (Red Dog concierge, briefings, recommendations, `window.entryRedDog` API)
- `public/member/tests/test_route_contract_bridge.py` — Robust REPO_ROOT discovery, updated test assertions

**Route Behavior Change**:

| Aspect | Before | After |
|--------|--------|-------|
| URL visible | `/member/foundup.html?id={id}` | `/f/{foundup_id}` (stays) |
| Redirect | Yes (`location.replace`) | No (direct render) |
| Identity source | Query param (`?id=`) | URL path (`/f/{id}`) |
| Subpath support | Forwarded as `&subpath=` | Captured for future `/app` |

**Red Dog Concierge** (architect-required):
- Full concierge HTML structure (`#conciergeScrim`, `#conciergeSheet`, `#entryRedDog`)
- Concierge CSS (floating FAB, sheet, scrim, readiness key)
- Concierge JS (toggle, briefing, recommendations)
- `window.entryRedDog` public API (open/close/toggle/isOpen/getContext)
- Script hooks: `shell-bridge-interceptor.js`, `red-dog-concierge.js`

**WSP 104 Compliance**:
- `/f/{foundup_id}` is the canonical landing namespace
- No redirect to transitional `/member/foundup.html?id=`
- Canonical URL stays visible in address bar
- Subpath captured for future `/f/{foundup_id}/app` mount
- Transitional entry preserved at `/member/foundup.html` for backward compat

**Test Fixes**:
- Robust REPO_ROOT: walks up directory tree to find `firebase.json` or `.git`
- Updated `test_landing_handles_invalid_id`: checks for "not found" (catalog behavior)
- Updated `test_no_transitional_redirect`: checks for auto-redirect patterns, not user nav

**Test Results**: 22 route contract + 19 entry shell = 41 passed

**WSP 104 Applied**: Canonical route namespace; no root sprawl; identity from path.
**WSP 97 Applied**: Landing content renders truthfully; stable identity routing.

---

## [2026-04-10] Portrait-First Video Wall Layout Phase 1 (Worker BJ, WSP 15/97)

**Who**: 0102 — Worker BJ
**Slice**: `PFMALL_TIGHT_VIDEO_TILE_GRID_PHASE1`
**What**: Refactor pfMALL default browse surface from square tiles to portrait-first Shorts-style video wall.

**Files Modified**:
- `public/member/css/mall-tile-field.css` — Portrait 9:16 aspect ratio, tight gaps, reduced chrome
- `public/member/js/mall-tile-field.js` — Updated density presets (3x4, 3x5, 4x6, 5x8), default 3x5
- `public/member/tests/test_video_mall_field_runtime.py` — 5 new tests for portrait geometry

**Layout Changes**:
1. **Tile aspect ratio**: Changed from `1` (square) to `9 / 16` (portrait Shorts-style)
2. **Default density**: Changed from `2x3` to `3x5` for mobile-first dense wall
3. **Density presets**: Updated from `2x3/3x4/3x5/5x8` to `3x4/3x5/4x6/5x8`
4. **Gap values**: Tightened from `0.65rem-0.3rem` to `0.25rem-0.1rem` for denser feel
5. **Border radius**: Reduced from `1.25rem-0.6rem` to `0.5rem-0.25rem` for less rounded-card feel

**Chrome Reduction**:
- Tile inner padding: `0.85rem` → `0.35rem`
- Token font: `0.65rem` → `0.5rem`
- Hero font: `clamp(2.2rem, 10vw, 3.5rem)` → `clamp(1.2rem, 6vw, 1.8rem)`
- Name font: `0.85rem` → `0.6rem`
- Badge sizes: Reduced positioning and padding
- Audio/expand buttons: `32px` → `24px`
- Play indicator: `3rem` → `2rem`
- Video control padding: `2.4rem` → `1.5rem`

**Runtime Semantics Preserved**: Preview, audio, expand functionality unchanged.

**WSP 97 Applied**: Layout-only changes — no UX flow modifications.

**Test Count**: 159 passed (154 existing + 5 new portrait geometry tests)

---

## [2026-04-10] Inline Preview Resource Hardening Phase 1 (Worker BD, WSP 15/97)

**Who**: 0102 — Worker BD
**Slice**: `PFMALL_PREVIEW_RESOURCE_HARDENING_PHASE1`
**What**: Harden pfMALL inline preview resource behavior for mobile/PWA reality.

**Files Modified**:
- `public/member/js/mall-tile-field.js` — Teardown hygiene, visibility handler, error fail-safes
- `public/member/tests/test_video_mall_field_runtime.py` — 13 new tests for resource hardening

**Lifecycle/Resource Safeguards Added**:
1. **Stale callback guard**: `previewGeneration` incremented FIRST in `stopInlinePreview()` to invalidate pending async callbacks
2. **HTML5 video teardown hygiene**:
   - `onerror` handler cleared before teardown
   - `video.load()` called to release media buffers
   - DOM node removed from parent
3. **Page visibility handler**: `visibilitychange` pauses preview when tab/page is hidden (battery discipline)
4. **Invalid URL fail-safe**: Validates URL length before attempting preview
5. **YouTube error callback**: `onError` handler guards against generation and cleans up
6. **HTML5 error handler**: `onerror` fails quietly without poisoning state
7. **Autoplay failure cleanup**: `.catch()` on `video.play()` calls `stopInlinePreview()`

**Cleanup Paths Improved**:
- `stopInlinePreview()`: Now increments generation first, clears error handlers, calls `load()`, removes DOM node
- `startInlinePreview()`: Defensive cleanup (always stops previous), URL validation, error handlers on both YT and HTML5

**WSP 97 Applied**: Runtime boundary respected — no changes to UX semantics, service worker, or PWA caching.

**Test Count**: 154 passed (141 existing + 13 new resource hardening tests)

---

## [2026-04-09] Tile Keyboard Accessibility Phase 1 (Worker BC, WSP 15/97)

**Who**: 0102 — Worker BC
**Slice**: `PFMALL_TILE_A11Y_AND_KEYBOARD_PARITY_PHASE1`
**What**: Add WCAG 2.1 Level AA keyboard accessibility to pfMALL tiles.

**Files Modified**:
- `public/member/css/mall-tile-field.css` — Distinct `:focus-visible` ring, control button focus styles
- `public/member/css/mall-planes.css` — Close button, CTA, secondary link focus-visible styles
- `public/member/js/mall-planes.js` — Focus return by stable `foundup_id` (survives projection changes)
- `public/member/tests/test_tile_keyboard_a11y.py` — New test suite (27 tests)

**A11y Improvements**:
1. **Focus visibility**: Tiles now have clear purple focus ring (`box-shadow: 0 0 0 3px rgba(141, 113, 255, 0.35)`) separate from hover
2. **Control focus**: Audio/expand buttons have `:focus-visible` outline
3. **Focus return by stable ID**: When closing quick-view, focus returns to originating tile by `data-foundup-id` (not `data-index`)
4. **Focus on open**: Close button receives focus when plane opens for immediate keyboard control
5. **Navigation tracking**: Arrow key navigation updates `returnFocusId` to navigated item's identity

**Projection-safe focus return**: Uses `returnFocusId` (foundup_id) and queries `[data-foundup-id="..."]` on close, so focus return works correctly even if Mall projection/filter changes while plane is open.

**Keyboard Behavior** (unchanged, now tested):
- **Space**: togglePlay (video tiles play/pause, non-video opens quick-view)
- **Enter**: enterFoundUp (opens quick-view plane)
- **Escape**: Close expanded view or stop preview

**Test Count**: 27 passed (tile keyboard accessibility suite)

---

## [2026-04-09] Non-Video Quick-View Action Surface Phase 2 (Worker BB, WSP 15/97)

**Who**: 0102 — Worker BB
**Slice**: `PFMALL_OBJECT_ACTION_SURFACE_PHASE2`
**What**: Strengthen non-video quick-view/overlay into a decisive action surface with dominant primary CTA and demoted secondary path.

**Files Modified**:
- `public/member/js/mall-planes.js` — Primary/secondary CTA split, source context with domain, extractDomain helper
- `public/member/css/mall-planes.css` — `.fv-primary-cta`, `.fv-secondary-link`, `.fv-source-context`, `.fv-secondary-actions`
- `public/member/index.html` — Overlay action surface update, extractDomain helper
- `public/member/css/member.css` — `.foundup-overlay-primary-cta`, `.foundup-overlay-secondary-link`, `.foundup-overlay-source-context`
- `public/member/tests/test_non_video_quickview_actions.py` — Updated/added tests for Phase 2 action surface

**Behavior**:
- **Non-video quick-view**: Primary CTA is source action (View Repo/Open App/Open Service), visually dominant
- **Secondary link**: "More about {name}" demoted to subtle text link below primary CTA
- **Source context**: Shows source type + destination domain (e.g., "github repo → github.com")
- **Video entries unchanged**: Primary CTA is "Open FoundUp" for video-backed entries
- **Open FoundUp retained**: Demoted but available for non-video entries needing full entry page

**WSP 97 Applied**: Action surface clarity achieved — primary CTA is visually and behaviorally dominant, secondary path does not compete.

**Test Count**: 42 passed (non-video quickview action surface)

---

## [2026-04-09] Red Dog Watch History Continue Badge CSS (Worker AV, WSP 97)

**Who**: 0102 — Worker AV
**Slice**: `PFMALL_REDDOG_WATCH_HISTORY_BADGE_CSS_PHASE1`
**What**: Add missing `.reddog-history-continue-badge` CSS for watch history cards.

**Files Modified**:
- `public/member/css/account-concierge.css` — Added `.reddog-history-continue-badge` selector

**CSS Added**:
```css
.reddog-history-continue-badge {
  display: inline-block;
  font-size: 0.62rem;
  font-weight: 500;
  color: rgba(124, 92, 252, 1);
  background: rgba(124, 92, 252, 0.15);
  padding: 0.1rem 0.35rem;
  border-radius: 0.2rem;
  margin-top: 0.15rem;
  white-space: nowrap;
}
```

**Test Count**: 142 passed (account concierge suite)

---

## [2026-04-09] Mall Locomotion and Gesture Polish Phase 1 (Worker AP, WSP 97)

**Who**: 0102 — Worker AP
**Slice**: `PFMALL_MALL_LOCOMOTION_AND_GESTURE_POLISH_PHASE1`
**What**: Desktop drag-to-scroll parity with touch, tap guard to prevent accidental tap during drag, scroll edge shadows for spatial awareness, touch-action clarity for gesture disambiguation.

**Files Modified**:
- `public/member/css/mall-tile-field.css` — `.is-dragging`, cursor states, `touch-action`, scroll edge shadow pseudo-elements, `.can-scroll-up`/`.can-scroll-down`
- `public/member/js/mall-tile-field.js` — `dragScrollInstance`, `tapGuardActive`, `bindDragScroll()`, `bindScrollState()`, tap guard in click handlers
- `public/member/tests/test_video_mall_field_runtime.py` — 18 tests in `TestMallLocomotionAndGestures` class

**Behavior**:
- Desktop: Mouse-drag scrolls 2D with grab/grabbing cursor, 100ms tap guard after drag
- Touch: `touch-action: pan-x pan-y` gives browser clear gesture intent
- Scroll shadows: Top/bottom gradients appear when content scrolls
- Tap guard: Prevents accidental tap/play during drag release

**Test Count**: 141 passed (+18 locomotion tests on top of AR's 123)

---

## [2026-04-09] Inline Preview Audio & Controls Polish Phase 2 (Worker AR, WSP 97)

**Who**: 0102 — Worker AR
**Slice**: `PFMALL_INLINE_PREVIEW_AUDIO_AND_CONTROLS_POLISH_PHASE2`
**What**: Inline grid preview for video-backed tiles. Tap plays video inside the tile (not fullscreen). Audio button with 4 CSS states. Expand button routes to fullscreen player.

**Files Modified**:
- `public/member/js/mall-tile-field.js` — `startInlinePreview()`, `stopInlinePreview()`, `pauseInlinePreview()`, `resumeInlinePreview()`, `togglePreviewMute()`, `applyTilePreviewState()`, `ensureYouTubeAPI()`, `extractYouTubeVideoId()`, session-guarded callbacks via `previewGeneration`
- `public/member/css/mall-tile-field.css` — `.mall-tile-preview`, `.mall-tile-audio` (4 states: `.is-active`, `:not(.is-muted)`, `.is-muted`, `.is-paused`), `.is-previewing`, touch override `(hover: none)`
- `public/member/tests/test_video_mall_field_runtime.py` — 6 new AR test classes replacing `TestTapPlayPause`

**Key Decisions**:
- Media fields use canonical `embed_url` / `source_url` (matching `PFMALL_VIDEO_MALL_CATALOG_SCHEMA.md` and `mall-video-player.js`)
- Audio button `aria-label` and `title` update per mute state ("Unmute preview" / "Mute preview")
- Old `TestTapPlayPause` removed (was asserting stale fullscreen-on-tap behavior)

**Test Count**: 123 passed (was 82 pre-AR)

---

## [2026-04-08] Expanded Video Field Animation Phase 1 (Worker AK, WSP 97)

**Who**: 0102 — Worker AK
**Slice**: `PFMALL_EXPANDED_VIDEO_FIELD_ANIMATION_PHASE1`
**What**: FLIP-style animation for pinch-out (tile expands to video field) and pinch-in (collapse back). Tile visually morphs during expand/collapse with geometry transitions.

**Files Modified**:
- `public/member/css/mall-tile-field.css` — `.mall-flip-layer`, `.flip-animating`, `.flip-collapsing` transition classes
- `public/member/js/mall-tile-field.js` — `expandSourceIndex`, `expandSourceVisual`, `prefersReducedMotion()`, `createFlipLayer()`, `cleanupFlipLayer()`, FLIP logic in `expandFoundUp()` / `collapseFoundUp()`
- `public/member/tests/test_video_mall_field_runtime.py` — 13 tests in `TestExpandCollapseAnimation` class

**Animation Behavior**:
- Expand: Capture source tile rect → create transition layer → animate left/top/width/height/border-radius to field rect
- Collapse: Use stored source visual (not first expanded tile) → animate back to original tile position
- Reduced-motion bypass via `prefers-reduced-motion: reduce` media query

**Test Count**: 82 passed (+13 animation tests)

---

## [2026-04-05] Resume position Phase 1 (Worker F, WSP 97)

**Who**: 0102 — Worker F  
**Slice**: `pfMALL_RESUME_POSITION_PHASE1`  
**What**: `playbackPosition` on `pfmall_watch_history` for HTML5 file sources; flush on close / queue change; seek on re-entry; **Continue at m:ss** badge in Recently Watched; `videoPlayerClose` refreshes history list; `open(..., { resumeSeconds })`.

**Files**: `js/mall-video-player.js`, `js/account-concierge.js`, `css/account-concierge.css`, `INTERFACE.md`, `tests/test_account_concierge.py`, `modules/foundups/docs/PFMALL_FULLSCREEN_PLAYER_CONTRACT.md`.

---

## [2026-04-05] Shell bridge backend registration seam (Worker H, WSP 97)

**Who**: 0102 — Worker H  
**Slice**: `HOLOINDEX_SHELL_BACKEND_REGISTRATION_PHASE1`  
**What**: Explicit `registerShellBridgeBackend` / `clearShellBridgeBackend` / `getShellBridgeBackendStatus` on `shell-bridge-interceptor.js`; stub vs registered routing; Node `vm` harness `tests/shell_bridge_interceptor_vm.mjs`; pytest subprocess + static tests.

---

## [2026-04-05] Saved/History Surface Doc Sync (Worker F, WSP_97)

**Who**: 0102 (Claude Opus 4.6) — Worker F
**Type**: Documentation
**Slice**: `pfMALL_SAVED_HISTORY_SURFACE_DOC_SYNC_PHASE1`
**Spec**: WSP_97

**Files Modified**:
- `public/member/INTERFACE.md` — Added Saved Videos and Watch History methods to `window.redDog` API table
- `modules/foundups/docs/PFMALL_FULLSCREEN_PLAYER_CONTRACT.md` — Added concierge browse surfaces note to Phase 2

**Documented**:
- `openSaved()`, `refreshSaved()` — Saved Videos concierge surface
- `openHistory()`, `refreshHistory()`, `clearHistory()` — Watch History concierge surface
- Concierge Plane Surfaces table (data source + re-entry action)

**No runtime changes** — docs-only slice.

---

## [2026-04-05] Watch History Surface Phase 1 (Worker C, WSP_97)

**Who**: 0102 (Claude Opus 4.6) — Worker C
**Type**: Feature (Watch History UI)
**Slice**: `pfMALL_WATCH_HISTORY_SURFACE_PHASE1`
**Spec**: WSP_97

**Files Modified**:
- `public/member/js/account-concierge.js` — Watch History section + re-entry + clear
- `public/member/css/account-concierge.css` — History card/list/clear styling
- `public/member/tests/test_account_concierge.py` — 28 new tests (21 surface + 7 CSS)

**Surface Added**:
- Recently Watched section in Red Dog plane (after Saved Videos)
- History count badge (purple theme to distinguish from saved's orange)
- Video cards with thumbnail, title, foundupId, watched date
- Clear History button wired to `mallVideoPlayer.clearHistory()`
- Empty state: "No watch history yet. Videos you play will appear here."

**Re-entry Behavior**:
- Primary: reconstruct queue from storedCatalog → find video by videoId → player.open()
- Fallback: navigate to `/member/foundup.html?id={foundupId}`

**Public API Added**:
- `window.redDog.openHistory()` — inject + scroll to history section
- `window.redDog.refreshHistory()` — re-render history cards
- `window.redDog.clearHistory()` — clear all watch history

**Mode Sheet**: Added `History` entry to MODE_ACTIONS

**Test Count**: 987 → 1015 (+28 new, 0 regressions)

---

## [2026-04-03] Saved Videos Surface Phase 1 (Worker C, WSP_97)

**Who**: 0102 (Claude Opus 4.6) — Worker C
**Type**: Feature (Saved Videos UI)
**Slice**: `pfMALL_SAVED_VIDEOS_SURFACE_PHASE1`
**Spec**: WSP_97

**Files Modified**:
- `public/member/js/account-concierge.js` — Saved Videos section + re-entry logic
- `public/member/css/account-concierge.css` — Saved card/list styling
- `public/member/tests/test_account_concierge.py` — 23 new tests

**Surface Added**:
- Saved Videos section in Red Dog plane (after Channels)
- Saved count badge
- Video cards with thumbnail, title, foundupId, savedAt
- Empty state: "No saved videos yet. Swipe left or use Save in the player to save a video."

**Re-entry Behavior**:
1. If catalog has the FoundUp with videos → open fullscreen player at saved video index
2. Fallback → navigate to `/member/foundup.html?id={foundupId}`

**Public API**:
| Method | Description |
|--------|-------------|
| `redDog.openSaved()` | Open plane scrolled to Saved Videos |
| `redDog.refreshSaved()` | Re-render saved list |

**Command Emitted**: `reenter_saved_video` `{ foundupId, videoId }`

**Tests**: 987 passed (23 new Saved Videos tests)

---

## [2026-04-03] Shell Bridge Interceptor Phase 1 (Worker F)

**Who**: 0102 (Claude Opus 4.5) — Worker F
**Type**: Feature (External FoundUp Integration)
**Slice**: `PFMALL_SHELL_BRIDGE_INTERCEPTOR_PHASE1`
**Protocol**: WSP 15, WSP 97

**Purpose**: Shell-side postMessage listener for external FoundUp iframes. Intercepts `agent_request` events and dispatches to backend, then posts `agent_response` back to origin iframe.

**Contract**: `holo_index/docs/EXTERNAL_FOUNDUP_BRIDGE_CONTRACT.md`

**Files Created**:
- `public/member/js/shell-bridge-interceptor.js` — Main interceptor module

**Files Modified**:
- `public/member/index.html` — Added script include (line 1038)
- `public/member/foundup.html` — Added script include (line 786)

**Message Structure** (per bridge contract):
```
Inbound:  { type: "agent_request", route: "openclaw_search", payload: { action: "..." } }
Outbound: { type: "agent_response", status: "success|error", data: {...} }
```

**Supported Routes**:
| Route | Actions |
|-------|---------|
| `openclaw_search` | `semantic_search`, `wsp_lookup` |

**Features**:
- Origin validation (allowlist + same-origin)
- Stub responses for Phase 1 (backend not wired)
- `window.shellBridgeInterceptor` API for runtime config
- Debug mode via `?debug=1`

**Phase 2 Integration Points**:
- `window.shellBridgeBackend.search()` — Real semantic search
- `window.shellBridgeBackend.wspLookup()` — Real WSP lookup
- `CONFIG.backendUrl` — Backend API endpoint

**Tests**: 37 tests in `test_shell_bridge_interceptor.py`

| Test Class | Count | Coverage |
|------------|-------|----------|
| TestInterceptorExists | 4 | File structure, IIFE, init |
| TestMessageTypeHandling | 3 | Type validation |
| TestRouteHandling | 4 | Route dispatch |
| TestActionHandlers | 6 | semantic_search, wsp_lookup |
| TestResponseFormat | 5 | Contract Section 3.1 |
| TestOriginValidation | 4 | Security |
| TestStubMode | 4 | Phase 1 stubs |
| TestPublicAPI | 4 | window.shellBridgeInterceptor |
| TestHTMLIntegration | 3 | HTML includes |

---

## [2026-04-03] Fullscreen Player Save Share History Phase 2 (Worker F)

**Who**: 0102 (Claude Opus 4.5) — Worker F
**Type**: Feature (Shell-Local Persistence)
**Slice**: `pfMALL_FULLSCREEN_PLAYER_SAVE_SHARE_HISTORY_PHASE2`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/js/mall-video-player.js` — Save, share, history implementation
- `public/member/css/mall-video-player.css` — Saved button state styling
- `modules/foundups/pfmall/tests/test_mall_video_player.py` — 27 new tests

**localStorage Keys**:
| Key | Purpose |
|-----|---------|
| `pfmall_saved_videos` | Map of `{foundupId}::{videoId}` → saved entry |
| `pfmall_watch_history` | Array of watch entries (max 50, newest first) |

**Save Behavior**:
- Toggle save per video within FoundUp queue
- Button state reflects saved vs unsaved (`.saved` class)
- Swipe-left gesture also toggles save
- Event emission preserved: `videoPlayerSave`

**Share Behavior**:
- `navigator.share` when available (mobile native share)
- Clipboard fallback (`navigator.clipboard.writeText` or `execCommand`)
- URL priority: `embed_url` > `source_url`
- Event emission preserved: `videoPlayerShare`

**Watch History**:
- Records on open and navigate
- Entry: `{ foundupId, videoId, videoIndex, title, thumbnail, timestamp }`
- Deduplicates by foundupId + videoId
- Max 50 entries (oldest trimmed)

**New API Methods**:
```javascript
mallVideoPlayer.isCurrentSaved()   // boolean
mallVideoPlayer.getSavedVideos()   // Map
mallVideoPlayer.getSavedCount()    // number
mallVideoPlayer.getHistory()       // Array
mallVideoPlayer.clearHistory()     // void
```

**Tests**: 69 player tests passed, 927 member tests passed

---

## [2026-04-03] Concierge Video Schema Sync Phase 1 (Worker C)

**Who**: 0102 (Claude Opus 4.5) — Worker C
**Type**: Fix (Schema Drift)
**Slice**: `CONCIERGE_VIDEO_SCHEMA_SYNC_PHASE1`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/js/account-concierge.js` — FoundUps grid renders video catalog fields
- `public/member/css/account-concierge.css` — Category-based icon colors, video status classes

**Stale Fields Removed**:

| Old Field | New Field | Fallback |
|-----------|-----------|----------|
| `item.theme` | `item.category` | `'default'` |
| `item.token_symbol` | `item.creator_display` or `item.creator` | Sliced to 4 chars |
| `item.name` | `item.title` or `item.entity` | `item.name` (legacy) |
| `item.launch_readiness` | `item.status` | `item.launch_readiness` (legacy) |

**CSS Changes**:

| Old Class | New Class |
|-----------|-----------|
| `.theme-antifafm` | `.cat-media` |
| `.theme-gotjunk` | `.cat-startup` |
| `.theme-magadoom` | `.cat-games` |
| — | `.cat-travel`, `.cat-music`, `.cat-ai-education`, `.cat-ai-research`, `.cat-thought-leadership`, `.cat-default` |
| `.status-ready` | `.status-active` (+ legacy compat kept) |
| — | `.status-placeholder`, `.status-archived`, `.status-pending` |

**Backward Compatible**: Legacy `item.name` and `item.launch_readiness` remain as fallbacks.

**Tests**: 916 passed (full member suite)

---

## [2026-04-03] Search Mall Filter UI Phase 2 (Worker C)

**Who**: 0102 (Claude Opus 4.5) — Worker C
**Type**: Feature (Filter UI)
**Slice**: `SEARCH_MALL_FILTER_UI_PHASE2`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/js/account-concierge.js` — Category pills + tag dropdown
- `public/member/css/account-concierge.css` — Filter row styling
- `public/member/tests/test_account_concierge.py` — 14 new filter tests
- `public/member/tests/test_search_mall_concierge_wiring_phase1.py` — Fixed block sizes

**UI Added**:
```html
<!-- Category filter pills -->
<div class="reddog-filter-row" data-reddog-category-filters>
  <span class="reddog-filter-label">Category:</span>
  <button class="reddog-filter-pill" data-reddog-category="travel">travel</button>
  <!-- ... music, media, startup, ai-education, ai-research, thought-leadership -->
</div>

<!-- Tag filter dropdown -->
<div class="reddog-filter-row">
  <span class="reddog-filter-label">Tag:</span>
  <select class="reddog-tag-select" data-reddog-tag-select>
    <option value="">All tags</option>
    <option value="012-lane">012-lane</option>
    <!-- ... ffcpln, consciousness, meditation, founders, ai, music, resistance, japan, expat -->
  </select>
</div>
```

**Wiring**:
| Filter | API | Command |
|--------|-----|---------|
| Category pill click | `mallTileField.filterByCategory(cat)` | `filter_category` |
| Tag select change | `mallTileField.filterByTag(tag)` | `filter_tag` |
| Clear (×) | `mallTileField.clearFieldScope()` | — |

**Mutual Exclusivity**:
- Selecting category clears tag and search input
- Selecting tag clears category and search input
- Typing in search clears category and tag

**CSS Added**:
- `.reddog-filter-row` — flex row with wrap
- `.reddog-filter-pill` — small rounded pill button
- `.reddog-filter-pill.active` — orange highlight
- `.reddog-tag-select` — styled dropdown

**Tests**: 916 passed (14 new filter tests)

---

## [2026-04-03] Member Doc Residual Sync Phase 2 (Worker C)

**Who**: 0102 (Claude Opus 4.5) — Worker C
**Type**: Documentation Fix
**Slice**: `MEMBER_DOC_RESIDUAL_SYNC_PHASE2`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/README.md` — Fixed catalog references, added Video Mall as primary
- `public/member/INTERFACE.md` — Fixed UI Contract gestures, updated catalog sources

**Drift Fixed**:

| Issue | Fix |
|-------|-----|
| `mall-catalog.json` as primary | → `mall-video-catalog.json` is primary |
| "tap-to-enter" | → "double-tap tile: enter FoundUp view" |
| "quick view" | → "FoundUp view" |
| "card taps open" | → Updated to current gesture grammar |

**Catalog Truth**:
- `mall-video-catalog.json` — Video Mall data source (primary)
- `mall-catalog.json` — Legacy FoundUp catalog (non-video)

**UI Contract Updated**:
- Mall Context: tap=play/pause, double-tap=enter, pinch=expand/collapse
- FoundUp View: pinch-in=collapse, swipe up=close, double-tap=save
- Red Dog Plane: swipe down or tap avatar

**Tests**: 902 passed (no runtime changes)

---

## [2026-04-03] Member Surface Doc Sync Phase 1 (Worker C)

**Who**: 0102 (Claude Opus 4.5) — Worker C
**Type**: Documentation
**Slice**: `PFMALL_MEMBER_SURFACE_DOC_SYNC_PHASE1`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/README.md` — Updated runtime shape, UX section, shell-local vs OpenClaw table
- `public/member/INTERFACE.md` — Full `window.redDog` and `window.mallTileField` API documentation
- `public/member/RED_DOG_DIGITAL_TWIN_CONTRACT.md` — Updated implementation status, success criteria

**Truth Locked**:
1. **Unified plane**: `account-concierge.js` is the unified Red Dog plane
2. **Public API**: `window.redDog` is the active API (`window.accountConcierge` is compat alias)
3. **Search Mall shim**: Text input is dev/testing shim, not final UI
4. **Shell-local vs OpenClaw**: Clear separation table in both README and INTERFACE

**API Documentation Added** (INTERFACE.md):
- `window.redDog` — 20+ methods
- `window.mallTileField` — 18+ methods
- `window.mallPlanes` — 5 methods
- `window.gestureZone` — 2 methods

**Version Bump**: INTERFACE.md 2.0.0 → 2.1.0

**Tests**: 902 passed (no changes to runtime)

---

## [2026-04-02] Search Mall Concierge Wiring Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Feature (UI Wiring)
**Slice**: `search_mall_concierge_wiring_phase1`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/js/account-concierge.js` — Search input UI, wiring to field scope APIs
- `public/member/css/account-concierge.css` — Search input styling
- `public/member/tests/test_account_concierge.py` — 13 new Search Mall wiring tests

**UI Added**:
```html
<!-- Search input (hidden by default, shown on Search Mall click) -->
<div class="reddog-search-container" data-reddog-search-container>
  <input type="text" class="reddog-search-input" data-reddog-search-input placeholder="Search by creator...">
  <button class="reddog-search-clear" data-reddog-search-clear>&times;</button>
</div>
```

**Functions Added**:
- `toggleSearchInput(show)` — Show/hide search input
- `clearSearch()` — Clear input and reset field scope

**Wiring**:
| Button/Input | Wires To |
|--------------|----------|
| Search Mall button | `toggleSearchInput(true)` → shows input |
| Search input (typing) | `mallTileField.searchByCreator(query)` |
| Clear button | `clearSearch()` → `mallTileField.clearFieldScope()` |
| Escape key | `clearSearch()` |
| `redDog.openSearchMall()` | `toggleSearchInput(true)` |

**CSS Added**:
- `.reddog-search-container` — flex container with rounded border
- `.reddog-search-input` — 44px min-height, transparent background
- `.reddog-search-clear` — 44px circular button

**Gaps Closed**:
- G-01: Search Mall button now wired to searchByCreator() ✓
- G-02: Creator search pill now wired ✓

**Tests**: 857 passed (13 new Search Mall wiring tests)

---

## [2026-04-02] Search Mall Projection Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Feature (Field Scope Search)
**Slice**: `search_mall_projection_phase1`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/js/mall-tile-field.js` — Extended field scope with search/filter APIs
- `public/member/tests/test_video_mall_field_runtime.py` — 12 new Search Mall tests

**New Hooks**:
```javascript
// Generic scope setter (replaces direct string scope)
window.mallTileField.setFieldScope({ type: 'creator', query: 'Move2Japan' });
window.mallTileField.setFieldScope({ type: 'category', query: 'travel' });
window.mallTileField.setFieldScope({ type: 'tag', query: '012-lane' });

// Convenience wrappers
window.mallTileField.searchByCreator('012');     // case-insensitive substring
window.mallTileField.filterByCategory('music');  // exact match
window.mallTileField.filterByTag('ffcpln');      // exact tag match
```

**Scope Types**:
| Type | Match Logic | Fields Searched |
|------|-------------|-----------------|
| `personal` | exact `creator === '012'` | creator |
| `creator` | case-insensitive substring | creator, entity |
| `category` | exact match (case-insensitive) | category |
| `tag` | exact match in tags array | tags[] |

**Sort Order** (all scopes):
1. `video_count > 0` first
2. `display_order` ascending
3. Zero-video lanes at end

**Grammar Preserved**:
- tap = play/pause
- double-tap = enter FoundUp
- pinch expand/collapse
- density/motion unchanged
- projection sorts work within scope

**No Backend**:
- String match only, no API calls
- Filters against `fullCatalog` in memory

**Tests**: 843 passed (12 new Search Mall tests)

---

## [2026-04-02] Personal Mall Projection Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Feature (Field Scope)
**Slice**: `personal_mall_projection_phase1`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/js/mall-tile-field.js` — Added field scope system
- `public/member/tests/test_video_mall_field_runtime.py` — 10 new Personal Mall tests

**New Hooks**:
```javascript
// Project Personal Mall (012 lanes only)
window.mallTileField.projectPersonalMall();

// Clear scope (show all lanes)
window.mallTileField.clearFieldScope();

// Get current scope ('personal' or null)
window.mallTileField.getFieldScope();
```

**Scope Logic**:
- Filter: `creator === '012'`
- Sort order within scope:
  1. `video_count > 0` first
  2. Then `display_order` ascending
  3. Zero-video lanes at end

**State Variables Added**:
- `currentFieldScope` — null (all) or 'personal' (012 lanes)
- `fullCatalog` — Unscoped catalog reference for reset

**Grammar Preserved**:
- tap = play/pause
- double-tap = enter FoundUp
- pinch expand/collapse
- density/motion unchanged
- projection sorts still work within scope

**Not Touched**:
- Red Dog controls
- Concierge
- Search
- Backend AI

**Tests**: 765 passed (10 new Personal Mall tests)

---

## [2026-04-02] Video Mall Feel Polish Phase 2 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Polish (Phone Feel)
**Slice**: `video_mall_feel_polish_phase2`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/css/mall-tile-field.css` — Feel polish (tap pulse, snap smoothness, density-adaptive styling)
- `public/member/js/mall-tile-field.js` — Tap pulse feedback, transition effects
- `public/member/tests/test_video_mall_field_runtime.py` — 9 new feel polish tests

**What Was Tuned**:

1. **Tap feel** — Added immediate tap-pulse animation (180ms) for visual confirmation before play state resolves

2. **Snap feel** — Added `scroll-behavior: smooth` to wrapper for phone-native scroll deceleration

3. **Expand/collapse feel** — Added fade transition (120ms) with `.transitioning` class for smooth content swap

4. **Density-adaptive styling**:
   - Border-radius scales with density: 1.25rem (2x3) → 0.6rem (5x8)
   - Gap scales with density: 0.65rem (2x3) → 0.3rem (5x8)
   - Minimum tile size: 3rem x 3rem for tap targets

5. **Play indicator** — Tightened from 150ms to 80ms for snappier response

6. **Collapse hint** — Uses CSS class with transform+opacity transition (150ms)

**Hooks Preserved**:
- `expandFoundUp(index)` — unchanged signature
- `collapseFoundUp()` — unchanged signature
- `setDensity(density)` — unchanged signature
- `setMotionMode(mode)` — unchanged signature
- `togglePlay(index)` — unchanged signature
- `enterFoundUp(index)` — unchanged signature

**Grammar Preserved**:
- tap = play/pause
- double-tap = enter FoundUp
- pinch-out = expand FoundUp into video field
- pinch-in = collapse back
- snap/glide motion modes

**Tests**: 755 passed (9 new feel polish tests)

**Manual Feel Checklist**:
- [ ] Tap pulse visible on tile tap
- [ ] No lag between tap and play indicator
- [ ] Snap settling feels deliberate, not jittery
- [ ] Expand fade is smooth, not jarring
- [ ] Collapse hint slides up with content
- [ ] 5x8 density tiles still tappable
- [ ] Border radius looks proportional at all densities

---

## [2026-04-02] Video Mall Field Runtime Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Feature (Video Runtime)
**Slice**: `video_mall_runtime_foundation_phase1`
**Protocol**: WSP 97

**Files Modified**:
- `public/member/js/mall-tile-field.js` — Video runtime (tap=play/pause, pinch expand/collapse)
- `public/member/js/gesture-engine.js` — Pinch detection (two-finger + ctrl+wheel)
- `public/member/css/mall-tile-field.css` — Video runtime styles (snap, density, play indicator)
- `public/member/index.html` — Escape handler uses isExpanded/collapseFoundUp
- `public/member/tests/test_mall_tile_field.py` — Updated for video runtime API
- `public/member/tests/test_mobile_blockers.py` — Updated for video runtime API

**Files Created**:
- `public/member/tests/test_video_mall_field_runtime.py` — 38 video runtime tests

**Video Runtime Features**:

Motion modes:
```javascript
window.mallTileField.setMotionMode('snap'); // Default - discrete paging
window.mallTileField.setMotionMode('glide'); // Fluid scroll override
```

Density presets (AI-controlled):
```javascript
window.mallTileField.setDensity('2x3'); // Default
window.mallTileField.setDensity('3x4');
window.mallTileField.setDensity('3x5');
window.mallTileField.setDensity('5x8');
```

Gesture behaviors:
- Tap tile = play/pause in Mall context
- Double-tap tile = enter FoundUp view
- Pinch-out = expand into FoundUp's video field
- Pinch-in = collapse back to Mall
- Escape = collapse expanded view

**Pinch Detection** (gesture-engine.js):
```javascript
gestureZone(el, {
  onPinchOut: function() { /* expand */ },
  onPinchIn: function() { /* collapse */ }
});
// Touch: two-finger distance change > 30px
// Desktop: ctrl+wheel
```

**Tests**: 746 passed (38 new video runtime tests)

---

## [2026-04-02] Localhost Mall Dev Harness Phase 3 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Developer Tooling
**Slice**: `pfmall_localhost_dev_harness_phase3`

**Files Modified**:
- `public/member/index.html` — localhost dev harness (bypasses Clerk/Firestore)
- `public/member/js/gesture-engine.js` — added `onTap` callback for desktop parity
- `public/f/index.html` — preserve devMall param on redirect

**Files Created**:
- `public/member/tests/test_localhost_dev_harness.py` — 28 harness tests

**Localhost Dev Harness**:

Activation requires BOTH:
```javascript
const isLocalhost = host === 'localhost' || host === '127.0.0.1';
const hasDevFlag = params.get('devMall') === '1';
return isLocalhost && hasDevFlag;
```

Mock data seeded:
```javascript
const mockUserData = {
  id: 'dev_member_001',
  username: 'devmember',
  email: 'dev@localhost',
  inviteValidated: true,
  inviteCodes: ['DEV-0001-0001', ...],
  upsBalance: 1000
};
```

Usage:
```
# Serve with firebase emulator or any local server
firebase serve --only hosting

# Test Mall
http://localhost:5000/member/?devMall=1

# Test Entry
http://localhost:5000/member/foundup.html?id=antifafm_001&devMall=1

# Test Route Bridge
http://localhost:5000/f/antifafm_001?devMall=1
```

**Gesture Engine Desktop Parity**:

Added `onTap` callback:
```javascript
gestureZone(el, {
  onTap: function() { /* single tap/click */ },
  onDoubleTap: function() { /* double tap/click */ },
  onSwipe: function(dir) { /* swipe direction */ }
});
```

Desktop parity:
- click = tap (fires after TAP_CONFIRM_DELAY if not double)
- double-click = double-tap (cancels pending tap)
- click-drag = swipe (unchanged)

**Protected Behaviors (unchanged)**:
- Production Clerk/Firestore auth flow
- Production invite gate
- Production route handling

**Test Results**: 627 passed (full member suite)

---

## [2026-04-02] Route Bridge Hosting Activation Phase 2 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Operational Deployment
**Slice**: `route_bridge_hosting_activation_phase2`

**Action**: Firebase Hosting deployment to activate route bridge rewrites

**Hosting Configuration** (firebase.json - gitignored):
```json
"rewrites": [
  { "source": "/f/**", "destination": "/f/index.html" },
  { "source": "**", "destination": "/index.html" }
]
```

**Deployment Target**: `foundupscom` site (https://foundupscom.web.app)

**Verified Route Contract**:
| Route | Behavior |
|-------|----------|
| `/f/{id}` | Serves bridge, JS redirects to `/member/foundup.html?id={id}` |
| `/f/` (no id) | Bridge shows error: "No FoundUp specified" |
| `/f/{invalid}` | Bridge shows error: "Invalid FoundUp ID" |
| `/**` (other) | Catch-all to gateway `/index.html` |

**Runtime Verification**:
- `curl -I /f/antifafm` → HTTP 200, text/html (bridge served)
- WebFetch confirms redirect logic executes
- Destination `/member/foundup.html?id=` loads correctly

**Note**: firebase.json is gitignored; this deployment is operational, not code-tracked.

---

## [2026-04-02] Mobile Thumb-Zone Refinement Phase 2 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: UX Improvement
**Slice**: `pfmall_mobile_thumbzone_refinement_phase2`

**Files Modified**:
- `public/member/css/mall-tile-field.css` — projection chip touch targets, inspector bottom sheet
- `public/member/css/member.css` — mall header safe-top padding
- `public/member/tests/test_mobile_blockers.py` — added 5 thumb-zone tests
- `public/member/tests/test_mall_tile_field.py` — added chip touch target test

**Phone Ergonomics Refinements**:

1. **Projection Chips** (44px WCAG touch targets)
```css
.mall-projection-chip {
  min-height: 44px;
  padding: 0.6rem 1rem;
  font-size: 0.8rem;
}
```

2. **Inspector as Bottom Sheet on Phone** (<=480px)
```css
@media (max-width: 480px) {
  .tile-inspector {
    top: auto;
    bottom: 0;
    transform: translateY(100%);
    border-radius: 1.5rem 1.5rem 0 0;
  }
}
```

3. **Inspector Enter Button** (48-52px thumb target)
```css
.tile-inspector-enter {
  min-height: 48px;  /* desktop */
}
@media (max-width: 480px) {
  .tile-inspector-enter {
    min-height: 52px; /* phone */
  }
}
```

4. **Mall Header Safe-Top** (notched phones)
```css
.mall-header {
  padding: calc(0.5rem + var(--safe-top)) 0 0.5rem;
}
```

5. **Bottom Sheet Handle Indicator**
```css
.tile-inspector::before {
  content: "";
  width: 2rem;
  height: 0.25rem;
  background: rgba(255, 255, 255, 0.25);
}
```

**Protected Behaviors (unchanged)**:
- Tap = inspect (immediate)
- Double-tap = enter FoundUp directly
- Three-anchor model
- Red Dog positioning

**Test Results**: 77 passed (mobile + tile field tests)

---

## [2026-04-02] Mobile Blockers Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Bug Fix / UX Improvement
**Slice**: `pfmall_mobile_blockers_phase1`

**Files Modified**:
- `public/member/css/member.css` — safe area variables, dynamic viewport height
- `public/member/js/mall-tile-field.js` — immediate tap response (no 300ms delay)
- `public/member/index.html` — viewport-fit=cover meta
- `public/member/foundup.html` — viewport-fit=cover, safe area, dynamic height
- `public/member/tests/test_mall_tile_field.py` — updated for renamed variable

**Files Created**:
- `public/member/tests/test_mobile_blockers.py` — 19 mobile blocker tests

**P0 Fixes Applied**:

1. **Safe Area Insets** (iPhone home indicator)
```css
:root {
  --safe-bottom: env(safe-area-inset-bottom, 0px);
}
.red-dog-anchor {
  bottom: calc(1.25rem + var(--safe-bottom));
}
```

2. **Dynamic Viewport Height** (iOS Safari 100vh bug)
```css
.member-area, .mall-shell {
  min-height: 100vh;
  min-height: 100dvh;
}
@supports not (min-height: 100dvh) {
  min-height: -webkit-fill-available;
}
```

3. **Tap Latency Fix** (300ms delay removed)
```javascript
// OLD: setTimeout wait before openInspector
// NEW: openInspector(index) called immediately
// Double-tap still works to bypass inspector and enter directly
```

**Behavioral Change**:
- Tap → opens inspector **immediately** (was: 300ms delay)
- Double-tap → enters FoundUp directly (unchanged semantics)

**Protected Behaviors (unchanged)**:
- Tile inspector overlay
- Tile enter flow (via inspector button or double-tap)
- Three-anchor structure
- /member/foundup.html?id= fallback path

**Test Results**: 485 passed, 2 warnings

---

## [2026-04-02] Route Contract Bridge Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Feature Addition
**Slice**: `pfmall_route_contract_bridge_phase1`

**Files Created**:
- `public/f/index.html` — route bridge for `/f/{foundup_id}`
- `public/member/tests/test_route_contract_bridge.py` — 15 route bridge tests

**Files Modified**:
- `firebase.json` — added `/f/**` rewrite rule before catch-all

**Bridge Behavior**:
```
/f/{foundup_id}  →  parse id  →  /member/foundup.html?id={foundup_id}
/f/{id}/{subpath} →  redirect with subpath param preserved
/f/ (no id)       →  error: "No FoundUp specified" + Mall link
/f/{invalid}      →  error: "Invalid FoundUp ID" + Mall link
```

**Firebase Hosting**:
```json
"rewrites": [
  { "source": "/f/**", "destination": "/f/index.html" },
  { "source": "**", "destination": "/index.html" }
]
```

**Route Contract Truth**:
- `/f/{id}` is the canonical route family per contract
- Current bridge redirects to transitional entry (shell-owned)
- No fake tenant runtime — explicit redirect to `/member/foundup.html`
- Subpath preserved for future routing expansion

**Test Results**: 403 passed, 2 warnings

---

## [2026-04-02] FoundUp Entry Shell Alignment Phase 3 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Refinement
**Slice**: `pfmall_foundup_entry_shell_alignment_phase3`

**Files Modified**:
- `public/member/foundup.html` — aligned branding and route-contract language

**Files Created**:
- `public/member/tests/test_foundup_entry_shell.py` — 19 focused entry shell tests

**Stale Branding Removed**:
- `p.fMALL` → `FoundUps Mall` (title, meta, dynamic title)
- "carousel" → removed from navigation copy

**Route Contract Wording**:
- "Route" → "Target Route" (clarifies not yet live)
- `routing_prefix` displayed as target, not active link

**Transitional Path Preserved**:
- `/member/foundup.html?id={foundup_id}` — unchanged, still the shell-owned entry

**Protected Behaviors (unchanged)**:
- Back to Mall navigation
- Red Dog concierge sheet
- Deep-linkable entry pages
- Readiness guide content

**Test Results**: 388 passed, 2 warnings

---

## [2026-04-01] FoundUp Handoff Plane Phase 2 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Refinement
**Slice**: `pfmall_foundup_handoff_plane_phase2`

**Files Modified**:
- `public/member/js/mall-planes.js` — refined handoff plane, removed stale semantics
- `public/member/tests/test_navigation_planes.py` — updated TestDoubleTapSave → TestFoundUpHandoff

**Stale Behaviors Removed**:
- Save/favorite localStorage logic (`toggleSave`, `isSaved`, `pfmall_saved_` prefix)
- `fvSaveIndicator` element in view plane
- "Double-tap to save" hint text
- `onDoubleTap: toggleSave` gesture binding

**Handoff Language Updated**:
- "Full details" → "Open FoundUp"
- `fv-detail-link` class → `fv-open-link` class
- Routing prefix surfaced in CTA: "Open FoundUp → /f/antifafm"
- Hint simplified to: "Swipe up to close · Swipe sideways for next"

**Fallback Path (truthful today)**:
- `/member/foundup.html?id={foundup_id}` — transitional shell-owned entry
- Future: `/f/{foundup_id}` when in-scope routes are live

**Protected Behaviors (unchanged)**:
- Tile tap → inspect
- Tile double-tap → enter view plane
- Swipe-up → close view plane
- Swipe left/right → navigate between FoundUps
- Escape → close view plane
- Account plane / Red Dog access

**Test Results**: 321 passed, 2 warnings

---

## [2026-04-01] Mall Projection Shell Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Feature Addition
**Slice**: `pfmall_mall_projection_shell_phase1`

**Files Modified**:
- `public/member/index.html` — added projection controls nav in middle anchor
- `public/member/css/mall-tile-field.css` — projection chip styles (already present from phase 1)
- `public/member/js/mall-tile-field.js` — projection sorting logic and API
- `public/member/tests/test_mall_tile_field.py` — added 19 projection tests

**Projection Controls**:
```html
<nav id="mallProjection" class="mall-projection" aria-label="Sort FoundUps">
  <button data-projection="default">All</button>
  <button data-projection="alpha">A-Z</button>
  <button data-projection="readiness">Readiness</button>
  <button data-projection="category">Category</button>
</nav>
```

**Sort Modes (using catalog fields only)**:
- `default` — original catalog order preserved
- `alpha` — sort by `name` A-Z
- `readiness` — sort by `launch_readiness` (ready > conditional > discoverable_only)
- `category` — sort by `category`, then alpha

**Public API Extended**:
```javascript
window.mallTileField.setProjection(name)   // Set projection mode
window.mallTileField.getProjection()       // Get current projection
window.mallTileField.resetProjection()     // Reset to default
```

**Chrome Minimal**: Chips are compact pills (0.72rem), low-contrast until active

**Ownership Boundaries**:
- B owns: projection UI, sorting logic, chip wiring
- C owns: account-plane content, Red Dog panel content/logic (untouched)

**Test Results**: 52 passed, 2 warnings

---

## [2026-04-01] Mall Anchor Shell Phase 2 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Shell Refinement
**Slice**: `pfmall_mall_anchor_shell_phase2`

**Files Modified**:
- `public/member/index.html` — aligned shell to 3-anchor model
- `public/member/css/member.css` — anchor layout, minimal header, self-anchor styles
- `public/member/css/mall-tile-field.css` — tile field takes full middle space
- `public/member/tests/test_mall_tile_field.py` — added 7 anchor model tests

**Anchor Model Alignment**:
```
+---------------------------+
|       TOP ANCHOR          |  data-anchor="top"
|  (minimal brand + avatar) |  Self / Account access
+---------------------------+
|                           |
|      MIDDLE FIELD         |  data-anchor="middle"
|   (#mallTileField)        |  Discovery / Navigation
|                           |
+---------------------------+
|      BOTTOM ANCHOR        |  data-anchor="bottom"
|   (#redDogAnchor)         |  Red Dog / Digital Twin
+---------------------------+
```

**Chrome Reduction**:
- REMOVED: `.mall-copy` instruction section ("Tap to inspect...")
- REMOVED: `.mall-brand-kicker` ("Invite access granted")
- REMOVED: `.mall-status-chip` ("invite admitted")
- MINIMIZED: Brand to small logo only (self-anchor dominates)

**Ownership Boundaries**:
- B owns: shell structure, anchor positioning, chrome
- C owns: account-plane content, Red Dog panel content/logic

**Test Results**: 259 passed, 2 warnings

---

## [2026-04-01] Tile Field Phase 1 (Worker B)

**Who**: 0102 (Claude Opus 4.5) — Worker B
**Type**: Feature Replacement
**Slice**: `pfmall_tile_field_phase1`

**Files Created**:
- `public/member/css/mall-tile-field.css` — tile grid layout, inspector overlay styles
- `public/member/js/mall-tile-field.js` — tile rendering, tap/double-tap detection, inspector
- `public/member/tests/test_mall_tile_field.py` — 26 tests for tile field structure and behavior

**Files Modified**:
- `public/member/index.html` — replaced carousel with tile field, reduced chrome, added SoftProto mount point
- `public/member/tests/test_account_concierge.py` — updated for tile field model
- `public/member/tests/test_navigation_planes.py` — updated for tile field model

**Structure Change**:
- REMOVED: `.mall-carousel-shell`, `.mall-track`, `.mall-dots`, `.mall-focus`
- ADDED: `#mallTileField[data-softproto-mount="tile-field"]`
- Chrome reduction: verbose marketing copy replaced with "Tap to inspect. Double-tap to enter."

**Gesture Map (Tile Field)**:
- Tap tile → opens inspector overlay (preview)
- Double-tap tile → enter FoundUp view directly
- Tap inspector scrim → close inspector
- Tap "Enter FoundUp" button → enter FoundUp view
- Escape → closes inspector first, then other planes

**SoftProto Integration**:
- Mount point: `#mallTileField[data-softproto-mount="tile-field"]`
- Each tile has `data-foundup-id` for addressable targeting
- Inspector z-index: 180-181 (below gesture hints 300)

**Guardrails Respected (D)**:
- Escape key handling preserved (inspector → planes → close)
- Red Dog button unchanged
- Account plane unchanged
- Invite gate / username claim blocking unchanged

**Test Results**: 145/145 passing

---

## [2026-04-01] Navigation Planes Phase 2 (Worker B)

**Who**: 0102 (Claude Opus 4.6) — Worker B
**Type**: Feature Addition
**Slice**: `pfmall_member_navigation_planes_phase2`

**Files Created**:
- `public/member/js/gesture-engine.js` — unified touch + mouse gesture detection (gestureZone, dragScroll)
- `public/member/js/mall-planes.js` — FoundUp view plane state machine + drag-scroll wiring
- `public/member/js/gesture-hints.js` — one-time dismissible gesture discovery hints
- `public/member/css/mall-planes.css` — view plane transitions, hint overlay styles
- `public/member/tests/test_navigation_planes.py` — 42 tests across 8 categories

**Files Modified**:
- `public/member/index.html` — added view plane HTML, CSS link, script tags, wired card click to in-page view, added closeSurfaces integration, added carousel sync callback, added gesture hints HTML

**Plane Model**:
1. Mall (default) — horizontal scroll-snap card carousel
2. Account plane (swipe-down from top) — unchanged, managed by account-concierge.js
3. FoundUp view (slides up from bottom) — new lightweight in-page overlay

**Gesture Map**:
- Tap card → opens FoundUp view (was: navigate to foundup.html)
- Swipe up in view → closes, returns to Mall
- Swipe left/right in view → navigate to next/previous FoundUp
- Double-tap / double-click in view → toggle save (localStorage)
- Mouse drag on Mall track → scroll carousel (desktop parity)
- Escape → closes view; ArrowLeft/ArrowRight → navigate in view

**Behavior Change**:
1. Card taps now open an in-page FoundUp quick view instead of navigating away.
2. Full entry page (foundup.html) remains accessible via "Full details" link inside the view.
3. Desktop users can drag the carousel track (mouse drag maps to touch swipe).
4. First-time visitors see a gesture discovery hint overlay (dismissible, persisted in localStorage).
5. Double-tap/click saves a FoundUp locally (heart indicator, localStorage).
6. FoundUp view supports swipe-left/right to browse without returning to Mall.
7. All existing surfaces (account plane, Red Dog panel, overlay scrim) remain untouched.

**Why**: Mall navigation lacked gesture-driven PWA feel. Card taps broke flow by navigating away. This slice adds physical, predictable plane transitions with desktop-touch parity.

---

## [2026-04-01] Red Dog Concierge Phase 1

**Who**: 0102 (Claude Opus 4.6)
**Type**: Feature Addition
**Slice**: `pfmall_member_red_dog_concierge_phase1`

**What**: Red Dog becomes a real shell-owned concierge surface on both Mall and FoundUp entry pages.

**Files Modified**:
- `public/member/foundup.html` — added concierge sheet with scrim, toggle, context-aware guidance, readiness key, navigation tips, Escape/scrim dismiss
- `public/member/index.html` — added readiness guide and navigation guidance sections to existing Red Dog panel
- `public/member/css/member.css` — added readiness dot/key styles for Mall panel

**Files Created**:
- `modules/foundups/pfmall/tests/test_member_red_dog_concierge.py` — 26 tests

**Behavior Change**:
1. FoundUp entry page: Red Dog opens a concierge sheet (not navigation).
2. Concierge sheet is context-aware — shows current FoundUp name, readiness, and entry copy.
3. Both pages now explain all three readiness levels (Ready, Conditional, Discoverable Only) with colored dots.
4. Both pages now include navigation guidance.
5. Sheet dismisses via scrim click or Escape key.
6. No backend dependency — all content is static or from mall-catalog.json.

**Why**: Red Dog was a return-to-Mall affordance on entry pages and lacked guidance on the Mall page. Phase 1 concierge gives it real utility without fake AI theater.

### [2026-04-01] Red Dog Concierge JS Module (Worker C)

**Who**: 0102 (Claude Opus 4.6) — Worker C
**Slice**: `pfmall_member_red_dog_concierge_phase1` (continued)

**Files Created**:
- `public/member/js/red-dog-concierge.js` — standalone concierge module (IIFE, no deps)
- `public/member/tests/test_red_dog_concierge.py` — 30 focused tests

**Files Modified**:
- `public/member/index.html` — added `<script src="js/red-dog-concierge.js">` tag
- `public/member/foundup.html` — added `<script src="js/red-dog-concierge.js">` tag

**What the module does**:
1. Detects page context (Mall vs FoundUp entry) via `#mallTrack` / `#entryContent`
2. Finds concierge host (`#redDogPanel` or `#conciergeSheet`)
3. Injects collapsible "Mall guide" help topics using `<details>` elements
4. Mall page topics: what the Mall is, how to browse, entering FoundUps, account info
5. Entry page topics: what this page shows, readiness states explained, navigation back
6. Injects minimal CSS for topic styling
7. No network calls, no fake AI, no backend dependency

**Hook mismatch noted**: Handoff specified `#redDogButton`, `#conciergeHost`, `#accountPlane`, `#accountPlaneHandle` — none exist. Built against actual hooks: `#redDogBtn`, `#redDogPanel`, `#entryRedDog`, `#conciergeSheet`.

---

## [2026-03-31] FoundUp Entry Page (Phase 1)

**Who**: 0102 (Claude Opus 4.6)
**Type**: Feature Addition
**Slice**: `pfmall_member_foundup_entry_phase1`

**What**: Card taps now navigate to a dedicated entry page instead of an in-page overlay.

**Files Created**:
- `public/member/foundup.html` — dedicated FoundUp entry view

**Files Modified**:
- `public/member/index.html` — card click navigates to `foundup.html?id={id}` instead of `openFoundupOverlay()`
- `public/member/README.md` — added `foundup.html` to runtime shape
- `public/member/INTERFACE.md` — updated hosted assets and UI contract
- `public/member/ModLog.md` — this entry

**Behavior Change**:
1. Tapping a FoundUp card navigates to `/member/foundup.html?id={foundup_id}`.
2. Entry page is deep-linkable (share URL, bookmark, back button works).
3. Shows readiness posture, detail rows, what-happens-next copy, and description.
4. Not-found state for unknown IDs. Back-to-Mall navigation.
5. Red Dog button present (currently returns to Mall).

**Why**: In-page overlays are not deep-linkable and break browser history. Dedicated page enables sharing, bookmarks, and proper back-button behavior.

---

## [2026-03-31] Invite-Gated Mall Cutover

**Who**: 0102 (Codex)
**Type**: Experience Cutover

**What**: Replaced the admitted `/member/` shell with a Firebase-hosted p.fMALL experience while preserving the existing invite/auth gateway.

**Files Modified**:
- `public/member/index.html`
- `public/member/css/member.css`
- `public/member/README.md`
- `public/member/INTERFACE.md`
- `public/member/ModLog.md`

**Files Created**:
- `public/member/mall-catalog.json`

**Behavior Change**:
1. Invite validation and username claim remain unchanged.
2. Authenticated admitted users now land in a swipe-first Mall shell instead of the legacy member shell.
3. Invite codes moved into the Red Dog concierge sheet.
4. No gateway rewrite or landing-page redirect surgery was required.

**Why**:
- `foundups.com` gateway behavior was already working and had to stay stable.
- The operational bug was the admitted `/member/` destination, not the invite gate itself.

---

## [2026-02-18] Layer 1: Shell Implementation

**Who**: 0102 (Claude Opus 4.5)
**Type**: New Module Creation
**WSP**: WSP 49 (Structure), WSP 72 (Independence)

**What**: Created member area shell with authentication and navigation.

**Files Created**:
- `public/member/index.html` - Main member area with auth state, navigation, placeholders
- `public/member/css/member.css` - Shared styles (dark theme, glassmorphism)
- `public/member/README.md` - Module documentation
- `public/member/INTERFACE.md` - Public API definition
- `public/member/ROADMAP.md` - Layer progression plan
- `public/member/ModLog.md` - This file

**Files Modified**:
- `public/index.html` - Added redirect to `/member/` after successful signup

**Architecture Decisions**:
1. **Occam's Layered** - Build one layer at a time, test, then next
2. **No God Modules** - Each section (wallet, foundups, agents) is independent
3. **Same Design Language** - Matches landing page (CSS variables, glassmorphism)
4. **Firebase Auth** - Uses same Firebase project as landing page
5. **Hash-based Routing** - Simple, no additional dependencies

**Layer 1 Features**:
- Firebase auth state listener
- Redirect to landing if not authenticated
- Sidebar navigation with section routing
- Mobile responsive (collapsible sidebar)
- User info display (name, avatar)
- Invite codes display with copy functionality
- Placeholder sections for all future modules
- Sign out functionality

**Next Layer**: Dashboard (Layer 2) - Real data integration

**WSP References**:
- WSP 49: Module structure compliance
- WSP 72: Module independence (no cross-dependencies)
- WSP 22: Change logging (this file)
- WSP 50: Searched HoloIndex before creating

---

*Created: 2026-02-18*
