# YouTube Shorts Scheduler - ROADMAP

## Dual-Pipe 20-Item Scheduling Floor, Declarative Roster & Relative-View RSI — 2026-12-24

Consolidated `0102-ANTIGRAVITY` takeover from `0102-CODEX-PC` (`YT-DAE-DISCOVERY-MEMEX-20261224`), prioritized under **WSP 15 (MPS)**:

| Slice ID | Summary | C | I | D | P | MPS | Priority | Status |
|---|---|---|---|---|---|---|---|---|
| `YT-DAE-S2` | `>= 20` scheduled pipe floor across BOTH `short` (`videos/short`) and `upload` (`videos/upload`) with automatic rotation to Indexing & M2M SEO once `>= 20` are in pipe | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Verified |
| `YT-DAE-S5` | Channel-relative view-distribution RSI (`compute_relative_view_cohort`, top-performer hashtag/topic mining, dual `short`/`upload` Public + Scheduled enhancement & rescheduling; zero hardcoded `< 100` thresholds) | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Verified |
| `YT-DAE-S1` | `1440x920` uncollapsed Studio drawer launch (`_ensure_studio_window_bounds`), studio editor unblock (`KQ7Tq6SeAs4`), and honest `warning` heartbeat on held loops | 3 | 5 | 4 | 5 | **17** | **P0** | Implemented & Live-Verified |
| `YT-DAE-S4` | Ask Studio topic-hashtag + winning-cohort + M2M (`[Ask Studio video index ...]`) description weave and UI-TARS (`ui-tars-1.5-7b`, `YT_SCHEDULER_VERIFY_MODE=wre-tars`) visual editor-field validation | 3 | 5 | 4 | 5 | **17** | **P0** | Implemented & Verified |
| `YT-DAE-S6` | `studio_ask_seo` Title/Description/Chapter SEO audit & composition (`0:00` Long-Form chapters, Shorts `Related Video` cross-linking, High-DPI `innerWidth >= 1320` drawer recovery, and 24h/7d `_rsi_lift_experiments.json` lift ledger) | 4 | 5 | 4 | 4 | **17** | **P0** | Implemented & Live-Verified (`#2606`) |
| `YT-DAE-S7` | Workload-aware scheduling & indexing priority (`_refill_rotation` empty-tier demotion, `30m -> 4h` exponential empty-audit backoff, `YT_SURPLUS_DRAIN_PER_PASS=4`, and `_prioritize_indexing_channels` `3 -> 6` adaptive batch boost) | 3 | 5 | 4 | 5 | **17** | **P0** | Implemented & Live-Verified (`#2607`) |
| `YT-DAE-S8` | Long-Form `upload` Ask Studio timeout scaling (`150s`/`240s`), stale `.ask-pending` orphan recovery, per-video timeout skip cooldown (`1h`), and Studio `"18+ only"` / `"Members only"` / `"Pending"` inventory row qualification | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Live-Verified (`#2608`) |
| `YT-DAE-S9` | Studio `<ytcp-button id="save">` + visible-only dialog wait in `click_save()`, and `[RESTORE]` cross-account Brand-Account Manager split-brain session prevention (`_can_restore_origin_without_account_split`) | 3 | 5 | 4 | 5 | **17** | **P0** | Implemented & Live-Verified (`#2609`) |
| `YT-DAE-S10` | Word-boundary Ask wrong-context detection (`"troops"` vs `"Oops"`), linkless aborted Studio upload draft row pagination/inventory handling (`UnDaoDu` page 7), cross-surface `short`<->`upload` claim coverage (`Move2Japan` `C3N04yW_CSM`), and canonical `long_form_calendar_unqualified` Phase 2 Indexing release | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Live-Verified (`#2609`) |
| `YT-DAE-S11` | Perpetual DAEmon stall auto-rectification (`rectify_safe_studio_stall`, CRITICAL escalation & fix tracking), unified Memex (`youtube_dae_memex.json` horizon & next pickup slot), WSP 15 MPS goal-pivoting spooler (`dae_spool_pilot`), scheduled-first indexing, Ask Studio title/description + Unlisted pre-optimization, 6h–12h complete-channel timeout, and 6-process boot verification schema | 4 | 5 | 5 | 5 | **19** | **P0** | Implemented & Verified |
| `S08-STUDIO-POST` | Direct PC-to-YouTube-Studio Brand-Account DOM uploader (`studio_dom_uploader.py`) bypassing Drive parking for PC Long-Form renders, with exact `CHANNEL_ID` pre-upload gate, SHA-256 duplicate/unknown ledger, sanctioned `OperatorCommandQueue` lease handoff, and independent catalog readback into resident DAEmon `Unlisted` pipe | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Verified |
| `S09B-DAE-FEEDER` | Declarative WSP 15 goal-gated daily content feeder (`video_lab_feeder_policy.py`, `video_lab_daily_feeder.py`, `video_lab_daily_mint`) wiring AntifaFM ~300-song LEGO/clip rotation, UnDaoDu emergence archive, FoundUps/EDUIT cross-archive, and Move2Japan/HornetHunter top-cohort highlights into the YouTube DAE (`us_story_time` declaratively excluded; 1/day lineage ledger) | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Verified |
| `S10-CUTAWAY-FRACTAL-MALL` | Declarative cutaway clip identification (`< 60s` `/videos/upload` + `"clips"` playlist), Studio `"clips"` assignment + `Scheduled -> Unlisted` revert (`-N3r8tKFaio`), `schedule_upload_<id>.json` slot cleanup, `CutawayClipsInventory` B-roll pool, and `fractal_mall_video_facets.v1` projection into `012_architect` Fractal Tile Graph (`0` `Unlisted` leaks into `public_mall`) | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Verified (`#2617`) |
| `S11-DAE-VIDEO-SCHEDULE-SOCIAL-ANNOUNCE` | Direct Studio Video Upload scheduler (`studio_dom_scheduler.py`), `16:9` condensed `0102` mashup daily feeder concatenation (`undaodu` & `foundups` `content_type="upload"` + immediate `Content -> Videos -> Scheduled` placement), and `012` Digital Twin `LinkedIn`/`X`/`Facebook` social announcer handoff | 4 | 5 | 4 | 5 | **18** | **P0** | Implemented & Verified |
| `YT-DAE-S17` | Autonomous per-browser Video Creation Lab DAEmon `PHASE 2.5` hook (`AutoModeratorDAE._execute_video_lab_daily_feeder_phase`, `run_daily_feeder_cycle(browser=...)`, PC source acquisition), Chromium `glic`/non-page target rebinding (`_bind_primary_page_target`), and passive Studio `"Welcome to YouTube Studio"` promo dialog dismissal (`dismiss_passive_studio_promo_dialogs`) | 4 | 5 | 5 | 5 | **19** | **P0** | Implemented & Verified |
| `YT-DAE-S3` | Declarative channel rotation (`Us Story Time` `UCfo9NxwyjAQvaVn3cEjXT4g`, `HornetHunter.com` `UC_lY08knSkEV5FCZj9Xf37A`), `registry_signature()` hot-reload, registry-wide `is_owned_channel()`, and full CLI onboarding | 3 | 4 | 3 | 4 | **14** | **P1** | Implemented & Live-Verified (`#2605`) |

