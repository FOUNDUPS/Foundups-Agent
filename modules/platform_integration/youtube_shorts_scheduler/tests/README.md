## 2026-12-27 - Multi-channel LIVE mashups & dynamic dual-pipe pivot (`YT-DAE-S18`, offline)

`test_s18_multi_channel_live_mashups.py` verifies YouTube Data API v3 completed `was_live` stream catalog harvesting (`live_stream_harvester`) and Phase 2 `get_priority_historical_unindexed_video_ids` indexing injection across `FoundUps`, `UnDaoDu`, `Move2Japan`, and `antifaFM`; declarative `excluded_source_ids` (`CX4oJw_IL6A`), `exclude_keywords` (`"hentai"` on `FoundUps`), and hornet/suzumebachi routing to `HornetHunter`; dynamic dual-pipe (`upload` <-> `short`) deficit pivoting (`resolve_dynamic_content_type`); first-party Creator YouTube Studio `Options (⋮) -> Download` fallback (`export_own_video_via_studio_dom`) when anonymous `yt-dlp` hits an authentication challenge; and FFmpeg-verified multi-LIVE `1280x720` `16:9` chronicle mashup rendering (`condense_multi_source_chronicle` + `execute_daily_channel_mint`) with channel-branded `PART 1` / `PART 2` cards and multi-source attribution.

## 2026-12-27 - Video Creation Lab DAEmon wiring & Chrome/Edge hold repairs (`YT-DAE-S17`, offline)

`test_s17_video_lab_daemon_and_holds.py` verifies browser-scoped `run_daily_feeder_cycle(browser="chrome" | "edge")` channel filtering, PC source acquisition, and per-channel exception isolation; `AutoModeratorDAE._execute_video_lab_daily_feeder_phase` lock discipline without `_active_studio` lease self-deadlock; `_bind_primary_page_target` switching off Chromium `gemini.google.com/glic` non-page targets; `rectify_safe_studio_stall` dismissal of passive `"Welcome to YouTube Studio"` promo modals while retaining real `012` drafts; `upload_video_via_studio_dom` `/comments/inbox` fallback & pre-transfer lease release; and `refresh_all_channels_memex` `video_lab_daily_mint` queue projection.

## 2026-12-26 - Direct Studio Video Upload scheduler & `16:9` `0102` mashup feeder (`S11`, offline)

`test_studio_dom_scheduler_and_upload_feeder.py` verifies `schedule_video_via_studio_dom` lease acquisition, Brand-Account alignment, bounded `scheduling_channel_busy` lock retry, independent saved-slot readback, fail-closed foreign-lease / `editor_hold` retention, `clear_cutaway_scheduling_hold`, and `execute_daily_channel_mint` `1280x720` `16:9` condensed `0102` mashup FFmpeg rendering + Studio upload + immediate scheduling + `LinkedIn`/`X`/`Facebook` social announcer handoff.

## 2026-12-26 - Cutaway clip classifier, `"clips"` playlist organizer & B-roll feeder (`S10`, offline)

`test_cutaway_clips_and_playlist.py` verifies `< 60s` & `"clips"` playlist cutaway classification, atomic `reconcile_unscheduled_upload_slot` cleanup of `schedule_upload_<channel_id>.json`, synthetic Studio DOM `"clips"` checkbox + `#first-container-expand-button` `Scheduled -> Unlisted` revert + reload readback + DAE lease release, fail-closed Brand-Account `CHANNEL_ID` mismatch refusal, and `discover_channel_mint_candidate` primary-source exclusion + `CutawayClipsInventory.select_cutaway_media_paths` B-roll selection.

## 2026-12-25 - Declarative WSP 15 daily content feeder (`S09B`, offline)

`test_video_lab_daily_feeder.py` verifies declarative exclusion of `us_story_time` and `made_for_kids: true` channels (preserving `channel_complete_timeout`), `antifafm` non-repeating song rotation + 1/day `DailyFeederLedger` quota, `foundups` cross-archive `EDUIT`/`eSingularity` candidate discovery from `undaodu`, `move2japan` top-cohort selection with hornet/nature subchannel routing to `hornethunter`, `Unlisted`-only `uploader_fn` handoff, and WSP 15 `MPS=16` (`unlisted_buffer_depleted`) vs `MPS=12` (`daily_goal_gated_mint`) prioritization.

