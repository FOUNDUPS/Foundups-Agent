## 2027-01-01 — Approved public attachment context

TESTED_LOCAL. Campaign, uploader boundary and SOCIAL adapter suites passed
281 tests and 17 subtests. Temporary SQLite, Google SDK requests and mock
transports covered an edited title, hashtagged description, reordered duplicate
tags, 146 synthetic timed cues, an existing automatic track, thumbnail metadata,
grant and source changes, drift after TLS connection and during inventory,
and lost responses replayed across private and public actions. The verified
parent remained unchanged. No live requests or hosted database writes.

## 2027-01-01 — Private video asset contract

TESTED_LOCAL. Campaign, uploader boundary and SOCIAL adapter suites passed
227 tests and 17 subtests with two disabled-plugin asyncio configuration
warnings. Temporary SQLite and the installed Google SDK with mock GET and
POST transports covered one winner, a preserved automatic track, changed
grants, identity and source checks, request mutation, missing or contradictory
echoes, canonical VTT equivalence, pending readback and no retry on 401,
403, redirect, server error or lost connection. Connection-time changes to
STOP, expiry, privacy, account and inventory produced zero POSTs. Error cases
retain only bounded provider status and recognized reasons. No live provider access.
WSP 10, 22, 50, 71, 91 and 97.

## 2027-01-01 — Disclosure evidence and private recovery

TESTED_LOCAL. The campaign, uploader boundary and SOCIAL adapter suites passed
169 tests and 17 subtests with plugin autoload disabled, --noconftest,
--import-mode=importlib and -p no:cacheprovider. Two asyncio configuration
warnings remained. Real temporary SQLite covers pre-migration data, binding
conflicts, one concurrent winner and immutable true, false or missing evidence.
Mock providers cover revocation, post-claim mutation, conditional failure,
interrupted readback, distinct ETags, changed status between reads and
status preservation. No live calls or publication.
WSP 10, 22, 50, 71, 91 and 97.

## 2026-12-26 — `012` Digital Twin Facebook, X & LinkedIn video social announcer (`S11-DAE-VIDEO-SCHEDULE-SOCIAL-ANNOUNCE`)

- Added `test_video_social_announcer_and_facebook.py` (4 offline cases): `compose_012_digital_twin_announcement` channel-authentic `012` Digital Twin voice, `0:00` chapters, and `<= 280`-char X truncation; `channels_config.json` / `channel_routing.json` `UnDaoDu` LinkedIn `68706058` & `enable_facebook: true` verification; `UnifiedFacebookInterface` Meta Graph Page API + tab-isolated `HumanBehavior` Selenium fallback + duplicate prevention; and `TabIsolatedLinkedInPoster` + `TabIsolatedXPoster` + `VideoSocialAnnouncementQueue` release-time hold & due-time dispatch preserving YouTube Studio's active tab handle untouched.

## 2026-11-18 - Canonical registry correction after hosted failure

CI44186084958/test134403133146 correctly stopped at stale test registry before
campaign tests ran. Recovered exact 11daee701 into an isolated cloud checkout
following host disconnect. Ran existing generate_test_registry.py --write then
--check:1848 tests,260 quarantined,current. Diff is one added collectable unit
fixture and total1847->1848; no classification, quarantine or gate changed.
Linux stdlib editorial/compiler/verified-X suite:55 passed in0.672s, including
both tests that failed on Windows. Full cloud pytest was unavailable (pytest
not installed), not passed. Existing hosted workflow will validate the new head.
No implementation bytes changed; preserve original failure and review receipts.

## 2026-11-18 - Editorial revision contract tests

Source baseline 20a7044c018fcd4a033226db644360cd9b216242; owned feature lane
feature/editorial-review-cycle-20261118. Frozen acceptance: stale source/copy/
asset/rubric review rejection, four required lenses, independent-ID check,
bounded refinement, oscillation rejection, separate golden benchmark target,
no effects or publication authority. Independent review repaired two findings.

Vetted host Python with plugin/conftest isolation: editorial tests + existing
compiler + tooling projection: 53 passed, 1 skipped, 122 subtests passed in
1.65s. The skip is an existing unavailable-symlink projection case, not a pass.
Python exit0 included a pyreadline3 console-destructor Windows warning after
pytest completion; no test failure was hidden. Independent focused unittest:
13 passed in 0.153s; git diff --check passed. Source SHA256
3cecb41c3c0979cb7f7b1ccb9e1c8b03d0ed2611169da64acda3d593efaa611b;
test SHA256 a029bf37a3bd9f8e4c0b03c68536262dfeb7bf54227f18dd721b995f64330117.

