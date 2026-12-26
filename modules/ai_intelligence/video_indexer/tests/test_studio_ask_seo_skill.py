# -*- coding: utf-8 -*-
"""Unit tests for `studio_ask_seo` skill (SEO Title/Description Audit, Chapter Composer,
RSI-cohort-aware Ask Studio prompt builder), Shorts->Long-Form Related Video matching,
High-DPI Studio viewport + left-drawer recovery, and 24h/7d RSI Lift Ledger."""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest

from modules.ai_intelligence.video_indexer.skillz.studio_ask_seo.seo_engine import (
    audit_video_seo,
    build_seo_ask_prompt,
    compose_seo_copy,
    execute_skill,
    select_related_longform_video,
)
from modules.ai_intelligence.video_indexer.src.ask_answer import response_digest
from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import (
    build_index_metadata_context,
)


VIDEO_ID = "KQ7Tq6SeAs4"


def _make_index(
    video_id: str = VIDEO_ID,
    channel: str = "antifafm",
    *,
    category: str = "ice_remix",
    topics: list[str] | None = None,
    suggested_title: str | None = "Inside the 5-Minute Community Defense Briefing & Legal Rights Guide",
    viewer_description: str | None = (
        "Break down the five-minute community defense briefing covering constitutional "
        "know-your-rights steps, witness documentation, and rapid legal support networks."
    ),
    segments: list[dict[str, str]] | None = None,
) -> tuple[dict, str]:
    ans: dict = {
        "source_video_id": video_id,
        "content_category": category,
        "topics": topics or ["Community Defense", "Know Your Rights", "Legal Support"],
        "segments": segments
        or [
            {"time": "0:00", "topic": "Community Defense Briefing", "summary": "Opening context on local rapid response."},
            {"time": "1:45", "topic": "Know Your Rights Checklist", "summary": "Constitutional protections during questioning."},
            {"time": "3:30", "topic": "Witness Documentation Protocol", "summary": "How observers verify badge and time details."},
        ],
    }
    if suggested_title is not None:
        ans["suggested_title"] = suggested_title
    if viewer_description is not None:
        ans["viewer_description"] = viewer_description
    raw = json.dumps(ans, ensure_ascii=False, separators=(",", ":"))
    index = {
        "video_id": video_id,
        "channel": channel,
        "indexed_at": "2026-12-24T12:00:00+00:00",
        "transcript_source": "gemini_summary",
        "success": True,
        "metadata": {
            "retrieval_eligible": True,
            "topics": ans["topics"],
            "provenance": {
                "provider": "youtube_studio_ask",
                "capture": "settled_studio_edit_answer",
                "identity_verified": True,
                "requested_video_id": video_id,
                "response_video_id": video_id,
                "response_sha256": response_digest(raw),
            },
        },
        "gemini_summary": {"ask_response": raw},
    }
    return index, raw


def test_audit_catches_raw_filename_thin_description_and_missing_longform_chapters():
    index, _ = _make_index()
    issues = audit_video_seo(
        "clip_04_final",
        "Highlight clip #Shorts",
        video_id=VIDEO_ID,
        content_type="upload",
        index=index,
    )
    assert "seo_title_filename_or_stub" in issues
    assert "seo_description_thin" in issues
    assert "seo_chapters_missing" in issues


def test_audit_flags_legacy_index_missing_creation_fields_for_reask():
    index, _ = _make_index(suggested_title=None, viewer_description=None)
    issues = audit_video_seo(
        "Rich human title on community defense rights",
        "A detailed human-written description covering constitutional protections and legal observer steps.",
        video_id=VIDEO_ID,
        content_type="short",
        index=index,
    )
    assert "seo_creation_fields_missing" in issues


