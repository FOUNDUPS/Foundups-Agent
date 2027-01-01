# -*- coding: utf-8 -*-
"""Deterministic replay and negative-control test suite for the 8-step UI-TARS Studio Ask workflow."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import pytest

from modules.ai_intelligence.video_indexer.skillz.studio_ask_seo.seo_engine import execute_skill
from modules.ai_intelligence.video_indexer.src.studio_ask_uitars_contract import (
    FOUNDUPS_CHANNEL_ID, NAMED_CHANNEL_SEO_PRIORITY, build_channel_studio_ask_prompt,
    compare_matched_channel_cohort, normalize_studio_insights_observation,
    order_channels_by_seo_priority, parse_vtt_cues, stage_description_hashtag_append,
    validate_ask_clip_proposals, validate_public_ask_prompt_and_copy,
)
from modules.ai_intelligence.video_indexer.src.studio_ask_uitars_workflow import run_studio_ask_uitars_workflow


def _recorded_t75g_baseline_description() -> str:
    """Build deterministic 1,482-char baseline description (+62-char hashtag block -> exact 1,544 chars)."""
    core = (
        "FoundUps 2027 open-source autonomous startup infrastructure preview: https://foundups.com\n"
        "Alpha / non-investment software architecture demonstration only; proposals are not financial advice.\n\n"
        "Chapters:\n"
        "00:00 Replacing Corporations Thesis\n00:45 Autonomous Agent Execution\n"
        "01:26 ChuckChuck Open-Source Model\n02:15 Distributed Compute Mesh\n"
        "03:05 Open Source Contributor Flow\n03:55 Return on Compute (ROC) vs ROI\n"
        "04:40 Alpha Governance Safeguards\n05:30 Verification & Receipts\n06:20 Next Milestones\n\n"
    )
    pad_needed = 1482 - len(core)
    filler = ("Open-source verification notes and reproducible architecture context. " * 20)[:pad_needed].rstrip()
    if len(core) + len(filler) < 1482:
        filler += "x" * (1482 - len(core) - len(filler))
    assert len(core + filler) == 1482
    return core + filler


RECORDED_T75G_VTT = """WEBVTT

00:00:00.200 --> 00:00:14.500
Replacing corporations in 2027 with AI-driven open-source FoundUps.
Software architecture alpha preview, non-investment demonstration.

00:00:14.600 --> 00:00:30.800
Instead of closed equity gatekeepers, contributors coordinate through verifiable work.

00:01:26.100 --> 00:02:08.900
ChuckChuck example line one
ChuckChuck example line two
ChuckChuck third caption line triggers truncation hold

00:03:55.100 --> 00:04:12.000
Return on Compute separates measurable compute contribution from legacy ROI.

