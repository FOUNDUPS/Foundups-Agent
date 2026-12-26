"""Offline unit regressions for YT-DAE-S14: 'No ad earnings' Ask Studio reframe + hashtags + Appeal."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import urlsplit

import pytest

from modules.ai_intelligence.video_indexer.src.ask_answer import (
    is_missing_transcript_prose,
    response_digest,
)
from modules.ai_intelligence.video_indexer.src.copy_review import (
    build_advertiser_safe_hashtags,
    build_no_ad_reframe_ask_prompt,
    compose_no_ad_reframe_copy,
    get_appeal_record,
    has_submitted_appeal,
    observe_copy,
    pending_no_ad_reviews,
    record_monetization_appeal,
)
from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import (
    AskResult,
    StudioAskIndexer,
    execute_no_ad_reframe_and_appeal,
)
from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
    load_archived_unlisted_census,
    record_archived_census_disposition,
    save_archived_unlisted_census,
)
from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import (
    YouTubeStudioDOM,
)

M2J_CHANNEL = "UC-LSSlOZwpGIRIYihaz8zCw"
VID_UPLOAD = "LHAcxJs5Yh0"
VID_SHORT = "3SYx0eUJ77w"


def test_no_ad_reframe_prompt_omits_toxic_inherited_livestream_title():
    prompt = build_no_ad_reframe_ask_prompt(VID_UPLOAD, content_type="upload")
    assert "\n" not in prompt and "\r" not in prompt
    assert VID_UPLOAD in prompt
    assert "advertiser-friendly" in prompt.lower()
    for toxic in ("pedo", "p3do", "naaazi", "fu*ck"):
        assert toxic not in prompt.lower()


def test_compose_no_ad_reframe_copy_weaves_advertiser_safe_hashtags_chapters_and_links():
    raw_inherited_title = (
        "Highlight 19:27 - 24:23 from 122 Lol MAGA Pedo, Unions Screwed by #Trump #Musk #Move2Japan Show LI"
    )
    raw_inherited_desc = (
        "Raw livestream dump text with p3do trigger words.\n"
        "https://foundups.com/join\n"
        "https://move2japan.info/guide"
    )
    ask_payload = json.dumps(
        {
            "source_video_id": VID_UPLOAD,
            "content_category": "educational",
            "topics": [
                "Labor Union Policy",
                "US Economic Shift",
                "pedophile trigger",
                "Living in Japan",
                "Worker Protections",
            ],
            "title_optimized": False,
            "suggested_title": "Highlight 19:27 - 24:23 from How Federal Labor Policy Changes Affect Union Workers #Unions",
            "viewer_description": (
                "An analysis of recent federal labor policy decisions and their direct impact on unionized workers. "
                "Compares workplace protections in the United States with everyday life in Japan."
            ),
            "segments": [
                {"time": "0:00", "topic": "Union Contract Breakdown", "summary": "Key collective bargaining shifts."},
                {"time": "2:15", "topic": "Japan Work-Life Comparison", "summary": "How labor standards compare."},
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )

    new_title, new_desc = compose_no_ad_reframe_copy(
        raw_inherited_title,
        raw_inherited_desc,
        ask_payload,
        VID_UPLOAD,
        channel_id=M2J_CHANNEL,
        channel_key="move2japan",
        content_type="upload",
    )
    assert new_title == "How Federal Labor Policy Changes Affect Union Workers"
    assert "pedo" not in new_title.lower() and "p3do" not in new_desc.lower()
    assert "Chapters:\n0:00 Union Contract Breakdown\n2:15 Japan Work-Life Comparison" in new_desc
    parsed_urls = {
        (u.scheme, u.hostname, u.path)
        for ln in new_desc.splitlines()
        if ln.strip().startswith("http")
        for u in (urlsplit(ln.strip()),)
    }
    assert ("https", "foundups.com", "/join") in parsed_urls
    assert ("https", "move2japan.info", "/guide") in parsed_urls
    assert "#LaborUnionPolicy" in new_desc
    assert "#Move2Japan" in new_desc
    assert "#PedophileTrigger" not in new_desc
    assert f"[Ask Studio video index {VID_UPLOAD} " in new_desc

    # Reject unsafe or unchanged title suggestions
    bad_payload = json.loads(ask_payload)
    bad_payload["suggested_title"] = "Why Naaazi Enablers Fail"
    with pytest.raises(ValueError, match="insufficient_clip_copy"):
        compose_no_ad_reframe_copy(
            raw_inherited_title,
            raw_inherited_desc,
            json.dumps(bad_payload),
            VID_UPLOAD,
            channel_id=M2J_CHANNEL,
            channel_key="move2japan",
        )


def test_appeal_ledger_prevents_double_appeal_and_memex_releases_unappealed_no_ad(tmp_path, monkeypatch):
    db = tmp_path / "metadata.sqlite3"
    observe_copy(M2J_CHANNEL, VID_UPLOAD, "Old inherited title", "Old body", db_path=db, notice="no_ad_earnings")
    observe_copy(M2J_CHANNEL, VID_SHORT, "Second inherited title", "Second body", db_path=db, notice="no_ad_earnings")
    assert pending_no_ad_reviews(M2J_CHANNEL, db_path=db) == [VID_UPLOAD, VID_SHORT]
    assert not has_submitted_appeal(M2J_CHANNEL, VID_UPLOAD, db_path=db)

    rec = record_monetization_appeal(
        M2J_CHANNEL,
        VID_UPLOAD,
        "Clean Reframed Title",
        "Clean reframed description #Move2Japan",
        db_path=db,
        status="appeal_submitted",
        response_sha256="a" * 64,
    )
    assert rec["status"] == "appeal_submitted"
    assert has_submitted_appeal(M2J_CHANNEL, VID_UPLOAD, db_path=db)
    assert get_appeal_record(M2J_CHANNEL, VID_UPLOAD, db_path=db)["response_sha256"] == "a" * 64
    assert pending_no_ad_reviews(M2J_CHANNEL, db_path=db) == [VID_SHORT]

    # Memex census: legacy unappealed 'no_ad_earnings' re-enters candidate pool when S14 flag is enabled,
    # whereas 'no_ad_earnings_appeal_pending' honors its recheck_after_seconds TTL.
    mem_dir = tmp_path / "sched_mem"
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.setenv("YT_AUTO_REFRAME_AND_APPEAL_NO_AD", "1")
    save_archived_unlisted_census(
        "move2japan",
        M2J_CHANNEL,
        [{"video_id": VID_UPLOAD, "title": "A"}, {"video_id": VID_SHORT, "title": "B"}],
        content_type="short",
        scheduler_mem_dir=mem_dir,
        now_ts=1000.0,
    )
    record_archived_census_disposition(
        "move2japan",
        M2J_CHANNEL,
        VID_SHORT,
        "quarantined",
        reason="no_ad_earnings",
        content_type="short",
        scheduler_mem_dir=mem_dir,
        now_ts=1005.0,
    )
    record_archived_census_disposition(
        "move2japan",
        M2J_CHANNEL,
        VID_UPLOAD,
        "quarantined",
        reason="no_ad_earnings_appeal_pending",
        content_type="short",
        scheduler_mem_dir=mem_dir,
        now_ts=1005.0,
        recheck_after_seconds=3600.0,
    )
    loaded_early = load_archived_unlisted_census(
        "move2japan",
        M2J_CHANNEL,
        content_type="short",
        scheduler_mem_dir=mem_dir,
        now_ts=1100.0,
    )
    assert [v["video_id"] for v in loaded_early["eligible_videos"]] == [VID_SHORT]
    assert VID_UPLOAD in loaded_early["quarantined"]

    loaded_after_ttl = load_archived_unlisted_census(
        "move2japan",
        M2J_CHANNEL,
        content_type="short",
        scheduler_mem_dir=mem_dir,
        now_ts=5000.0,
    )
    assert [v["video_id"] for v in loaded_after_ttl["eligible_videos"]] == [VID_UPLOAD, VID_SHORT]


def test_submit_no_ad_earnings_appeal_dom_flow_and_fail_closed_cancel(monkeypatch):
    import modules.platform_integration.youtube_shorts_scheduler.src.video_policy as vp

    monkeypatch.setattr(vp, "require_public_gate", lambda: None)
    state = {
        "dialog_open": False,
        "checked": False,
        "submitted": False,
        "canceled": False,
        "unlock_allowed": True,
    }

    def fake_exec(script, *args):
        if "earnings_notice: earningsNotice" in script:
            return {
                "channel_id": M2J_CHANNEL,
                "url": f"https://studio.youtube.com/video/{VID_SHORT}/edit",
                "save_present": True,
                "save_disabled": True,
                "prompt_open": state["dialog_open"],
                "made_for_kids": False,
                "audience_ready": True,
                "title": "Reframed Short Title",
                "description": "Reframed description #Move2Japan",
                "earnings_notice": None if state["submitted"] else "no_ad_earnings",
            }
        if "save_present:" in script:
            return {
                "channel_id": M2J_CHANNEL,
                "url": f"https://studio.youtube.com/video/{VID_SHORT}/edit",
                "save_present": True,
                "save_disabled": True,
                "prompt_open": state["dialog_open"],
                "made_for_kids": False,
                "audience_ready": True,
                "title": "Reframed Short Title",
                "description": "Reframed description #Move2Japan",
            }
        if "appeal_button_present:" in script:
            return {
                "notice_text": "Under review" if state["submitted"] else "No ad earnings",
                "appeal_button_present": not state["submitted"],
                "under_review": state["submitted"],
            }
        if "ytcpVideoNoticesNoticesContent" in script:
            state["dialog_open"] = True
            return True
        if "return !!(dlg && cb && sub)" in script:
            return state["dialog_open"]
        if "cb.getAttribute('aria-checked') !== 'true'" in script:
            state["checked"] = True
            return None
        if "return {submitted: true" in script:
            if state["checked"] and state["unlock_allowed"]:
                state["submitted"] = True
                state["dialog_open"] = False
                return {"submitted": True, "caption": "Request review"}
            return {"submitted": False, "checked": state["checked"], "unlocked": False}
        if "cancel-button" in script:
            state["canceled"] = True
            state["dialog_open"] = False
            return None
        return None

    driver = SimpleNamespace(
        current_window_handle="tab-1",
        current_url=f"https://studio.youtube.com/video/{VID_SHORT}/edit",
        execute_script=fake_exec,
    )
    dom = YouTubeStudioDOM(driver, capture_diagnostics=False)
    dom.human_delay = lambda base=0.1, var=0.0: 0.0

    # 1) Fail-closed cancel if submit button stays locked
    state["unlock_allowed"] = False
    fail_res = dom.submit_no_ad_earnings_appeal(M2J_CHANNEL, VID_SHORT, handle="tab-1")
    assert fail_res["ok"] is False
    assert fail_res["status"] == "appeal_checkbox_unlock_failed"
    assert state["canceled"] is True and state["dialog_open"] is False

    # 2) Happy path: unlocks, clicks Request review, closes modal, verifies Under review readback
    state.update(dialog_open=False, checked=False, submitted=False, canceled=False, unlock_allowed=True)
    ok_res = dom.submit_no_ad_earnings_appeal(M2J_CHANNEL, VID_SHORT, handle="tab-1")
    assert ok_res["ok"] is True
    assert ok_res["status"] == "appeal_submitted"
    assert ok_res["provider_verified"] is True
    assert ok_res["under_review"] is True
    assert ok_res["appeal_button_present"] is False

    # 3) Fail-closed provider readback: if modal closes without transitioning to Under review or clearing notice
    #    (even after one same-tab driver.refresh()), return ok=False / appeal_provider_unconfirmed.
    refreshes = []

    def unconfirmed_exec(script, *args):
        if script and "return {submitted: true" in script:
            state["dialog_open"] = False
            return {"submitted": True, "caption": "Request review"}
        out = fake_exec(script, *args)
        if isinstance(out, dict) and "under_review" in out:
            return {"notice_text": "No ad earnings", "appeal_button_present": True, "under_review": False}
        if isinstance(out, dict) and "earnings_notice" in out:
            return {**out, "earnings_notice": "no_ad_earnings"}
        return out

    driver_unconf = SimpleNamespace(
        current_window_handle="tab-1",
        current_url=f"https://studio.youtube.com/video/{VID_SHORT}/edit",
        execute_script=unconfirmed_exec,
        refresh=lambda: refreshes.append(True),
    )
    dom_unconf = YouTubeStudioDOM(driver_unconf, capture_diagnostics=False)
    dom_unconf.human_delay = lambda base=0.1, var=0.0: 0.0
    state.update(dialog_open=False, checked=False, submitted=False, canceled=False, unlock_allowed=True)
    unconf_res = dom_unconf.submit_no_ad_earnings_appeal(M2J_CHANNEL, VID_SHORT, handle="tab-1")
    assert unconf_res["ok"] is False
    assert unconf_res["status"] == "appeal_provider_unconfirmed"
    assert unconf_res["provider_verified"] is False
    assert len(refreshes) == 1


def test_no_ad_appeal_default_off_and_coppa_disallowed(monkeypatch, tmp_path):
    from modules.ai_intelligence.video_indexer.src.copy_review import no_ad_appeal_enabled
    from modules.infrastructure.shared_utilities import youtube_channel_registry as reg

    # Explicit default-OFF even when PYTHON_DOTENV_DISABLED is absent
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.delenv("YT_AUTO_REFRAME_AND_APPEAL_NO_AD", raising=False)
    assert no_ad_appeal_enabled(channel_id=M2J_CHANNEL, channel_key="move2japan") is False

    # Opt-in ON for adult channel, but strictly OFF for COPPA made_for_kids channel
    monkeypatch.setenv("YT_AUTO_REFRAME_AND_APPEAL_NO_AD", "1")
    kids_cid = "UCfo9NxwyjAQvaVn3cEjXT4g"
    kids_entry = reg._normalize_channel(
        {"key": "us_story_time", "id": kids_cid, "name": "Us Story Time", "shorts": {"made_for_kids": True}}
    )
    adult_entry = reg._normalize_channel(
        {"key": "move2japan", "id": M2J_CHANNEL, "name": "Move2Japan", "shorts": {"made_for_kids": False}}
    )
    monkeypatch.setattr(reg, "get_channels_readonly", lambda role=None: [adult_entry, kids_entry])
    assert no_ad_appeal_enabled(channel_id=M2J_CHANNEL, channel_key="move2japan") is True
    assert no_ad_appeal_enabled(channel_id=kids_cid, channel_key="us_story_time") is False

    denied = asyncio.run(
        execute_no_ad_reframe_and_appeal(
            SimpleNamespace(),
            channel_id=kids_cid,
            channel_key="us_story_time",
            video_id=VID_SHORT,
            index_root=tmp_path,
        )
    )
    assert denied == {
        "ok": False,
        "status": "coppa_made_for_kids_appeal_disallowed",
        "video_id": VID_SHORT,
    }


def test_execute_no_ad_reframe_and_appeal_end_to_end_and_idempotency(tmp_path, monkeypatch):
    monkeypatch.setenv("VIDEO_INDEXER_ARTIFACT_PATH", str(tmp_path))
    monkeypatch.setenv("YT_AUTO_REFRAME_AND_APPEAL_NO_AD", "1")

    ask_json = json.dumps(
        {
            "source_video_id": VID_SHORT,
            "content_category": "educational",
            "topics": ["Media Literacy", "Political Accountability", "Move2Japan Commentary"],
            "title_optimized": False,
            "suggested_title": "Media Accountability and Public Standards Discussion in Japan",
            "viewer_description": (
                "A focused commentary clip examining public accountability standards and media literacy "
                "from an expat perspective in Japan."
            ),
            "segments": [{"time": "0:00", "topic": "Accountability Standards", "summary": "Core commentary point."}],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )

    fake_indexer = StudioAskIndexer(driver=None)
    ask_calls = []

    async def fake_ask(video_id, channel_entry=None, channel_id=None):
        ask_calls.append((video_id, getattr(fake_indexer, "_force_no_ad_reframe", False)))
        return AskResult(
            video_id=video_id,
            title="Fu*ck #MAGA #TRUMP p3DO enabler",
            response_text=ask_json,
            topics=["Media Literacy", "Political Accountability", "Move2Japan Commentary"],
            timestamps=[{"time": "0:00", "topic": "Accountability Standards", "summary": "Core commentary point."}],
            success=True,
            content_category="educational",
            response_video_id=video_id,
            identity_verified=True,
            response_sha256=response_digest(ask_json),
            capture="settled_studio_edit_answer",
        )

    fake_indexer.ask_about_video = fake_ask
    fake_indexer._close_ask_studio_panel = lambda: None

    saved_calls = []

    def fake_inspect(self, channel_id, video_id):
        return {
            "earnings_notice": "no_ad_earnings",
            "notice_text": "No ad earnings",
            "appeal_button_present": True,
            "under_review": False,
            "save_disabled": True,
            "prompt_open": False,
            "title": "Fu*ck #MAGA #TRUMP p3DO enabler",
            "description": "Inherited stream copy https://move2japan.info",
        }

    def fake_save_and_appeal(self, channel_id, video_id, new_title, new_description, handle=None):
        saved_calls.append((channel_id, video_id, new_title, new_description))
        return {
            "ok": True,
            "status": "appeal_submitted",
            "metadata_saved": True,
            "metadata_changed": True,
            "title": new_title,
            "appeal": {"ok": True, "status": "appeal_submitted", "under_review": True},
        }

    monkeypatch.setattr(YouTubeStudioDOM, "inspect_earnings_notice_state", fake_inspect)
    monkeypatch.setattr(YouTubeStudioDOM, "save_reframed_metadata_and_appeal", fake_save_and_appeal)
    monkeypatch.setattr("asyncio.sleep", AsyncMock())

    driver = SimpleNamespace(
        current_url=f"https://studio.youtube.com/video/{VID_SHORT}/edit",
        current_window_handle="tab-m2j",
        execute_script=lambda script, *a: {"save_disabled": True, "prompt_open": False},
    )

    out1 = asyncio.run(
        execute_no_ad_reframe_and_appeal(
            driver,
            channel_id=M2J_CHANNEL,
            channel_key="move2japan",
            video_id=VID_SHORT,
            content_type="short",
            index_root=tmp_path,
            indexer=fake_indexer,
        )
    )
    assert out1["ok"] is True
    assert out1["status"] == "appeal_submitted"
    assert ask_calls == [(VID_SHORT, True)]
    assert len(saved_calls) == 1
    _, _, saved_title, saved_desc = saved_calls[0]
    assert saved_title == "Media Accountability and Public Standards Discussion in Japan"
    assert "#MediaLiteracy" in saved_desc and "#Move2Japan" in saved_desc
    saved_urls = {
        (u.scheme, u.hostname, u.path)
        for ln in saved_desc.splitlines()
        if ln.strip().startswith("http")
        for u in (urlsplit(ln.strip()),)
    }
    assert ("https", "move2japan.info", "") in saved_urls

    artifact = json.loads((tmp_path / "move2japan" / f"{VID_SHORT}.json").read_text(encoding="utf-8"))
    assert artifact["monetization_appeal"]["status"] == "appeal_submitted"
    assert has_submitted_appeal(M2J_CHANNEL, VID_SHORT, db_path=tmp_path / "metadata.sqlite3")

    # Second invocation must short-circuit as already_appealed with zero extra Ask or DOM saves
    out2 = asyncio.run(
        execute_no_ad_reframe_and_appeal(
            driver,
            channel_id=M2J_CHANNEL,
            channel_key="move2japan",
            video_id=VID_SHORT,
            content_type="short",
            index_root=tmp_path,
            indexer=fake_indexer,
        )
    )
    assert out2["ok"] is True and out2["status"] == "already_appealed"
    assert len(ask_calls) == 1 and len(saved_calls) == 1


def test_scheduler_check_or_reframe_studio_notice_appeals_and_sets_recheck_ttl(tmp_path, monkeypatch):
    from modules.platform_integration.youtube_shorts_scheduler.src.scheduler import YouTubeShortsScheduler
    import modules.platform_integration.youtube_shorts_scheduler.src.video_policy as vp
    import modules.ai_intelligence.video_indexer.src.studio_ask_indexer as sai

    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.setenv("YT_AUTO_REFRAME_AND_APPEAL_NO_AD", "1")
    monkeypatch.setenv("YT_NO_AD_APPEAL_RECHECK_SEC", "7200")

    sched = YouTubeShortsScheduler.__new__(YouTubeShortsScheduler)
    sched.channel_key = "move2japan"
    sched.channel_id = M2J_CHANNEL
    sched.channel_name = "Move2Japan"
    sched.dry_run = False
    sched.content_type = "short"
    sched.tracker = SimpleNamespace(storage_dir=tmp_path)
    sched.driver = SimpleNamespace(current_window_handle="tab-1")

    notice_calls = []

    def fake_sched_notice(driver, channel_id, video_id, **kw):
        notice_calls.append(video_id)
        return ("no_ad_earnings", "native")

    async def fake_exec_reframe(driver, **kwargs):
        return {"ok": True, "status": "appeal_submitted", "video_id": kwargs["video_id"]}

    monkeypatch.setattr(vp, "scheduling_notice", fake_sched_notice)
    monkeypatch.setattr(sai, "execute_no_ad_reframe_and_appeal", fake_exec_reframe)

    results = {"skipped": []}
    deferred = asyncio.run(sched._check_or_reframe_studio_notice(VID_SHORT, results))
    assert deferred is True
    assert results["no_ad_appeals"][VID_SHORT]["status"] == "appeal_submitted"
    assert results["skipped"] == [{"video_id": VID_SHORT, "reason": "no_ad_earnings_appeal_pending", "visual": "native"}]

    census_file = tmp_path / f"unlisted_census_short_{M2J_CHANNEL}.json"
    census_data = json.loads(census_file.read_text(encoding="utf-8"))
    q_row = census_data["quarantined"][VID_SHORT]
    assert q_row["reason"] == "no_ad_earnings_appeal_pending"
    assert q_row["recheck_after_ts"] > q_row["quarantined_at_ts"]


def test_missing_caption_prose_additional_studio_variants():
    msg = (
        "I can't review the content of [Highlight 7:46:58 - 7:51:58 from Move2Japan is live!] "
        "(https://studio.youtube.com/video/dUQ90udCvIU) yet because there's no transcript, captions, "
        "or description available for this 5-minute clip. Without those, I can't ground the topics, "
        "title, description hook, or chapter timestamps in what actually happens in the video.\n"
        "If you'd like to share a quick summary or paste a transcript of what you cover in those "
        "5 minutes, I can put together the exact JSON index with the searchable topics, title, "
        "description hook, and chapter timestamps right away."
    )
    assert is_missing_transcript_prose(msg) is True