def test_compose_seo_copy_upgrades_weak_title_enriches_body_adds_chapters_and_keeps_links():
    index, payload = _make_index()
    orig_title = "stream_clip_7"
    orig_desc = "Full stream: https://youtube.com/watch?v=abc12345678 #antifaFM"
    issues = audit_video_seo(
        orig_title, orig_desc, video_id=VIDEO_ID, content_type="upload", index=index
    )
    new_title, new_desc = compose_seo_copy(
        orig_title,
        orig_desc,
        payload,
        VIDEO_ID,
        content_type="upload",
        seo_issues=issues,
    )
    assert new_title == "Inside the 5-Minute Community Defense Briefing & Legal Rights Guide"
    assert "Break down the five-minute community defense briefing" in new_desc
    assert any(
        urlsplit(tok).hostname == "youtube.com" and urlsplit(tok).query == "v=abc12345678"
        for tok in new_desc.split()
    )
    assert "Chapters:\n0:00 Community Defense Briefing\n1:45 Know Your Rights Checklist" in new_desc
    assert f"[Ask Studio video index {VIDEO_ID} " in new_desc


def test_build_index_metadata_context_applies_seo_upgrade_and_omits_shorts_tag_on_upload(tmp_path, monkeypatch):
    monkeypatch.setenv("YT_STUDIO_SEO_ENHANCE", "1")
    ch_dir = tmp_path / "antifafm"
    ch_dir.mkdir(parents=True)
    index, _ = _make_index()
    (ch_dir / f"{VIDEO_ID}.json").write_text(json.dumps(index), encoding="utf-8")

    ctx = build_index_metadata_context(
        channel_key="antifafm",
        video_id=VIDEO_ID,
        original_title="August 7, 2026",
        base_description="https://antifafm.com",
        base_dir=tmp_path,
        content_type="upload",
    )
    assert ctx is not None
    assert ctx.new_title == "Inside the 5-Minute Community Defense Briefing & Legal Rights Guide"
    assert "Chapters:\n0:00 Community Defense Briefing" in ctx.new_description
    assert any(urlsplit(tok).hostname == "antifafm.com" for tok in ctx.new_description.split())
    assert "#Shorts" not in ctx.new_description


@pytest.mark.parametrize("inherited", [True, False])
@pytest.mark.parametrize("content_type", ["short", "upload"])
def test_ordinary_ask_publication_metadata(tmp_path, monkeypatch, inherited, content_type):
    from modules.infrastructure.shared_utilities import youtube_channel_registry as registry
    from modules.platform_integration.youtube_shorts_scheduler.src import index_weave, video_policy

    topic_title = "How Federal Labor Policy Changes Affect Union Workers"
    prefix = "Highlight 19:27 - 24:23 from "
    title = prefix + "Parent stream" if inherited else "Highlight reel from the community meeting"
    index, payload = _make_index(suggested_title=prefix + topic_title + " #Unions")
    monkeypatch.setattr(index_weave, "load_index_json", lambda **kwargs: index)
    monkeypatch.setattr(index_weave, "extract_winning_channel_hashtags", lambda *a, **kw: ["#One", "#Two"])
    monkeypatch.setattr(registry, "get_channel_by_key", lambda _: {"shorts": {"description_hashtag": "#antifaFM"}})
    monkeypatch.setenv("YT_SCHEDULER_INDEX_TOPIC_HASHTAGS", "true")
    monkeypatch.setenv("YT_STUDIO_SEO_ENHANCE", "0")
    body = "Credits: studio team.\nhttps://example.org/credits\n#Original"
    kwargs = dict(channel_key="antifafm", video_id=VIDEO_ID, base_dir=tmp_path, content_type=content_type)
    ctx = build_index_metadata_context(original_title=title, base_description=body, **kwargs)
    assert ctx.new_title == (topic_title if inherited else title)
    assert bool(video_policy.metadata_audit_issues(title, body)) is inherited
    assert ctx.new_description.startswith(body + "\n\n")
    head, block = ctx.new_description.split("[Ask Studio video index ")
    assert "#CommunityDefense" in head and "#antifaFM" in head
    assert ("#Shorts" in head) is (content_type == "short")
    assert block.splitlines()[1:] == [payload, "[/Ask Studio video index]"]
    retry = build_index_metadata_context(original_title=ctx.new_title, base_description=ctx.new_description, **kwargs)
    assert retry == ctx
    legacy = body + "\n\n[Ask Studio video index " + block + "\nPhoto credit: archive."
    repaired = build_index_metadata_context(original_title=ctx.new_title, base_description=legacy, **kwargs)
    assert repaired.new_description == ctx.new_description + "\nPhoto credit: archive."
    if inherited:
        monkeypatch.setenv("YT_STUDIO_SEO_ENHANCE", "1")
        previous = legacy + '\nM2M_CONTEXT\n{"modality":"video"}'
        updated = build_index_metadata_context(original_title=title, base_description=previous, **kwargs)
        assert updated.new_title == topic_title
        assert updated.new_description == repaired.new_description + '\nM2M_CONTEXT\n{"modality":"video"}'
        repeat = build_index_metadata_context(
            original_title=updated.new_title, base_description=updated.new_description, **kwargs,
        )
        assert repeat == updated


