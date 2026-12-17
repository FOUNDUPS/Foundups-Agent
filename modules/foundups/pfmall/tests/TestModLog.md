# p.fMALL Test ModLog

## 2026-12-17 — Audit remediation tests: fail-closed grant_checker, per-row FoundUp-wide tile filtering, WebM Range playback, and `/member/feedback` WAVE contract

- Updated `tests/test_tile_feedback_service.py` (15/15 PASS): replaced default permissive grant test with `test_default_grant_checker_fails_closed_for_all_actions`, added `test_foundup_wide_list_filters_restricted_child_tiles`, added `test_real_webm_upload_range_playback_and_invalid_media_rejected` (WebM EBML upload, `206 Partial Content` Range check, SVG/invalid-magic rejection, `404 media_not_uploaded` without stored clip), and verified canonical `wave://classaction/tile:classaction:docs/member/feedback` `threads["feedback"]["blip_ids"]` persistence. WSP 22/50/97.

## 2026-12-17 — Universal Tile Video Feedback & Freemium/Member isolation tests

- Added `tests/test_tile_feedback_service.py` covering fail-closed 503 unconfigured gate, SQLite WAL persistence across fresh service/client reopen for two FoundUps + nested child document anchor + video timestamp targets, idempotent duplicate retry, 61-second rejection, missing consent rejection, changed source revision `409`, privacy isolation, moderation removal, parameterized denial (`403 membership_required`) across `guest`, `free`, `invite_only`, `expired`, `revoked`, `pending`, and `unknown` accounts with zero leaked counts/titles, `team` audience isolation, `youtube_unlisted` blocked playback on protected replies, mid-session revocation cutoff, and `/api/wave/attachments` remaining `503`. WSP 22/50/97.

## 2026-12-16 — WAVE attachment scanner admission regression

- Test-first reproduction: an authenticated structurally valid upload returned
  201 with no scanner configured; the new expected result is 503.
- Added unavailable-scanner, invalid-injection, scanner ERROR/UNKNOWN/exception
  cases. Existing attachment success/revocation coverage now explicitly injects
  a synthetic test scanner. Request JSON cannot enable scanning.
- These are local synthetic host tests, not certification of a malware engine,
  live Clerk/IAP or Cloud SQL. See the owning work receipt for executed results.
- Executed: host suite 14 passed; existing member WAVE Node contract suite eight
  checks passed. A locally built image using the repository Dockerfile passed
  nine synthetic HTTP checks as non-root with a read-only filesystem and no
  external network, including default attachment rejection before decoding.

## 2026-12-15 — Cloud Run WAVE Host Contract Suite (`FME-WAVE-HOSTED-PILOT-20261215`)

- Added `tests/test_wave_host.py` verifying fail-closed `WAVE_HOST_POLICY_FILE` loading, `GET /healthz`, CORS preflight & TLS guards, Clerk RS256 auth + forged header/query/body rejection, multi-FoundUp/multi-depth room & draft isolation, attachment quarantine/pixel-bomb/signed-download/revocation, sliding-window `429`, SSE `StreamConnectionTracker` `503` + `redact_audit_event`, and `PostgresWaveStore` + `WaveBackupManager` failover/restore round-trip through the ASGI host.
- Extended `public/member/tests/mall_wave_v1_contract_vm.mjs` (preserving all existing assertions and keeping `public/member/js/mall-wave-rooms.js` untouched).

## 2026-12-01 — Retire progressive_execution_agent expected catalog/manifest counts

- Updated `TestLegacyMallEligibilityBoundary` in `test_member_catalog_export.py` to assert `17` internal discovered manifests, `get_foundup("progressive_execution_agent") is None`, and `12` eligible legacy `mall-catalog.json` entries.

## 2026-12-01 — Legacy mall-catalog eligibility boundary regressions

- Extended `modules/foundups/pfmall/tests/test_member_catalog_export.py` with `TestLegacyMallEligibilityBoundary` verifying internal `list_foundups()` discovery retains all `18` local manifests while `build_mall_catalog()` / committed `public/member/mall-catalog.json` match deterministically with only the `13` eligible IDs (`detect_ai`, `getk`, `layer_command`, `memory_horizon`, `shield` excluded) and fail-closed custom registry checks.

## 2026-11-26 — Fractal Tile Graph backend & API test port onto post-HPC main

