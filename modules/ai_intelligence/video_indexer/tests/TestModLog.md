# Video Indexer Tests - ModLog

## 2027-01-01 — 8-Step UI-TARS Studio Ask / SEO / Insights / Clips Workflow & Independent Review Hardening (`YT-VIDEO-LAB-20261224#S19`)

- Added `test_studio_ask_uitars_8step_workflow.py` (11 offline cases) and `test_studio_ask_uitars_review_gates.py` (13 offline cases) covering exact `t75gG4gMgVE` 8-step replay (`1,544`-char persisted readback, single Save, provenance-bound VTT cue & 3-line truncation workflow rejection vs clean VTT completion), default `draft_only` hold, existing `OperatorCommandQueue` + `automation_gates` scoped `video_policy` metadata save claim & post-readback settlement (`owner_save_authority_unverified` when `--authorize-hashtag-save` or caller JSON is passed without active scoped `set_video_policy` or when `YT_AUTOMATION_ENABLED=false`), atomic browser-turn `title`/`description`/`visibility`/`made_for_kids` baseline protection immediately before both Step 4 DOM staging (`owner_concurrent_edit_before_stage`) and Step 5 Save click (`owner_concurrent_edit_before_save`), malformed/inverted clip range rejection (`clip_proposals_rejected`), `yt_approved_vtt_provenance.v1` video/channel/SHA-256 binding (`vtt_provenance_unbound`), verified Step 8 return-to-Details navigation (`step8_return_to_details_failed`), `urlparse(u).hostname` URL validation (CodeQL #407), `owner_title_locked_no_overwrite`, `Move2Japan -> UnDaoDu -> Antifa FM` priority ordering, `move2japan.com` & private-context rejection, duplicate hashtag idempotency, `"Not enough data"` non-imputation & matched-cohort guards, audio/music rights & duplicate lineage clip gates, and `studio_ask_seo.execute_skill` integration. WSP 5, 6, 22, 62, 84, 97.

## 2026-12-29 — `studio_ask_indexer.py` Tier-5 Mega-Monolith `WSP_62` decomposition parity verification (`YT-BLOOD-S03`)

- Verified `test_action_surface.py`, `test_audio_label_observe.py`, `test_clean_editor_and_upload_ask_layer8.py`, `test_s14_no_ad_reframe_and_appeal.py`, `test_s16_highlight_ask_seo.py`, `test_studio_ask_seo_skill.py`, and `youtube_shorts_scheduler/tests/test_workload_priority_layer7.py` pass unchanged against `StudioAskParsingMixin`, `studio_ask_reframe_runner.py`, and `studio_indexing_cycle.py`. WSP 5, 22, 62, 97.

## 2026-12-27 — Ask Studio `"Highlight"` Title, Description, Chapter & Hashtag Audit/Repair (`YT-DAE-S16`)

- Added `test_s16_highlight_ask_seo.py` (10 offline cases): `is_highlight_title` & `metadata_audit_issues` flagging all Studio `"Highlight"` placeholder variants; `clean_suggested_title` & `usable_creation_fields` wrapper stripping vs empty-stub rejection; Ask Studio prompt de-priming & explicit `"Highlight"` prohibition; `build_index_metadata_context` automatic `gihRD6PvINI` `"Highlight"` title, inherited-stream description, `0:00` `Chapters:`, and topic + `#AntifaFMcom` hashtag upgrade (filtering `#antifaFMlivehighlight` and `#Shorts` on `upload`); `execute_highlight_metadata_repair` legacy re-ask, `save_verified_metadata` readback, and idempotency; and COPPA `made_for_kids` URL/CTA sanitization on `"Live highlight"` clips. WSP 5, 22, 84, 97.

## 2026-12-27 — Studio highlight metadata

Added offline Short and upload cases for inherited titles, authored titles, missing suggestions, hashtag selection and repeat processing with preserved credits and index data. WSP 5, 22, 50, 97.

## 2026-12-27 — Default-Off Appeal Gate, COPPA Appeal Refusal & Provider-Verified Appeal Readback (`YT-DAE-S15`)

- Extended `test_s14_no_ad_reframe_and_appeal.py` (8 offline cases) with `test_no_ad_appeal_default_off_and_coppa_disallowed` and reload-backed `appeal_provider_unconfirmed` fail-closed verification in `test_submit_no_ad_earnings_appeal_dom_flow_and_fail_closed_cancel`. WSP 5, 22, 84, 97.

## 2026-12-26 — `"No ad earnings"` Ask Studio Reframing, Hashtag Weave & Automated Studio Appeal (`YT-DAE-S14`)

- Added `test_s14_no_ad_reframe_and_appeal.py` (7 offline cases): title-free `build_no_ad_reframe_ask_prompt` safety, `compose_no_ad_reframe_copy` advertiser-safe hashtag/chapter/link composition, `studio_monetization_appeals` duplicate-appeal prevention + Memex unappealed `no_ad_earnings` release & `recheck_after_seconds` TTL, `YouTubeStudioDOM.submit_no_ad_earnings_appeal` (`ytpp-limited-ads-appeal-dialog` `#ack-checkbox` unlock + fail-closed `Cancel`), `execute_no_ad_reframe_and_appeal` idempotency, `YouTubeShortsScheduler._check_or_reframe_studio_notice`, and additional missing-caption prose variants. WSP 5, 22, 84, 97.

## 2026-12-26 — Ask Studio missing-caption prose detection & Faster-Whisper transcript bridge (`YT-DAE-S13c`)

- Covered `is_missing_transcript_prose`, `format_rough_transcript_followup`, `StudioAskIndexer.ask_about_video` local transcript follow-up recovery, and silent-clip `studio_source_unavailable` panel close in `modules/communication/livechat/tests/test_s13_comments_memex_trump_quiz.py` while keeping `test_shorts_indexing_pass.py` green. WSP 5, 22, 84, 97.

## 2026-12-25 — `"I can't help with that"` Ask Studio Refusal Detection & `012` `HumanBehavior` Retry (`YT-DAE-S12`)

- Extended `tests/test_studio_ask_human_input.py` with `"I can't help with that. Can you try something else?"` fail-closed parametrization, `_build_video_prompt` hashtag/imperative sanitization assertions, and `test_cant_help_with_that_refusal_retries_once_with_gentle_012_human_prompt` verifying 1-time title-free creator prompt recovery via `HumanBehavior`. WSP 5, 6, 22, 84, 97.

## 2026-12-25 — Word-boundary Ask Studio wrong-context regression (`Layer 10`)

- Covered `StudioAskIndexer._detect_wrong_context` word-boundary matching (`"troops"` vs `"Oops"` / `"This page isn't available"`) in `modules/platform_integration/youtube_shorts_scheduler/tests/test_layer9_layer10_closure.py` alongside `test_studio_ask_channel_context.py`.

## 2026-12-25 — Long-Form `upload` Ask Studio timeout scaling & stale `.ask-pending` orphan recovery (`Layer 8`)

- Added `test_clean_editor_and_upload_ask_layer8.py` (3 cases): `_effective_timeouts` scaling for `content_type="upload"` (`150.0s`/`240.0s` + env overrides) while preserving custom instance overrides; `_clear_stale_catalog_orphan_claim` clearing stale in-flight orphan claims while preserving `studio_source_unavailable` receipts and recent claims; and verified `0`-row catalog `complete_for_visible_catalog=True` qualification.

## 2026-12-24 — Ask Studio indexing backlog priority, adaptive batch boost & empty-catalog cooldown

- Covered `_prioritize_indexing_channels` (`UnDaoDu` `#1` on Chrome, `FoundUps` `#1` on Edge, `3 -> 6` adaptive batch boost, `Us Story Time` / `HornetHunter.com` empty-tier demotion) and `run_video_indexing_cycle` `empty_catalog_cooldown` skip behavior in `modules/platform_integration/youtube_shorts_scheduler/tests/test_workload_priority_layer7.py`.

## 2026-12-24 — `studio_ask_seo`, Related-Video matching, High-DPI Studio viewport & 24h/7d RSI Lift Ledger

- Added `test_studio_ask_seo_skill.py` (9 cases): `audit_video_seo` detection of raw filename titles, thin descriptions, missing Long-Form `0:00` chapters, and legacy indexes missing creation fields; `compose_seo_copy` & `build_index_metadata_context` (`YT_STUDIO_SEO_ENHANCE=1`) title/description/chapter composition with authored link preservation and `content_type="upload"` `#Shorts` omission; single-line video-pinned RSI-aware `build_seo_ask_prompt`; async `execute_skill` round-trip; `1.25x` High-DPI `window.innerWidth < 1320` maximization + cold-boot left-drawer `#menu-button` expansion; `select_related_longform_video` 5-minute highlight matching (rejecting sibling Shorts and unrelated Long-Form videos); and `record_rsi_experiment` / `evaluate_rsi_lift` 24h & 7d view-velocity lift boosting into `winning_hashtags`.

## Studio review and indexed source selection — 2026-12-24

Exercise cross-channel isolation, missing evidence, edited copy, duplicate pairs, malformed answers, overflowing descriptions, clip time bounds and review replay. Preserve the schedule → routine index → comments order and stop at an uncertain scheduling handoff. The two-row Shorts fixture injects a failed ranking read and verifies a reportable incident.

## 2026-12-24 — Ask Studio title regression

The synthetic editor exposes different strings for its title control and its editable field. The indexer uses the editable field.

## 2026-11-16 — Local archive retrieval pilot & fail-closed DatasetBuilder regressions

- Updated `test_index_integrity.py::test_dataset_builder_rejects_gemini_summary_but_accepts_verbatim`
  to assert fail-closed rejection of raw unlabeled lists, unlabeled `segments` dicts,
  `training_eligible=False` with `youtube_transcript`/`whisper_transcript`,
  contradictory `indexer="gemini"` with `youtube_transcript` (`contradictory_metadata`),
  and explicit speaker attribution on valid verbatim fixtures.
- Added `test_local_archive_retrieval_and_dataset_builder.py` (21 offline synthetic test
  items, WSP 62 compliant `< 800` lines / `<= 50` lines per function, zero private
  paths/transcripts, zero network/ASR):
  - `DatasetBuilder` & `transcript_admission_guard` eligibility/provenance veto order,
    raw list & legacy dict rejection, music-channel exclusion, guest speaker filtering
    with preserved context, untimed `None` timestamp handling, and `process_folder`
    rejection/corrupt-JSON accounting.
  - `LocalArchiveRetrievalPilot` `<= 10` record hard cap (`ValueError` on `>10` cap or
    strict list, bounded truncation on directory scan), known-answer & stopword/OOV
    adversarial not-found queries (including multi-term OOV L2-attenuation regression)
    across JSON/SRT/VTT/JSONL/JSON3/TXT, `BLOCKED_MISSING_TRANSCRIPT` on
    `scheduler_stub`/`.info.json`/`.mp4` with `subprocess.run` forbidden, genuine vs
    partial vs `ABSENT` (`None`) timestamps, and lexical/CJK fallback.
  - Five dedicated adversarial seam regressions across both `DatasetBuilder` and
    `LocalArchiveRetrievalPilot`: (1) contradictory cross-layer metadata, (2) summaries
    mislabeled as transcripts, (3) missing speakers never inventing `"012"` (preserving
    `"unknown"` / `None`), (4) mixed speakers & `require_verified_speaker` attribution,
    and (5) invalid (`NaN`, `Inf`, `bool`, `"01:99"`, inverted, dangling end) and
    nonmonotonic timestamps (`TIMESTAMP_INVALID` / `TIMESTAMP_NONMONOTONIC` without
    `&t=` deep links).
- Fresh execution evidence (`python -B -m pytest -p no:cacheprovider`):
  - `test_local_archive_retrieval_and_dataset_builder.py` (21) + `test_index_integrity.py` (5): **26 passed**
  - `test_shorts_indexing_pass.py` + `test_action_surface.py` + `test_indexer_scheduler_order.py`: **32 passed**
  - `modules/ai_intelligence/video_indexer/tests/ -m "not integration" -q`: **178 passed, 13 deselected**
- Scope boundary: offline synthetic unit validation only (code-seam proofs kept separate
  from direct archive file inspection); merge/deployment (pending) and blocked model
  training / verbatim archive transcription remain separate gates. WSP 00/5/6/22/50/62/84/97.

## 2026-11-07 — No unattended paid enrichment after Studio indexing

Extend the existing actual-cycle test with key-absent/key-present cases, a
synthetic credential sentinel and a forbidden direct analyzer constructor.
Assert that neither analyzer nor enrichment persistence runs, browser-pass
summaries retain three indexed results, and `gemini_analysis` remains an empty
mapping for compatibility. The new cases against old source yield **1 failed,
1 passed**: the key-present case detects the unwanted constructor despite the
old cycle's exception handler. No production credential or provider call is used.

The corrected selection of `test_shorts_indexing_pass.py`, `test_action_surface.py`
and `test_indexer_scheduler_order.py` yields **32 passed** offline. Existing
adapter checks and source-text phase-order assertions are retained; they are
not end-to-end browser or scheduler acceptance. No video-capable shared routing,
live indexing, merge or deployment follows from this receipt. WSP00/5/6/22/50/77/97.

The same selection is connected to the existing `youtube-selected-batch` job.
Its XML check requires exactly 32 cases, no failures/errors/skips and the
key-present regression; the existing artifact action retains the result. The
CI-style command also passes 32 locally; hosted execution remains separate.

The first PR head passed the hosted 32-case selection and exposed two stale
backend-manifest bindings in general CI. The existing generator changes only
this source hash, preserving all 1,485 runtime members; both canonical digest
pins are refreshed without changing their assertions. Independent source review
accepted the supplement. After generation and staging finished, all eight
`scripts/tests/test_generate_reddog_backend_manifest.py` cases passed locally.
An earlier overlapping generation/test run is not acceptance evidence.

## 2026-10-22 - Omitted language and real factory compatibility

Added nine real-factory construction cases: omitted multilingual and `.en`
defaults, explicit English/Japanese/auto-detection, and `.en` rejection of
explicit `None`/Japanese or an invalid code. Temporary output directories isolate
transcript storage; model initialization is patched to fail if invoked and asserted unused.
Before the fix, the initial 13-case analyzer run reproduced two `.en` omission
failures (11 passed). After the fix, all 14 analyzer language cases and seven existing
voice language/offset cases pass: **21 passed, 0 failed**. Existing mocked
Japanese/mixed/unknown conversion and local-file forwarding cases remain intact.
This is local constructor/mock validation, not real ASR or native-worker evidence.
WSP00/5/6/11/22/77/84/97.

## 2026-09-21 - Audio language and timestamp regressions

Five offline tests pass: batch language/output forwarding; Japanese, mixed
and unknown evidence labels; preserved chunk offsets; local-file language
forwarding. Uses fake extractor, model and metadata response; no live requests.
**WSP Compliance**: WSP 34 (Test Documentation), WSP 22 (Change Log)

## 2026-09-22 - Pre-merge full module run

- `python -m pytest modules/ai_intelligence/video_indexer/tests -q --tb=short`
  with isolated pytest, pytest-asyncio, dotenv, Selenium and requests dependencies:
  **142 passed, 13 skipped**.
- Added nested-cycle-failure and legacy Gemini exclusion coverage. Browser mock
  responses now arrive after input; stale static response fixtures no longer
  contradict the new guard. Registry routing tests use explicit content types.
- Live authenticated browser indexing is not covered by this mock/unit result.

## 2026-09-21 - VIDEO_INDEX_PORTFOLIO_INTEGRITY

- Added a retained-response regression: an answer visible before submit is
  ignored until a different response arrives.
- Added per-video identity/provenance, duplicate-response digest, semantic
  training-exclusion, and Gemini enrichment-merge tests.
- Updated action-surface coverage for channel, portfolio, and bounded-daemon IDs;
  portfolio grouping proves Chrome receives Move2Japan/UnDaoDu while Edge
  receives FoundUps.
- Fixed the four previously documented parse-only `_pattern_memory`
  `AttributeError` paths by making the optional memory lookup defensive.
- Local full pytest run was blocked because pytest is absent. Direct equivalent
  integrity checks and `py_compile` passed; live Studio DOM remains an operator
  proof requiring authenticated Chrome 9222 and Edge 9223 sessions.

## 2026-06-17 - STUDIO_ASK_GEMINI_READINESS_RETRY_PHASE1 (heartbeat + no-hang budget + content_category normalize/preserve) [updates #836] (Worker-Lane SSREADY-POLISH)

### Test Run
- **Command**: `python -m pytest modules/ai_intelligence/video_indexer/tests/ -q`
- **Result**: 122 passed, 2 skipped, 5 FAILED (all pre-existing, unrelated:
  4x `gemini_video_analyzer.py` `_pattern_memory` AttributeError; 1x
  `stage2_batch_navigation` live-browser test needing signed-in Chrome on 9222).
  None touch `studio_ask_indexer.py`.

### New (mock only - NO live browser; NON-VACUOUS) - test_studio_ask_readiness_polish.py (11 tests)
Reuses the #836 multi-window shadow-DOM mock harness (imported MultiTab / El /
_build_tab / _PollingStreamEl).
- HEARTBEAT: `test_heartbeat_emitted_during_multi_tick_answer_wait` runs the
  answer-capture loop for several real ticks (greeting READY, answer never
  arrives) and asserts a "[STUDIO-ASK] heartbeat:" caplog line carrying the phase
  + "t+Ns/<budget>s". NON-VACUOUS: a probe that neutralizes `_maybe_heartbeat`
  emits ZERO heartbeat lines. Plus `test_maybe_heartbeat_respects_interval_and_emits`
  (interval-gated pure-helper proof).