The existing contextual-campaign CI job includes the new fixture. These are
synthetic contract tests, not Gemini/OpenRouter calls, writing-quality benchmarks,
provider posts, metrics or RSI transfer. Full hosted exact-head/main CI and secret
scan are separate gates. No local gitleaks binary was available; do not claim full
security certification. Manual scope review: stdlib validation/hash/copy only;
no new dependencies, file/network/process effects or credential reads. The lazy
benchmark import uses the existing pure task contract.

## 2026-11-16 — Exact generated-manifest security metadata re-review

The replacement head's scanner reported39 manifest metadata rows after the
whole-file digest changed. Each row matches prior reviewed bytes and actual
immutable source SHA256; independent review approved only39 exact new bindings,
preserving4579 entries/order (4618 total). No scanner policy, exclusions, raw
credentials or fingerprint algorithm changed. Public per-row proof is in
`.github/security/reviewed-jhr-manifest-evidence.json`; fresh tree/history/hosted
checks remain required. Original failed security result retained. Existing exact-fingerprint/scanner-error contracts:10 passed (43 unrelated deselected); actual fresh scans remain required.

## 2026-11-16 — Publication reconciliation dependency binding repair

The first PR2414 hosted Python job correctly rejected a stale generated backend
manifest and staged-index checksum after the new content helper/import. Refresh
the existing generator output: exactly one added runtime member,
`social_media_orchestrator/src/content/publication_reconciliation.py`, no removals,
and only `campaign_planner.py` changes an existing source digest. Both canonical
pins are `a511d3efb70cf88f1f15700db6128f4bd97487469d1879d729267abf6bca031b`.
The exact count boundary accepts1488 and rejects1489; all existing assertions,
schema/API/graph and byte caps remain enforced. Measured manifest336692 LF /
339741 CRLF bytes fits332KiB (339968); runtime20567270 bytes / maxfile184403 fits
32MiB / 2MiB. No installed activation or provider/memory claim.

Local validation: all eight existing Python generator/index cases pass in102.51s;
Node compatibility contract, preflight (including imported async/query owners),
async, package-manifest and package-surface commands pass. The Windows sandbox
denied preflight's temporary junction setup; the same unmodified fixture passes
outside that boundary. Package surface remains70files/979415bytes under1MiB.
Independent read-only packaging review recomputed the digest and exact added/
changed membership and found no blocker. Hosted checks must qualify the new head;
the original failed run is retained, with no unchanged rerun or check bypass.
WSP11/22/50/84/97; no generator/validator algorithm or publication code changed.

## 2026-11-16: Publication reconciliation and existing route validation

Extended the existing content fixture after inspecting its README/TestModLog;
no parallel test owner or quarantined scaffold replacement. The immutable
b0b81bf5 route rejects the new reconcile action (source-bound characterization).
The initial sandbox run stalled in Windows asyncio fallback_socketpair accept;
owned runs were terminated. A bounded offline run outside that loopback boundary
found four test-harness TypeErrors from a helper parameter collision; renamed the
helper parameter without removing an assertion. Final real content plus existing
SOCIAL adapter selection: **36 passed,119 subtests passed** in1.30s. Application
environment/file/network/subprocess effects are denied in the route fixtures.

Coverage includes merged/saved versus exact live issue, wrong host/anchor/issue/
revision/hash and stale/future observations, archive/build commit binding,
platform/locale/destination/source-scoped approvals, delivery artifact/identity,
private queues unknown, known permalink no-repost, stale unknown-send readback
only, old open-work preservation, requested editions before amplification,
strict malformed JSON/authority rejection, detached memory receipts/age/owner and
changed provenance changing the review revision. No host/provider/model call,
publication or memory write is qualified by these fixtures.

