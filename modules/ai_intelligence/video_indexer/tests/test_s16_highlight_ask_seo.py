# -*- coding: utf-8 -*-
"""YT-DAE-S16 offline unit & regression tests: Ask Studio 'Highlight' title, description,
0:00 chapter, and hashtag audit/repair across Phase 3 Scheduling & Phase 2 Indexing."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import urlsplit

import pytest

from modules.ai_intelligence.video_indexer.skillz.studio_ask_seo.seo_engine import (
    audit_video_seo,
    build_seo_ask_prompt,
    compose_seo_copy,
)
from modules.ai_intelligence.video_indexer.src import studio_ask_indexer as studio
from modules.ai_intelligence.video_indexer.src.ask_answer import (
    clean_suggested_title,
    clean_viewer_description_highlights,
    format_rough_transcript_followup,
    response_digest,
    usable_creation_fields,
)
from modules.platform_integration.youtube_shorts_scheduler.src import index_weave, video_policy


GIH_VIDEO_ID = "gihRD6PvINI"
ANTIFA_CHANNEL = "UCVSmg5aOhP4tnQ9KFUg97qA"


def _make_gih_index(
    *,
    video_id: str = GIH_VIDEO_ID,
    channel: str = "antifafm",
    title: str = "Highlight 0:00 - 3:50 from antifaFM is live! #CivilWar2 starts Nov3 when #Trump tries to steal midte",
    suggested_title: str | None = "Choose the Cliff Over Reality: Political Song Highlight from antifaFM",
    viewer_description: str | None = (
        "This political song highlight from antifaFM explores sunk cost fallacy and denial in modern politics. "
        "Hear the full track on choosing the cliff over reality."
    ),
) -> tuple[dict, str]:
    ans: dict = {
        "source_video_id": video_id,
        "content_category": "Music & Political Commentary",
        "topics": [
            "antifaFM live highlight",
            "political rap song",
            "Trump voters commentary",
            "sunk cost fallacy politics",
            "anti-Trump music",
            "political satire lyrics",
        ],
        "segments": [
            {"time": "0:00", "topic": "Instrumental Intro", "summary": "Opening instrumental beat before the vocals begin."},
            {"time": "0:55", "topic": "Opening Chorus", "summary": "Lyrics about voters escalating their bet rather than facing regret."},
            {"time": "1:37", "topic": "Sunk Cost Fallacy Verse", "summary": "A verse describing refusal to look back and defending past mistakes."},
            {"time": "2:41", "topic": "Final Chorus and Outro", "summary": "A reprise of the main hook emphasizing choosing the cliff over reality."},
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
        "title": title,
        "indexed_at": "2026-12-25T19:37:38.974188",
        "transcript_source": "gemini_summary",
        "success": True,
        "metadata": {
            "content_type": "upload",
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


@pytest.mark.parametrize(
    "bad_title",
    [
        "Highlight 0:00 - 3:50 from antifaFM is live! #CivilWar2 starts Nov3 when #Trump tries to steal midte",
        "Highlight 7:46:58 - 7:51:58 from Move2Japan is live!",
        "Live highlight",
        "Choose the Cliff Over Reality: Political Song Highlight from antifaFM",
        "antifaFM Live Highlight: Independent Minds & Cable News Critique",
    ],
)
def test_metadata_audit_flags_all_highlight_title_variants(bad_title):
    assert video_policy.is_highlight_title(bad_title) is True
    issues = video_policy.metadata_audit_issues(bad_title, "Grounded viewer description.")
    assert "title_missing_or_placeholder" in issues


def test_clean_suggested_title_strips_highlight_wrappers_and_rejects_empty_stubs():
    assert (
        clean_suggested_title("Choose the Cliff Over Reality: Political Song Highlight from antifaFM")
        == "Choose the Cliff Over Reality: Political Song | antifaFM"
    )
    assert (
        clean_suggested_title("antifaFM Live Highlight: Independent Minds & Cable News Critique")
        == "Independent Minds & Cable News Critique"
    )
    assert (
        clean_suggested_title(
            "Title (required)\nHighlight 1:09:02 - 1:14:01 from Tariff Shock & Gas Prices Explained\nSuggested hashtags"
        )
        == "Tariff Shock & Gas Prices Explained"
    )
    assert clean_suggested_title("Live highlight") == ""
    assert usable_creation_fields({"suggested_title": "Live highlight", "viewer_description": "A short clip."}) is False
    assert (
        usable_creation_fields(
            {
                "suggested_title": "Choose the Cliff Over Reality: Political Song Highlight from antifaFM",
                "viewer_description": "Explores sunk cost fallacy in modern political loyalty.",
            }
        )
        is True
    )
    assert "highlight" not in clean_viewer_description_highlights(
        "This political song highlight from antifaFM explores sunk cost fallacy."
    ).lower()


def test_ask_prompts_never_prime_with_highlight_and_forbid_highlight_output():
    raw_title = "Highlight 0:00 - 3:50 from antifaFM is live! #CivilWar2"
    p1 = studio.StudioAskIndexer._build_video_prompt(raw_title, GIH_VIDEO_ID)
    assert "\n" not in p1
    assert "suggested_title" in p1 and "searchable topic terms" in p1
    assert "never use the word Highlight" in p1
    assert "Highlight 0:00 - 3:50" not in p1

    p2 = build_seo_ask_prompt(raw_title, GIH_VIDEO_ID, content_type="upload")
    assert "\n" not in p2
    assert "never include the word Highlight" in p2
    assert "Highlight 0:00 - 3:50" not in p2

    p3 = format_rough_transcript_followup(GIH_VIDEO_ID, [{"time": "0:00", "text": "Opening lyrics."}])
    assert "never using the word Highlight" in p3


def test_build_index_metadata_context_upgrades_highlight_title_description_chapters_and_hashtags(
    tmp_path, monkeypatch
):
    monkeypatch.delenv("YT_STUDIO_SEO_ENHANCE", raising=False)
    monkeypatch.delenv("YT_SCHEDULER_INDEX_TOPIC_HASHTAGS", raising=False)
    from modules.infrastructure.shared_utilities import youtube_channel_registry as reg

    monkeypatch.setattr(
        reg,
        "get_channel_by_key",
        lambda key: {
            "key": "antifafm",
            "id": ANTIFA_CHANNEL,
            "name": "antifaFM",
            "description_hashtag": "#AntifaFMcom",
            "shorts": {"made_for_kids": False},
        }
        if key == "antifafm"
        else None,
    )

    idx, _ = _make_gih_index()
    ch_dir = tmp_path / "antifafm"
    ch_dir.mkdir(parents=True)
    (ch_dir / f"{GIH_VIDEO_ID}.json").write_text(json.dumps(idx), encoding="utf-8")

    inherited_stream_desc = (
        "antifaFM 24/7 radio stream is live! Tune in daily.\n"
        "https://antifafm.com"
    )
    ctx = index_weave.build_index_metadata_context(
        channel_key="antifafm",
        video_id=GIH_VIDEO_ID,
        original_title=idx["title"],
        base_description=inherited_stream_desc,
        inform_title=False,
        enhance_description=True,
        base_dir=tmp_path,
        content_type="upload",
    )
    assert ctx is not None
    assert ctx.new_title == "Choose the Cliff Over Reality: Political Song | antifaFM"
    assert "highlight" not in ctx.new_title.lower()
    assert ctx.new_description.startswith(
        "This political song from antifaFM explores sunk cost fallacy and denial in modern politics."
    )
    assert "antifaFM 24/7 radio stream is live!" not in ctx.new_description
    parsed_urls = {
        (u.scheme, u.hostname, u.path)
        for ln in ctx.new_description.splitlines()
        if ln.strip().startswith("http")
        for u in (urlsplit(ln.strip()),)
    }
    assert ("https", "antifafm.com", "") in parsed_urls
    assert "Chapters:\n0:00 Instrumental Intro\n0:55 Opening Chorus\n1:37 Sunk Cost Fallacy Verse" in ctx.new_description
    assert "#politicalrapsong" in ctx.new_description
    assert "#AntifaFMcom" in ctx.new_description
    assert "#antifaFMlivehighlight" not in ctx.new_description
    assert "#Shorts" not in ctx.new_description
    assert f"[Ask Studio video index {GIH_VIDEO_ID} " in ctx.new_description
    assert video_policy.metadata_audit_issues(ctx.new_title, ctx.new_description) == []


@pytest.mark.asyncio
async def test_execute_highlight_metadata_repair_reasks_legacy_index_and_saves_verified(tmp_path, monkeypatch):
    from modules.infrastructure.shared_utilities import youtube_channel_registry as reg

    monkeypatch.setattr(reg, "is_coppa_kids_channel", lambda **kw: False)
    monkeypatch.setattr(
        reg,
        "get_channel_by_key",
        lambda key: {"key": "antifafm", "id": ANTIFA_CHANNEL, "name": "antifaFM", "description_hashtag": "#AntifaFMcom"},
    )
    monkeypatch.setattr(
        studio,
        "get_channel_by_id",
        lambda cid: {"key": "antifafm", "id": ANTIFA_CHANNEL, "name": "antifaFM", "description_hashtag": "#AntifaFMcom"},
    )

    legacy_idx, _ = _make_gih_index(suggested_title=None, viewer_description=None)
    ch_dir = tmp_path / "antifafm"
    ch_dir.mkdir(parents=True)
    idx_file = ch_dir / f"{GIH_VIDEO_ID}.json"
    idx_file.write_text(json.dumps(legacy_idx), encoding="utf-8")

    editor_url = f"https://studio.youtube.com/video/{GIH_VIDEO_ID}/edit"
    live_state = {
        "channel_id": ANTIFA_CHANNEL,
        "url": editor_url,
        "title": legacy_idx["title"],
        "description": "Inherited stream blurb\nhttps://antifafm.com",
        "save_disabled": True,
        "prompt_open": False,
    }
    driver = SimpleNamespace(
        current_url=editor_url,
        current_window_handle="tab-1",
        execute_script=lambda *_a: dict(live_state),
        refresh=lambda: None,
    )

    _, fresh_raw = _make_gih_index(
        suggested_title="Choosing the Cliff Over Reality: Political Satire Song | antifaFM",
        viewer_description="Explores the sunk cost fallacy in political loyalty through an original satirical rap track.",
    )
    fake_indexer = SimpleNamespace(
        _close_ask_studio_panel=lambda: None,
        ask_about_video=AsyncMock(
            return_value=studio.AskResult(
                video_id=GIH_VIDEO_ID,
                title=live_state["title"],
                response_text=fresh_raw,
                topics=["political rap song", "sunk cost fallacy"],
                timestamps=[
                    {"time": "0:00", "topic": "Intro", "summary": "Beat intro."},
                    {"time": "0:55", "topic": "Main Hook", "summary": "Chorus on sunk cost fallacy."},
                ],
                success=True,
                content_category="ffcpln_music",
                response_video_id=GIH_VIDEO_ID,
                identity_verified=True,
                response_sha256=response_digest(fresh_raw),
                capture="settled_studio_edit_answer",
            )
        ),
        _ask_result_to_index_data=studio.StudioAskIndexer._ask_result_to_index_data,
    )

    saved_calls = []

    class FakeDOM:
        def __init__(self, drv, capture_diagnostics=False):
            self.driver = drv

        def navigate_to_video(self, vid):
            self.driver.current_url = f"https://studio.youtube.com/video/{vid}/edit"

        def save_verified_metadata(self, cid, vid, new_title, new_desc, handle=None):
            saved_calls.append((cid, vid, new_title, new_desc))
            live_state["title"] = new_title
            live_state["description"] = new_desc
            return {"ok": True, "status": "verified", "metadata_saved": True, "metadata_changed": True, "title": new_title}

    monkeypatch.setattr(
        "modules.platform_integration.youtube_shorts_scheduler.src.dom_automation.YouTubeStudioDOM",
        FakeDOM,
    )

    out = await studio.execute_highlight_metadata_repair(
        driver,
        channel_id=ANTIFA_CHANNEL,
        channel_key="antifafm",
        video_id=GIH_VIDEO_ID,
        content_type="upload",
        index_root=tmp_path,
        indexer=fake_indexer,
    )
    assert out["ok"] is True
    assert out["status"] == "verified"
    assert len(saved_calls) == 1
    assert fake_indexer.ask_about_video.await_count == 1
    assert "highlight" not in live_state["title"].lower()
    assert "#politicalrapsong" in live_state["description"]
    assert "#AntifaFMcom" in live_state["description"]

    updated_doc = json.loads(idx_file.read_text(encoding="utf-8"))
    assert updated_doc["title"] == live_state["title"]
    assert updated_doc["description_sync"]["status"] == "verified"

    # Second pass is idempotent — zero re-asks and zero extra Saves
    out2 = await studio.execute_highlight_metadata_repair(
        driver,
        channel_id=ANTIFA_CHANNEL,
        channel_key="antifafm",
        video_id=GIH_VIDEO_ID,
        content_type="upload",
        index_root=tmp_path,
        indexer=fake_indexer,
    )
    assert out2["ok"] is True
    assert out2["status"] == "already_clean"
    assert len(saved_calls) == 1


def test_coppa_kids_highlight_upgrade_strips_urls_ctas_and_unsafe_hashtags(monkeypatch):
    from modules.infrastructure.shared_utilities import youtube_channel_registry as reg

    monkeypatch.setattr(reg, "is_coppa_kids_channel", lambda **kw: True)
    idx, payload = _make_gih_index(
        channel="us_story_time",
        title="Live highlight",
        suggested_title="The Little Lantern Fox Bedtime Adventure",
        viewer_description="A gentle bedtime story about a lantern fox helping forest friends. Comment down below!",
    )
    issues = audit_video_seo(
        "Live highlight",
        "Join our discord https://example.com/chat",
        video_id=GIH_VIDEO_ID,
        content_type="short",
        index=idx,
    )
    new_title, new_desc = compose_seo_copy(
        "Live highlight",
        "Join our discord https://example.com/chat",
        payload,
        GIH_VIDEO_ID,
        content_type="short",
        seo_issues=issues,
        channel_key="us_story_time",
    )
    visible_prose = new_desc.split("[Ask Studio video index ", 1)[0]
    assert new_title == "The Little Lantern Fox Bedtime Adventure"
    assert "https://" not in visible_prose
    assert "comment down below" not in visible_prose.lower()
    assert "discord" not in visible_prose.lower()