- NO-HANG BUDGET: `test_tiny_total_budget_times_out_and_never_persists` (budget
  0.0, never-arriving answer) -> `success=False`, `error="ask_studio_timeout"`,
  `save_index` call_count == 0. `test_answer_capture_budget_caps_scrape_loop`
  (small nonzero budget exercises the answer-capture-phase guard).
  `test_total_budget_does_not_break_happy_path` (ample budget -> still succeeds +
  parses). NON-VACUOUS: pre-polish the same never-arriving-answer stream produced
  `ask_studio_no_answer`, never `ask_studio_timeout`.
- CONTENT_CATEGORY NORMALIZE/PRESERVE:
  `test_normalize_maps_rich_label_and_preserves_raw` ("Educational Philosophy &
  Future Trends" -> educational + raw preserved),
  `test_normalize_exact_enum_passes_through` (personal_vlog passes through),
  `test_normalize_nonsense_maps_to_other_preserving_raw` (other + raw kept),
  `test_normalize_keyword_map_each_bucket` (per-bucket map + None/non-str -> other),
  `test_rich_category_surfaces_on_askresult_and_persisted_index` (raw surfaces on
  AskResult AND persisted index metadata), `test_askresult_default_raw_is_none`.
  NON-VACUOUS: pre-polish a non-enum label was coerced to "other" and DISCARDED.
- All prior #836 readiness tests still pass (18/18; 107/107 across all studio_ask
  test files incl. the 11 new polish tests).

