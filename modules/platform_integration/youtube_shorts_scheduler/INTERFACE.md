# YouTube Shorts Scheduler - Interface Documentation

## Multi-Channel LIVE Mashups & Dynamic Dual-Pipe (`upload` <-> `short`) Pivot (`src.video_lab_live_mashup`, `src.video_lab_feeder_policy`, `src.dae_vitals`) — 2026-12-27

- **`resolve_dynamic_content_type(profile, *, shorts_scheduled=None, uploads_scheduled=None, min_scheduled_per_pipe=20) -> str`**:
  - Evaluates `profile["supported_content_types"]` (e.g. `["short", "upload"]` on `antifaFM`, `Move2Japan`, `FoundUps`, `UnDaoDu`; `["short"]` on `HornetHunter`; disabled on `us_story_time`) against observed per-pipe scheduled counts and pivots dynamically to whichever pipe has the larger deficit below `min_scheduled_per_pipe` (`20`).
- **`resolve_or_acquire_candidate_media(candidate, *, video_cache_dir, acquire_missing=False, allow_studio_dom_export=True, max_duration_sec=28800, acquire_fn=None) -> tuple[bool, dict]`**:
  - Resolves single-LIVE and multi-LIVE (`source_ids=[...]`, `2..3` distinct owned completed `was_live` broadcasts) cache paths in `memory/video_cache/<video_id>.mp4`, falling back from `yt-dlp` to first-party Creator YouTube Studio `Options (⋮) -> Download` (`export_own_video_via_studio_dom`) under an `OperatorCommandQueue` Studio lease without ever bypassing anti-bot challenges.
- **`discover_channel_mint_candidate(..., live_catalog=None, target_content_type=None) -> Optional[dict]`**:
  - Merges completed `was_live` broadcasts from `memory/video_lab/live_streams_catalog.json` (`live_stream_harvester.load_or_refresh_live_streams_catalog`) with `memory/video_index`, enforces declarative `excluded_source_ids` (e.g. `CX4oJw_IL6A`), `exclude_keywords` (e.g. `["hentai"]` on `FoundUps`), and topic routing (`hornet`/`suzumebachi` -> `HornetHunter`), and emits `multi_live_mashup=True` (`multi_live:<a>+<b>`) when `>= 2` distinct channel-appropriate LIVEs are eligible on `content_type="upload"`.
- **`get_priority_historical_unindexed_video_ids(..., live_catalog_path=None) -> list[str]`**:
  - Feeds unindexed completed `was_live` video IDs from `memory/video_lab/live_streams_catalog.json` across `FoundUps`, `UnDaoDu`, `Move2Japan`, and `antifaFM` into Phase 2 `StudioAskIndexer` (`upload` pass).

## Browser-Scoped Daily Feeder & DAE Auto-Governor (`src.video_lab_daily_feeder`) — 2026-12-27

- **`feeder_runtime_mode(override=None) -> str`** (`"off"` | `"auto"` | `"force"`):
  - Default `"off"` when `YT_VIDEO_LAB_DAILY_FEEDER_ENABLED` is unset (preserving offline unit tests & library imports); `main.py:monitor_youtube` defaults `YT_VIDEO_LAB_DAILY_FEEDER_ENABLED="auto"` so the DAE dynamically turns Video Creation Lab ON when a channel's scheduled pipe (`< 20`) or unlisted reserve (`< min_unlisted_buffer`) needs replenishment and turns it OFF when the pipe & reserve are healthy, when `unlisted_backlog >= max_unlisted_backlog` (`12`), during `DailyFeederLedger` exponential failure backoff / daily failure cap (`3`), or when free disk drops below `min_free_disk_gb` (`8.0 GiB`).
- **`run_daily_feeder_cycle(*, role="shorts", browser=None, upload_to_studio=False, acquire_missing_pc_video=None, schedule_on_studio=None, announce_on_social=None, policy=None, ledger=None, should_stop=None, uploader_fn=None, scheduler_fn=None, social_announcer_fn=None, now_utc=None) -> dict`**:
  - Filters registered channels to `browser` (`"chrome"` or `"edge"`) when supplied so each `AutoModeratorDAE` browser loop mints, uploads, and schedules only its own channels under its own `browser_lock`.
  - Defaults `acquire_missing_pc_video=True` when `upload_to_studio=True` (`YT_VIDEO_LAB_ACQUIRE_PC_VIDEO`), honors cooperative `should_stop`, and isolates per-channel failures as `status="mint_or_upload_failed"` while recording `DailyFeederLedger.record_failure` backoff.

