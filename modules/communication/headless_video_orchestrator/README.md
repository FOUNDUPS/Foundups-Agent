# Headless Video Orchestrator

**Domain**: `communication/`  
**Purpose**: Assemble faceless music videos (audio + visuals), run deterministic staging/benchmark verification, and prepare dry-run daily handoffs to existing upload/scheduling/indexing owners.

## Scope (Occam)
- Build music videos from local audio tracks and visual clips (`legacy` or `staging_720p` profiles; 4K disallowed).
- Enforce explicit soundtrack mapping (`-map 0:v:0 -map 1:a:0`), `<180s` (`<=178.5s` default) Shorts ceiling, `720x1280` / `1280x720` `24fps` `H.264/yuv420p` `AAC 192k` staging, and optional clean audio fade-out.
- Audit media streams, embedded `mov_text`/SRT lyric cues vs. stage directions, 16kHz mono RMS/onset-flux quantiles, 24fps frame-grid `audio_telemetry.v1`, satire factual-claim provenance, native crop sharpness, and `camera_only` vs. `stepped_character_action` truth labels.
- Video Lab media editor/assembler bridge (`src/video_lab_bridge.py`, `src/historical_emergence.py`): declarative zero-hardcoding channel & Brand subchannel profile resolver, canonical `WSP_99` `0102_m2m_v1` + `video_lab_job.v1` job/lease/`STOP` contract, Shorts-UI-safe (`x<=888, y<=1440`) `1080x1920` `30fps` editorial archival assembler with seam fades and verbatim caption provenance enforcement, multi-act story stitcher (`-c:v copy` with honest `audio_stream_copied_lossless` reporting), and declarative `historical_sequence.v1` livestream reconciler + Short-to-Long-Form daily digestion planner reusing `ScheduleTracker.preview_copy()` (`max_per_day=1`). Strictly media editor/assembler and read-only sequence planner — zero parallel uploader or browser takeover.
- Reuse `youtube_shorts/src/youtube_uploader.py` and `youtube_shorts_scheduler/src/schedule_tracker.py` (`preview_copy()` + `max_per_day=1`) without parallel uploaders, schedulers, or browser takeover.
- Condense owned multi-hour livestreams (`src/livestream_condenser.py`, `src/condensed_stage_renderer.py`), harvest completed `was_live` broadcasts via YouTube Data API v3 + first-party Creator YouTube Studio `Options (⋮) -> Download` fallback (`src/live_stream_harvester.py` — `YT-DAE-S18`), and mash `2..3` distinct LIVE recordings into channel-branded unified documentary chronicles (`src/multi_source_chronicle.py` — `S06-CONDENSE` / `S07-TRILOGY` / `YT-DAE-S18`) as zero-dead-air `1280x720` `16:9` Long-Form uploads, stripping copyrighted/ambient music blocks (`audio_content_classifier` + verbatim `json3` tags), jump-cutting dead pauses `>=0.42s` with `90ms` breath padding, rendering Part divider cards and true full-VOD offset timecodes, and mastering to `-14 LUFS` EBU R128.
- AntifaFM 300-song catalog & LEGO/clip music-video factory (`src/antifafm_song_catalog.py`, `src/lego_music_video_factory.py` — `S09A`): discovers rights-verified local Suno/AntifaFM MP3s joined with `ffcpln_lyrics.db` + `lyrics_cache.db` millisecond karaoke timestamps, enforces non-repeating epoch rotation across all ~300 tracks (`AntifaFMSongRotationLedger`), and renders decode-verified `9:16` Shorts or `16:9` music videos in either procedural 2x-oversampled LEGO stepped-plate mode (`render_benchmark_excerpt`) or owned B-roll clip-montage + ASS lyric burn-in mode (`HeadlessVideoOrchestrator`).
- Verified `Blood v0.0.26` freestanding WebAssembly policy & 16kHz PCM16 DSP kernel (`blood/yt_dae_kernel/`, `wasm/yt_dae_kernel.wasm`, `src/blood_wasm_kernel.py` — `YT-BLOOD-S01`): zero-capability (`caps: []`, `0` host imports, SHA-256 `4fb01f32...` verified fail-closed under `WSP_71`) `5,702`-byte `.wasm` kernel delivering `68.7x` (WASM) to `88.4x` (`ctypes`) faster 16kHz PCM speech-window & clipping scanning plus `pkg/verify`-proved 3-strike `[DAEMON-RECTIFY]` circuit-breaker, anti-bot scrape gate, and `WSP_15` channel spool evaluation with automatic pure-Python fallback under offline `EffectGuard`.

## Reused Modules
- `modules/communication/youtube_shorts/src/video_editor.py` (concat + legacy formatting)
- `modules/communication/youtube_shorts/src/youtube_uploader.py` (sole YouTube upload seam, canonical channel pinning)
- `modules/platform_integration/youtube_shorts_scheduler/src/schedule_tracker.py` (browser-free 1/day slot preview)
- `modules/ai_intelligence/video_indexer` (post-schedule indexing owner)

## Preschool Story Time destination

Kids Episodes uses **Us_Story_Time** (`us_story_time`) for reviewed preschool story output. Assembly stays here/the existing Kids renderer; upload stays in `YouTubeShortsUploader.publish_story_episode`, with FoundUps OAuth set 10 and an exact channel-ID check. See [binding instructions](../youtube_shorts/docs/KIDS_LOCAL_PRODUCTION.md#us_story_time-publishing-destination--2026-10-26). This destination registration does not install a headless worker or schedule uploads.