00:04:12.200 --> 00:04:26.900
All figures remain bounded alpha proposals, not investment returns.
"""

RECORDED_ASK_ANSWER = (
    "### Hashtags\n#Foundups #AIAgents #OpenSource #Bitcoin #DistributedCompute\n\n"
    "### Clip Ideas\n"
    "1. 00:00–00:31 : Replacing Corporations 2027 thesis\n"
    "2. 01:26–02:09 : ChuckChuck chicken cooperative example\n"
    "3. 03:55–04:27 : ROC vs ROI compute framing\n"
)


class FakeAskIndexer:
    def __init__(self, response: str = RECORDED_ASK_ANSWER) -> None:
        self.response = response
        self.queries: List[Dict[str, str]] = []

    async def query_public_prompt(self, *, video_id: str, prompt: str, channel_id: str) -> str:
        self.queries.append({"video_id": video_id, "prompt": prompt, "channel_id": channel_id})
        return self.response

    def _close_ask_studio_panel(self) -> None:
        return None


class FakeStudioDriver:
    def __init__(
        self, *, channel_id: str = FOUNDUPS_CHANNEL_ID, video_id: str = "t75gG4gMgVE",
        title: str = "Replacing Corporations 2027 AI driven Open-Source Startups... They #EATtheCORP #EATtheBillionaire",
        description: Optional[str] = None, visibility: str = "Public",
        signed_out: bool = False, push_signin: bool = False,
        ask_studio_visible: bool = True, concurrent_edit_before_step4: Optional[str] = None,
    ) -> None:
        self.channel_id = channel_id
        self.video_id = video_id
        self.current_url = f"https://studio.youtube.com/video/{video_id}/edit"
        self.persisted_title = title
        self.persisted_description = description if description is not None else _recorded_t75g_baseline_description()
        self.staged_title = self.persisted_title
        self.staged_description = self.persisted_description
        self.visibility = visibility
        self.signed_out = signed_out
        self.push_signin = push_signin
        self.ask_studio_visible = ask_studio_visible
        self.save_disabled = True
        self.save_clicks = 0
        self._detail_reads = 0
        self._concurrent_edit_before_step4 = concurrent_edit_before_step4

    def get(self, url: str) -> None:
        self.current_url = url
        if url.endswith("/edit"):
            self.staged_title = self.persisted_title
            self.staged_description = self.persisted_description
            self.save_disabled = True

    def execute_script(self, script: str, *args: Any) -> Any:
        if "google_push_signin_required" in script:
            return {
                "url": self.current_url, "host": "accounts.google.com" if self.signed_out else "studio.youtube.com",
                "signed_out": self.signed_out, "google_push_signin_required": self.push_signin,
                "channel_id": None if self.signed_out else self.channel_id,
                "visibility": self.visibility, "ask_studio_visible": self.ask_studio_visible,
            }
        if "studioDetailAction" in script and "audience_ready" in script:
            self._detail_reads += 1
            if self._detail_reads == 2 and self._concurrent_edit_before_step4 is not None:
                self.persisted_description = self._concurrent_edit_before_step4
                self.staged_description = self._concurrent_edit_before_step4
            return {
                "channel_id": self.channel_id, "url": self.current_url,
                "save_present": True, "save_disabled": self.save_disabled, "prompt_open": False,
                "made_for_kids": False, "audience_ready": True,
                "title": self.staged_title, "description": self.staged_description,
            }
        if "expectedDraft = arguments[0]" in script:
            self.staged_description = str(args[0])
            self.save_disabled = (self.staged_description == self.persisted_description)
            return {
                "ok": True, "aria_label": "Tell viewers about your video (type @ to mention a channel)",
                "readback_text": self.staged_description, "readback_len": len(self.staged_description),
                "save_enabled": not self.save_disabled,
            }
        if "save_button_disabled" in script and "inner.click()" in script:
            if self.save_disabled:
                return {"clicked": False, "reason": "save_button_disabled"}
            self.save_clicks += 1
            self.persisted_title = self.staged_title
            self.persisted_description = self.staged_description
            self.save_disabled = True
            return {"clicked": True}
        if "all_changes_saved_visible" in script:
            return {"save_disabled": self.save_disabled, "all_changes_saved_visible": self.save_disabled, "status_text": "All changes saved"}
        if "unknown_nav_section" in script:
            sec = str(args[0])
            route = {
                "details": f"https://studio.youtube.com/video/{self.video_id}/edit",
                "insights": f"https://studio.youtube.com/video/{self.video_id}/analytics/tab-overview",
                "editor": f"https://studio.youtube.com/video/{self.video_id}/editor",
                "clips": f"https://studio.youtube.com/video/{self.video_id}/clips",
            }[sec]
            self.current_url = route
            if sec == "details":
                self.staged_title = self.persisted_title
                self.staged_description = self.persisted_description
                self.save_disabled = True
            return {"ok": True, "href": route, "url_after": route}
        if "advanced_mode_visible" in script:
            return {
                "url": self.current_url, "visible_tabs": ["Overview", "Reach", "Engagement", "Audience"],
                "advanced_mode_visible": True, "not_enough_data_banner": True,
                "raw_metrics": {
                    "views": "42", "watch_time_hours": "1.8", "subscribers_net": "+3",
                    "realtime_views": "19", "impressions": "310", "impressions_ctr_pct": "6.4%",
                    "early_retention_pct": "Not enough data", "likes": "Not enough data", "unique_viewers": "—",
                    "traffic_sources": ["Browse features", "Channel pages", "Direct or unknown"],
                },
            }
        if "timeline_present" in script:
            return {
                "url": self.current_url, "observed_controls": ["Trim & cut", "Blur", "Audio", "End screen", "Info cards"],
                "timeline_present": True, "save_disabled": True, "mutations_clicked": 0,
            }
        if "create_menu_found" in script:
            return {
                "url": self.current_url, "create_menu_found": True,
                "observed_options": ["New video clip", "New Short"],
                "clip_created": False, "clip_published": False,
            }
        raise AssertionError(f"Unhandled script: {script[:60]}")


def test_recorded_t75g_8step_replay_exact_1544_readback_and_vtt_gates(tmp_path: Path) -> None:
    driver = FakeStudioDriver()
    res = asyncio.run(
        run_studio_ask_uitars_workflow(
            driver, indexer=FakeAskIndexer(),
            channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
            authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
            vtt_text=RECORDED_T75G_VTT, media_duration_sec=447.958,
            audio_mode="narration_only", receipt_dir=tmp_path, sleep_sec=0.0,
        )
    )
    assert res["ok"] is True and res["provider_readback_verified"] is True
    assert [s["step"] for s in res["steps"]] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert res["steps"][4]["save_clicked_count"] == 1
    assert res["steps"][4]["persisted_char_count"] == 1544
    assert driver.persisted_description.endswith("\n\n#Foundups #AIAgents #OpenSource #Bitcoin #DistributedCompute")
    assert driver.persisted_title.endswith("#EATtheCORP #EATtheBillionaire")

    insights = res["insights"]
    assert insights["metrics"]["views"] == 42 and insights["metrics"]["impressions"] == 310
    assert insights["metrics"]["early_retention_pct"] is None and insights["zero_imputed"] is False
    assert set(insights["not_enough_data_metrics"]) == {"early_retention_pct", "likes", "unique_viewers"}

    assert res["steps"][6]["observed"]["mutations_clicked"] == 0
    clip_val = res["clip_validation"]
    assert clip_val["native_studio_clip_published"] is False
    assert len(clip_val["admitted"]) == 2 and len(clip_val["rejected"]) == 1
    assert "three_line_caption_truncation_hold" in clip_val["rejected"][0]["reasons"]
    assert json.loads((tmp_path / "uitars_8step_t75gG4gMgVE.jsonl").read_text(encoding="utf-8"))["ok"] is True


def test_default_draft_only_holds_without_provider_save() -> None:
    driver = FakeStudioDriver()
    baseline_desc = driver.persisted_description
    res = asyncio.run(
        run_studio_ask_uitars_workflow(
            driver, indexer=FakeAskIndexer(),
            channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
            authorized_save=False, sleep_sec=0.0,
        )
    )
    assert res["ok"] is True and res["provider_readback_verified"] is False
    assert res["steps"][4]["status"] == "held_draft_only_no_provider_save"
    assert driver.save_clicks == 0 and driver.persisted_description == baseline_desc


@pytest.mark.parametrize(
    "driver_kwargs,expected_status",
    [
        ({"signed_out": True}, "session_unauthenticated"),
        ({"push_signin": True}, "google_push_signin_unavailable"),
        ({"channel_id": "UC-LSSlOZwpGIRIYihaz8zCw"}, "wrong_channel_or_video"),
        ({"ask_studio_visible": False}, "ask_studio_unavailable"),
    ],
)
def test_fail_closed_session_identity_and_ask_availability_gates(driver_kwargs: Dict[str, Any], expected_status: str) -> None:
    driver = FakeStudioDriver(**driver_kwargs)
    res = asyncio.run(run_studio_ask_uitars_workflow(
        driver, indexer=FakeAskIndexer(), channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups",
        video_id="t75gG4gMgVE", authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert res["ok"] is False and res["status"] == expected_status and driver.save_clicks == 0


def test_concurrent_owner_edit_and_foundups_title_lock_fail_closed() -> None:
    driver = FakeStudioDriver(concurrent_edit_before_step4="Owner edited live description mid-run.")
    res = asyncio.run(run_studio_ask_uitars_workflow(
        driver, indexer=FakeAskIndexer(), channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups",
        video_id="t75gG4gMgVE", authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert res["ok"] is False and res["status"] == "owner_concurrent_edit_detected" and driver.save_clicks == 0

    driver_title = FakeStudioDriver()
    res_title = asyncio.run(run_studio_ask_uitars_workflow(
        driver_title, indexer=FakeAskIndexer(), channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups",
        video_id="t75gG4gMgVE", proposed_title="Unauthorized Replacement Title",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert res_title["ok"] is False and res_title["status"] == "owner_title_locked_no_overwrite"


def test_channel_priority_domain_ban_and_private_context_rejection() -> None:
    channels = [
        {"key": "foundups", "id": FOUNDUPS_CHANNEL_ID},
        {"key": "antifafm", "id": "UCVSmg5aOhP4tnQ9KFUg97qA"},
        {"key": "undaodu", "id": "UCfHM9Fw9HD-NwiS0seD_oIA"},
        {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw"},
    ]
    assert [c["key"] for c in order_channels_by_seo_priority(channels)] == [*NAMED_CHANNEL_SEO_PRIORITY, "foundups"]

    m2j_prompt = build_channel_studio_ask_prompt(
        channel_id="UC-LSSlOZwpGIRIYihaz8zCw", channel_key="move2japan",
        video_id="GzYcbrJ9q7w", title="Akiya Workshop Build in Rural Japan",
        mode="channel_variant_draft", has_local_japan_example=True,
    )
    prompt_hosts = {urlparse(u).hostname for u in re.findall(r"https?://[^\s,)\"']+", m2j_prompt)}
    assert prompt_hosts == {"foundups.com"}
    ok_prompt, prompt_reasons = validate_public_ask_prompt_and_copy(m2j_prompt)
    assert ok_prompt is True and prompt_reasons == []

    for bad_text, expected_code in (
        ("Visit https://www.move2japan.com/contact/ for housing", "disallowed_domain_move2japan_com"),
        ("Check move2japan.com for Kobe apartments", "disallowed_domain_move2japan_com"),
        ("See https://docs.google.com/document/d/SYNTHETIC_DOC_ID_0001/edit", "private_context_rejected"),
        ("Contact redacted@example.com or Sentinel_abc123", "private_context_rejected"),
    ):
        ok, reasons = validate_public_ask_prompt_and_copy(bad_text)
        assert ok is False and any(expected_code in r for r in reasons)

    driver = FakeStudioDriver(channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="GzYcbrJ9q7w")
    bad_run = asyncio.run(
        run_studio_ask_uitars_workflow(
            driver, indexer=FakeAskIndexer(),
            channel_id="UC-LSSlOZwpGIRIYihaz8zCw", channel_key="move2japan", video_id="GzYcbrJ9q7w",
            custom_public_prompt="Link viewers to https://www.move2japan.com", sleep_sec=0.0,
        )
    )
    assert bad_run["ok"] is False and bad_run["status"] == "disallowed_domain_move2japan_com"


def test_duplicate_hashtag_idempotency_and_matched_cohort_rules() -> None:
    snap = {
        "channel_id": FOUNDUPS_CHANNEL_ID, "video_id": "t75gG4gMgVE", "title": "Title #EATtheCORP",
        "description": "Body.\n\n#Foundups #AIAgents #OpenSource #Bitcoin #DistributedCompute",
        "visibility": "Public",
    }
    res = stage_description_hashtag_append(
        channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE",
        baseline_snapshot=snap, current_snapshot=snap,
        recommended_hashtags=["#foundups", "#EATtheCORP", "#AIAgents"],
    )
    assert res["ok"] is True and res["status"] == "no_new_unique_hashtags" and res["changed"] is False

    obs_a = normalize_studio_insights_observation(
        channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="GzYcbrJ9q7w",
        content_format="long_form", age_window="7d",
        raw_metrics={"views": "1,200", "impressions": "15,000", "early_retention_pct": "Not enough data"},
    )
    obs_b = normalize_studio_insights_observation(
        channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="USEq43UQgG0",
        content_format="long_form", age_window="7d",
        raw_metrics={"views": "900", "impressions": "12,000", "early_retention_pct": "52.5%"},
    )
    matched = compare_matched_channel_cohort(obs_a, obs_b)
    assert matched["ok"] is True and matched["deltas"]["views"] == 300.0
    assert matched["deltas"]["early_retention_pct"] is None and matched["causal_claim_permitted"] is False
    assert compare_matched_channel_cohort(obs_a, {**obs_b, "content_format": "short"})["ok"] is False
    assert compare_matched_channel_cohort(obs_a, {**obs_b, "channel_id": FOUNDUPS_CHANNEL_ID})["ok"] is False


def test_clip_rights_timecode_and_duplicate_gates_and_skill_dispatch() -> None:
    cues = parse_vtt_cues(RECORDED_T75G_VTT)
    bad_rights = validate_ask_clip_proposals(
        channel_id="UCVSmg5aOhP4tnQ9KFUg97qA", source_video_id="t75gG4gMgVE",
        proposals=[{"start_timecode": "00:00", "end_timecode": "00:31", "label": "Thesis"}],
        vtt_cues=cues, media_duration_sec=447.9, audio_mode="external_protected_music",
    )
    assert bad_rights["ok"] is False and "unverified_music_rights" in bad_rights["rejected"][0]["reasons"]

    good_local_music = validate_ask_clip_proposals(
        channel_id="UCVSmg5aOhP4tnQ9KFUg97qA", source_video_id="t75gG4gMgVE",
        proposals=[
            {"start_timecode": "00:00", "end_timecode": "00:31", "label": "Thesis"},
            {"start_timecode": "02:30", "end_timecode": "02:55", "label": "Uncaptioned gap"},
        ],
        vtt_cues=cues, media_duration_sec=447.9,
        audio_mode="authorized_original_local_music", authorized_music_asset_id="antifafm_song_001",
        consumed_lineages={"ask_clip:t75gG4gMgVE:0-31000"},
    )
    assert "duplicate_clip_lineage" in good_local_music["rejected"][0]["reasons"]
    assert "caption_timecode_mismatch" in good_local_music["rejected"][1]["reasons"]

    skill_res = asyncio.run(
        execute_skill(
            action="build_channel_public_prompt", channel_key="undaodu",
            channel_id="UCfHM9Fw9HD-NwiS0seD_oIA", video_id="t75gG4gMgVE",
            title="Autonomous Open-Source Economics", prompt_mode="channel_variant_draft",
        )
    )
    assert skill_res["ok"] is True and "separating alpha proposals from measured results" in skill_res["prompt"]


def test_real_studio_ask_indexer_step3_wiring_and_unoverridable_locks(monkeypatch: pytest.MonkeyPatch) -> None:
    from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import StudioAskIndexer
    from modules.ai_intelligence.video_indexer.src.studio_ask_uitars_contract import (
        detect_concurrent_owner_edit,
        is_owner_title_locked,
    )

    assert is_owner_title_locked(channel_id=FOUNDUPS_CHANNEL_ID, video_id="abc12345678", explicit_lock=False) is True
    assert is_owner_title_locked(channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="t75gG4gMgVE", explicit_lock=False) is True
    changed, fields = detect_concurrent_owner_edit({"description": "body"}, {"description": None})
    assert changed is True and fields == ["description"]

    driver = FakeStudioDriver()
    real_indexer = StudioAskIndexer(driver=driver)
    typed_prompts: List[str] = []

    async def _fake_open_ready(video_id: str, **_: Any) -> str:
        return "ready"

    async def _fake_scrape(prompt: str = "", **_: Any) -> str:
        assert "t75gG4gMgVE" in prompt
        return RECORDED_ASK_ANSWER

    async def _no_delay(*_: Any, **__: Any) -> None:
        return None

    monkeypatch.setattr(real_indexer, "_open_ask_studio_ready", _fake_open_ready)
    monkeypatch.setattr(real_indexer, "_first_element", lambda _sels: object())
    monkeypatch.setattr(real_indexer, "_current_extracted_answer", lambda _p: "")
    monkeypatch.setattr(real_indexer, "_type_prompt_human", lambda _box, txt: typed_prompts.append(txt))
    monkeypatch.setattr(real_indexer, "_submit_ask_prompt", lambda _box: "button")
    monkeypatch.setattr(real_indexer, "_scrape_ask_response", _fake_scrape)
    monkeypatch.setattr(real_indexer, "_human_delay", _no_delay)
    monkeypatch.setattr(real_indexer, "_close_ask_studio_panel", lambda: None)

    res = asyncio.run(
        run_studio_ask_uitars_workflow(
            driver, indexer=real_indexer,
            channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
            authorized_save=False, sleep_sec=0.0,
        )
    )
    assert res["ok"] is True and len(typed_prompts) == 1
    assert res["suggestion"]["prompt"] == typed_prompts[0]


def test_step5_no_blind_retry_readback_mismatch_and_editor_violation() -> None:
    class UnconfirmedSaveDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            if "all_changes_saved_visible" in script:
                return {"save_disabled": False, "all_changes_saved_visible": False, "status_text": "Saving..."}
            return super().execute_script(script, *args)

    d1 = UnconfirmedSaveDriver()
    r1 = asyncio.run(
        run_studio_ask_uitars_workflow(
            d1, indexer=FakeAskIndexer(),
            channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
            authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
            sleep_sec=0.0, max_save_confirm_polls=4,
        )
    )
    assert r1["ok"] is False and r1["status"] == "save_not_confirmed_no_blind_retry" and d1.save_clicks == 1

    class CorruptReturnDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            out = super().execute_script(script, *args)
            if "unknown_nav_section" in script and str(args[0]) == "details":
                self.staged_description = "server dropped hashtags"
            return out

    r2 = asyncio.run(
        run_studio_ask_uitars_workflow(
            CorruptReturnDriver(), indexer=FakeAskIndexer(),
            channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
            authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
        )
    )
    assert r2["ok"] is False and r2["status"] == "fresh_details_readback_mismatch"

    class DirtyEditorDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            if "timeline_present" in script:
                return {"url": self.current_url, "observed_controls": [], "timeline_present": True, "save_disabled": False, "mutations_clicked": 1}
            return super().execute_script(script, *args)

    r3 = asyncio.run(
        run_studio_ask_uitars_workflow(
            DirtyEditorDriver(), indexer=FakeAskIndexer(),
            channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
            authorized_save=False, sleep_sec=0.0,
        )
    )
    assert r3["ok"] is False and r3["status"] == "editor_readonly_violation"


def test_all_new_seo_skill_actions_and_cli_uitars_8step_flag(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from modules.ai_intelligence.video_indexer import cli as indexer_cli
    from modules.ai_intelligence.video_indexer.src import action_surface

    q_res = asyncio.run(execute_skill(action="ask_title_desc_question", title="VID_001", description="short", video_id="GzYcbrJ9q7w", channel_key="move2japan"))
    assert q_res["ok"] is True and q_res["ask_prompt"] == q_res["prompt"]

    st_res = asyncio.run(execute_skill(action="stage_hashtag_append_draft", channel_key="move2japan", video_id="GzYcbrJ9q7w", title="Rural Akiya", description="Base body", recommended_hashtags=["#Japan", "#Akiya"]))
    assert st_res["ok"] is True and st_res["appended_hashtags"] == ["#Japan", "#Akiya"]

    in_res = asyncio.run(execute_skill(action="normalize_studio_insights", channel_key="move2japan", video_id="GzYcbrJ9q7w", content_type="upload", raw_metrics={"views": "88", "likes": "Not enough data"}))
    assert in_res["ok"] is True and in_res["observation"]["metrics"]["views"] == 88 and in_res["observation"]["metrics"]["likes"] is None

    cl_res = asyncio.run(execute_skill(action="validate_ask_clip_proposals", channel_key="foundups", video_id="t75gG4gMgVE", proposals=[{"start_timecode": "00:00", "end_timecode": "00:31"}], vtt_text=RECORDED_T75G_VTT, media_duration_sec=447.9))
    assert cl_res["ok"] is True and len(cl_res["admitted"]) == 1

    wf_res = asyncio.run(execute_skill(action="run_uitars_8step_workflow", driver=FakeStudioDriver(), indexer=FakeAskIndexer(), channel_key="foundups", video_id="t75gG4gMgVE", content_type="upload", sleep_sec=0.0))
    assert wf_res["ok"] is True

    fake_drv = FakeStudioDriver(channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="GzYcbrJ9q7w")
    monkeypatch.setattr(action_surface, "_connect_attached_driver", lambda _b: fake_drv)
    monkeypatch.setattr("modules.ai_intelligence.video_indexer.src.studio_ask_uitars_workflow.StudioAskUITarsWorkflowRunner._ask_indexer", lambda _self: FakeAskIndexer())
    monkeypatch.setattr("sys.argv", ["cli.py", "--channel", "move2japan", "--video-id", "GzYcbrJ9q7w", "--uitars-8step", "--receipt-dir", str(tmp_path)])
    assert indexer_cli.main() == 0
    assert (tmp_path / "uitars_8step_GzYcbrJ9q7w.jsonl").is_file()
