# Headless Video Orchestrator - Interface

## Public API

### `HeadlessVideoOrchestrator` (`src/orchestrator.py`)

`MusicVideoRequest` adds optional `render_profile` (`"legacy"` default or `"staging_720p"`), `max_duration_sec` (default `178.5`, strictly `<180.0` for Shorts staging), and `audio_fade_out_sec`. Profile, orientation, 4K refusal, and `<180.0s` bounds are validated upfront **before** any FFmpeg subprocess runs. `_overlay_audio` explicitly maps `0:v:0` and `1:a:0` with finite timeouts and Windows `CREATE_NO_WINDOW`.

### Antifa FM Staging & Benchmark Utilities (`src/media_signal_audit.py`, `src/antifafm_staging.py`)

- `probe_media_artifact(path) -> dict`: SHA256, container/stream durations, geometry/fps, and explicit `subtitle_streams` / `has_embedded_subtitles`.
- `parse_embedded_srt(srt_text, *, max_audio_duration_sec=None) -> dict`: Separates positive-duration `lyric_cues` from zero-duration or bracketed `[...]` `stage_directions`; `audio_alignment_verified` remains `False`.
- `compare_audio_sources(path_a, path_b) -> dict`: Compares decoded 16kHz mono RMS envelope correlation and duration delta across containers (e.g. `.m4a` vs `.mp3`).
- `analyze_audio_16k_mono(path, *, quantile=0.85, preferred_max_sec=178.5, hard_limit_sec=180.0) -> dict`: Computes 16kHz mono normalized RMS and `normalized_rms_positive_first_difference` quantiles (`selection_threshold_validated=False`, `musical_ending_verified=False`).
- `audit_satire_claims(claims) -> dict`: Fails closed on unverified factual assertions (`numeric_stat`, `benefit_claim`, `constitutional_legal`, `phone_number`, `allegation`) and official Onion/Spy affiliation claims.
- `render_benchmark_excerpt(...) -> dict`: Validates every source frame's dimensions, renders deterministic `720x1280` or `1280x720` `24fps` `H.264/yuv420p` `AAC 192k` excerpts (reusing `VideoEditor` with isolated temp dir for multi-segment stitches), and writes `antifafm_cut_manifest.v1` JSON. Still pan/zoom is labeled `camera_only`; multi-hash sequences are labeled `multi_image_sequence_unreviewed` (`true_character_animation=False` until independent human/peer visual evaluation). Native crop ratios `<1.0` set `upscale_interpolation_warning=True`. `rsi_promotion_status` stays `"candidate_unpromoted"`.
- `verify_rendered_output(video_path, ...) -> dict`: Runs full `ffmpeg -f null -` decode with `blackdetect`/`freezedetect`, H264/yuv420p/AAC/frame-count/`<180s` and per-channel PCM sample-peak checks (`stereo_true_peak_certified=False`, `visual_and_listening_review_verified=False`). Black or frozen (`>=2.5s`) cuts fail closed (`FAILED_TECHNICAL_VERIFICATION`); passing technical checks return `TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED`.
- `plan_daily_publish_slots(...)` & `stage_antifafm_daily_candidate(...)`: Reuses `ScheduleTracker(..., persist=False).preview_copy()` with `max_per_day=1` (`calendar_inventory_qualified=False` unless Studio inventory is complete), enforces canonical Antifa FM channel `UCVSmg5aOhP4tnQ9KFUg97qA`, blocks duplicate SHA256s, and refuses `dry_run is not True` before any uploader/service construction.
- `extract_24fps_audio_telemetry(path, *, fps=24, quantile=0.85) -> dict`: Emits deterministic `audio_telemetry.v1` per-frame RMS, normalized RMS, and positive `onset_flux` transients.

### Video Lab Editor / Assembler Bridge (`src/video_lab_bridge.py`)

- `resolve_declarative_channel_profile(channel_key, *, profiles_config, env=None, registry_channels=None, require_channel_id=False) -> dict`: Resolves channel and Brand subchannel editorial/safe-zone metadata strictly from declarative config + env/registry indirection (zero hardcoded channel IDs, handles, or OAuth set integers).
- `check_stop_and_lease(*, stop_file_path=None, lease_owner, lease_expires_at, now_utc=None) -> dict`: Enforces fail-closed `STOP` file detection and `WSP_91 §3.0` finite UTC worker lease expiry.
- `validate_video_lab_job_manifest(envelope, ...) -> dict` & `stage_incoming_job_package(...) -> dict`: Validates canonical `WSP_99` `0102_m2m_v1` task envelope wrapping `video_lab_job.v1`, hash-bound `job_id`, separate `recording_date_label` vs. `verified_published_at` provenance, explicit boolean `made_for_kids` & `contains_synthetic_media`, verbatim caption provenance (rejecting non-verbatim Studio Ask summaries), immutable source preservation, `synced_cues.srt`, and `audio_telemetry.json`.
- `assemble_editorial_short(...) -> dict`: Assembles `1080x1920` `30fps` `H.264/yuv420p` + `48kHz` `AAC` Shorts inside YouTube Shorts UI safe zones (`x<=888`, `y<=1440`), auto-selecting `framed_archival` for landscape clips and zero-pillarbox `full_bleed_portrait` for portrait (`height > width`) clips, applies per-segment RMS leveling + boundary `afade`s, drifting end-card with low-level ambient bed, runs `verify_rendered_output`, and writes `video_lab_output.v1` `.provenance.json`.
- `stitch_multi_act_story(act_paths, output_path, *, expected_sha256s=None, normalize_loudness_lufs=None) -> dict`: Verifies stream parity & SHA-256 across `2..24` acts, stream-copies video (`-c:v copy`), and sets `audio_stream_copied_lossless=False` whenever `normalize_loudness_lufs` re-encodes audio (`-c:a aac`).