def test_ordinary_highlight_without_a_bound_suggestion_holds(tmp_path, monkeypatch):
    from modules.platform_integration.youtube_shorts_scheduler.src import index_weave

    index, _ = _make_index(suggested_title=None)
    monkeypatch.setattr(index_weave, "load_index_json", lambda **kwargs: index)
    assert build_index_metadata_context(
        original_title="Highlight 19:27 - 24:23 from Parent stream",
        base_description="Credit to the interview team.", channel_key="antifafm",
        video_id=VIDEO_ID, base_dir=tmp_path,
    ) is None


def test_build_seo_ask_prompt_is_single_line_video_pinned_and_rsi_aware():
    prompt = build_seo_ask_prompt(
        "August 7, 2026",
        VIDEO_ID,
        content_type="upload",
        channel_entry={"name": "Us Story Time", "shorts": {"made_for_kids": True}},
        winning_topics=["Bedtime Folktales", "Kindness Stories"],
    )
    assert "\n" not in prompt
    assert VIDEO_ID in prompt
    assert f'"source_video_id":"{VIDEO_ID}"' in prompt
    assert "Long-Form Video" in prompt
    assert "family-friendly kids storytime" in prompt
    assert "Bedtime Folktales, Kindness Stories" in prompt


@pytest.mark.asyncio
async def test_execute_skill_compose_copy_round_trip():
    index, _ = _make_index()
    res = await execute_skill(
        action="compose_copy",
        title="IMG_9921",
        description="Clip",
        video_id=VIDEO_ID,
        channel_key="antifafm",
        content_type="short",
        index=index,
    )
    assert res["ok"] is True
    assert res["new_title"].startswith("Inside the 5-Minute Community Defense")
    assert "Chapters:" not in res["new_description"]


def test_high_dpi_studio_window_maximizes_and_expands_collapsed_drawer(monkeypatch):
    from modules.infrastructure.dependency_launcher.src import dae_dependencies as deps

    cdp_calls = []
    scripts = []
    hydration_states = iter(["mounting", "ready"])

    class FakeDriver:
        current_url = "https://studio.youtube.com/channel/UCfo9NxwyjAQvaVn3cEjXT4g/videos/upload"

        def execute_cdp_cmd(self, cmd, params):
            cdp_calls.append((cmd, params))
            if cmd == "Browser.getWindowForTarget":
                return {"windowId": 7, "bounds": {"windowState": "normal", "width": 1440, "height": 920}}
            return {}

        def execute_script(self, script):
            scripts.append(script)
            if "innerWidth" in script:
                return 1136  # 1440px physical at 1.25x DPI => < 1320 CSS breakpoint!
            return next(hydration_states)

    fake_selenium = SimpleNamespace(
        Chrome=lambda options=None: FakeDriver(),
        Edge=lambda options=None: FakeDriver(),
    )
    monkeypatch.setattr(deps, "is_devtools_responding", lambda port, timeout=1.0: True)
    monkeypatch.setattr(deps.time, "sleep", lambda _s: None)
    monkeypatch.setitem(sys.modules, "selenium.webdriver", fake_selenium)
    import selenium
    monkeypatch.setattr(selenium, "webdriver", fake_selenium, raising=False)

    deps._ensure_studio_window_bounds(deps.EDGE_DEBUG_PORT, wait_studio_hydration=True)
    maximized = [
        params for cmd, params in cdp_calls
        if cmd == "Browser.setWindowBounds" and (params.get("bounds") or {}).get("windowState") == "maximized"
    ]
    assert maximized, f"Expected High-DPI window to maximize when innerWidth=1136 < 1320; got {cdp_calls}"
    assert any("menu-button" in s for s in scripts)