## Direct Studio Video Upload Scheduler & `16:9` Mashup Renderer (`src.studio_dom_scheduler`, `src.video_lab_mint_renderer`) — 2026-12-26

- **`schedule_video_via_studio_dom(*, channel_key, video_ids, content_type="upload", update_metadata=False, dry_run=False, tracker_storage_dir=None, release_dae_lease=True, lock_wait_sec=30.0, ...) -> StudioDomScheduleResult`**:
  - Acquires/reuses `OperatorCommandQueue.pause_studio(..., reason="operator_edit")`, verifies Brand-Account `CHANNEL_ID`, runs `YouTubeShortsScheduler(channel_key, content_type=content_type).run_scheduling_cycle(max_videos=len(video_ids), update_metadata=update_metadata, video_ids=list(video_ids))` with bounded calendar-lock retry, verifies independent saved-slot readback (`saved_state_verified=True`), updates `memory/video_index/<channel>/<video_id>.json`, and releases the Studio lease cleanly.
- **`clear_cutaway_scheduling_hold(policy_id, *, command_path=None, acknowledgement_path=None) -> str`**:
  - Enqueues `clear_video_policy` into `memory/012_manifest.json` for a previously placed cutaway scheduling hold.
- **`render_mint_candidate_media(...) -> dict` & `compose_mint_metadata(..., youtube_chapters="") -> tuple[str, str]`**:
  - Renders `1280x720` `16:9` condensed multi-act `0102` mashups (`content_type="upload"`) or `9:16` Shorts (`content_type="short"`), omitting `#Shorts` and weaving `0:00` `Chapters:` on Video Uploads.

## Cutaway Clip Classifier & Studio `"clips"` Organizer (`src.cutaway_clip_classifier`, `src.studio_cutaway_organizer`) — 2026-12-26

- **`classify_upload_asset_role(*, video_id, channel_key, channel_id="", title="", description="", content_type="upload", duration_sec=None, playlists=(), visibility="unlisted", index_doc=None, policy=None) -> dict`**:
  - Wraps `pfmall_discovery.src.fractal_video_facets.extract_fractal_mall_video_facets` with declarative `cutaway_clips` thresholds (`min_standalone_upload_duration_sec=60.0`, `playlist_names=["clips", "Clips"]`) and returns `is_cutaway_clip`, `reasons`, `target_playlist`, `target_visibility="unlisted"`, `exclude_from_public_schedule`, and `facets` (`fractal_mall_video_facets.v1`).
- **`reconcile_unscheduled_upload_slot(channel_id, video_id, *, storage_dir=None, clear_reservation=True) -> dict`**:
  - Atomically removes a reverted cutaway clip's slot and reservation from `schedule_upload_<channel_id>.json` under `channel_calendar_lock(channel_id, "upload")`.
- **`CutawayClipsInventory(path=None)`**:
  - Atomic JSON registry (`memory/video_lab/cutaway_clips_inventory.json`, `cutaway_clips_inventory.v1`) with `upsert_clip`, `is_cutaway_clip`, `list_clips`, and `select_cutaway_media_paths` for Video Lab B-roll and `012_architect` Fractal Mall projection.
- **`designate_studio_cutaway_clip(*, channel_key, video_id, playlist_name=None, create_playlist_if_missing=None, force_cutaway=False, register_scheduling_hold=True, release_dae_lease=True, ...) -> dict`**:
  - Acquires `OperatorCommandQueue.pause_studio`, verifies exact Brand-Account `CHANNEL_ID`, assigns `"clips"` in `ytcp-playlist-dialog`, expands `#first-container-expand-button` when `Scheduled` to revert visibility to `Unlisted`, commits header `Save`, verifies reload readback, cleans `schedule_upload_<channel_id>.json`, registers in `CutawayClipsInventory`, enqueues a 24h `scheduling_enabled=False` policy hold, and releases the Studio lease cleanly.

## Declarative Daily Video Lab Content Feeder (`src.video_lab_feeder_policy`, `src.video_lab_daily_feeder`) — 2026-12-25

- **`load_feeder_policy(policy_path=None) -> dict` & `resolve_channel_feeder_profile(channel_entry, *, policy=None) -> dict`**:
  - Merges `config/video_lab_feeder_policy.json` (`video_lab_feeder_policy.v1`) with optional registry `channel_entry["video_lab"]`; channels with `shorts.made_for_kids is True` default to `enabled=False` unless `allow_kids_lane is True` (zero hardcoded channel exclusions).