A supplied current JHR #003 packet returns BLOCKED_OPEN_WORK, website release
gaps, READBACK_EXISTING_NO_REPOST and PROPOSED_NOT_WRITTEN; it admits no effect.
Static archive validation passes four unique issues, three immutable manuscript
owners and23 local links. Canonical skill/projection parity, Skill Creator quick
validation, registry check (1845files/260quarantines) and git diff --check pass.
Independent code and documentation reviews have no blocking findings after
receipt/approval/amplification fixes. Hosted checks and main acceptance remain
separate PR gates. No Brain/Memex sink acknowledgement or live delivery claimed.

## 2026-10-29: Current reconciliation local validation

Existing Python manifest suite: eight passed after the measured 330 KiB
Windows byte-bound amendment. Existing Node compatibility contract, preflight
and async commands all pass, including actual LF/CRLF, exact byte maximum/+1
and 1477/1478 member controls. Canonical registry check is current at 1792
files / 260 quarantines. The original failing byte-bound result is retained;
no compiler assertion, Node preflight assertion, source hash or runtime-member
check was removed. Hosted checks and resulting-main/Holo proof remain required.
This is local packaging evidence, not installed service or provider acceptance.

## 2026-10-29: Reconcile existing editorial-package PR #2238

WSP 11/22/50/71/84/97. Preserve the original compiler/strict content route while
integrating main45aa97ba, including the newer preflight and Ollama owners. This
is bounded compilation of caller-supplied, unverified sources, with proposed
dates only; it grants no publication authority or live operation.

The actual integrated package imports pass the original ten compiler methods
and thirteen current adapter methods: 23 methods / 72 subtests. Production
leaf replacements: none. Central DAE registration is isolated; Windows asyncio
setup alone permits loopback fixture creation (16 events). Application imports
and execution have a denied network/process/private-file/storage-write guard;
zero denied-effect attempts occurred. These are local offline contracts, not a
live campaign, installed runtime or independent human/agent review. Preserve
the repaired, quarantined legacy content scaffold and every original compiler
assertion; only its introductory replacement claim is corrected. Historical
October 27 totals and verifier claims below remain dated source records.

## 2026-10-27: Source-backed editorial-package contracts

- Retrieved existing TestModLog/README and actual content scaffold before test authoring. The old tests/test_content/content_orchestrator.py was invalid Python with two empty assertions; replace with test_content/test_content_orchestrator.py covering source preservation, identity/rules truth boundaries, revision binding, deterministic priorities/deduplication, overlength draft withholding, timezone/overflow, malformed fields/URLs/JSON and denied common file/process/network effects through the real campaign dispatcher.
- Reuse test_social_campaign_adapter.py plus existing AntifaFM/petition/publication/drafter fixtures for connected regression. No duplicate provider or scheduler tests created.107 tests +131 subtests passed locally on Python3.12.14; campaign_brief+campaign_planner coverage99.54% (162 statements, one unreachable-after-DNS-filter IP diagnostic line uncovered). No module-wide coverage claim.
- Independent verifier separately exercised145 wrong-type/shape mutations, scope/calendar and malformed JSON cases, common denied effects and actual command routing. Found ID/locale mismatch, decoded surrogate serialization and ambiguous length labeling; fixed and rechecked. No live provider/model/browser/account or resident installation qualified.

## 2026-10-18: AntifaFM listener context and verified X pilot

- New bounded contract: default preview cannot reach configuration, credentials,
  a provider, the local model or the publication ledger. Existing CLI gate/audit
  behavior remains outside this leaf guarantee.
- Separate `test_antifafm_campaign.py` covers the new campaign and conversation
  reader, using provider/model doubles and inline thread dispatch. It does not
  duplicate scheduler or publication-store tests. Cases cover account identity,
  listener initiation, parent/quote relationships, incomplete/error responses,
  command validation, and uncertain publication outcomes.
- `test_verified_x_publication.py` independently exercises actual disposable
  SQLite claims/readback and denied-I/O real-package imports. No live provider,
  account, model, browser, message, or daemon is exercised.
- Final connected selection passed **86 tests and 32 subtests** with
  `--import-mode=importlib --noconftest -c /dev/null`, plugin autoload/cache/bytecode
  disabled; exact four-file command is in tests/README.md. An initial combined
  collection without importlib mode hit duplicate `tests` package names and ran
  no tests; corrected collection passed. The skill validator and diff check pass.
  Prior scheduler evidence below is unchanged. No actual model quality or live
  delivery is inferred from these provider/model doubles.