## Coverage and recovery — 2026-12-24

**Blocked Save.** Check for a missing Audience selection on the original draft before submitting. UI-TARS reads only the two radio buttons. The DAE fills a confirmed blank from the channel declaration and verifies both the selection and the enabled Save. Keep conflicts, warnings and uncertain submissions on hold.

**Thumbnail pilot, planned.** Preserve scheduling priority. After the verified booking and index, use the [indexer thumbnail review](../../ai_intelligence/video_indexer/ROADMAP.md#thumbnail-review) when eligible. Keep the original editor owner, check the saved thumbnail on that video, and leave the booking untouched if the thumbnail is unavailable or uncertain.

The operator deployment targets 20 confirmed future Shorts per channel. Its opt-in plan starts in a 20:00–22:00 Tokyo window, projects the varied four-hour cadence onto US Eastern dates and allows at most six new bookings per day per channel. Keep old bookings and reserve uncertain slots. A theoretical six daily slots yield 2,190 opportunities in 2027 per channel. Supply, restrictions and measured channel outcomes determine how many to use.

- Verify the original browser, owner, visibility, notice and editor before edits. Check exact saved fields and time after Save. Do not replay unknown outcomes.
- Prefer eligible Unlisted work on the most depleted calendars. Unknown inventory needs an observation. If none is eligible, evaluate existing permitted recovery separately. Never change a public video's visibility merely because of low reach.
- Qualify the full operator-only Ask preparation and notice-review path on a clean release before promotion. Keep editorial review separate from a monetization appeal. No automatic attestation or appeal follows a text edit.
- Measure eligible supply, confirmed slots, time to the next eligible booking and remaining unknowns. Check DST, clock rollover, channel mixtures and stored work on restart.

## Pre-save audit follow-through — 2026-11-10

Source now adds metadata completeness and observed audience checks to the existing
detail scheduling guard. Incomplete metadata repairs consume matched existing
analysis; content-list entry uses detail inspection, and legacy inline Save is
blocked. See the [audit skill](skillz/youtube-presave-audit/SKILL.md).
Remaining live qualification: native audience selectors on each configured channel,
Us Story Time's exact native-ID policy, current AntifaFM fields and evidence-bound
metadata application, structured UI-TARS audience diagnostics, and independent
persisted schedule readback. Permission-page failures remain a separate access
issue. The 60-second browser-wide manual takeover and shared router lanes below
are not completed by this change.

## Repair work list — 2026-11-07

This dated list supersedes older readiness shorthand below for the current
repair. It records dependencies, not runtime admission. The [YouTube DAE
checkpoint](../../communication/livechat/README.md#youtube-dae-repair-checkpoint--2026-11-07)
separates installed PR2314 source from pending restart and semantic live proof.

1. **Manual takeover — SPECIFIED_NOT_IMPLEMENTED.** Wait at least 60 seconds
   before a passive recheck of the same action/page. While yielded, preserve the
   draft and prohibit Escape, refresh, other videos/channels, fallback writers,
   audits and origin restoration. After a started or unknown Save, never retry
   the writer. Extend the existing DOM/CPS/scheduler/launch owners and propagate
   yield to continuous and DAE callers; keep takeover separate from STOP.
   Source gaps at `fa7d487f3`: workflow catches dismiss dialogs; batch loops
   continue; audit/restore ignore takeover; outer owners may start another phase.
   Current detail snapshots watch title/description, while inline snapshots
   bind popup/row identity; manual date/time changes need explicit coverage.
   Existing empty-channel cooldown is not human inactivity detection. Acceptance
   must cover the 60-second boundary, continued manual edits, no navigation or
   retry after unknown submission, prompt preservation and STOP/cancellation.
2. **Foundups YUMORI song metadata — SPECIFIED_NOT_IMPLEMENTED.** Use existing
   per-video evidence to identify the song and prepare accurate metadata before
   scheduling, including `#YUMORIme` and `https://music.YUMORI.me/`. Preserve
   manual drafts and existing policy, identity and saved-state gates. Missing
   evidence cannot become invented song details or blanket campaign tagging.
3. **Studio indexing cost boundary — offline validated; merge/deployment pending.**
   At this baseline, `video_indexer/src/studio_ask_indexer.py:2871` starts a
   separate direct Gemini API enrichment pass when new indexes and a configured
   key exist. The candidate removes only that unattended paid pass, retaining
   browser Studio Ask results and the compatible empty `gemini_analysis` field.
   The [scoped offline selection](../../ai_intelligence/video_indexer/tests/TestModLog.md#2026-11-07--no-unattended-paid-enrichment-after-studio-indexing)
   passes 32; the key-presence regression fails on old source. This is not a
   video-capable router implementation or installed-runtime proof.
4. **Shared AI router migration audit — SPECIFIED_NOT_IMPLEMENTED.** 012 requires
   AI calls to use the existing shared router. Inventory direct provider calls
   before migration and preserve capability, cost and authority controls. The
   current [YouTube gateway owner](../../ai_intelligence/ai_gateway/src/youtube_model_routing.py)
   supports only `comments`/`livechat` and `assess`/`write`/`review`; it does not
   establish video analysis capability. See the [indexer boundary](../../ai_intelligence/video_indexer/README.md#studio-indexing-cost-and-routing-boundary--2026-11-07).
5. **Operational qualification — pending.** Pass scoped offline acceptance and
   required repository checks before installing each change. Then separately
   observe an authorized fresh daemon, same-page takeover behavior and correct
   persisted/delivered results. Preserve all uncertain comment/schedule records.
   LM Link disable was acknowledged; 36 passive samples over 36 seconds found
   no connector while the GUI remained present. This bounded observation is not
   model availability proof or qualification across a later restart.

## Current reconciliation — 2026-10-22

PR1860: qualify the existing selected-batch route and connected offline CI,
then converge to main. Preserve dated audits as historical evidence. Remaining
operational acceptance: authorized host/browser qualification, independently
verified saved schedules, and the existing recent-clip discovery owner.
Offline source tests do not establish live scheduling or native RSI.

> **0102 Pickup Point**: Full WRE stack validated manually. Ready for Selenium automation.

## Current Status: V0.8.9 (2026-01-18)

✅ **Full Cake in Production Orchestrator (Validated)**
- Production chain executes: index (stub default) → (optional) index-informed title → description weave → schedule → dialog Done/Save → page Save
- Selector hardening applied for dense schedule UI (date/time/timezone cluster)
- Launcher stabilized against session-restore multi-tab focus drift

---

## Phase 1: Layer-by-Layer Selenium Tests (CURRENT)

### Sprint 1.1: Layer Tests with Visual Validation

Each layer gets its own test file with two modes:
1. **Visual Mode**: Browser subagent validates DOM (initial verification)  
2. **Selenium Mode**: Pure DOM automation (production speed)

| Layer | Test File | Visual | Selenium |
|-------|-----------|--------|----------|
| L0 | `test_layer0_entry.py` | ⬜ TODO | ⬜ TODO |
| L1 | `test_layer1_visibility.py` | ✅ Verified | ⬜ TODO |
| L2 | `test_layer2_date.py` | ✅ Verified | ⬜ TODO |
| L3 | `test_layer3_time.py` | ✅ Verified | ⬜ TODO |
| L4 | `test_layer4_done.py` | ✅ Verified | ⬜ TODO |
| L5.1 | `test_layer5_related.py` | ⚠️ Selector issue | ⬜ TODO |
| L5.2 | `test_layer5_select.py` | ⚠️ Top-left fix | ⬜ TODO |
| L5.3 | `test_layer5_save.py` | ✅ Verified | ⬜ TODO |
| L5.4 | `test_layer5_return.py` | ✅ Verified | ⬜ TODO |
| L5.5 | `test_layer5_refresh.py` | ✅ Verified | ⬜ TODO |

### Sprint 1.2: Known Issues

**L5.1-5.2 Related Video Selection:**
- [ ] Fix: Select first thumbnail (top-left), not arbitrary position
- [ ] Add: Search feature support for related video
- [ ] Selector: Need reliable DOM path for video grid

### Sprint 1.3: Schedule → DBA (PatternMemory) Logging (NEW)
- [x] Record successful schedule events to the existing WRE SQLite DBA (`wre_core/data/pattern_memory.db`)
  - Skill name: `youtube_shorts_scheduler_schedule`
  - Fields: channel_id, video_id, date_str, time_str, details (readback, selectors)
- [ ] Add a minimal query/status command (read-only) to summarize recent schedule outcomes (future)

### Sprint 1.4: Schedule → Index Weave (NEXT)
- [x] Weave into `modules/ai_intelligence/video_indexer` + `memory/video_index/`
  - Best-effort index creation via Gemini Tier 1 when index JSON is missing
  - Append `0102 DIGITAL TWIN INDEX v1` JSON block into YouTube description (cloud memory)
  - Update local index JSON with `scheduling` + `description_sync` after successful schedule
  - Do NOT block scheduling on indexing failures (Occam layering)
  - Toggle: `YT_SCHEDULER_INDEX_WEAVE_ENABLED=false` to disable
- [ ] Index utility routing (POC)
  - 012 voice → Digital Twin memory
  - music/video → RavingANTIFA or faceless-video pipeline (module in development)

---

## Phase 2: Layer Linking (WRE Loop)

### Sprint 2.1: Sequential Layer Chain
```python
def run_scheduling_chain(video_index: int = 0):
    """Execute L0-L5.5 as atomic unit."""
    l0_entry()        # Select video from list
    l1_visibility()   # Open dialog
    l2_date(date)     # Set date
    l3_time(time)     # Set time
    l4_done()         # Confirm
    l5_related()      # Set related video
    l5_save()         # Save changes
    l5_return()       # Back to list
    l5_refresh()      # Refresh (CRITICAL before loop)
```

### Sprint 2.3: Full Cake in Production Orchestrator (COMPLETE)
- [x] Full cake executes via `src/scheduler.py` (no duplicated test selectors):
  - index (stub by default) → index-informed title (optional) → description weave → schedule → dialog Done/Save → page Save
- [x] Page Save selector hardened in `src/dom_automation.py`

### Sprint 2.4: Scheduler Control Plane (COMPLETE)
- [x] Centralize scheduler switches under YouTube Controls in `main.py`
- [x] Add **content-type selector placeholder** (`YT_SCHEDULER_CONTENT_TYPE=shorts|videos`)
  - `videos` remains a placeholder until the “Videos list” DOM selectors are implemented (next layer after Shorts stability)

### Sprint 2.2: Recursive Loop
```python
def run_batch_scheduling(max_videos: int = 8):
    """Process all unlisted videos in queue."""
    for i in range(max_videos):
        if not has_unlisted_videos():
            break
        run_scheduling_chain(i)
        log(f"Scheduled video {i+1}/{max_videos}")
```

---

## Phase 3: DAE Integration (Self-Monitoring)

### Sprint 3.1: YouTubeShortsSchedulerDAE
- [ ] Create `dae_orchestrator.py` following WSP 27/80 pattern
- [ ] 4-phase DAE: SENSE → PROCESS → ACT → LEARN
- [ ] Pattern memory integration for error recovery
- [ ] AI Overseer gate registration

### Sprint 3.2: Self-Improvement Loop
- [ ] Error detection and retry logic per layer
- [ ] Screenshot capture on failure for WRE training
- [ ] DOM selector auto-healing (fallback chains)

---

## DOM Selector Reference (L0-L5)

```
L0  Entry:        click(video_row[0]) → edit page
L1  Visibility:   //button[contains(@aria-label,'visibility')]
L1.1 Expand:      //button[contains(@aria-label,'expand')]
L2  Date:         //input[contains(@aria-label,'Date')]
L3  Time:         //input[contains(@aria-label,'time')]
L4  Done:         //button[.//span[text()='Done']]
L5.1 Related:     ytcp-dropdown-trigger (index 1)
L5.2 Select:      video-grid thumbnail[0] ← NEEDS FIX
L5.3 Save:        button#save-button
L5.4 Return:      #back-button
L5.5 Refresh:     F5 key
```

## Current Studio Scheduling DOM (0102-proven)

The date/time fields are not always aria-labeled inputs until clicked. Current stable paths:

- Date trigger text: `ytcp-text-dropdown-trigger#datepicker-trigger div.left-container`
- Date picker input: `ytcp-date-picker tp-yt-paper-dialog#dialog input.tp-yt-paper-input`
- Time input: `ytcp-form-input-container#time-of-day-container input.tp-yt-paper-input`

---

## Acceptance Criteria

| Phase | Criteria |
|-------|----------|
| Phase 1 | Each layer test passes independently |
| Phase 2 | Full chain executes 3+ videos without error |
| Phase 3 | DAE runs autonomously for 1 hour with recovery |

---

## Dependencies

- Chrome with remote debugging (port 9222)
- Selenium WebDriver
- WSP 27/80 DAE patterns
- AI Overseer (optional, for gating)

---

## `YT-DAE-MODULARITY-20261228` — Reconciled Inventory & WSP 15 Decomposition Sequence

Baseline `d358eaa03` -> `origin/main` `3aec49c83436315f4b9561ebeea0c83bb344cbe7` (post-`YT-DAE-S21c`, PR #2636).
Reconciled across all 13 YouTube DAE modules (698 tracked `.py`, 322 non-test prod `.py`): **11** prod files `>= 1500` LOC (7 top-level core candidates + 3 omitted `d358` files + `comment_engagement_dae.py` newly crossed in S19–S21b). **0** `wsp_62_exemptions.yaml` files exist across those modules (no manufactured exemptions).

| Slice | Target | LOC (`3aec49c834`) | WSP 15 / Status |
|---|---|---:|---|
| **S01** | `dom_automation.py` -> `dom_earnings_appeal.py` (`StudioEarningsAppealMixin`) + `PHASE_6_RSI_CORRECTION` (`actionable_audit_handoff.py`) | 4,761 -> 4,428 (-333) | **P1 / IN REVIEW** (rebased onto `f133e1dd78`; distinct-reviewer & revision gate hardened) |
| S02 | `dom_automation.py` schedule picker / cycle break (`reschedule_open_set_save -> content_page_scheduler`) | 4,428 | Queued (breaks 3 lazy cycles) |
| **S03** | `studio_ask_indexer.py` -> `studio_ask_parsing.py` (`695`L) + `studio_ask_reframe_runner.py` (`449`L) + `studio_indexing_cycle.py` (`586`L) (`YT-BLOOD-S03` `#2648`) | 4,229 -> 2,487 (-1,742) | **`MERGED_VERIFIED_MAIN` (`97b5937080`)** |
| S04 | `scheduler.py` public `VideoIndexerService` contract (remove 5 private `StudioAskIndexer` reach-ins) | 2,090 | Queued (breaks 5 lazy cycles) |
| S05 | Post-S21c `video_comments` (`intelligent_reply_generator.py` 2,974, `comment_processor.py` 1,920, `comment_engagement_dae.py` 1,635) & `livechat` (`multi_channel_coordinator.py` 1,708, `message_processor.py` 1,527) | — | Queued (`dae_vitals.py` 1,651->928 `#2646`, `no_quota_stream_checker.py` 1,537->1,338 `#2640`, `youtube_menu.py` 1,515->963 `#2648` already `MERGED_VERIFIED_MAIN`; `Blood v0.0.26` Pilots #1–#5 live) |
| S06 | `auto_moderator_dae.py` (3,122 -> `studio_browser_helpers.py` / `video_lab_phase_runner.py` / `youtube_dae_heartbeat.py`) & `scripts/launch.py` (2,112) | 3,122 / 2,112 | Queued (requires AST-harness coordination) |

## Last Updated

**V0.8.10** (2026-12-28): `YT-DAE-MODULARITY-20261228` S01 extracted `StudioEarningsAppealMixin` (`dom_earnings_appeal.py`) from `dom_automation.py` (4,761 -> 4,428 LOC) with full signature and behavior parity.