- **`DailyFeederLedger(path=None)` & `discover_channel_mint_candidate(channel_entry, ...) -> Optional[dict]`**:
  - Enforces 1/day per-channel mint quotas (`can_mint_today`) and durable `(channel_key, lineage_key)` + SHA-256 deduplication across `antifafm_song_catalog`, `historical_emergence_and_archive`, `topic_filtered_cross_archive` (`FoundUps` + `EDUIT`/`eSingularity` on `undaodu`), and `top_view_cohort_highlights` (`Move2Japan` `_rsi_view_cohort.json` with declarative subchannel topic routing to `hornethunter`).
- **`evaluate_daily_feeder_wsp15_task(...) -> Optional[dict]` & `execute_daily_channel_mint(channel_entry, ..., upload_to_studio=False) -> dict`**:
  - Emits `stage="video_lab_daily_mint"` (`P0 / MPS=16` when `unlisted_backlog < min_unlisted_buffer` and `pipe_deficit > 0`; `P2 / MPS=12` after scheduling/indexing goals settle) when `YT_VIDEO_LAB_DAILY_FEEDER_ENABLED=true`, renders decode-verified `9:16` Shorts reusing `render_antifafm_music_video` / `assemble_editorial_short`, and optionally stages directly to YouTube Studio as `Unlisted` (`allow_public=False`) via `upload_video_via_studio_dom`.

## Direct PC-to-Studio Brand-Account Uploader (`src.studio_dom_uploader`) — 2026-12-25

- **`upload_video_via_studio_dom(*, channel_key, video_path, title, description, made_for_kids=False, visibility="unlisted", content_type="upload", allow_public=False, lease_anchor_video_id="RDJkIGTIxVc", release_dae_lease=True, upload_timeout_sec=900.0, ledger_path=None) -> StudioDomUploadResult`**:
  - Validates local `.mp4`/`.mov`/`.webm` file stability (pre/post SHA-256 `size` + `mtime_ns`), YouTube angle-bracket prohibition, `metadata_audit_issues(title, description)`, `configured_audience(channel_id)` consistency, and `require_public_gate()`.
  - Prevents duplicate or ambiguous retries via `StudioUploadLedger` (`memory/studio_dom_uploads.json`); interrupted transfers after `<input type="file">` submission persist `status="unknown"` and raise `StudioUploadOutcomeUnknown` while retaining the Studio handoff lease.
  - Verifies exact Brand-Account `CHANNEL_ID` on `/videos/upload` via `confirm_index_catalog_channel` before opening Studio's `Create` (`ytcp-button.ytcpAppHeaderCreateIcon button[aria-label="Create"]`) -> `Upload videos` (`tp-yt-paper-item[test-id="upload"]`) dialog.
  - Independently verifies the assigned 11-character `video_id` in the receiving channel's Studio catalog (`/videos/{upload|short}`) before marking `catalog_readback_verified=True` and releasing the `OperatorCommandQueue` Studio lease.

## Dual-Pipe (`short` + `upload`), UI-TARS Field Verification & Relative-View RSI — 2026-12-24

- **`ScheduleTracker(channel_id, storage_dir=None, *, persist=True, content_type="short")`**:
  - `content_type="short"` persists to `schedule_<channel_id>.json`; `content_type="upload"` persists to `schedule_upload_<channel_id>.json` under a `content_type`-scoped `channel_calendar_lock`.
- **`YouTubeShortsScheduler(channel_key, dry_run=False, *, content_type="short")`** & **`ContentPageScheduler`**:
  - Supports both `content_type="short"` (`/videos/short`) and `content_type="upload"` (`/videos/upload`, 5-minute highlights and long-form uploads).
  - When `YT_SHORTS_MIN_SCHEDULED` (e.g. `20`) is met across Shorts + Videos, `scripts.launch.run_multi_channel_scheduler` returns `status="pipe_target_met"` and releases Phase 2 Ask Studio Indexing & M2M SEO enhancement.
- **`src.video_policy.observe_editor_fields(driver, channel_id, video_id, handle)`**:
  - When `YT_SCHEDULER_VERIFY_MODE=wre-tars`, captures an isolated Studio Title+Description crop via CDP and returns a content-free UI-TARS (`ui-tars-1.5-7b`) verdict (`fields_populated`, `title_empty`, `description_empty`, `both_empty`, `unknown`, `unavailable`).
- **`src.low_view_recovery.compute_relative_view_cohort(rows)` & `extract_top_performer_insights(channel_key, rows)`**:
  - Dynamically derives `cutoff_views` and `top_cutoff_views` from the channel's own observed `total_views`, `mean_views`, and `median_views` (never locking to a hardcoded `< 100` threshold when low sits at `1,000` and top sits at `100,000`).
  - Persists view-weighted winning hashtags/topics from top performers to `memory/video_index/<channel_key>/_rsi_view_cohort.json` (`extract_winning_channel_hashtags`) and optionally enhances/reschedules lower-cohort Public (`YT_PUBLIC_ENHANCE_APPLY=1` / `YT_PUBLIC_RESCHEDULE_APPLY=1`) items across `short` and `upload`.

