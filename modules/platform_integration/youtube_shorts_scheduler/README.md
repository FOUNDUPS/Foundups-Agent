# YouTube Shorts Scheduler

## Multi-Channel Completed LIVE Mashups & Dynamic Dual-Pipe Pivot (`YT-DAE-S18`) — 2026-12-27

`src.video_lab_live_mashup`, `src.video_lab_feeder_policy`, and `src.dae_vitals` wire first-party completed livestream harvesting (`live_stream_harvester.py`), multi-LIVE `16:9` chronicle mashup rendering (`multi_source_chronicle.py`), first-party Creator YouTube Studio `Options (⋮) -> Download` fallback (`export_own_video_via_studio_dom`), and dynamic dual-pipe (`upload` <-> `short`) deficit pivoting across `FoundUps`, `UnDaoDu`, `Move2Japan`, `antifaFM`, and `HornetHunter`:

- **Completed LIVE Discovery & Phase 2 Ask Studio Indexing**: Harvests completed `was_live` broadcasts (`duration >= 600s`) via YouTube Data API v3 into `memory/video_lab/live_streams_catalog.json` and feeds unindexed LIVEs into `get_priority_historical_unindexed_video_ids` (`StudioAskIndexer` `upload` pass) alongside Video Lab candidate discovery.
- **Channel-Appropriate Topic Filtering & Multi-LIVE Mashups**: Mashes `2..3` distinct owned LIVEs (`condense_multi_source_chronicle`, `strip_music=True`, dead-air jump-cuts, channel-branded `PART 1` / `PART 2` cards, `0:00` YouTube chapters, multi-source attribution) while enforcing declarative `excluded_source_ids` (e.g. `CX4oJw_IL6A`), `exclude_keywords` (e.g. `"hentai"` on `FoundUps`), and hornet/suzumebachi routing from `Move2Japan` to `HornetHunter`.
- **Dynamic Dual-Pipe (`upload` <-> `short`) Deficit Auto-Pivot**: Evaluates `supported_content_types` against real 20-video pipe deficits (`resolve_dynamic_content_type`) so channels automatically switch between `16:9` `upload` mashups/MVs and `9:16` `short` cuts as either pipe fills (`us_story_time` remains declaratively disabled under COPPA).

## Autonomous Per-Browser Video Creation Lab DAEmon Integration (`YT-DAE-S17`) — 2026-12-27

`src.video_lab_daily_feeder.run_daily_feeder_cycle(browser="chrome" | "edge", upload_to_studio=True, acquire_missing_pc_video=True)` is invoked autonomously inside `AutoModeratorDAE._browser_engagement_loop` (`PHASE 2.5`) under each browser's lock with `YT_VIDEO_LAB_DAILY_FEEDER_ENABLED=auto` (default in `main.py:monitor_youtube`; default-off `"false"` in offline imports), dynamically turning Video Creation Lab ON when a channel's scheduled pipe (`< 20`) or unlisted reserve (`< min_unlisted_buffer`) needs replenishment and turning it OFF when pipe + reserve are healthy, `unlisted_backlog >= max_unlisted_backlog` (`12`), failure circuit-breaker cooldown is active, or free disk `< min_free_disk_gb` (`8.0 GiB`). Mints 1 non-repeating daily video per eligible channel (`us_story_time` declaratively excluded, `"Highlight"` placeholder titles/hashtags sanitized at mint), acquires uncached owned sources via `acquire_owned_livestream` when needed, uploads as `Unlisted` via `upload_video_via_studio_dom`, schedules via `schedule_video_via_studio_dom`, and queues `012` Digital Twin social announcements.

## Direct Studio Video Upload Scheduling & `16:9` `0102` Mashup Social Handoff (`S11`) — 2026-12-26

`src.studio_dom_scheduler` (`schedule_video_via_studio_dom`) and `src.video_lab_mint_renderer` concatenate `16:9` condensed `0102` mashup creation, direct Studio upload, immediate `Content -> Videos -> Scheduled` placement, and `012` Digital Twin cross-platform social announcements (`LinkedIn`, `X`, `Facebook`) into `src.video_lab_daily_feeder`:

- **`undaodu` & `foundups` `16:9` `0102` Mashup Video Uploads (`content_type="upload"`)**: Declaratively configured in `config/video_lab_feeder_policy.json` to condense non-repeating `600s` livestream windows via `analyze_speech_and_dead_space` + `plan_condensed_acts` + `render_condensed_livestream` (`1280x720`, `-14 LUFS`, `0:00` `Chapters:` woven into description without `#Shorts`).
- **Immediate Post-Upload Scheduling (`schedule_video_via_studio_dom`)**: Chains directly after `upload_video_via_studio_dom` under one unbroken `OperatorCommandQueue.pause_studio` handoff lease, delegating exact `video_ids` to `YouTubeShortsScheduler(..., content_type="upload")` so newly created `0102` mashups never sit unscheduled behind legacy `Unlisted` backlogs and appear immediately in YouTube Studio `Content -> Videos -> Scheduled` for `012` inspection.
- **`012` Digital Twin Social Announcement Queue**: Automatically hands scheduled/uploaded releases to `social_media_orchestrator.src.video_social_announcer.queue_or_dispatch_video_announcement` across `LinkedIn`, `X`, and `Facebook`.

## Cutaway Clip Identification, `"clips"` Playlist Routing & Fractal Mall Inventory (`S10`) — 2026-12-26

`src.cutaway_clip_classifier`, `src.studio_cutaway_dom`, and `src.studio_cutaway_organizer` identify short horizontal building-block clips on `/videos/upload` (declaratively configured under `cutaway_clips` in `config/video_lab_feeder_policy.json`: `< min_standalone_upload_duration_sec` [`60.0s`], `"clips"` playlist membership, or Ask Studio `asset_role == "cutaway_clip"`):

- Assigns reusable building-block clips to YouTube Studio's `"clips"` playlist (`ytcp-video-metadata-playlists`), reverts mistakenly `Scheduled` cutaways (e.g. `19s` `-N3r8tKFaio` on `UnDaoDu`) back to `Unlisted` with independent reload readback, purges the bogus slot from `schedule_upload_<channel_id>.json` (`reconcile_unscheduled_upload_slot`), and places a bounded `OperatorCommandQueue` `set_video_policy` (`scheduling_enabled=False`) hold.
- Registers each clip + its `fractal_mall_video_facets.v1` visual/scene/training cues in `memory/video_lab/cutaway_clips_inventory.json` (`visibility_scope="principal_only"`), excluding cutaways as standalone primary Video Lab sources while supplying local PC-cached B-roll paths for `clip_montage` mashups and `012_architect` Fractal Mall discovery.

## Declarative WSP 15 Goal-Gated Daily Content Feeder (`S09B`) — 2026-12-25

`src.video_lab_feeder_policy` (`config/video_lab_feeder_policy.json`) and `src.video_lab_daily_feeder` wire `headless_video_orchestrator` and `studio_dom_uploader` into the YouTube DAE `WSP 15` spooler (`video_lab_daily_mint`, master-gated by `YT_VIDEO_LAB_DAILY_FEEDER_ENABLED`):

- **Declarative channel profiles (zero hardcoded exclusions)**: `us_story_time` and `shorts.made_for_kids: true` channels resolve `enabled=False` declaratively and enter normal `6h–12h` `channel_complete_timeout`; `antifafm` rotates through all ~300 owned songs via `discover_antifafm_songs` + `AntifaFMSongRotationLedger` (`lego_stepped` / owned `clip_montage`); `undaodu` digests `historical_emergence_targets.json` + archive livestreams; `foundups` cross-mines `foundups` + `undaodu` (`EDUIT` / `eSingularity` / `FoundUps` / `0102`) topics; `move2japan` selects `_rsi_view_cohort.json` top-viewed highlights while routing hornet/nature topics to `hornethunter`.
- **WSP 15 goal-gated priority & 1/day lineage ledger**: Scores `MPS = 16` (`P0`, `unlisted_buffer_depleted`) when `unlisted_backlog < min_unlisted_buffer` and `pipe_deficit > 0`, or `MPS = 12` (`P2`, `daily_goal_gated_mint`) once scheduling and indexing goals settle, bounded by `DailyFeederLedger` (`1/day` per channel + non-repeating segment/song lineage + SHA-256 duplicate refusal) and staged as `Unlisted` via `upload_video_via_studio_dom`.

