# Headless Video Orchestrator TestModLog

## 2026-12-24 — Video Lab bridge, Shorts-safe editorial assembler, and multi-act stitcher offline suite

Command: `python -B -m pytest modules/communication/headless_video_orchestrator/tests/test_headless_video_orchestrator.py modules/communication/headless_video_orchestrator/tests/test_video_lab_bridge.py -o addopts=""`
Scope: Declarative channel & Brand subchannel resolution (zero hardcoded IDs), `STOP` file & finite UTC worker lease expiry enforcement (`WSP_91 §3.0`), `0102_m2m_v1` + `video_lab_job.v1` validation (rejecting non-verbatim Studio Ask summaries and non-boolean `made_for_kids`), immutable source pre-trimming + 24fps `audio_telemetry.v1`, `1080x1920` `30fps` Shorts-UI-safe (`x<=888, y<=1440`) editorial short assembly across both `framed_archival` (landscape) and zero-pillarbox `full_bleed_portrait` (`9:16` portrait) layouts passing `verify_rendered_output` (`0` black / `0` freeze / `0` clipped samples), and multi-act `-c:v copy` stitcher parity/mismatch/loudnorm honesty checks.

## 2026-11-16 — Initial offline staging and A/B/C benchmark contract suite

Command: `python -B -m pytest modules/communication/headless_video_orchestrator/tests/test_headless_video_orchestrator.py -o addopts=""`
Scope: Embedded SRT lyric vs. stage-direction parsing, M4A/MP3 16kHz correlation and `normalized_rms_positive_first_difference` quantiles, satire claim provenance gating, secondary-frame dimension mismatch rejection, Variant B low-res atlas upscale warning (`camera_only`), Variant C native-resolution + `multi_image_sequence_unreviewed` (`true_character_animation=False`), black/frozen render rejection (`FAILED_TECHNICAL_VERIFICATION`), unqualified calendar preview guard, strict `dry_run is True` / FoundUps channel / duplicate SHA256 refusal, `ScheduleTracker.preview_copy()` 1/day cadence, and `HeadlessVideoOrchestrator` upfront validation before FFmpeg subprocess launch. Synthetic media only; no creative quality or live YouTube/Drive claim.