## Optional coverage controls — 2026-12-24

Set shorts.interval_hours and shorts.max_per_day in the existing registry. Optional shorts.start_window takes first_date, timezone, earliest and latest with quarter-hour wall times. The same channel and cycle regenerate the same plan. Invalid explicit settings fail closed. Calendar counts exclude unresolved effects and count an exact matching booking and retained reservation once.

YT_SHORTS_MIN_SCHEDULED prioritizes the smallest future calendar. YT_RECONCILE_ELAPSED_SHORTS=1 allows the queue owner to archive an expired, unscoped attempt after complete Scheduled and Unlisted reads. YT_STUDIO_COPY_REVIEW=1 enrolls clean editor observations in duplicate detection. Existing STOP, native-ID, policy and confirmation checks still apply.

## Bounded unlisted preview (2026-11-16, development only)

`src.reschedule_planner.plan_bounded_unlisted_batch(...)` is a pure planning
seam in the existing planner, separate from its unchanged rebalance API. It is
not registered in the CLI/manifest and its result is **not** a writer input,
approval, reservation, saved schedule or qualified provider observation.

Required keyword inputs:
- Native `channel_id`; `allowed_video_ids`; ordered `candidates` with exactly
  `channel_id`, `video_id`, `visibility`, aware `source_at`, `topic`,
  `evidence_ref`, Boolean `content_verified` and Boolean `held`.
- Explicit aware `source_start`/`source_end` and finite ordered `windows` of
  `(start, end)` pairs. Both use half-open bounds. Supply each authorized night
  (for example 20:00 JST to next-day 04:00 JST); no dates or recurrence are inferred.
- `timezone` (observed Studio IANA zone), `occupied` rows with exactly
  `channel_id`, `video_id`, aware `publish_at`, and status
  `scheduled|reserved|unknown`; `inventory_complete` Boolean.
- Injected aware `now`, `observed_at`, `live_state` (`not_live|live|unknown`),
  and Boolean `operator_editing`. These describe one reconciled snapshot.
  A snapshot older than 60 seconds, future observation, incomplete inventory,
  active/unknown live state or operator editing blocks all proposals.

Optional `minimum_spacing_minutes` defaults to 240 (minimum 240);
`minute_offsets` defaults to deterministic `(7,19,31)` (at least two distinct
integer offsets 0..59); `max_per_day` can lower but not raise the existing
channel cap; `audience_timezone` defaults to America/New_York. Windows are
bounded to 31 explicit intervals spanning at most 31 days, each at most 24 hours.
Malformed/conflicting inputs raise `ValueError`, never a partial executable plan.

Selection alternates top/bottom traversal of eligible IDs, scanning from that
end for a different verified topic when available. Position/title are not topic
evidence. Identical duplicates collapse; conflicting duplicates refuse the plan.
Held, scheduled/reserved, non-unlisted, outside-scope, future-source and
evidence-missing candidates stay excluded. Missing allowed IDs are reported.
Offsets cannot cross a window end or violate minimum UTC spacing; collisions
skip a proposed slot. Existing occupied IDs count toward Studio-local daily
caps across midnight. Ambiguous destination DST wall times are not offered.

Result: `status=preview_only|blocked`, `planned`, `excluded`, `unplaced`,
`effects_disabled=True`, `execution_authorized=False`, `scheduling_verified=False`.
Planned entries retain evidence references and full UTC/Studio/audience instants.
Input flags/references are caller assertions, not cryptographic/provider proof.
No stale snapshot, malicious content or returned plan grants execution authority.
Future publication still needs independently qualified live-state checks; this
preview cannot guarantee that a future stream will not overlap a release.
Existing detail audit, holds, calendar claims and independent readback gates
remain unchanged. Native integration and live qualification are separate work.

## Recorded-stream first-test entry (2026-11-10)

`cli --request-id <id> --browser chrome|edge --inspect-request` reads only an
already accepted, pending recorded first-test snapshot. It never calls refresh,
claim or finish. `stream_schedule_inspect_only=True` requires a frozen request
and returns immediately after native inventory, before any scheduling claim.
Tracker persistence and screenshot diagnostics are disabled for this inspection.
The result keeps `scheduling_verified=False` and exit 2; `inspection_only=True`
distinguishes it from attempted scheduling. Bounded booleans/counts and reason
codes diagnose route, native identity, filters, loading, rows and pagination.