## Direct PC-to-Studio Brand-Account Upload Seam (`S08-STUDIO-POST`) — 2026-12-25

For PC-rendered Long-Form (`content_type="upload"`) or Short (`content_type="short"`) artifacts targeting Brand-Account channels that share a primary Google login (such as `UnDaoDu` `UCfHM9Fw9HD-NwiS0seD_oIA`, where OAuth token set 1 resolves `Move2Japan`), `src.studio_dom_uploader.upload_video_via_studio_dom(...)` uploads directly from local disk into YouTube Studio without routing multi-hundred-MB Long-Form renders through Google Drive:

- Acquires a sanctioned `OperatorCommandQueue.pause_studio` browser handoff lease (preserving `memory/STOP_YT_AUTOMATION` and resident DAEmon `AutoModeratorDAE` continuity).
- Switches and verifies exact Brand-Account identity (`confirm_index_catalog_channel` + `window.ytcfg.get('CHANNEL_ID') == expected_channel_id`) before touching `<input type="file">`.
- Enforces durable SHA-256 duplicate prevention and `unknown`-outcome retry blocking in `memory/studio_dom_uploads.json`.
- Stages uploads as `Unlisted` by default, verifies independent catalog readback on `/videos/{upload|short}`, returns the tab to a clean Shorts catalog, and releases the handoff lease so the resident DAEmon runs Ask Studio indexing, UI-TARS verification, and 20-item pipe scheduling automatically.

## First test after a stream ends

For an already accepted, pending request, add `--inspect-request` to the native
CLI command below to diagnose Unlisted inventory through the same browser owner.
It reads only that request and returns content-free page checks and match counts.
It does not consume inbox commands, claim a batch, reserve slots or save content.
Expired or terminal requests are not inspectable through this execution entry.
Inspection retains the runtime lease, source/access checks and verification handoff.

An explicit private `recorded_source` and `first_test_only: true` request can
name an ended stream without inventing a live session. The native Agent CLI
accepts `--request-id <id> --browser chrome|edge` after the producer enqueues it.
It consumes only that named command and uses the same host runtime lease as the
DAE. Do not run it beside older processes that do not participate in this lease.

The agent verifies the native parent channel, video and exact observed title,
then reads Shorts filtered to Unlisted. It freezes every exact-title match but
permits only the first ID through the existing calendar and Save owner, with
title/description preserved. Incomplete metadata blocks this test instead of
being rewritten. No alternate Short is attempted when the first is blocked.
All remaining IDs stay held. Save attempts remain unknown; an independent
saved-slot proof and a separately qualified continuation are required before
title variation or the rest of the batch. This is native scheduler execution,
not proof of a registered WRE skill invocation.

## Schedule Shorts from the current stream

The private `schedule_stream_shorts` command uses the confirmed live session at
acceptance. It freezes that channel and stream title, finds all Unlisted Shorts
with that exact title, and claims that fixed batch. This follows 012's title
selection rule; it does not infer native clip lineage from a matching title.
No Short links are required. A stopped daemon or missing confirmed session cannot
accept the command. A later stream or title change cannot redirect it.

The existing browser owner must demonstrate access to the exact source stream.
Before allocating, it reads the channel's complete scheduled calendar and keeps
existing bookings. It uses empty future slots, configured cadence and timezone,
plus durable reservations for uncertain earlier saves. The detail editor audits
metadata, Audience and Studio's displayed date/time/timezone before Save. Missing
or contradictory evidence blocks the batch. It does not enable disabled gates.

