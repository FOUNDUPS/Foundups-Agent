"""
Headless Video Orchestrator exports.
"""

from .orchestrator import (
    HeadlessVideoOrchestrator,
    MusicVideoRequest,
    MusicVideoOutput,
    MusicVideoBuildError,
)
from .oss_adapters import run_ai_shorts_generator, ExternalToolError
from .antifafm_staging import (
    ANTIFAFM_CANONICAL_CHANNEL_ID,
    CutSpec,
    analyze_audio_16k_mono,
    audit_satire_claims,
    check_duplicate_delivery,
    compare_audio_sources,
    parse_embedded_srt,
    plan_daily_publish_slots,
    probe_media_artifact,
    render_benchmark_excerpt,
    sha256_file,
    stage_antifafm_daily_candidate,
    verify_rendered_output,
)
from .media_signal_audit import extract_24fps_audio_telemetry, measure_ebur128_loudness_and_true_peak
from .video_lab_bridge import (
    EditorialSegmentSpec,
    EndCardSpec,
    FORBIDDEN_CAPTION_SOURCES,
    VerbatimCaptionCue,
    assemble_editorial_short,
    build_kitchen_videos_handoff_packet,
    check_stop_and_lease,
    extract_verbatim_cues_from_video_index,
    resolve_declarative_channel_profile,
    stage_incoming_job_package,
    stitch_multi_act_story,
    validate_video_lab_job_manifest,
)

__all__ = [
    "HeadlessVideoOrchestrator",
    "MusicVideoRequest",
    "MusicVideoOutput",
    "MusicVideoBuildError",
    "run_ai_shorts_generator",
    "ExternalToolError",
    "ANTIFAFM_CANONICAL_CHANNEL_ID",
    "CutSpec",
    "EditorialSegmentSpec",
    "EndCardSpec",
    "FORBIDDEN_CAPTION_SOURCES",
    "VerbatimCaptionCue",
    "analyze_audio_16k_mono",
    "assemble_editorial_short",
    "audit_satire_claims",
    "build_kitchen_videos_handoff_packet",
    "check_duplicate_delivery",
    "check_stop_and_lease",
    "compare_audio_sources",
    "extract_24fps_audio_telemetry",
    "extract_verbatim_cues_from_video_index",
    "measure_ebur128_loudness_and_true_peak",
    "parse_embedded_srt",
    "plan_daily_publish_slots",
    "probe_media_artifact",
    "render_benchmark_excerpt",
    "resolve_declarative_channel_profile",
    "sha256_file",
    "stage_antifafm_daily_candidate",
    "stage_incoming_job_package",
    "stitch_multi_act_story",
    "validate_video_lab_job_manifest",
    "verify_rendered_output",
]