`cli --request-id <id> --browser chrome|edge` resolves one existing private
manifest command through `refresh_stream_schedule_request`. It loads only its
own checkout's `.env` without overriding inherited values. Other CLI execution
modes cannot be combined. A host runtime lease excludes cooperating full DAE
runs; older processes and pre-DAE setup still require runtime observation.

`verify_schedule_target_access(..., expected_title=...)` additionally compares
the actual parent editor title for recorded-source requests. Browser preference
does not establish channel access. Full Unlisted Shorts selection is frozen,
but `first_test_only` passes only its first ID, `max_videos=1` and
`update_metadata=False`. The effect guard rejects a different member or a session
that permits metadata updates. Required metadata/Audience/calendar gates remain.

The CLI reports inspection and execution separately, exits 2 without independently
verified scheduling, and never retries a terminal request. The remaining frozen
IDs are withheld; no continuation or saved-slot verifier is introduced here.

## Frozen stream Shorts request (2026-11-10)

The existing private manifest action `schedule_stream_shorts` freezes the confirmed
live session's native channel, parent video, title and deadline when accepted.
The existing DAE browser owner consumes it through `run_multi_channel_scheduler`
with `stream_schedule_requests`. The request branch verifies parent editor access
on its supplied browser, discovers every exact-title Unlisted Short on that
channel, then durably claims the immutable ID batch. This is an explicit operator
title rule, not proof of YouTube parent-child lineage. No substring match, private
video, other channel or ordinary backlog is included. Ending or switching streams
after acceptance cannot retarget the frozen request.

`discover_stream_title_batch(title)` requires a complete native-channel, Unlisted,
Shorts-tab, first-to-last-page inventory. Partial reads return no executable IDs.
The request uses the same attached driver throughout; expiry, STOP, scheduling
switch, cancellation, detail identity and original title are rechecked before
staging and Save. A browser port or configuration entry is not access proof.

Routine scheduling reuses the persisted channel tracker when its video IDs,
daily counts and exact slots agree and every pending claim has a reservation.
It enters the chosen date and time directly. Set `YT_SCHEDULER_DO_SYNC=true`
to refresh from Studio after external schedule changes. Selected batches,
missing or incomplete histories and unresolved legacy requests require a
complete current calendar. A Scheduled row can supply its native publication
instant when the video identity, action, status and visible date agree.

A legacy request without a slot can stop blocking other videos only after
one matching WRE submission and all recorded alternatives are safely past.
The missing timezone is bounded conservatively by two days. The original
video stays quarantined. Ambiguous, conflicting and future requests still
block allocation. A partial calendar never replaces the tracker.

Studio's default-local picker qualifies only with an explicit local-time hint,
the configured IANA zone from the browser and matching current offsets. A
numeric offset alone is insufficient. Only the exact native Done action can
stage the picker. The guarded header Save remains separate. A native
channel lock serializes local scheduling owners. A slot reservation is durable at
the guarded Save boundary, after metadata/audience and observed Studio timezone
checks. Existing bookings are not moved. External manual changes still require
fresh reconciliation; the local lock is not a YouTube transaction.

Live results distinguish `reserved_ids` from `submitted_ids` and
`submission_attempts` with unknown outcome;
`scheduled`/`total_scheduled` are not populated from Save booleans. A clean editor
only permits the next distinct candidate. Unknown reservations cannot be replayed
or silently cleared. Readback qualification remains separate from request receipt,
browser access, workflow return values and native WRE skill invocation.

`schedule_all_visible` delegates its exact visible Unlisted IDs to this same
detail/calendar owner. A long-form list is refused instead of treated as Shorts.
The separate general manual-takeover and persisted-schedule readback work remains
open; this request branch does not invoke an additional sender or model.

## Pre-save completeness audit (2026-11-10)

`prepare_schedule_audit()` consumes matched existing index evidence for incomplete
metadata when metadata changes are permitted, then selects the exact configured
Audience answer and reads it back. `audit_schedule(session, snapshot)` rechecks
metadata completeness, audience, draft identity, future date/time and explicit
timezone at the scheduling save owner. `PreSaveAuditBlocked` carries reason codes,
never private text. The audience value is included in the durable schedule digest.
The radio check requires exactly one enabled, visible native Yes and No control.