## 2026-12-25 - Direct PC-to-Studio Brand-Account DOM uploader (offline)

`test_studio_dom_uploader.py` verifies `src.studio_dom_uploader.upload_video_via_studio_dom` offline using synthetic Studio DOM and `OperatorCommandQueue` fixtures: exact Brand-Account `CHANNEL_ID` gating before `<input type="file">`, SHA-256 duplicate prevention and durable `unknown` locks on interrupted transfers, `<`/`>` and public-visibility policy gates, independent catalog readback, and sanctioned DAEmon lease release.

## 2026-11-16 - Bounded unlisted preview (offline)

`test_reschedule_planner.py` retains the legacy rebalance cases and adds the
pure finite-window preview contract: exact-ID/top-bottom topic diversity,
evidence/hold/source exclusions, duplicate conflicts, complete/fresh observation
gates, active/unknown live state, operator editing, deterministic offsets, UTC
collision spacing, Studio-local day caps, DST folds and audience conversion.
Effect-denial controls forbid file/network/reservation effects after timezone
data loading. No native publisher integration or browser qualification is claimed.

Observed: 55 planner cases and 102 combined planner/calendar-reservation/peak
cases pass. The seven legacy long-form timezone tests also fail on the unchanged
base planner (empty allocation); retained separately as a baseline failure, not
silently skipped or reported as passing.

## Offline visual-harness caller controls

The four `test_visual_harness_*` cases in `test_layer3_schedule.py` use a fake
runner, synthetic readback and a native import guard for the scheduler parent,
`pytz` and model packages. The production DOM constructor loads only on manual
use, so collection does not require the full scheduler's dependencies. Run them with
`python -m pytest modules/platform_integration/youtube_shorts_scheduler/tests/test_layer3_schedule.py -k visual_harness --import-mode=importlib`.
They never attach Chrome or call UI-TARS. The separate manual `--wre-tars` path
stops after any failed verification and exits nonzero for an absent, empty, failed
or inconsistent summary. Its date/time value assertion is DOM evidence;
the earlier visual checks only localize described targets. These checks do not
prove a saved or published schedule.

## 2026-11-10 — Native request inventory inspection

The sealed calendar suite retains all 233 previous cases and adds 50 controls.
Real disposable queue bytes stay unchanged during inspection, including unseen,
expired, access-blocked, verification-handoff and widened-scope requests. The
actual launcher exits before claim/finish or scheduling. Diagnostics keep only
bounded counts, flags and reason codes; tests reject titles/IDs/URLs in that data.
The inventory suite retains its 102 cases. Pagination tests bind the qualified
page witness, require a single observed-control click and changed rows, and refuse
scope drift before clicking. No real browser, account, model, network or provider
action occurs in these tests.

## 2026-11-10 — Frozen stream browser access

`test_remote_cli.py` exercises `verify_schedule_target_access` with synthetic
Studio observations. A verified receipt requires the exact native channel,
parent video edit URL, detail fields and observed permission. Oops, missing
observations and mismatched identities block that candidate. A verification
handoff propagates to the browser owner. The helper observes the supplied
driver after the caller navigates under its browser lock. Port preferences
only order candidates. The fixture covers source behavior and leaves live
Studio qualification separate.

## 2026-11-10 — Pre-save audit and audience configuration

The existing protected directives runner selects114 cases, including48 new
pre-save audit/configuration controls. Synthetic drafts exercise actual preparation
and Save owners: metadata completeness, eligible analysis reuse, observed audience,
late changes, exact identity, invalid/DST slots and detail-owner handoff. Thirteen
configuration cases cover native-ID Yes/No without enabling channels, invalid or
conflicting configuration with zero writes, and registry audience round trips.
All66 prior directive/upload controls remain. No browser/model/public action occurs.

## 2026-11-05 — Native visibility readiness regression

