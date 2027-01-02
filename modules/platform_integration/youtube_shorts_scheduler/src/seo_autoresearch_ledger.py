# -*- coding: utf-8 -*-
"""Thin adapter delegating to canonical `modules.ai_intelligence.seo_optimizer`."""

from modules.ai_intelligence.seo_optimizer.src.autoresearch_ledger import (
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

__all__ = [
    "AUTORESEARCH_EVENTS_FILENAME",
    "AUTORESEARCH_LEDGER_FILENAME",
    "DEFAULT_PROTECTED_VIDEO_IDS",
    "SEOAutoResearchLedger",
    "channel_effective_pipe_target",
    "env_truthy",
    "is_protected_video",
    "score_video_seo_copy",
    "zero_unlisted_reschedule_enabled",
]