`CHANNELS[*].made_for_kids` accepts a literal boolean from the registry's
`shorts.made_for_kids`, preserved by registry normalization/save/load.
`configured_audience(channel_id)` additionally reads the current environment's
`YT_MADE_FOR_KIDS_CHANNEL_IDS` and `YT_NOT_MADE_FOR_KIDS_CHANNEL_IDS` lists.
Entries must be exact native IDs, unique within and across lists. A conflicting
registry answer or duplicate registry identity refuses; missing policy is unknown.
There is no channel-name default or duration inference. The helper never loads
dotenv itself, adds a channel or enables its roles; startup owns environment loading.

`schedule_video_from_row` now verifies the row identity and uses the detail owner;
`schedule_all_visible` delegates its bounded list snapshot to the calendar owner.
Legacy inline submission is refused before a durable claim or click. A full
description/audience audit cannot be inferred from a popup or stale cached receipt.
Valid intent does not prove live inventory completeness or persisted timezone/slot.

## Private operator directives (2026-11-01)

Existing 012 queue `get_video_policy(channel_id, video_id, surface=...)` supplies
sparse metadata/scheduling fields. No field means existing behavior; unavailable,
busy, corrupt or blocked input refuses writes. Private context/sources are never
copied into titles, descriptions or public feedback. A directive does not open
the existing automation gate or establish account access.

The actual detail Save and inline popup button owners recheck current policy,
STOP/automation, receiving identity and cycle cap immediately before submission.
`begin_policy_edit(channel_id, video_id, *, allow_metadata=True)` captures exact
detail-page strings before our edits. Preserve restores that original only while
current fields still equal our known draft; a foreign/manual change refuses Save.
The CLI's preserve-metadata flag continues to prevent metadata edits. Exact
replacement uses queue-validated single-video text with no promotional appendix.

Durable queue save claims precede clicks. An uncertain receiving-video save is
blocked across navigation/restart even if its draft or policy changes. Save bools
remain click-workflow receipts. Metadata-only saves can settle `applied` after a
same-window, clean/disabled-Save/no-prompt check, fresh-document reload witness,
and exact native channel/video/title/description readback. This conditional tab
check is not exclusive ownership or protection from all concurrent human work.
Scheduling claims bind intended slot/timezone/visibility as well as metadata;
they remain unknown because no complete account-timezone/slot readback owner is
qualified here. No automatic undo or retry follows uncertain submission.

Inline writes additionally require one visible popup explicitly associated with
the exact connected row (containment or ARIA reference). An unassociated portal
popup refuses before claim/click; row presence alone is insufficient. Installed
selector/association qualification remains separate from controlled offline tests.

## Qualified scheduled inventory

`YouTubeStudioDOM.read_scheduled_inventory(channel_id, *, max_pages=100) -> dict`
reads the current filtered list without account navigation or content changes.
`status` is `complete`, `partial` or `failed`; `total_scheduled` is an integer
only for a complete read, including a qualified empty result. Other fields are
`channel_id`, `channel_verified`, `filter_verified`, `start_verified`,
`pagination_complete`, `pages_read`, `rows_seen`, `rows_parsed`,
`observed_scheduled_count`, `videos`, `unparsed_rows` and `issues`.
Each qualified video includes exact `video_id`, displayed `date`/`time`, raw
`visibility_text`, raw `date_text`/`date_label`, and `schedule_source` equal to
`visibility_cell` or `schedule_labeled_date_cell`. A Date cell supplies a slot
only when its own text/aria-label/title explicitly says Scheduled, with no
Uploaded/Published contradiction. Unlabeled/upload dates never supply one. These are channel-local displayed wall
times, not an assertion of timezone or a verified publication write.

Native receiving ID (`ytcfg.get` or `yt.config_`, with conflicts refused) and exact Studio path must agree on every page. An actual
single Scheduled/Has schedule chip, no extra search/filter, an observed first
page and known final pagination state are required. Missing pagination controls,
repeated pages/IDs, invalid slots, changed channel/filter, parse failures or the
100-page bound retain partial observations and leave the total unknown.

`ContentPageScheduler.audit_calendar` adds `status`, `inventory`,
`observed_scheduled_count`, `observed_conflicts` and `observed_heavy_days`.
Partial reads have no automatic `conflicts`/`heavy_days` repair input and cannot
recommend a clean calendar. `ScheduleAuditor.run_audit` returns `healthy=None`
when incomplete, with no absence-based comparisons or tracker auto-heal.
`ScheduleTracker.sync_from_youtube(videos, *, inventory=None) -> bool` refuses
to reset state without a complete matching receipt, returning false unchanged.
`resolve_conflicts(..., *, inventory=None)` requires a complete receipt and every
supplied member/slot bound to it. `thin_schedule` requires matching complete
inventory, video list, channel config and tracker identity before any repair.
These read receipts establish observed inputs, not live write/readback authority.