def test_select_related_longform_video_matches_5min_highlight_and_skips_shorts(tmp_path):
    ch_dir = tmp_path / "antifafm"
    ch_dir.mkdir(parents=True)

    short_idx, _ = _make_index(
        video_id="ShrtClip123",
        topics=["Community Defense", "Legal Support"],
        segments=[{"time": "0:00", "topic": "Intro", "summary": "Short clip."}],
    )
    (ch_dir / "ShrtClip123.json").write_text(json.dumps(short_idx), encoding="utf-8")

    other_short_idx, _ = _make_index(
        video_id="OthrShrt456",
        topics=["Community Defense", "Legal Support", "Know Your Rights"],
        segments=[{"time": "0:00", "topic": "Intro", "summary": "Another short."}, {"time": "0:35", "topic": "End", "summary": "Wrap."}],
    )
    (ch_dir / "OthrShrt456.json").write_text(json.dumps(other_short_idx), encoding="utf-8")

    unrel_long_idx, _ = _make_index(
        video_id="UnrelLng789",
        topics=["Solar Panel Wiring", "Battery Inverters"],
        suggested_title="Off-Grid Solar Panel Wiring Guide",
        segments=[{"time": "0:00", "topic": "Panels", "summary": "Setup."}, {"time": "4:10", "topic": "Inverter", "summary": "Test."}],
    )
    (ch_dir / "UnrelLng789.json").write_text(json.dumps(unrel_long_idx), encoding="utf-8")

    match_long_idx, _ = _make_index(
        video_id="FullHigh999",
        topics=["Community Defense", "Know Your Rights", "Legal Support"],
        suggested_title="Full 5-Minute Community Defense & Legal Support Briefing",
        segments=[{"time": "0:00", "topic": "Opening", "summary": "Context."}, {"time": "3:45", "topic": "Checklist", "summary": "Steps."}],
    )
    (ch_dir / "FullHigh999.json").write_text(json.dumps(match_long_idx), encoding="utf-8")

    chosen = select_related_longform_video(
        "antifafm",
        "ShrtClip123",
        short_idx,
        short_title="Community Defense Legal Tip",
        base_dir=tmp_path,
        schedule_dir=tmp_path / "no_sched",
    )
    assert chosen is not None
    assert chosen["related_video_id"] == "FullHigh999"
    assert "community" in chosen["shared_tokens"] or "defense" in chosen["shared_tokens"]


def test_rsi_lift_ledger_evaluates_24h_and_7d_deltas_and_boosts_winning_hashtags(tmp_path):
    from datetime import datetime, timezone
    from modules.platform_integration.youtube_shorts_scheduler.src.low_view_recovery import (
        evaluate_rsi_lift,
        extract_top_performer_insights,
        record_rsi_experiment,
    )

    t0 = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
    t_recent = datetime(2026, 12, 24, 6, 0, tzinfo=timezone.utc)
    now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)

    record_rsi_experiment(
        "antifafm",
        video_id="LiftWin1111",
        action="public_enhance",
        baseline_views=150,
        hashtags=["#RapidResponse", "#KnowYourRights"],
        base_dir=tmp_path,
        now=t0,
    )
    record_rsi_experiment(
        "antifafm",
        video_id="TooSoon2222",
        action="scheduled_reschedule",
        baseline_views=50,
        hashtags=["#TooEarly"],
        base_dir=tmp_path,
        now=t_recent,
    )

    rows = [
        {"video_id": "LiftWin1111", "views": 4150, "title": "Community Legal Guide"},
        {"video_id": "TooSoon2222", "views": 500, "title": "Recent Clip"},
        {"video_id": "PeerVid3333", "views": 300, "title": "Other Clip"},
    ]
    lift = evaluate_rsi_lift("antifafm", rows, base_dir=tmp_path, now=now)
    assert lift["evaluated_24h"] == 1
    assert lift["evaluated_7d"] == 1
    assert lift["positive_lift_count"] == 1
    assert lift["positive_hashtag_lift"]["#RapidResponse"] == 4000

    insights = extract_top_performer_insights("antifafm", rows, base_dir=tmp_path, now=now)
    assert "#RapidResponse" in insights["winning_hashtags"]
    assert insights["lift_summary"]["positive_lift_count"] == 1