- Ported `test_fractal_tile_graph.py`, `test_tile_graph_patch_api.py`, `test_member_catalog_export.py` additions, and `test_http_api.py` routes onto post-`#2459` `main` while aligning `schumerout` child count dynamically with `modules/foundups/hpc/mall_projection.json` and post-census tracked paths cleanly.

## 2026-11-25 — Current admission contract assertion

Broader player/media contracts found one inherited BuildV20 static test still
expecting the retired apex portal constant; it is also absent at prior B26
source187c79a5. Reconcile that assertion to the current registered Play origin,
same-host portal selection and admission-request helper. Keep the existing
entry helper checks and independently executed routing/boot boundary VMs.
The broader selection had307 passes/one stale expectation; successor replay
is required. This changes no admission behavior, scanner or CI enforcement.

## 2026-11-25 — Growing HPC collection with retained review holds

Hosted broad test at `82466032895dedaa0b7f017b2be9204ff14a1489` found a fixed eight-video assertion in the isolated playback-probe fixture (1 failed, 1,856 passed; dependent evidence upload then lacked its skipped output). The same fixture also protects four diagnostic-only exclusions; one authentic hashtag match had crossed its prior editorial disposition. Preserve all nine unique recorded content/diagnostic holds in the curation input, and replace only the obsolete fixed size with exact original-eight prefix/order, unique IDs and the requested regular-video identity. Retain all four diagnostic exclusion assertions. No production player, probe allowlist or authorization gate is weakened.

Corrected overlay: isolated probe VM six passed; complete matching Mall/member/simulator/stream-resolver Python contract selection 1,857 passed (one inherited OAuth-manager deprecation warning). Focused ingestion/discovery/projection 115 passed and publisher 18 passed are overlapping/separate scopes, not an aggregate coverage total.

## 2026-11-22 - existing probe fixture admitted into phone composition

The current-main six-case `hpc_iphone_playback_probe_vm.mjs` stays with its
existing canonical JS/reference owners. Public `/member/playback-probe/` source
copies are removed from the candidate; an exact stale metadata JSON is retained
only as a regression fixture. The member wrapper preserves the phone owner's
29 cases and executes these six existing probe cases, with explicit CI source
hashes. The metadata factory's ten groups keep all original validation checks.
This is reuse of existing diagnostics, not a new provider or graph pipeline.
Fresh exact-head qualification, preview assembly/route parity and actual
iPhone Safari/PWA playback remain separate gates; no publication here.

## 2026-11-22 — HPC source-selected Vote skin

- Reconciled the catalog rebuild assertion to `/contact#hpc`; it retains the exact destination and full projection/idempotency checks.
- Initial PR #2444 CI found this cross-owner stale expectation (1 failed, 1856 passed). The earlier bounded search covered HPC and public member tests but missed pfMALL's generator contract. Include the projection producer's tests when changing shared catalog fields.
- After correction, the complete `test_mall_video_catalog.py` suite passed locally: 33/33. The dependent missing-artifact CI error followed skipped later steps; no upload or acceptance gate was weakened.

## 2026-11-20 — Red Dog guest conversation client contract

- Added `reddog_public_guest_client.mjs` for the actual browser module. It proves
  explicit same-origin canonical endpoint admission, zero API requests on
  construction/modal open, exact consent and generic/HPC turn payloads,
  in-memory bearer use, no lost-turn replay or legacy fallback, native dialog
  focus return, and transcript/consent clearing on context rebind.
- Focused result: `node modules/foundups/pfmall/tests/reddog_public_guest_client.mjs`
  passed. After the optional public FoundUp binding and exact HPC-origin policy
  landed in the shared candidate, the canonical Python public-surface suite
  passed 234 tests with two inherited pytest configuration warnings. The actual
  member concierge VM passed 25 tests and its static boundary suite passed 9
  tests with the same two inherited warnings. The offline Chromium oracle used
  the actual HPC member shell at 390x844 and passed consent-before-network,
  route-bound “What is this?”, reply display, transcript clearing, and
  encounter/turn/withdraw order. These are local source/fixture checks, not live
  provider, host, deployment, or physical-device proof.

## 2026-11-16 — Isolated HPC iPhone playback probe VM and delivery gates