## 2026-06-17 - STUDIO_ASK_GEMINI_READINESS_RETRY_PHASE1 (zero-state SUGGESTION-variant fix) [updates #836]

### Test Run
- **Command**: `python -m pytest modules/ai_intelligence/video_indexer/ -q`
- **Result**: 111 passed, 2 skipped, 5 FAILED (all pre-existing, unrelated:
  4x `gemini_video_analyzer.py` `_pattern_memory` AttributeError; 1x
  `stage2_batch_navigation` live-browser test needing signed-in Chrome on 9222).
  None touch `studio_ask_indexer.py`.

### New (mock only - NO live browser; NON-VACUOUS)
Added to `test_studio_ask_gemini_readiness.py` (now 18 tests). New `MultiTab`
polling-stream element `_PollingStreamEl` returns the ZERO-STATE for the first N
reads, then the real JSON answer (mocks the live "zero-state stable at +6s, real
answer streams ~30s later" timing).
- (a) `test_zero_state_then_json_answer_captures_json_not_zero_state`: the
  zero-state suggestion variant for the first 3 polls THEN the JSON answer ->
  capture returns the JSON answer (content_category=educational, topics
  alpha/beta), NOT the suggestion chips. NON-VACUOUS: pre-fix the chips stabilized
  at +6s and were saved (topics=[] category=other).
- (b) `test_zero_state_suggestion_only_whole_timeout_fails_closed_no_persist`: the
  EXACT 106-char suggestion stream ("A/B Testing Guide / Hello, UnDaoDu / Suggest
  new video ideas / Summarize my channel performance / More suggestions") for the
  WHOLE timeout -> fail closed `ask_studio_no_answer`, `save_index` call_count==0.
- `test_zero_state_markers_cover_suggestion_variant`: the extended
  `ZERO_STATE_MARKERS` catch every chip phrase + the channel greeting; the variant
  is `_is_zero_state` True and `_is_real_answer` False.
- `test_is_real_answer_gate_json_vs_short_prose`: JSON block OR >=400-char prose is
  a real answer; a short remainder / "" is not.
- (c) All prior #836 readiness/retry/strip tests still pass (18/18 here; 75/75
  across all studio_ask test files).

## 2026-06-17 - STUDIO_ASK_GEMINI_READINESS_RETRY_PHASE1

### Test Run
- **Command**: `python -m pytest modules/ai_intelligence/video_indexer/tests/ -q`
- **Result**: 107 passed, 2 skipped, 5 FAILED (all pre-existing, unrelated:
  4x `gemini_video_analyzer.py` `_pattern_memory` AttributeError; 1x
  `stage2_batch_navigation` live-browser test needing signed-in Chrome on 9222).
  None touch `studio_ask_indexer.py`.

### New / Changed (mock only - NO live browser; NON-VACUOUS)
- NEW `test_studio_ask_gemini_readiness.py` (14 tests). Multi-window mock driver
  (`MultiTab`) with per-tab shadow `deep_map`, `current_window_handle`,
  `window_handles`, `switch_to.new_window/window`, `close`, `execute_cdp_cmd`.
  Proves: readiness gate blocks typing on a BLANK panel; new-tab retry opens a
  new tab AND closes the old blank tab then proceeds on attempt 2; never-loads ->
  `gemini_did_not_load` + no persist; `_extract_answer` strips
  disclaimer/processing/echo and does NOT zero on the persistent greeting
  (non-vacuous: the RAW stream the pre-fix scraper returned DOES contain the
  disclaimer); fail-closed on boilerplate-only -> `ask_studio_no_answer` + no
  persist; stealth CDP hook registered per tab; LAST qualifying JSON block wins;
  tab cleanup keeps only the active answer tab.
- Updated to the new contract: `test_response_timeout_fails_closed`
  (`gemini_did_not_load`), `test_zero_state_not_scraped_as_answer`
  (`ask_studio_no_answer`), `test_channel_prompt_threaded_into_ask` ->
  `test_primary_prompt_names_the_specific_video`.
- #825/#827/#833 behavior tests (single submit, target/channel fail-closed,
  shadow finder) all still green.

