# Headless Video Orchestrator - Roadmap

## Phase 0 (Complete)
- Scaffolding, docs, and minimal build pipeline (audio overlay + visuals concat).
- Output Shorts (9:16) and longform (16:9) variants.

## Phase 1 (Current — Offline Staging & Benchmark Gate)
- `staging_720p` (`720x1280` / `1280x720`, `24fps`, `H.264/yuv420p`, `AAC 192k`, `<180s` ceiling, explicit soundtrack mapping).
- Media/SRT/16kHz signal audit, 24fps `audio_telemetry.v1`, satire provenance gate, A/B/C cut-manifest & sharpness/motion-truth verifier, and browser-free 1/day dry-run staging via `ScheduleTracker.preview_copy()`.
- Autonomous 2-pass livestream condenser & multi-source chronicle mashup (`S06-CONDENSE` / `S07-TRILOGY` in `src/livestream_condenser.py`, `src/condensed_stage_renderer.py`, `src/multi_source_chronicle.py`): owned-channel preflight gate, music/TTS-error stripping (`audio_content_classifier` + `local_archive_parsers`), micro dead-space jump-cutter (`>=0.42s` pauses removed), `1280x720` `16:9` split-stage/landscape rendering, multi-video chronicle Part dividers with full-VOD offset timecodes, and `0:00`-chaptered `.provenance.json` (`publish_eligible=False`).
- AntifaFM 300-song catalog discovery, non-repeating rotation ledger, and LEGO stepped-plate / owned B-roll clip music-video factory (`S09A` in `src/antifafm_song_catalog.py`, `src/lego_music_video_factory.py`): joins local `suno_audio_cache/*.mp3` with `ffcpln_lyrics.db` + `lyrics_cache.db` millisecond karaoke timestamps, rotates deterministically across all ~300 owned songs per format before epoch rollover, and renders decode-verified `9:16` Shorts or `16:9` music videos (`lego_stepped` via `render_benchmark_excerpt` + `stitch_multi_act_story`; `clip_montage` via `HeadlessVideoOrchestrator.build_music_video` + ASS karaoke burn-in).
- Verified `Blood v0.0.26` freestanding WebAssembly policy, calendar/COPPA, reply-safety, channel-relative view-cohort, `012` Digital Twin random cooldown & 16kHz PCM16 DSP kernel (`YT-BLOOD-S01`..`S04` in `blood/yt_dae_kernel/`, `wasm/yt_dae_kernel.wasm`, `src/blood_wasm_kernel.py`): zero-capability (`caps: []`, `0` host imports, `17/17` `pkg/verify` formal proofs & mutation/property suites) `22,386`-byte `.wasm` kernel wired directly into live `DAEmon` runtime (`auto_moderator_dae.py`, `delay_utils.py`, `no_quota_antibot_pacing.py`, `comment_engagement_dae.py`, `dae_wsp15_spool.py`, `low_view_recovery.py`, `reply_context.py`, `media_signal_audit.py`, and `youtube_dae_heartbeat.py`).
- Video Lab media editor/assembler bridge (`video_lab_bridge.py`, `r11_short_qa_and_variant_prep.py`, `historical_emergence.py`): declarative zero-hardcoding channel/Brand-subchannel profile resolver, canonical `WSP_99` `0102_m2m_v1` + `video_lab_job.v1` job/lease/`STOP` admission, Shorts-UI-safe (`x<=888, y<=1440`) `1080x1920` `30fps` editorial archival assembler (continuous frame-exact trim, 1-frame ROI black-flash QA, source-static slide freeze classification, non-truncating 4–6 line verbatim caption layout, and disjoint R11 channel-variant/Short preparation with `Move2Japan -> UnDaoDu -> Antifa FM` priority & spoken-CTA public hold), multi-act story stitcher (`-c:v copy`), and declarative `historical_sequence.v1` 4-surface livestream reconciler + Short-to-Long-Form 1/day digestion schedule planner reusing `ScheduleTracker.preview_copy()`. Upstream source ranking/feeder, YouTube uploading/scheduling, and 24h/7d/28d WRE analytics remain in their existing owners.
- Remaining gates before live daily release: dedicated Antifa FM OAuth credential set verified to `UCVSmg5aOhP4tnQ9KFUg97qA`, verified image/video generation budget for equal-excerpt creative renders, independent human/peer visual + listening review, and `videos.list(part="status")` schedule readback qualification.

## Phase 2
- Visual generator integration (Veo3/Sora2) with deterministic prompts.
- Per-track visual style presets (retro MTV, lyric visualizer, abstract loops).
- Admitted visual generator integration (Nano Banana 2.1 / OpenRouter Flux storyboard + Gemini Omni 1.2 Flash or local stepped plates) under explicit cost bounds.
- Retained RSI evaluation via WRE `PatternMemory` only after independent evaluation and held-out reuse.

## Phase 3
- AI_overseer autonomous queue (generate -> schedule -> index).
- Telemetry + retry loop for failed builds.

## Proposed cross-module video identity and reward experiment (2026-11-16)

For LEGO-style and music-video outputs, reuse the existing Shorts production owner and its [video provenance/RSI/reward PoC](../youtube_shorts/docs/VIDEO_PROVENANCE_RSI_REWARDS_POC.md). Sequence: exact-copy/hash fixture -> signed provenance manifest -> watermark red-team benchmark -> WRE research qualification -> agent authority and gifted collectible policy -> isolated geometry research. Assembly remains here; do not create a second signing or NFT service. This is unimplemented research, not a Phase 0 completion claim.

Architectural clarification: this orchestrator is a reusable assembly candidate, not an antifaFM-specific or LEGO-only renderer. Any FoundUp producer may supply code-built scenes, animation, clips or other authorized assets. Keep cryptographic provenance and optional Mall collectible rewards behind separate adapters; see the [shared-tool boundary](../youtube_shorts/docs/VIDEO_PROVENANCE_RSI_REWARDS_POC.md#architectural-correction-shared-tool-not-a-channel-owned-product-012-2026-11-16). Do not duplicate existing FFmpeg/editor/publisher owners.