- Added `tests/fixtures/hpc_iphone_playback_probe_vm.mjs` (`6 passed`) wired into `public/member/tests/test_mall_product_state.py` verifying `public/member/playback-probe/` non-presence in git, strict `?v=` / `?host=` allowlists, 4 diagnostic-only Shorts isolation, controls outside `#hpc-probe-embed`, bidirectional `Mall <-> official embed` selection retention, `SW controller` vs cache provenance, and `101/150` vs `LOGIN_REQUIRED` error classification.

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

## 2026-11-16 - Discovery cards and explicit canonical/source separation

Implemented the three explicitly requested already-public registry projects:
Vote/Ballots (`voteballots`), Trade (`trade`) and MAGADOOM (`magadoom_001`).
Their declared unfinished/internal-PoC status remains visible; entry uses the
existing canonical Member Portal/sign-in/invite-code doorway. No new gate,
registry visibility promotion, launched-product claim or private namespace.

The supplied catalog now has 20 CARD RECORDS: 13 map to existing canonical
IDs, six are creator/source channels, and FoundUps House is one project
candidate with null canonical identity. This is not a finalized count of
FoundUps. Personal LinkedIn channels remain sources; aliases `antifafm` and
`science_swarm` retain stable lane/video IDs while entry maps to
`antifafm_001` and `science_swarm_hub`. The source and candidate views do not
offer a fabricated FoundUp entry. The 144 target remains capacity only.

Existing portrait cards now have accessible About/Back faces, escaped pitch
metadata, stage and truthful participation links, with keyboard/touch/Escape
focus restoration. Catalog metadata required by existing filters is preserved.
The refresh projection retains HPC's validated canonical ID and the derived
scoped catalog was regenerated; strict rebuild equality was not waived.

FoundUps House is explicitly a discoverable PROJECT CANDIDATE, not a registered
House entity or listing. Public planning provenance is the pinned existing
[opportunity model](../../docs/PFMALL_OPPORTUNITY_INSTANCE_MODEL.md). No first-house
record ID, address, location, availability or public disclosure permission was
verified. Do not alias it to Move2Japan or a Fukui source listing. The intended
find-houses/Join-to-add-House flow is described, with Join/submission integration
unavailable. Existing generic admission does not create a house. Recover 012's
first-House owner record and approved public projection before offering it.

Validation: independent controlled Chromium/WebKit discovery-card and shared
header/entity groups pass; 127 catalog/tile pytest cases and 24 Node state/cache
checks pass. The new offline page exporter has 28 passed / one native junction
test skipped; deterministic redirect-resolution rejection passes. It extends
the existing refresh owner without API/auth calls. Network paging assets and
scoped TV/pinch integration are the NEXT slice, not qualified by these results.
See [before/after matrix](../../docs/PFMALL_V22_REGRESSION_MATRIX.md).

No production deployment or merge; physical Safari/PWA remains unexecuted as
a structured feature matrix. Exact-source push/preview/CI receipts are separate.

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

See [before/after regression matrix](../../docs/PFMALL_V22_REGRESSION_MATRIX.md)
for preserved routes, actions, gestures and explicit acceptance changes.
Native integration, remote push/PR/checks and fresh preview parity are separate
receipts. Physical Safari/PWA on Wi-Fi/cellular remains unexecuted as a structured
matrix. Principal-reported VPN-off playback is retained without invented numeric
telemetry. WSP 22, 50, 71, 91, 97 and 110 apply.

## 2026-11-16 - Bounded header and public entity-grid candidates

Base: native Build v21 `1b5b77323325b855faf25d4a04ba3e671462084e`.
Executed against isolated continuation source; native branch untouched.

- `python -m pytest -q -p no:cacheprovider` on `test_mall_tile_field.py`,
  `test_tile_keyboard_a11y.py`, `test_mall_product_state.py`,
  `test_public_discovery_concierge.py`, `test_refresh_catalog_safety.py`
  and `pfmall/tests/test_mall_video_player.py`: **209 passed**.
- Direct `node public/member/tests/mall_product_state_vm.mjs`: **24 passed**.
  This overlaps the pytest wrapper; do not sum it as 24 additional unique cases.
- Independent controlled Chromium/WebKit: **93 header checks, 51 entity
  checks, zero failures**. Header evidence includes 320/390/844/1366 layouts,
  actual whole-art aspect ratio, build above, Voice navigation, player/header
  clearance and rotation. Entity evidence includes native observer loading,
  manual six-item fallback, actual 16 IDs/names, portrait geometry, search/reset,
  modeled entry gate, same iframe while appending, deferred local image requests,
  saved scroll above 1000px and far-index return under both motion preferences.