Reservations, actual Save attempts and independently verified saved schedules are
separate outcomes. Unknown saves remain protected. After executing a request or
yielding for verification, that browser's DAE loop stays held for operator review;
the supervisor does not silently restart it. The other browser and live chat have
their own owners. Source/offline validation does not establish live Studio access,
calendar timezone semantics, saved delivery or native WRE skill invocation.

Use one installed checkout's canonical tracker directory for live scheduling.
Preview may use disposable/custom storage; live allocation refuses it. The legacy
single-channel `run_shorts_scheduler` live scheduling branch now refuses before
attachment; use the existing primary scheduling owner/private request path.
See [the request contract](../../communication/livechat/docs/VIDEO_POLICY_INTERFACE.md)
and [scheduler interface](INTERFACE.md).

## Scheduling pre-save audit — 2026-11-10

The [audit skill](skillz/youtube-presave-audit/SKILL.md) binds title, description,
Audience and schedule intent to the existing detail Save guard. Missing/date-only
metadata can be repaired from matched existing index evidence; otherwise Save is
blocked. Audience comes from explicit native-ID configuration, with no channel-name
defaults. In the existing runtime `.env`, `YT_MADE_FOR_KIDS_CHANNEL_IDS` and
`YT_NOT_MADE_FOR_KIDS_CHANNEL_IDS` accept comma-separated exact channel IDs.
The registry also supports a literal `shorts.made_for_kids` boolean. Missing,
malformed, duplicate or conflicting policy holds scheduling. These settings do
not enable any channel's scheduler, comments or indexing roles. Manual draft
changes and private preserve policies remain protected.

Content-list scheduling hands its exact visible Unlisted snapshot to the audited
detail/calendar owner. Legacy inline Save refuses because it cannot inspect the complete
draft. Offline validation does not qualify installed selectors, permission to
access UnDaoDu, UI-TARS diagnosis, browser-wide takeover or persisted schedules.
Existing uncertain save claims are retained.

## Pending operator-control repair — 2026-11-07

**SPECIFIED_NOT_IMPLEMENTED:** when 012 takes over a scheduling edit, wait at
least 60 seconds before rechecking the same action. Preserve the page and draft:
no Escape, refresh, next Short/channel, fallback writer, calendar audit or origin
restore during takeover. An unknown Save permits observation, never a timed
writer retry. Existing draft/identity guards and durable unknown claims remain
required; they do not yet propagate a browser-scoped yield through every caller.

**SPECIFIED_NOT_IMPLEMENTED:** for evidence-identified Foundups YUMORI songs,
prepare accurate title/description metadata before scheduling, including
`#YUMORIme` and `https://music.YUMORI.me/`. Use the actual song/index evidence;
do not apply campaign text to unrelated or unidentified videos, invent content,
overwrite manual drafts, or bypass existing policy and saved-state checks.

