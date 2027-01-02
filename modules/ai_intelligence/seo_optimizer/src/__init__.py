# -*- coding: utf-8 -*-
"""Canonical YouTube SEO Optimizer Module (`modules/ai_intelligence/seo_optimizer`)."""

from .autoresearch_ledger import (
    AUTORESEARCH_EVENTS_FILENAME,
    AUTORESEARCH_LEDGER_FILENAME,
    DEFAULT_PROTECTED_VIDEO_IDS,
    SEOAutoResearchLedger,
    channel_effective_pipe_target,
    env_truthy,
    is_protected_video,
    score_video_seo_copy,
    zero_unlisted_reschedule_enabled,
)
from .seo_wasm_bridge import (
    EXPECTED_SEO_WASM_SHA256,
    compute_reschedule_priority,
    evaluate_autoresearch_lift,
    score_seo_metadata,
    verify_seo_wasm_artifact,
)
from .studio_seo_rescheduler import (
    ensure_unlisted_ask_seo_before_schedule,
    run_zero_unlisted_seo_reschedule_pass,
)

__all__ = [
    "AUTORESEARCH_EVENTS_FILENAME",
    "AUTORESEARCH_LEDGER_FILENAME",
    "DEFAULT_PROTECTED_VIDEO_IDS",
    "EXPECTED_SEO_WASM_SHA256",
    "SEOAutoResearchLedger",
    "channel_effective_pipe_target",
    "compute_reschedule_priority",
    "ensure_unlisted_ask_seo_before_schedule",
    "env_truthy",
    "evaluate_autoresearch_lift",
    "is_protected_video",
    "run_zero_unlisted_seo_rescheduler_pass",
    "run_zero_unlisted_seo_reschedule_pass",
    "score_seo_metadata",
    "score_video_seo_copy",
    "verify_seo_wasm_artifact",
    "zero_unlisted_reschedule_enabled",
]

run_zero_unlisted_seo_rescheduler_pass = run_zero_unlisted_seo_reschedule_pass
