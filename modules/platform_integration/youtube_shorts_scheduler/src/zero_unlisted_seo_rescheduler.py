# -*- coding: utf-8 -*-
"""Thin adapter delegating to canonical `modules.ai_intelligence.seo_optimizer`."""

from modules.ai_intelligence.seo_optimizer.src.autoresearch_ledger import (
    AUTORESEARCH_EVENTS_FILENAME,
    AUTORESEARCH_LEDGER_FILENAME,
    DEFAULT_PROTECTED_VIDEO_IDS,
    SEOAutoResearchLedger,
    channel_effective_pipe_target,
    is_protected_video,
    score_video_seo_copy,
    zero_unlisted_reschedule_enabled,
)
from modules.ai_intelligence.seo_optimizer.src.studio_seo_rescheduler import (
    ensure_unlisted_ask_seo_before_schedule,
    run_zero_unlisted_seo_reschedule_pass,
)

__all__ = [
    "AUTORESEARCH_EVENTS_FILENAME",
    "AUTORESEARCH_LEDGER_FILENAME",
    "DEFAULT_PROTECTED_VIDEO_IDS",
    "SEOAutoResearchLedger",
    "channel_effective_pipe_target",
    "ensure_unlisted_ask_seo_before_schedule",
    "is_protected_video",
    "run_zero_unlisted_seo_reschedule_pass",
    "score_video_seo_copy",
    "zero_unlisted_reschedule_enabled",
]