- Existing `mall_scoped_video_browser.py --header-entities` is the permanent
  focused runner; it retains the exact restoration oracle and excludes the
  legacy full tuck/audio acceptance. The default legacy invocation does not
  run the new entity function.
- Independent source review: `/root/reuse_hpc_assets`; production bindings and
  controlled QA receipts are retained with the coordinator's candidate receipt.

All 144-record inputs are synthetic local test fixtures; production metadata
remains 16 records. Request counts and render timings are fixture measurements,
not live performance or adaptive-capacity guarantees. This is incremental
append, not virtualization or server metadata pagination. Network/provider,
account and destination routes are controlled; service workers are blocked in
browser contexts. The separate Node worker checks do not prove an installed
iPhone PWA. Physical Safari/PWA Wi-Fi/cellular receipts remain incomplete.

Historical v20/v21 tests below are not approval of fully hidden YouTube audio.
The current player's full-offscreen tuck and tucked visibility bypass remain
unfixed release blockers. Native owner acceptance/integration, build/cache
generation, independent exact-head release checks and deployment are separate.
No new production release or hosted preview is claimed here. WSP 22/50/97 apply.

<!-- Native 155a89c historical record; reconciled acceptance and fresh checks supersede conflicting counts, ticker and hidden-playback claims. -->
## 2026-11-16 — Build v22 catalog truth gate, OSP narrative, and phone patch-load verification

- Verified reconciled 16-entry `mall-video-catalog.json` (`voteballots`, `trade`, `magadoom_001`, `kids_episodes` + WSP 109 `outcome`/`solution`/`pain` + `"trading"` in `VALID_CATEGORIES` + idempotent `project_public_video_lanes`) across `test_mall_video_catalog.py`, `test_catalog_foundup_truth_gate.py`, and `test_projector.py`, plus full `pytest` (`2,290 passed, 0 failed`), all 6 Node VM suites, and Chromium + WebKit `mall_scoped_video_browser.py` (`Build v22`).

## 2026-11-16 — Build v21 open Mall (`play.foundups.com`) & `foundups.com` Member Portal handoff tests

- Extended `test_mall_video_player.py` (`+2` tests) verifying `['play.foundups.com', 'mall']`, `MEMBER_PORTAL_ORIGIN = 'https://foundups.com'`, `isOpenMallHost`, `resolveMemberEntry`, and `memberPortalUrl` contracts across `mall-video-projection.js` and `mall-video-player.js`, alongside gateway checks in `test_gateway_roc_shell.py` and `test_gateway_terms_gate.py`.
- Verification: combined `pytest -q -p no:cacheprovider public/member/tests modules/foundups/pfmall/tests` -> `2,290 passed, 0 failed`, all 6 Node VM suites (`EXIT=0`), and Chromium + WebKit `mall_scoped_video_browser.py` (`EXIT=0`).

## 2026-11-16 — Build v20 floating player, tuck/restore, pinch gestures, and bounded WikiTube recovery tests

- Added `TestFloatingAndWikiTubeBuildV20` (`5` tests) to `test_mall_video_player.py` verifying `.video-player-floating` / `.is-tucked` / `.video-player-tuck-handle` / `.video-player-wikitube` CSS contracts, public API methods (`selectVideo`, `openWikiTube`, `collapseToFloating`, `tuck`, `untuck`, `isTucked`, `isFloating`, `isWikiTube`, `syncFloatingGeometry`), accessible gesture alternatives, `reuseYouTubeInstance` (`loadVideoById` / `cueVideoById`) + `PLAY_START_GUARD_MS`, and bounded WikiTube sequential recovery (`MAX_CONSECUTIVE_AUTO_SKIPS`, `failedQueueIndices`, `queueHalted`).
- Verification: combined `pytest -q -p no:cacheprovider public/member/tests modules/foundups/pfmall/tests` -> `2,288 passed, 0 failed`, plus Chromium + WebKit `mall_scoped_video_browser.py` (`EXIT=0`).

## 2026-11-16 — Manifest boot, catalog truth gate, and PWA hardening test reconciliation