## 2026-06-17 - STUDIO_ASK_SHADOW_DOM_SELECTORS_PHASE1

### Test Run
- **Command**: `python -m pytest modules/ai_intelligence/video_indexer/tests/ -q`
- **Result**: 90 passed, 2 skipped, 8 FAILED (all pre-existing, unrelated:
  4x `gemini_video_analyzer.py` `_pattern_memory` AttributeError; 4x live-browser
  integration/stage tests needing a signed-in Chrome on 9222 - "Chrome not
  running on port 9222" / "Expected 10 videos, got 0"). None touch
  `studio_ask_indexer.py` or the new shadow-DOM files.
- New `test_studio_ask_shadow_dom.py`: 10 passed. Prior #825/#827 suites
  (`test_studio_ask_header.py` + `test_studio_ask_human_input.py` +
  `test_studio_ask_channel_context.py`): 44 passed (unchanged behavior via the
  flat fallback).

### Notes
- `test_studio_ask_shadow_dom.py`: NON-VACUOUS flat-fails/shadow-finds. A
  `ShadowDriver` models a shadow tree where the OLD flat selector is ABSENT
  (`find_element` raises) but the element exists under a shadow root (resolved by
  `execute_script`). The flat path returns None (pre-fix flat-only code fails)
  while the deep finder returns the real element. Covers title + Ask button +
  full primary path + dialog-open-via-children + zero-state-not-scraped +
  wrong/error page fail-closed (#827) + no-persist-on-failure + #825 single
  submit preserved. NON-VACUITY also proven by disabling the deep finder (the
  pre-slice flat-only model) -> both shadow-rooted elements resolve to None/False.

## 2026-06-16 - STUDIO_ASK_HUMAN_INPUT_BEHAVIOR_PHASE1

### Test Run
- **Command**: `python -m pytest modules/ai_intelligence/video_indexer/tests/test_studio_ask_human_input.py modules/ai_intelligence/video_indexer/tests/test_studio_ask_header.py -q`
- **Result**: PASS (14 new + 12 updated = 26 tests)
- **Full module**: 62 passed, 2 skipped, 8 FAILED (all pre-existing, unrelated:
  4x `gemini_video_analyzer.py` `_pattern_memory` AttributeError; 4x live-browser
  integration tests needing a signed-in Chrome on 9222 - the attached Chrome was
  on a Gemini page, `0 videos found`). None touch `studio_ask_indexer.py`.

### Notes
- `test_studio_ask_human_input.py`: NON-VACUOUS single-submit regression. A mock
  contenteditable models submit-on-Enter; asserts EXACTLY 1 submit on a multi-line
  prompt. Old code (`send_keys(ASK_PROMPT)` + Enter) yields 16 submits -> regression
  FAILS on old code. Also covers human_type reuse, Shift+Enter soft newlines,
  wait-for-stabilization scraping, and fail-closed refusal (nothing persisted).
- `test_studio_ask_header.py`: two #817 assertions updated from whole-string
  `send_keys` to char-by-char content (helper `_typed_text`) - reflects the new
  newline-safe typing contract.
- MOCK-ONLY: selectors / real send-button presence / streaming timing are NOT
  live-verified (#817 KNOWN-GAP class); 012 live re-test required.

## 2026-02-06

### Test Run
- **Command**: `python -m pytest modules/ai_intelligence/video_indexer/tests/test_studio_ask_indexer_persistence.py -v`
- **Result**: PASS (1 test)
- **Warnings**:
  - PytestConfigWarning: Unknown config option `asyncio_default_fixture_loop_scope`
  - PytestConfigWarning: Unknown config option `asyncio_mode`
  - Pydantic warning about `<built-in function any>` type

### Notes
- Validates Ask-Gemini JSON persistence path and IndexData conversion.

### Test Run
- **Command**: `python -m pytest modules/ai_intelligence/video_indexer/tests/test_studio_ask_indexer_persistence.py modules/ai_intelligence/video_indexer/tests/test_studio_ask_indexer_signals.py -v`
- **Result**: PASS (3 tests)
- **Warnings**:
  - PytestConfigWarning: Unknown config option `asyncio_default_fixture_loop_scope`
  - PytestConfigWarning: Unknown config option `asyncio_mode`
  - Pydantic warning about `<built-in function any>` type

### Notes
- Validates signal helpers (STOP/REINDEX) and index count telemetry helpers.

## 2026-03-11

### Browser Isolation Fix
- **Change**: Added `group_channels_by_browser()` filter in `studio_ask_indexer.py`
- **Purpose**: Prevent Chrome OOPS on Edge-only channels (antifaFM, FoundUps)
- **Test**: Manual verification of channel grouping
  ```
  CHROME: ['move2japan', 'undaodu']
  EDGE: ['foundups', 'antifafm']
  ```
- **Result**: PASS - Chrome no longer accesses antifaFM/FoundUps channels

### WSP Compliance
- WSP 50: Verified channel registry before modifying indexer
- WSP 72: Browser isolation respects module boundaries