Rotation binds canonical receiving IDs to scheduler/config/tracker/cache and
verifies native ID, Studio path and known permission before any writer. Unknown
or failed switches skip writers; fallback is deferred to its own canonical
entry. Unbound/incomplete zero caches are ignored. This is an additive receipt
and deliberate safety change for historical unqualified tracker-sync callers.

## Channel cadence

Omitted daily cap now resolves per channel: Move2Japan is eight/day at
08:00,10:00,12:00,14:00,16:00,18:00,20:00,22:00 America/New_York;
all other/unknown channels retain three/day. Explicit lower caps are preserved.
The global ET environment override does not override this explicit Move2Japan
policy. Its slots have no random jitter. Aggregate plan `cap: null` means
per-channel policy; each channel plan contains its resolved numeric cap.


Remote requirements and current gaps: [remote runbook](docs/REMOTE_SCHEDULING.md).

## CLI Interface (Agent-Callable)

```bash
# Check the configured host transport
python -m modules.platform_integration.youtube_shorts_scheduler.cli --channel move2japan --preflight

# Schedule with limit
python -m modules.platform_integration.youtube_shorts_scheduler.cli --channel undaodu --video-ids abcdefghijk,lmnopqrstuv --max-videos 1 --preserve-metadata

# List available channels
python -m modules.platform_integration.youtube_shorts_scheduler.cli --list-channels

# Dry run (show what would be scheduled)
python -m modules.platform_integration.youtube_shorts_scheduler.cli --channel move2japan --video-ids abcdefghijk,lmnopqrstuv --dry-run --preserve-metadata
```

### CLI Arguments

| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--channel`, `-c` | str | required | Channel key: move2japan, undaodu, foundups |
| `--max-videos`, `-m` | int | 0 | Optional limit; 0 processes the entire batch |
| `--video-ids` | str | required for preview/apply | Comma-separated exact recording-batch IDs |
| `--list-channels` | flag | - | List available channels and exit |
| `--dry-run` | flag | - | Show what would be scheduled |
| `--preflight` | flag | - | Probe local browser transport only; no launch or scheduling |
| `--preserve-metadata` | flag | - | Retain existing titles/descriptions |
| `--browser`, `-b` | str | channel registry | Validate browser: chrome or edge |
| `--verbose`, `-v` | flag | - | Enable verbose logging |

The CLI defaults to `max_videos=0` (all clips); only an explicit positive value
limits a request. Negative or non-integer API limits are rejected. Attempts, including failed writes, consume the shared cross-visibility limit. It returns a
JSON receipt and a nonzero exit on failure. Preview reports `planned` and
`total_planned`; `scheduled=[]` and `total_scheduled=0`. With `--video-ids`,
inventory pagination collects the exact batch before edits (at most 100 pages per visibility pass) and preserves
requested order within each visibility pass. Preview scans that entire batch,
without persisting tracker changes or
running channel-wide sync or postcycle audit/autoheal. Simulated tracker state is discarded after each preview invocation. Preview connections disable DOM diagnostic screenshot writes; importing the DOM module does not create its diagnostics directory. These guarantees cover scheduler tracker and screenshot effects, not all optional telemetry or host logging. Preflight success proves transport only.
Use `--video-ids=...` when an ID starts with a hyphen. Empty or malformed
selections fail before connecting. Missing/failed IDs appear in
`unresolved_video_ids`; `batch_complete=false` makes the CLI return failure.
Without explicit IDs, the remote CLI returns `clip_selection_required` before
connecting; preflight/list-channels remain read-only exceptions. Automatic
recent discovery must extend the existing Work `publish_daily_clips` prototype.
Generated metadata manifests are not yet supported.
`main.py` is not required for this one-shot entry point.

---

## Public API

### YouTubeShortsScheduler

Main orchestrator class for scheduling automation. Current callable contract:

```python
scheduler = YouTubeShortsScheduler(channel_key="move2japan", storage_dir=None, dry_run=True)
if scheduler.connect_browser():
    try:
        result = await scheduler.run_scheduling_cycle(video_ids=recorded_clip_ids, update_metadata=False)
    finally:
        scheduler.disconnect()  # Leave the shared host browser running.