The [repair work list](ROADMAP.md#repair-work-list--2026-11-07) owns sequencing,
source gaps and acceptance. These requirements do not qualify live scheduling.

The detail-page visibility readiness check also recognizes the existing visible
`PUBLISH_FROM_PRIVATE` schedule control used by its next step. Hidden or stale
native controls do not establish readiness. This bounded 2026-11-05 correction does not
choose an Audience answer or establish the cause of a particular live timeout.

Private 012 metadata/scheduling directives now reach the existing detail Save,
manual enhancement and inline scheduling owners. Preserve keeps exact detail-page
originals while permitting scheduling; late directives are rechecked at the actual
button. Foreign drafts, unknown identity, STOP, pause, cap or unavailable policy
refuse the effect. Unknown saves receive durable retry blockers. Only qualified
metadata reload/readback can report applied; scheduling remains unverified until
the complete persisted slot/timezone is independently established. See INTERFACE.

## Local scheduler qualification — 2026-10-29

Calendar audits and optional tracker sync now use `YouTubeStudioDOM.read_scheduled_inventory`.
The additive receipt reports `complete`, `partial` or `failed`, the expected
channel, page/row coverage, retained parsed rows and unparsed raw observations.
Every page must bind the known native `CHANNEL_ID` locations to the exact Studio channel URL and an
actual Scheduled/Has schedule chip. A whole-list read requires the known first
page, bounded progress and known final pagination state; an explicit qualified
empty state can establish zero. Unknown totals remain `None`. A visibility-cell
slot or an explicitly Scheduled-labeled modern Date cell/tooltip can supply a
slot; Uploaded, Published and unlabeled generic dates cannot. Failed filtering refuses an unfiltered read;
the existing Skillz chip-bar filter path is reused.

Partial/failed reads cannot certify a clean calendar, establish absence for
auto-heal, reset tracker state, or supply a known-zero channel cache. Useful
positive slots and observed conflicts remain visible. Tracker reset requires
the matching complete inventory receipt. Legacy list-returning DOM methods are
compatibility helpers, not completeness evidence.
Calendar repair consumers also require that receipt and matching video/slot
bindings; a caller-supplied `status="complete"` alone grants no repair input.

Rotation freezes the canonical receiving ID and verifies first and later
switches using native ID, Studio path and known permission state. Scheduler,
config, tracker, alternate receipts and cache bind to that ID. Failed/unknown
access bypasses writers; permission fallback waits for its canonical once-per-ID
entry. Legacy, unbound or incomplete zero caches cannot suppress a channel.

This layer is locally qualified with synthetic DOM/permission inputs. Installed
browser selectors, account access, full daemon startup and saved schedules still
require separate authorized live qualification. No existing schedule or content
was changed by the offline checks.
An installed page showing only `Scheduled` plus an unlabeled Date column remains
an explicit selector-evidence gap, with unknown slots rather than inferred dates.

**WSP Compliant Module** - YouTube Studio automation for Shorts scheduling.

Remote use: [host requirements and command receipts](docs/REMOTE_SCHEDULING.md)
and the [existing Work skill audit](docs/PRIOR_WORK_AUDIT_2026-09-22.md).
Start with `youtube action scheduling channel=move2japan preflight=true` through
the existing agent adapter. A one-shot command does not require `main.py`.

Skill composition: [ordered workflow and evidence handoffs](skillz/README.md).

## Overview

Automated scheduling system for YouTube Shorts across multiple channels:
- **Move2Japan** (UC-LSSlOZwpGIRIYihaz8zCw)
- **UnDaoDu** (UCfHM9Fw9HD-NwiS0seD_oIA)
- **FoundUps** (UCSNTUXjAgpd4sgWYP0xoJgw)

## Features

- Selenium/UI-TARS DOM automation for YouTube Studio
- Multi-channel scheduling with time slot management
- Channel-specific slot allocation; resolve limits through the shared scheduling policy
- Evidence-gated title/description generation with metadata preservation fallback
- Optional **Schedule → Index Weave**:
  - Reads existing `memory/video_index/{channel}/{video_id}.json` artifacts; this scheduler does not run Gemini or create missing index evidence.
  - Metadata generation can reuse existing index context. Preserving metadata retains the current description.
  - Records scheduling on existing index artifacts. Changed descriptions require independent saved-state readback before sync can be verified; preserving metadata preserves prior sync evidence.
- **Index Utility Routing (POC)**:
  - If indexing identifies 012 voice → route to Digital Twin memory
  - If indexing identifies music/video → route to RavingANTIFA or faceless-video pipeline (module in development)
- Schedule tracking with JSON persistence
- Visibility workflow automation (Unlisted -> Scheduled -> Public)

## Architecture

```
youtube_shorts_scheduler/
├── README.md           # This file
├── INTERFACE.md        # Public API documentation
├── ModLog.md           # Change log
├── requirements.txt    # Dependencies
├── src/
│   ├── __init__.py
│   ├── scheduler.py           # Main scheduler orchestrator
│   ├── channel_config.py      # Multi-channel configuration
│   ├── dom_automation.py      # Selenium DOM interactions
│   ├── schedule_tracker.py    # Schedule state management
│   ├── index_weave.py         # Schedule ↔ Index ↔ Description integration
│   └── content_generator.py   # Title/description templates
└── tests/
    ├── __init__.py
    └── test_scheduler.py
```

## Time Slot Strategy

| Slot | Japan Time | EST Time | Purpose |
|------|------------|----------|---------|
| 1    | 5:00 AM    | 3:00 PM  | US afternoon engagement |
| 2    | 11:00 AM   | 9:00 PM  | US prime time |
| 3    | 5:00 PM    | 3:00 AM  | Japan morning / EU |

## Usage

```python
from modules.platform_integration.youtube_shorts_scheduler.src.scheduler import YouTubeShortsScheduler

# Initialize for a channel
scheduler = YouTubeShortsScheduler(channel="move2japan")

# Gather existing schedule
scheduler.gather_existing_schedule()

# Schedule unlisted videos
scheduler.run_scheduling_workflow(max_videos=10)
```

## DOM Selectors Reference

See `src/dom_automation.py` for comprehensive selector documentation:
- Page 1: Channel Content (Shorts List)
- Page 2: Video Details/Edit Page
- Page 3: Visibility/Scheduling Dialog

## CLI Usage (V0.9.x)

```bash
python main.py
# Select 1 (YouTube DAEs) → 3 (Shorts Scheduler)
# Options:
#   1. Schedule NEXT unlisted Short (full cake)
#   2. Schedule ALL unlisted Shorts (until empty; safety stops on no slots)
#   3. DRY RUN preview (no save)
#   4-5. Multi-channel rotation (browser-grouped)
#   6. Indexing handoff (use YouTube DAEs → 8 [INDEX])
#   7. Full videos placeholder (future layer)
```

## WRE Layer Stack

```
L0:   Select unlisted video
L1:   Open visibility dialog + expand schedule
L2:   Set DATE
L3:   Set TIME
L4:   Click Done → "Scheduled"
L5.1: Related Video modal
L5.2: Select video
L5.3: SAVE
L5.4: Return to list
L5.5: REFRESH (F5) ← CRITICAL before loop
```

## WSP Compliance

- WSP 3: Platform Integration domain
- WSP 22: ModLog documentation
- WSP 49: Standard module structure
- WSP 62: scripts/launch.py extraction
- WSP 80: DAE pattern for autonomous scheduling
- WSP 95: SKILLz.md for content enhancement
- WSP 60 / WSP 73: Index JSON + description-as-cloud-memory (Digital Twin weave)

## Feature Flags

- **`YT_SCHEDULER_INDEX_WEAVE_ENABLED`**: default `true`
  - When enabled, scheduler attempts to index each video (if missing) and append the Digital Twin index block to the description.

- **`YT_SCHEDULER_CONTENT_TYPE`**: default `shorts`
  - Control-plane selector for what the scheduler targets: `shorts` or `videos`.
  - **`videos` is a placeholder surface only** until DOM selectors are implemented (next layer after Shorts stability).

- **`YT_SCHEDULER_VERIFY_MODE`**: default `none`
  - Control-plane placeholder for verification gating: `none` or `wre-tars`.
  - Currently used as a run-intent switch only (tests may consume it); production Shorts scheduling does not hard-require UI‑TARS.

- **`YT_SCHEDULER_INDEX_INFORM_TITLE`**: default `false`
  - When enabled, the local index artifact informs the clickbait title hint (deterministic extraction; no LLM).

- **`YT_SCHEDULER_PRE_SAVE_DELAY_SEC`**: default `1.0`
  - Delay between dialog Done/Save and page-level Save click (stabilizes Studio animation timing).

## Frozen-request list navigation

The native stream request opens Shorts with the Unlisted URL filter through the
existing DOM owner. It then qualifies the actual applied chip, receiving channel,
rows and complete pagination before selecting exact-title matches. A URL or row
wait alone is insufficient. Frozen selected navigation uses the same route without
model fallback; ordinary channel rotation retains its existing behavior.
