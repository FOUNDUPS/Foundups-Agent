# -*- coding: utf-8 -*-
"""Unit, Integration & Blood v0.0.26 WASM Differential Parity Tests for `seo_optimizer`."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from modules.ai_intelligence.seo_optimizer.src import (
    SEOAutoResearchLedger,
    channel_effective_pipe_target,
    compute_reschedule_priority,
    evaluate_autoresearch_lift,
    is_protected_video,
    run_zero_unlisted_seo_reschedule_pass,
    score_seo_metadata,
    score_video_seo_copy,
    verify_seo_wasm_artifact,
)
from modules.ai_intelligence.seo_optimizer.src.seo_wasm_bridge import (
    FLAG_GENERIC_TEMPLATE_SPAM,
    FLAG_HAS_ASK_GROUNDING,
    FLAG_LONG_FORM_UPLOAD,
    FLAG_TOPIC_ALIGNED,
    LIFT_CONFIRMED,
    LIFT_PENDING_24H,
    LIFT_UNDERPERFORMED,
    TIER_CRITICAL_REWRITE,
    TIER_PASS,
)
from modules.ai_intelligence.video_indexer.src.copy_review import (
    audit_video_seo,
    build_seo_ask_prompt,
    compose_seo_copy,
)
from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import _score_channel_indexing_need
from modules.infrastructure.foundups_selenium.src.human_behavior import HumanBehavior
from modules.platform_integration.youtube_shorts_scheduler.src.channel_config import get_channel_config
from modules.platform_integration.youtube_shorts_scheduler.src.peak_window import (
    ANTIFAFM_CHANNEL_ID,
    get_peak_slots_et,
    is_antifafm,
)


def test_seo_wasm_artifact_wsp71_zero_imports_and_parity():
    info = verify_seo_wasm_artifact()
    assert info["host_imports"] == 0
    assert info["wasm_bytes"] == 3859

    cases = [
        (54, 0, 165, 3, 4, FLAG_LONG_FORM_UPLOAD | FLAG_HAS_ASK_GROUNDING | FLAG_TOPIC_ALIGNED),
        (46, 2, 140, 2, 0, FLAG_GENERIC_TEMPLATE_SPAM | FLAG_HAS_ASK_GROUNDING),
        (10, 0, 20, 8, 0, 0),
    ]
    for args in cases:
        w = score_seo_metadata(*args, backend="wasm")
        p = score_seo_metadata(*args, backend="python")
        assert w == p

    assert score_seo_metadata(*cases[0], backend="wasm")[0] == TIER_PASS
    assert score_seo_metadata(*cases[1], backend="wasm")[0] == TIER_CRITICAL_REWRITE

    for l_args in ((3600, 1, 200, 50), (90000, 1, 400, 12), (650000, 20, 200, 20)):
        assert evaluate_autoresearch_lift(*l_args, backend="wasm") == evaluate_autoresearch_lift(*l_args, backend="python")

    assert evaluate_autoresearch_lift(3600, 1, 200, 50, backend="wasm")[0] == LIFT_PENDING_24H
    assert evaluate_autoresearch_lift(90000, 1, 400, 12, backend="wasm")[0] == LIFT_CONFIRMED
    assert evaluate_autoresearch_lift(650000, 20, 200, 20, backend="wasm")[0] == LIFT_UNDERPERFORMED

    p0_wasm = compute_reschedule_priority(0, 10, 400, 2200, 0, backend="wasm")
    p0_py = compute_reschedule_priority(0, 10, 400, 2200, 0, backend="python")
    p_hi = compute_reschedule_priority(3, 10, 200, 8000, 0, backend="wasm")
    p_blk = compute_reschedule_priority(0, 10, 400, 2200, 1, backend="wasm")
    assert p0_wasm == p0_py and p0_wasm > p_hi and p_blk == 0


def test_antifafm_8_per_day_cadence_and_pipe_target_48(monkeypatch):
    monkeypatch.delenv("YT_PIPE_TARGET_ANTIFAFM", raising=False)
    assert is_antifafm(ANTIFAFM_CHANNEL_ID) is True
    slots = get_peak_slots_et(ANTIFAFM_CHANNEL_ID)
    assert len(slots) == 8
    assert slots[0] in ("08:00", "00:00") and len(set(slots)) == 8
    cfg = get_channel_config("antifafm")
    assert cfg["max_per_day"] == 8
    assert channel_effective_pipe_target("antifafm", 20) == 48
    assert channel_effective_pipe_target("antifafm", 0) == 0


def test_fast_human_type_and_short_context_implicit_ask_prompt():
    prompt = build_seo_ask_prompt(
        "🔥 #FFCPLN Anti-Fascist Music Exposing #MAGA ⚠️",
        "_18t41O3_tk",
        content_type="short",
        on_video_page=True,
    )
    assert "this open video" in prompt
    assert "studio.youtube.com/video/" not in prompt
    assert "titled " not in prompt
    assert '"source_video_id":"_18t41O3_tk"' in prompt
    assert "Highlight" in prompt

    el = MagicMock()
    el.get_attribute.side_effect = lambda k: "true" if k == "contenteditable" else ""
    driver = MagicMock()
    hb = HumanBehavior(driver)
    with patch("time.sleep"):
        hb.human_type(el, prompt)
    # Fast touch-typist bursts send ~6-14 char chunks (~40-90 calls vs ~300+ char-by-char)
    assert 15 <= el.send_keys.call_count <= 120
    for call in el.send_keys.call_args_list:
        assert "\n" not in call.args[0]

    # Multi-line string passed into contenteditable must NEVER emit raw '\n' or '\r'
    el.reset_mock()
    with patch("time.sleep"):
        hb.human_type(el, "line one\r\nline two\nline three")
    for call in el.send_keys.call_args_list:
        assert "\n" not in call.args[0] and "\r" not in call.args[0]


def test_audit_video_seo_upgrades_antifafm_boilerplate_and_indexing_unlisted_gap(tmp_path):
    idx = {
        "video_id": "_18t41O3_tk",
        "channel": "antifafm",
        "saved_ask_summary": {
            "source_video_id": "_18t41O3_tk",
            "content_category": "ffcpln_music",
            "topics": ["Anti-Fascist Protest Song", "Federal Court Ruling"],
            "topic_summary": "Anti-fascist protest song examining a federal court ruling and redacted files.",
            "suggested_title": "Anti-Fascist Protest Song: Federal Court Ruling & Redacted Files",
            "viewer_description": "An original protest track breaking down a federal court ruling and newly surfaced redacted files.",
            "hashtags": ["#AntifaFM", "#ProtestMusic", "#CourtRuling"],
            "segments": [{"time": "0:00", "topic": "Court Ruling", "summary": "Opening verse on court ruling."}],
        },
    }
    spam_title = "🔥 #FFCPLN Anti-Fascist Music Exposing #MAGA ⚠️"
    issues = audit_video_seo(spam_title, "short stub", video_id="_18t41O3_tk", content_type="short", index=idx)
    assert any(
        k in issues
        for k in ("seo_title_ask_upgrade_recommended", "seo_title_hashtag_stuffed", "seo_title_generic_template")
    )
    import json

    new_t, new_d = compose_seo_copy(
        spam_title,
        "short stub",
        json.dumps(idx["saved_ask_summary"]),
        "_18t41O3_tk",
        content_type="short",
        seo_issues=issues,
        allow_title_upgrade=True,
        allow_description_upgrade=True,
        channel_key="antifafm",
    )
    assert new_t == "Anti-Fascist Protest Song: Federal Court Ruling & Redacted Files"
    assert "federal court ruling" in new_d.lower()

    # Unlisted YouTube Studio count > local artifact count must register in non_ask_backlog
    cache = {"antifafm": {"channel_id": ANTIFAFM_CHANNEL_ID, "last_unlisted_count": 16}}
    need = _score_channel_indexing_need(
        {"id": ANTIFAFM_CHANNEL_ID, "key": "antifafm"}, tmp_path, schedule_cache=cache
    )
    assert need["non_ask_backlog"] >= 16


def test_autoresearch_ledger_and_zero_unlisted_rescheduler_pass(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_ZERO_UNLISTED_SEO_RESCHEDULE_ENABLED", "1")
    monkeypatch.setenv("YT_PUBLIC_RESCHEDULE_APPLY", "1")
    assert is_protected_video("t75gG4gMgVE") is True

    ledger = SEOAutoResearchLedger("antifafm", base_dir=tmp_path)
    t0 = 1_800_000_000.0
    rec = ledger.record_intervention(
        channel_id=ANTIFAFM_CHANNEL_ID,
        video_id="vid_old_lift",
        action="zero_unlisted_re_seo",
        views_before=1,
        age_days_before=4.0,
        title_before="🔥 #FFCPLN Anti-Fascist Music Exposing #MAGA ⚠️",
        title_after="Protest Anthem: Redacted Court Files",
        description_before="",
        description_after="Full breakdown of redacted court files.\n\n#AntifaFM #CourtFiles",
        visibility_before="public",
        applied_hashtags=["#AntifaFM", "#CourtFiles"],
        now_ts=t0 - 95000.0,
    )
    assert rec["intervention"]["seo_score_delta_bp"] > 2000
    assert ledger.is_in_cooldown("vid_old_lift", now_ts=t0) is True

    eval_out = ledger.evaluate_checkpoints(
        [{"video_id": "vid_old_lift", "views": 18}],
        now_ts=t0,
    )
    assert eval_out["lift_confirmed"] == 1
    assert "#CourtFiles" in eval_out["promoted_hashtags"]

    # End-to-end zero-unlisted reschedule pass on lowest-view candidate `vid_zero`
    dom = MagicMock()
    dom.read_edit_page_visibility.return_value = "public"
    dom.begin_policy_edit.return_value = SimpleNamespace(
        original={"title": "🔥 #FFCPLN Anti-Fascist Music Exposing #MAGA ⚠️", "description": "old"}
    )
    dom.schedule_video.return_value = True
    tracker = MagicMock()
    tracker.get_next_available_slot.return_value = ("Jan 3, 2027", "8:00 AM")
    sched = SimpleNamespace(
        dry_run=False,
        channel_key="antifafm",
        channel_id=ANTIFAFM_CHANNEL_ID,
        channel_tz="America/New_York",
        content_type="short",
        driver=MagicMock(),
        dom=dom,
        tracker=tracker,
        time_slots=["8:00 AM", "10:00 AM"],
        max_per_day=8,
    )
    fake_ask_res = SimpleNamespace(
        success=True,
        error=None,
        topics=["Protest Song", "Court Ruling"],
    )
    import json
    from modules.ai_intelligence.video_indexer.src.ask_answer import response_digest

    raw_answer = json.dumps({
        "source_video_id": "v1dZ3r0View",
        "content_category": "ffcpln_music",
        "topic_summary": "Protest song dissecting federal court ruling.",
        "topics": ["Protest Song", "Court Ruling"],
        "hashtags": ["#AntifaFM", "#ConstitutionalLaw"],
        "suggested_title": "Protest Song: Federal Court Ruling Explained",
        "viewer_description": "Original protest song dissecting the federal court ruling and constitutional stakes.",
        "segments": [{"time": "0:00", "topic": "Court Ruling", "summary": "Opening verse on court ruling."}],
    })
    fake_idx_doc = {
        "video_id": "v1dZ3r0View",
        "channel": "antifafm",
        "metadata": {
            "provenance": {
                "provider": "youtube_studio_ask",
                "requested_video_id": "v1dZ3r0View",
                "response_video_id": "v1dZ3r0View",
                "identity_verified": True,
                "response_sha256": response_digest(raw_answer),
            }
        },
        "gemini_summary": {"ask_response": raw_answer},
        "saved_ask_summary": json.loads(raw_answer),
    }
    pub_rows = [
        {"video_id": "v1dZ3r0View", "views": 0, "published_text": "Jan 1, 2026", "title": "🔥 #FFCPLN Anti-Fascist Music Exposing #MAGA ⚠️"},
        {"video_id": "t75gG4gMgVE", "views": 0, "published_text": "Jan 1, 2026", "title": "Protected"},
        {"video_id": "v1dTopPerf1", "views": 40, "published_text": "Jan 1, 2026", "title": "Top 1"},
        {"video_id": "v1dTopPerf2", "views": 50, "published_text": "Jan 1, 2026", "title": "Top 2"},
    ]
    with patch(
        "modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler.ContentPageScheduler.navigate_to_content",
        return_value=True,
    ), patch(
        "modules.platform_integration.youtube_shorts_scheduler.src.schedule_inventory.collect_public_inventory",
        return_value={"videos": pub_rows},
    ), patch(
        "modules.platform_integration.youtube_shorts_scheduler.src.channel_config.verify_schedule_target_access",
        return_value={"verified": True},
    ), patch(
        "modules.ai_intelligence.video_indexer.src.studio_ask_indexer.StudioAskIndexer.ask_about_video",
        new=AsyncMock(return_value=fake_ask_res),
    ), patch(
        "modules.ai_intelligence.video_indexer.src.studio_ask_indexer.StudioAskIndexer._ask_result_to_index_data",
        return_value=fake_idx_doc,
    ):
        out = asyncio.run(run_zero_unlisted_seo_reschedule_pass(sched, max_candidates=2, base_dir=tmp_path))

    assert out["status"] == "optimized"
    assert len(out["optimized"]) == 1
    assert out["optimized"][0]["video_id"] == "v1dZ3r0View"
    assert out["optimized"][0]["new_title"] == "Protest Song: Federal Court Ruling Explained"
    assert len(out["rescheduled"]) == 1
    dom.edit_title.assert_called_once_with("Protest Song: Federal Court Ruling Explained")