```

Both DAE and remote CLI default to `0 = unlimited`. Batch size is independent
of daily slot spacing. Internal dry-run rows retain the legacy `scheduled` key; the CLI
normalizes them to `planned`. `await preview_slots(count=10)` uses a nonpersistent
copy of the current tracker, including custom storage.

Legacy `channel=`/`driver=` constructor arguments and
`run_scheduling_workflow()` are not implemented. Use the current contract above.

### ChannelConfig

Channel configuration management.

```python
CHANNELS = {
    "move2japan": {
        "id": "UC-LSSlOZwpGIRIYihaz8zCw",
        "name": "Move2Japan",
        "timezone": "Asia/Tokyo",
        "time_slots": ["5:00 AM", "11:00 AM", "5:00 PM"]
    },
    "undaodu": {
        "id": "UCfHM9Fw9HD-NwiS0seD_oIA",
        "name": "UnDaoDu",
        "timezone": "Asia/Tokyo",
        "time_slots": ["5:00 AM", "11:00 AM", "5:00 PM"]
    },
    "foundups": {
        "id": "UCSNTUXjAgpd4sgWYP0xoJgw",
        "name": "FoundUps",
        "timezone": "America/New_York",
        "time_slots": ["9:00 AM", "3:00 PM", "9:00 PM"]
    }
}
```

### ScheduleTracker

Persistent schedule state management.

```python
class ScheduleTracker:
    def __init__(self, channel_id: str, storage_dir=None, *, persist: bool = True):
        """Load/create schedule state for channel."""

    def preview_copy(self):
        """Independent in-memory copy; no directories or tracker files written."""

    def get_count(self, date_str: str) -> int:
        """Get video count for a date."""

    def increment(self, date_str: str) -> None:
        """Record a scheduled video."""

    def save(self) -> None:
        """Persist to JSON."""
```

## Events

The scheduler emits events for monitoring:

- `schedule_started` - Workflow beginning
- `video_found` - Unlisted video discovered
- `video_scheduled` - Successfully scheduled
- `schedule_failed` - Scheduling error
- `schedule_completed` - Workflow finished

## Error Handling

```python
class SchedulerError(Exception):
    """Base scheduler error."""

class DOMError(SchedulerError):
    """Element not found or interaction failed."""

class AuthError(SchedulerError):
    """Not logged in or session expired."""

class QuotaError(SchedulerError):
    """Rate limited by YouTube."""
```

### Selected edit and receipt boundary (2026-10-22)

Before a selected clip is changed, its Studio edit URL and current visibility
must match the requested ID/pass. Failed metadata updates stop that clip.
`attempted_video_ids` records attempts; partial batches remain unsuccessful.
Preserve mode retains existing description-sync evidence. Metadata updates mark
sync unverified (`synced_to_youtube=false`, `independent_readback_required`);
this is lack of verification, not proof of absence on YouTube.
RedDog requires process success plus an explicit boolean success receipt, no
errors, and no incomplete-batch marker. Missing/malformed receipts fail closed.


## Evidence-bound metadata and learning (2026-10-25)

`src/content_generator.py::validated_video_evidence(index, video_id)` is an offline
identity/provenance gate, not a factual verifier. Metadata generation requires a
matching, retrieval-eligible existing artifact containing explicit Studio Ask,
Gemini video-summary, or timestamped YouTube/Whisper transcript evidence.
Missing/ineligible evidence preserves existing metadata; schedule-only mode
continues to bypass enrichment. No analyzer is launched by the scheduler.
`YT_SCHEDULER_INDEX_INFORM_TITLE` retains its existing opt-in. Description opt-out
preserves the complete description. Proposals reject platform-limit overflow.

`record_schedule_outcome` retains its Boolean storage return. A positive learning
outcome now additionally requires `details.requested_timezone` and independent
`details.readback` with matching `channel_id`, `video_id`, `date_str`, `time_str`,
`timezone` and `visibility="scheduled"`. Old callers remain recorded with
`reported_success=true`, but no verified success or positive fidelity score.
Audience performance is always marked unmeasured; no analytics/model promotion
is connected here.

Move2Japan cadence is not qualified for live reschedule apply: that legacy adapter
skips it with `cadence_live_unqualified` until independent timezone and occupied-slot
receipts exist. Allocation/planning rejects unknown Studio timezone or any slot
whose local date differs from its ET date (including Asia/Tokyo). This prevents
clock-only conversion from silently publishing on the wrong calendar date.

## Earnings-Appeal Mixin Boundary (`YT-DAE-MODULARITY-20261228` S01)

`src/dom_earnings_appeal.py::StudioEarningsAppealMixin` owns the four YouTube Studio
"No ad earnings" and verified-metadata methods inherited by `YouTubeStudioDOM`
(`src/dom_automation.py`): `inspect_earnings_notice_state`,
`submit_no_ad_earnings_appeal`, `save_verified_metadata`, and
`save_reframed_metadata_and_appeal`. All public import paths, method names,
signatures, lazy `.video_policy` guards, and return schemas remain unchanged on
`YouTubeStudioDOM`.
