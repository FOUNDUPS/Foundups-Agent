# -*- coding: utf-8 -*-
"""Layer 8 regressions: Long-Form upload Ask timeout scaling & stale catalog orphan recovery."""
from __future__ import annotations

import json
import os
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from modules.ai_intelligence.video_indexer.src import studio_ask_indexer as studio
from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import StudioAskIndexer


def test_upload_content_type_scales_ask_response_and_total_budgets(monkeypatch):
    indexer = StudioAskIndexer()

    assert indexer._effective_timeouts(None) == (60.0, 180.0)
    assert indexer._effective_timeouts("short") == (60.0, 180.0)
    assert indexer._effective_timeouts("upload") == (150.0, 240.0)

    monkeypatch.setenv("YT_ASK_UPLOAD_RESPONSE_TIMEOUT_SECONDS", "165")
    monkeypatch.setenv("YT_ASK_UPLOAD_TOTAL_BUDGET_SECONDS", "270")
    assert indexer._effective_timeouts("upload") == (165.0, 270.0)

    # Instance/test overrides must never be clobbered by upload scaling.
    indexer.RESPONSE_TIMEOUT_SECONDS = 0.08
    indexer.ASK_TOTAL_RUNTIME_BUDGET_SECONDS = 6.2
    assert indexer._effective_timeouts("upload") == (0.08, 6.2)


def test_stale_catalog_orphan_claim_clears_old_inflight_but_keeps_unavailable_and_recent(tmp_path):
    pending_dir = tmp_path / ".ask-pending"
    pending_dir.mkdir(parents=True)

    # 1. Settled negative receipt (studio_source_unavailable) is never unlinked.
    unavail = pending_dir / "30BQMLHGA-4"
    unavail.write_text(
        json.dumps({"video": "30BQMLHGA-4", "outcome": "studio_source_unavailable"}),
        encoding="utf-8",
    )
    old_ts = time.time() - 7200
    os.utime(unavail, (old_ts, old_ts))
    assert studio._clear_stale_catalog_orphan_claim(unavail, max_age_seconds=600.0) is False
    assert unavail.exists()

    # 2. Recent in-flight claim (< max_age_seconds) is preserved.
    fresh = pending_dir / "JeuFQ0lCeTQ"
    fresh.write_text(json.dumps({"video": "JeuFQ0lCeTQ"}), encoding="utf-8")
    assert studio._clear_stale_catalog_orphan_claim(fresh, max_age_seconds=600.0) is False
    assert fresh.exists()

    # 3. Stale orphaned in-flight claim (>= max_age_seconds, no settled outcome) is cleared.
    orphan = pending_dir / "nEM-OcBq90Q"
    orphan.write_text(json.dumps({"video": "nEM-OcBq90Q"}), encoding="utf-8")
    os.utime(orphan, (old_ts, old_ts))
    assert studio._clear_stale_catalog_orphan_claim(orphan, max_age_seconds=600.0) is True
    assert not orphan.exists()


@pytest.mark.asyncio
async def test_empty_verified_catalog_qualifies_complete_and_timeout_cooldown_skips(monkeypatch):
    driver = SimpleNamespace(
        current_url="https://studio.youtube.com/",
        get=lambda _u: None,
        execute_script=lambda *_a, **_k: "no_sort_button",
        find_elements=lambda *_a, **_k: [],
    )
    indexer = StudioAskIndexer(driver=driver, max_videos_per_cycle=2)
    monkeypatch.setattr(indexer, "_human_delay", AsyncMock())
    monkeypatch.setattr(studio, "get_channel_by_id", lambda cid: {"id": cid, "key": "us_story_time", "name": "Us Story Time"})

    summary = await indexer.index_channel_videos("UCfo9NxwyjAQvaVn3cEjXT4g", content_type="short")
    assert summary["indexed"] == 0
    assert summary["complete_for_visible_catalog"] is True


def test_visibility_cell_accepts_age_and_member_subbadges_without_weakening_visibility():
    from modules.platform_integration.youtube_shorts_scheduler.src.schedule_inventory import (
        _is_pending_upload_row,
        _visibility_cell_matches,
    )

    assert _visibility_cell_matches("Unlisted", "unlisted") is True
    assert _visibility_cell_matches("Unlisted\n18+ only", "unlisted") is True
    assert _visibility_cell_matches("Public\n18+ only", "public") is True
    assert _visibility_cell_matches("Public\nMembers only", "public") is True
    assert _visibility_cell_matches("Private", "unlisted") is False
    assert _visibility_cell_matches("Scheduled\nDec 28, 2026", "unlisted") is False
    assert _visibility_cell_matches("Unlisted\nScheduled", "unlisted") is False
    assert _is_pending_upload_row({"schedule_text": "Pending"}, "unlisted") is True
    assert _is_pending_upload_row({"schedule_text": "Pending"}, "public") is False
    assert _is_pending_upload_row({"schedule_text": "Private"}, "unlisted") is False