## 2026-09-28: Verify scheduler caller/reload characterization

- Candidate `8e3c526a2a` passed51/51 methods (57 finite inputs),0 failures/errors/skips in [CI36412636624](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/36412636624). All25 exact file records and nine caller records were independently reviewed; all ten PR checks and CI/CodeQL passed. Three normal controls and six failure-boundary witnesses passed against unchanged production. Final-head/main checks and owned closure remain receipt-bound.
- A pre-replace failure returns an in-memory created action absent after reload, an executed action reattempted by a fresh fake dependency, or a cancelled reminder executed after reload. Post-replace errors retain new visible state but leave durability uncertain. No production repair or retained RSI is claimed.

## 2026-09-28: Qualify scheduler caller acknowledgement and reload

- WSP00/5/6/15/22/50/62/84/97: fresh14/P1 selection after PR1943 verified main closure; preserve its42 fixed methods/48 inputs.
- Extend the same fixture with nine current-behavior cases across create/execute/cancel and normal/pre-/post-replace publication. Observe exact returns/logs/file bytes/reload and bounded fake replay. Production unchanged.
- Named hosted selection is51 methods/57 finite inputs;25 file and9 caller records. Existing50 test bodies unchanged, including8 unselected legacy methods. Fixture/effect review and hosted results pending; no host-local application tests or live effects.
- WSP62: bounded955-line cohesive file in guideline range; new helpers<=50lines, new class<=200. Existing loader/fixture reused, no new module or exemption. Further growth requires fresh cohesion/decomposition review.

## 2026-09-28: Validate scheduler safe publication under fixed controls

- WSP00/5/6/15/22/50/62/84/97: Baseline `5d0da3625d` in [CI36401910480](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/36401910480) ran42 methods:29 passed,13 failed with15 assertion failures,0 errors/skips. The identical fixture against candidate `8f36929dc0` in [CI36402439857](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/36402439857) passed42/42 methods (48 finite inputs),0 failures/errors/skips; all16 file-evidence records were hash-checked. Candidate CI/CodeQL and all10 PR checks passed. Final reviewed-head/main checks and owned closure remain receipt-bound.
- Reuse17-line explicit posting-result projection and unchanged atomic writer. Live response/disposition and load/return contracts remain unchanged. Positive evidence is synthetic execution feedback, not independent external delivery, crash proof or retained RSI. Save acknowledgement/restart replay and Windows behavior remain unqualified.

## 2026-09-28: Implement bounded schedule publication repair

- WSP15=15/P1; WSP97/84 reuse the existing scheduler and unchanged shared atomic writer. Project explicit PostResponse fields without mutating the live object, then serialize the full schedule before any destination write.
- Preserve action disposition, original response identity, JSON archival reload and existing logged-error/None return. Use configured parent rather than hardcoded memory. Before-replace failure preserves old bytes; after-replace sync failure can leave new complete bytes with uncertain durability.
- Frozen42-method/48-input hosted acceptance is unchanged; baseline/candidate results pending. No local application execution or live posting. Caller acknowledgement, restart replay safety, Windows publication and retained RSI remain open.

## 2026-09-28: Freeze scheduler safe-publication acceptance

- WSP00/5/6/15/22/50/62/84/97: existing save-owner repair scores15/P1 after verified PR1942 closure at main12663d7e4f.
- Freeze42 methods/48 finite inputs in the existing source-bound fixture and named hosted CI selection. Preserve26 completion and8 unselected legacy bodies. Disposable-file effects and exact publication failure seams require independent review.
- Production source is unchanged at baseline. Validation is pending; no passing repair, native RSI, external delivery or persistence acknowledgement claim.

## 2026-09-28: Qualify real scheduler save/load behavior