The same four-file private-directive consumer selection now passes66 controls
(retained60 plus six readiness cases). Actual `open_visibility_dialog` uses a
synthetic driver: the existing visible native schedule radio and prior named/
legacy paths pass; hidden, stale or absent native controls alone remain unready. The regression
first failed only the native-radio case on the previous source. The existing
qualified replay uses fixed credential-free children, private paths and effect
denials; no real browser, Audience decision or schedule is exercised.

## 2026-11-01 — Private operator directive consumers

The fixed four-module consumer selection passed60 cases:19 detail/button,
16 real queue claim/reload,9 inline popup and16 Shorts controls. Canonical test
admission classified all four collectable without quarantine exceptions. Minimal
explicit environment, private paths and denied browser/model/network/process
effects were used; no captured JUnit streams or skipped cases.

`test_video_policy_consumers.py` tests late preserve/pause/foreign edits at actual
Save. `test_video_policy_save_readback.py` proves durable unknown retry refusal,
fresh-document metadata readback and no verification from a no-op refresh or a
metadata-only schedule read. `test_video_policy_inline.py` exercises actual popup
submission with strict target association and no fallback after uncertain click.
The fourth module is Shorts `test_operator_upload_policy.py`.

Adjacent185 cases passed: existing selected-batch147, metadata evidence23 and
publisher boundary15. Strict typed DOM fixtures gained the new explicit edit
session contract; valid synthetic native IDs replaced invalid placeholders.
All original assertions and selected-batch case counts remain.

## 2026-10-29 — Qualified scheduled inventory, offline only

`test_scheduled_inventory.py` exercises actual parser/collector and consumer
definitions with synthetic DOM snapshots: useful multi-page slots and qualified
empty; raw parse failures and upload-date rejection; native/URL account mismatch;
extra/missing filters; unknown first/final pagination; repeated pages, limits,
later drift and failed page transitions. Tracker/auditor/CPS/scheduler controls
verify positive reads plus no clean/absence/auto-heal/reset on unknown. Existing
visibility and post-audit breadcrumb tests remain adjacent regressions.
The local selection passed102 cases, zero failures/errors/skips:86 inventory and
consumer controls,9 existing visibility checks and7 breadcrumb controls. Useful
positive repairs use fake writers; no schedule is changed. Explicitly Scheduled
modern date cells/tooltips pass while generic/upload dates and contradictory
slots fail. This does not qualify a live selector or a real saved schedule.

The external local harness clears the child environment to a fixed credential-
free allowlist before source imports, disables dotenv/bytecode/plugin autoload,
denies process/HTTP/socket/SQLite effects and confines writes/registry/temporary
storage outside Git. A timers/tasks-only test loop avoids Windows asyncio's
otherwise real TCP wakeup socketpair. No browser, scheduler service, model or
main.py is started. Synthetic inputs qualify logic, not installed DOM selectors
or live scheduling. Manual browser suites below remain excluded.

## Offline selected-batch closure (2026-10-22)

The CI job `youtube-selected-batch` runs explicit mocked scheduler/adapter and
transcript-language cases using `--import-mode=importlib -p pytest_asyncio.plugin`
with dotenv loading and plugin autoload disabled. No browser/model is started.
`test_remote_cli.py` covers edit identity and visibility, malformed receipts,
partial results, attempted-write budgets, bounded pagination, repeatable preview,
channel-sync suppression and honest description-sync evidence. Other manual
browser suites below are not substituted by these offline checks.

# YouTube Shorts Scheduler - Test Documentation

Remote regression coverage: `test_remote_cli.py` exercises host preflight,
nonpersistent previews, exact recording batches (3/8/13 and 61 across pages),
whole-batch defaults, incomplete receipts and optional limits. It uses fake
browser/model boundaries; no live publication. For combined module runs use
`--import-mode=importlib` to avoid colliding `tests` package names.

> **WSP 34 Compliance**: Test documentation for the youtube_shorts_scheduler module.

## Test Overview

This module contains integration tests for YouTube Studio automation via Selenium.
Tests require a Chrome browser running in debug mode on port 9222.

## Selenium Test Suite (V0.8.x)