- Repaired `REPO_ROOT` resolution (`parents[4]`) and `gotjunk_001` `entry_url` expectation in `test_shell_core.py`, verifying `PfmallShell().boot()` loads all 12 manifests with zero invalid-manifest warnings.
- Updated `test_mall_video_catalog.py` for `"internal_app"` source type and `"commerce"` / `"infrastructure"` topic families, and verified `esingularity_001`, `holoindex_prod_01`, `gotjunk_001`, `autopost`, and video schema normalization across `test_catalog_foundup_truth_gate.py`.
- Reconciled `test_member_pwa_hardening.py` (service worker `CATALOG_URL` `networkFirst`, `emptyVideoCatalog` fallback, and `/^\/media\/posters\/.../` cache), `test_member_foundup_entry.py`, `test_member_red_dog_concierge.py`, and `test_video_mall_media_delivery.py`.
- Verification: `pytest -q -p no:cacheprovider modules/foundups/pfmall/tests` -> `752 passed, 0 failed`.

## 2026-10-26 — Exact registry projection after hosted rejection

CI40248799360 rejects stale registry bytes;6b5d7902f precedes one independently
reviewed process-capability field. Generator check and50 unchanged cases pass.
All817-case sources remain exact; retain the failed CI and require fresh gates.

## 2026-10-26 — Real serving acceptance frozen before profile change

Allocation665112e88,14/P1: append three real-process/loopback cases to the existing
RSA owner, with bounded startup/read/cleanup and child port0/PID log evidence.
The valid path exercises minimal health,401/201/404, no-store, no server/access
header logging and actual chunked valid-JSON padding beyond16KiB rejection.
Missing/malformed policy must terminate before any listening-port announcement.
Reuse existing RSA/config helpers and all814 cases without oracle changes.
Old patched profile RED:814PASS/3FAIL/0ERROR/0SKIP; Uvicorn is not installed there.
Sources stay stable during the run. Evidence: external foundups-member-serving-
20261026, serving_red JSON/JUnit/log and child logs. The clean child environment
and loopback subprocess are explicit permissions, not OS/network isolation.
Freeze these assertions before adding the separate server profile or CI change.
First new-profile run:816PASS/1FAIL; the server starts but Windows' venv redirector
has a different PID. Separate actual-process/CIM evidence proves server-parent equals
launcher PID; taskkill/T reaps the owned tree and listener absence is checked.
Correct only this new test's platform ownership/cleanup rule; retain the failed run,
all three HTTP/config assertions, original814 oracles and separate old environment.
Second run:816PASS/1FAIL; the new unauthorized fixture used an invalid empty body,
so the existing body-first contract correctly returns400. Supply the original
valid PROPOSAL/origin to isolate absent-bearer401; preserve the401 assertion and
both failed runs. No application logic or existing test assertion is changed.
Third run:817PASS/0FAIL/0ERROR/0SKIP, retaining the unsuppressed TestClient warning.
Independent review found taskkill errors could bypass later cleanup; this normal
PASS did not prove that exception path. Allocate a finally-based launcher fallback
plus verified-child liveness check, retaining all HTTP/config assertions. Freeze
that test-only revision and require a new run plus independent fault-path review.
Repaired run817PASS/0FAIL/0ERROR/0SKIP, all814 old IDs and43 definition ASTs retained;
one unsuppressed TestClient warning. Independent fault-path acceptance is separate.

## 2026-10-26 — Isolated host acceptance frozen before authoring

Allocationf8fa5b25c,15/P1. Reuse the patched Python3.12.10/pytest9.0.3 HTTP/RSA
profile and all seven owners: fresh baseline786PASS. Add28 cases to the existing
real-RSA owner for factory isolation, minimal routes, generic config rejection,
public-policy validation and exact16KiB boundary. No new test file/fixture framework.
First RED785PASS/28FAIL/1ERROR retains a Windows10055 socket-buffer setup error
in one unchanged TestClient case. Correct only the new test's handler-module lookup
before production; frozen RED786PASS/28FAIL/0ERROR/0SKIP. All old case IDs and
oracles remain; the new host module does not yet exist. No filtering/quarantine,
dependency install, provider call, deployment or authority assertion.
Exact sources/cases/logs: external foundups-member-host-discovery-20261026.

GREEN:814PASS/0FAIL/0ERROR/0SKIP after the isolated factory and one request.app
policy lookup change. Frozen acceptance bytes stay fixed; all786 baseline IDs
and outcomes remain. Existing36 named test/helper definitions are AST-identical.
No dependency install or changed old oracle. The initial resource error remains
historical; independent source/held-out and hosted gates are separate.