- WSP00/5/6/15/22/50/62/84/97: C2/I4/D4/Impact4=14/P1 after current ownership/source reconciliation. Reuse the existing scheduler test/CI owners; no production persistence repair.
- PR1941 is merged/main-verified at `6acb3f55c2`: the frozen26 methods/32 inputs passed on final PR CI36380808132 and main CI36381188667; both CodeQL runs passed. Its owned branch/worktree were retired after recovery preservation.
- Freeze six independently reviewed cases: two round-trip controls and four typed-result serialization/reload witnesses, including future-action preservation in memory versus invalid file replacement. Preserve all 26 completion methods,32 existing inputs and eight unselected legacy bodies.
- Actual save/load effects stay under one disposable directory per case. Exact before/after synthetic bytes and hashes are retained in hosted output. Clock/logger/cwd are restored before scratch deletion; no real posting, account or runtime activation.
- Candidate `e8e06ea86f` passed all 32 methods / 38 fixed inputs in [CI36390957294](https://github.com/FOUNDUPS/Foundups-Agent/actions/runs/36390957294), with zero failures/errors/skips. All six exact file-evidence records were verified: two valid controls and four serialization/reload defect witnesses. CI and CodeQL passed; final integrated-head and merged-main validation remain receipt-bound.
- Passing witnesses establish the characterized defect, not corrected persistence, external delivery, native admission or retained RSI. Exact PR/main and cleanup evidence remains in the canonical backlog closure receipt.

## 2026-09-28: Freeze scheduler completion repair acceptance

- PR1936 qualification is closed: all13 fixed witnesses passed on reviewed PR and merged main `cd7e62d680`; source was unchanged. Its nine misleading-success witnesses are defects, not verified posting.
- Reuse the same inert loader, denied constructor, fixed clock, memory actions and save spy. Correct the13 prior scenario oracles, add8 malformed-response controls,4 invalid-target controls and1 target-mutation control:26 test methods /32 fixed input cases including finite container/counter variants.
- Old `claims_success` / `still_claims_executed` methods now use `rejects_unsupported` / `rejects_preserving_response` names for the same five unsupported and four negative stream scenarios. Reminder, complete success, dependency exception and no-due controls remain; eight legacy bodies are unchanged and unselected.
- Acceptance is frozen before production edits. No host-local application execution is qualified. The existing hosted command remains `python -I -B modules/platform_integration/social_media_orchestrator/tests/test_autonomous_scheduler.py TestExecutionEvidence -v`; fixture/effect review and exact red/green receipts govern results.
- Hosted baseline CI36379506634 at `34ed9b69ae` ran the frozen26 methods/32 inputs: 5 methods passed,21 failed with27 assertion failures,0 errors/skips. This reproduces incorrect completion against unchanged production source. Repaired candidate `9bc31ed6e0` passed the identical26 methods/32 inputs in CI36380266749 (0 failures/errors/skips); CI and CodeQL succeeded. Final integrated-head and merged-main validation remain required; exact closure is receipt-bound.
- Status/result/error, original response identity, save requests, success/failure logs and terminal no-retry are observed in memory only. No delivery, durable persistence, native admission, retained RSI or authority expansion is inferred. WSP00/5/6/15/22/50/62/84/97.

## 2026-09-28: Fixed scheduler execution-evidence qualification

- Initial PR1936 CI stopped at the stale canonical test registry; all13 scheduler cases were skipped. Refresh the existing generated registry and rerun the same frozen cases; no successful execution is inferred.

- WSP 00/5/6/15/22/50/62/84/97; existing `test_autonomous_scheduler.py` extended after retrieving this log, tests README and actual scheduler/producer source. No new test file or production implementation.
- Add 13 independently specified current-behavior witnesses: five non-effect branches, local reminder, five stream-result shapes, exception and no-due batch. Actual enum/dataclass declarations and unchanged scheduler leaf; private imports, denied constructor, fixed time, awaited spy and memory-only bookkeeping.
- Preserve all eight legacy test bodies; they are excluded from this qualification and cannot invoke the real constructor through the new fixture. A successful characterization is evidence of observed behavior, including defects, not a truthful-posting acceptance pass.
- Exact command: `python -I -B modules/platform_integration/social_media_orchestrator/tests/test_autonomous_scheduler.py TestExecutionEvidence -v`. Reuse one named step in existing CI. Execution results, original logs and independent review remain in the canonical queue's closure receipt; no result claimed at preparation.
- No account, browser, provider, native worker or real database/save/load operation is tested. The save spy proves only a requested bookkeeping call.

﻿# social_media_orchestrator Test Execution Log

## WSP 34 Test Documentation Protocol
This log tracks test execution results for the social_media_orchestrator module.

---

## Test Execution History

### [2026-03-08] - Optional MCP LinkedIn Fallback Coverage

**Action**: Added targeted regression coverage for missing `fastmcp` fallback behavior.
**WSP Compliance**: WSP 5 (Testing Standards), WSP 22 (Documentation), WSP 91 (Graceful Failure)

#### Files Added
- `tests/test_unified_linkedin_interface_fallback.py`

#### Validation
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest modules/platform_integration/social_media_orchestrator/tests/test_unified_linkedin_interface_fallback.py -q`
- Result: `1 passed`

### [2025-08-10 12:04:44] - Initial Test Setup
**Test Coverage**: 0% (No tests yet)
**Status**: 竢ｳ Pending implementation

---

### [2025-08-31] - Root Directory WSP Violation Cleanup

**Action**: Moved test files from root to tests/integration/
**WSP Compliance**: WSP 49 (module structure), WSP 85 (anti-pollution)

#### Files Moved and Audited
| File | Timestamp | Status | Notes |
|------|-----------|--------|-------|
| test_final_posting.py | 12:41 | [OK] KEPT | Latest comprehensive test |
| test_simple_posting.py | 12:31 | [FAIL] REMOVED | Duplicate of test_final |
| test_social_posting.py | 12:29 | [FAIL] REMOVED | Older duplicate |
| test_detailed_linkedin.py | 00:57 | [OK] KEPT | LinkedIn specific tests |
| test_linkedin_debug.py | 00:46 | [OK] KEPT | LinkedIn debugging |
| test_git_push_social.py | 04:28 | [OK] KEPT | Git integration |
| test_verify_posts.py | 00:33 | [OK] KEPT | Post verification |

#### Test Results Summary
- **LinkedIn Posting**: [OK] Confirmed working by user
- **X/Twitter Posting**: [OK] POST button identified (last button, #13)
- **Unified Interface**: [OK] Created and integrated

#### Import Path Updates Required
```python
# All test files need update from:
sys.path.insert(0, 'O:/Foundups-Agent')

# To (from tests/integration/):
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
```

#### Known Issues
- Some tests may fail due to import path changes
- Selenium ChromeDriver encoding issues with emojis
- OAuth credential sets 8, 9, 10 showing validation warnings

---

*Test log maintained per WSP 34 protocol*
## 2026-03-18: Social Media DAE launch stop-hook coverage
- Command: `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; python -m pytest modules/platform_integration/social_media_orchestrator/tests/test_launch_runtime.py tests/test_main_runtime_bootstrap.py -q`
- Status: PASS
- Coverage:
  - Confirms `stop_social_media_dae()` returns `not_running` when no broker-managed instance exists.
  - Confirms `SocialMediaDAE.stop()` interrupts the cadence wait instead of waiting out the full sleep.
  - Confirms the launch wrapper exposes a live Social Media DAE instance that can be stopped through the broker hook.
  - Confirms `main.bootstrap_runtime_dae_launches()` registers `social_media` with a real `stop_callable`.

## 2027-01-01 — Video launch offline acceptance

TESTED_LOCAL on base444bfa2 plus campaign overlay: focused campaign, uploader
boundary and SOCIAL adapter selection returned80passed plus17subtests, with two
existing async-plugin configuration warnings. Temporary SQLite/descriptor hashing
and fake providers cover unknown/no-retry, concurrent claims, account/source
binding, final approval/STOP revocation, processed metadata/disclosure,
continuation, and past-schedule/missing-source recovery. No live delivery proved.

The broader Windows verified-X selection returned59passed,2failed: temporary
SQLite cleanup WinError32 and existing network-denial interception of Windows
asyncio socketpair. This is not a passing regression result; Linux CI is required.
WSP00/10/11/15/22/50/71/84/91/97.

Final independent focused acceptance after one-use guards, host path/store pins and per-chunk gates:94passed plus17subtests. No live provider actions by these tests.

## 2027-01-01 — Consumer pins for campaign runtime

CI backend binding tests rejected two old manifest pins. Bound extension consumer
and independent Python assertion to canonical b74794ca787b0f3a4c4ae3f3df49fbb89a64a916a7a000019933fedba66010c5.
One added leaf requires1569 files: Node boundary accepts1569 and refuses1570.
Byte/bundle caps, hash verification and scanner rules remain unchanged. Existing
Node compatibility contract passed. Full CI/main acceptance separate.
WSP10/22/50/71/84/97.