| Test File | Description |
|-----------|-------------|
| `test_full_chain.py` | Full cake via production scheduler (index → title → description → schedule → done/save → page save) |
| `test_layer0_entry.py` | Navigate to unlisted, select video |
| `test_layer1_filter.py` | Apply unlisted filter |
| `test_layer2_edit.py` | Open edit page, find visibility |
| `test_layer3_schedule.py` | Visibility → Schedule → date/time → Done |
| `test_layer4_schedule_audit.py` | Scan scheduled list, detect date/time conflicts |

## Quick Run

```bash
# Run the production-aligned full cake test
python -m modules.platform_integration.youtube_shorts_scheduler.tests.test_full_chain --selenium
```

## Key Features (V0.8.x)

### Deterministic 012 Interaction (Occam)
- Production scheduling favors stability in dense UI clusters (date/time/timezone):
  - `scrollIntoView` → delay → `.click()` → delay
  - ActionChains/JS fallbacks only when needed

## Test Modes

### Layer 1 Filter Tests

```bash
# URL-based filter (default, most reliable)
python -m modules.platform_integration.youtube_shorts_scheduler.tests.test_layer1_filter

# URL-first with DOM fallback
python -m modules.platform_integration.youtube_shorts_scheduler.tests.test_layer1_filter --fallback
```

### Layer 3 Schedule Test

```bash
# Full schedule flow (production-aligned DOM automation)
python -m modules.platform_integration.youtube_shorts_scheduler.tests.test_layer3_schedule --selenium
```

### Layer 4 Schedule Audit (Conflicts)

```bash
# Scan scheduled list and report duplicate date/time slots
python -m modules.platform_integration.youtube_shorts_scheduler.tests.test_layer4_schedule_audit --selenium
```

## Prerequisites

1. Chrome running with remote debugging:
   ```bash
   chrome.exe --remote-debugging-port=9222 --user-data-dir="C:\chrome_profile"
   ```

2. Logged into YouTube Studio for the target channel

## Coverage Status (V0.7.0)

| Layer | Component | Status |
|-------|-----------|--------|
| L0 | Entry (navigate + select) | ✅ Selenium |
| L1 | Filter (URL-based) | ✅ Selenium |
| L2 | Edit (visibility section) | ✅ Selenium |
| L2.5 | SKILLz (FFCPLN enhance) | ✅ Selenium |
| L3.1 | Visibility button | ✅ Selenium |
| L3.2 | Schedule expand | ✅ Selenium + 3s wait |
| L3.3 | Date (Ctrl+A + type) | ✅ Selenium |
| L3.4 | Time (Ctrl+A + type) | ✅ Selenium |
| L4 | Done button | ✅ Selenium |
| L5 | Save + Return | ✅ Selenium (page save hardened) |

## DBA Logging (PatternMemory)

On successful scheduling, the production scheduler records an outcome into the existing WRE SQLite DBA:

- **DB**: `modules/infrastructure/wre_core/data/pattern_memory.db`
- **Skill name**: `youtube_shorts_scheduler_schedule`
- **Purpose**: 0102 can recall what was scheduled without rescanning Studio.

## Schedule → Index Weave (Digital Twin)

When `YT_SCHEDULER_INDEX_WEAVE_ENABLED=true` (default), the production scheduler will:

- Ensure an index artifact exists at `memory/video_index/{channel}/{video_id}.json` (Gemini Tier 1 when missing)
- Append a compact `0102 DIGITAL TWIN INDEX v1` JSON block into the video description
- Update the index JSON with `scheduling` + `description_sync` after successful scheduling

## Architecture Decisions

- **ADR-014**: Occam 012 Deterministic Clicks (V0.8.x)
  - Dense schedule UI (date/time/timezone) is prone to mis-targets with Bezier/jitter.
  - Deterministic click cadence reduces drift and improves repeatability.

## Last Updated

- **V0.8.x** (2026-01-18): Production-aligned full cake; deterministic click cadence; page save hardened
# Scheduling pre-save audit controls

`test_presave_audit.py` exercises incomplete metadata, exact channel audience,
unknown/changed controls, late draft changes, valid/invalid schedule intent,
matched evidence repair and the content-row handoff to the detail owner. No live
browser, GPU, model, upload or scheduling operation runs. Existing private-policy
and durable readback controls remain applicable with fully specified draft fixtures.