## 2026-10-26 — Patched optional HTTP profile qualification

Do not promote the initial profile below: public PyPI metadata found published
advisories in its Starlette0.50.0 and cryptography46.0.7. This is package evidence,
not proof that the selected JSON/RSA path was exploitable. After pre-change
allocation3bbbb2ee4, qualify a separate environment with FastAPI0.162.0,
Starlette1.10.0, PyJWT2.15.1 and cryptography50.0.2. The original environment,
failures, scanner bindings and V1 receipt remain unchanged historical evidence.

All786 identical cases pass locally, retaining all695 original IDs/outcomes,
with zero failure/error/skip. The old AnyIO alias warning is gone; one new
Starlette HTTPX test-client deprecation is explicitly reviewed, with no warning
filter or changed test expectation. All25 newly resolved development packages
have zero published advisories in the inspected public registry snapshot. A
separate installed-inventory comparison found bootstrap pip25.0.1 outside those
25 packages, with published advisories. Pre-change allocationc6557db8b authorizes
repair only to pip26.2.2 locally and in existing CI; separate acquisition report
retained. Identical786 cases pass again, with all26 installed distributions now
showing zero published registry advisories. This does not certify installed
binaries/platforms or whole-system security.
Independent profile review accepts all26 reported official wheel digests and
metadata contracts, unchanged11 held-outs and separate optional-import-denied
actual-ASGI503. Separate static review accepts the final workflow/inventory line.
Both reports are bound by the patched-profile receipt. Exact-head hosted/security/
main gates remain required. Product logic, original and new test bodies, legacy HMAC and the
resident manifest are unchanged. Full details: current allocation and the
patched-profile receipt, superseding the V1 environment for this component.

## 2026-10-26 — Member draft intake, test-first allocation

The distinct `test_clerk_proposal_intake.py` owner covers real ephemeral RSA
signatures through the actual FastAPI route, body-before-auth ordering, bearer/
issuer/origin/time/session policy, wire caps, generic rejection and identity
minimization. Existing HTTP/nomination/HMAC/mapper/transport/validator owners are
unchanged. Allocation6efb68f50 precedes tests and product authoring.
Credential-free Python3.12.10/pytest9.0.3/PyJWT2.15.1/cryptography46.0.7/
FastAPI0.128.0/Starlette0.50.0/httpx0.28.1 baseline695PASS. Initial80-case RED:
695PASS/2FAIL/78ERROR (missing adapter/route). Final frozen87-case RED at2e46fd2aa
is695PASS/2FAIL/85ERROR; product's first GREEN is782PASS, no failures/errors/skips,
with two warnings: baseline Starlette/AnyIO deprecated alias and a new short
synthetic HMAC fixture. Increase only that rejection fixture's key length to
remove the incidental warning; no assertion/oracle changes or warning filters.
The one baseline dependency warning remains reviewed, not silently omitted.
All695 original IDs/outcomes remain present. These scopes overlap;
do not sum counts. The five boundary additions and two reviewer-requested act
cases precede product authoring; earlier RED runs remain retained.
Logs/JUnit/exact cases/source hashes are external under
`foundups-member-intake-20261026`. No live identity, deployment, OS confinement
or full-repository promotion claim. WSP6/22/50/84/97.

Independent11-function ASGI/RSA review found public-PEM trailing private-material
acceptance (10PASS/1FAIL), with a separate missing-optional-dependency import/503
probe passing. Freeze initial productfff44de99; add three rejection regressions
plus CRLF positive before repair. Their actual RED is783PASS/3FAIL, no errors/
skips, with the one reviewed baseline dependency warning. No original test oracle
or failure history is removed. This adds no bearer/identity or live exposure claim.

Repair6e9b13da requires one canonical public SubjectPublicKeyInfo PEM, accepts
CRLF/omitted final newline, rejects extra documents/material and stores only the
canonical public text. Final local786PASS/0FAIL/0ERROR/0SKIP, one baseline warning;
all695 parent IDs/outcomes retained. Identical independent held-out bytes now
11/11PASS; separate fresh optional-import-denied ASGI503 probePASS. All13 selected
source hashes stay stable. Final report SHA256
`d49d1cfdd1d7a929cfe703857bd5b64c57fda3b5e635e9363b88ab4e406d5a79`.
Existing manifest8 and Node3 commands pass with1615 source hashes unchanged;
they bind their recorded allocation-HEAD/overlay, not a fresh full-repository or
installed-runtime qualification. Canonical registry1773/273 quarantine; no old
test removal, quarantine, skip or warning filter. Exact-head hosted/security and
main convergence remain separate from these local results.

## 2026-10-25 — FX1 gateway link and public filter reuse

Extended the existing `test_gateway_roc_shell.py` with HTML-parser coverage of
the normal FX navigation anchor to `/f/`, accessible label and retained existing
links. The existing gateway/admission tests remain active. Extended the existing
member route VM for real filter callbacks; no new suite or public API.

Both complete files (`test_gateway_roc_shell.py` and
`public/member/tests/test_route_contract_bridge.py`) passed **300 cases**, zero
failures/skips, with two inherited unknown asyncio-config warnings. The initial
FX-only red run and exact green command/environment are recorded in
repository-root `public/member/tests/TestModLog.md`. Bytecode/cache writes were disabled;
scratch state stayed outside the checkout. This is local source evidence, not
browser layout, deployment, authentication-provider, asset or market evidence.

## 2026-10-23 — Private item handoff documentation and shared matcher

- Added no Python runtime or private-media endpoint in this contract slice.
  Verified linked document targets, draft-field alignment, manifest byte sizes
  and hashes, navigation syntax and registry preservation.
- The affected existing member VM harnesses passed; detailed regression and
  21/21 concierge results are in `public/member/tests/TestModLog.md` and the PR.
  The matcher regression fails on unchanged source before the repair.
- C1-C3 acceptance is specified in `../AUTOPOST_ITEM_CAPTURE_HANDOFF.md`:
  two-item local grouping/reload, original-media integrity, cross-principal
  denial, idempotent revisions and private rendering are future proofs.
- No new pytest, live upload, phone, provider deployment, private ACL or Holo
  generation proof is claimed by documentation verification.

## 2026-08-23 — Tier-0 repository regression

- Extended `holo_index/tests/test_tier0_retrieval_hardening.py` with a
  real-repository assertion for the tracked `modules/foundups/pfmall` module.
- The regression proves module-intent discovery includes PFMall, exact query
  inference resolves it, and both canonical Tier-0 files exist.
- No collection, embedding model, persistent store, network, replica, or
  reindex is used by the test.
- Candidate and detached original pre-rebase baseline `f06ca1f` each reported
  the identical 19 failing PFMall node IDs and 588 passes, proving no
  module-suite regression was introduced by this documentation slice. The
  exact post-#1538 Git parent is `69b7f073`.

## Existing coverage baseline

- Shell core: validation, discovery, catalog, routing, overlays, boot.
- Read adapters: Python and FastAPI surfaces plus static handoff.
- Member runtime: catalog, player, PWA, FoundUp entry, media delivery, gateway,
  and shell-local RedDog concierge.
- Safety: catalog truth gates and VerificationGapGuard protected-action rules.

See `README.md` in this directory for the file-level inventory and commands.

## 2026-11-16 - Combined card/player and admitted-entry preservation

Independent source review identified two interactions absent from isolated new-card
checks: filtered-out retained players lost null/canonical entry identity, and the
player's document Escape capture displaced the inner About dismissal. The source
now caches explicit entry identity for the active lane and yields to active card
backs. Raw video/lane identity remains stable; unknown public entry fails closed.

The admitted entry page resolves canonical aliases and displays their canonical
fallback route. Explicit-null records do not invent a namespace. Unfinished app
information links and concierge actions no longer claim Open App; existing View
Repo behavior is preserved. Entry/root/router projection asset queries align with
v22. The synthetic gateway growth counter is retired in favor of neutral discovery
copy; no actual FoundUp count is chosen while classification continues.

Controlled Chromium/WebKit combined regressions pass through both alias admission
fixtures and real entry HTML, retained source/alias mode changes, About-first Escape
and second-Escape player dismissal. Post-fix player-policy runs pass on both engines;
84 entry/Red Dog static checks pass. Authentication/provider/device behavior remains
fixture-qualified only. The existing test registry was regenerated for the refresh
safety test's process capability, with no quarantine increase (1845 files/260
quarantined). Backend manifest check passes for 1487 runtime files.

These corrections preserve the current source checkpoint before scoped TV/network
paging, rather than asserting that pending work is complete. No merge or production
deployment is authorized. See PFMALL_V22_REGRESSION_MATRIX.md and coordinator receipts.
