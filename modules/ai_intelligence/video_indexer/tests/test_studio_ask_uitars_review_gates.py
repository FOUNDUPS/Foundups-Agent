# -*- coding: utf-8 -*-
"""Independent review-return negative gates for YT-VIDEO-LAB-20261224#S19 (YT-S19-PR2668-509F3C-REVIEW-RETURN-20270101)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from modules.ai_intelligence.video_indexer import cli as indexer_cli
from modules.ai_intelligence.video_indexer.skillz.studio_ask_seo.seo_engine import execute_skill
from modules.ai_intelligence.video_indexer.src import action_surface
from modules.ai_intelligence.video_indexer.src.studio_ask_uitars_contract import (
    FOUNDUPS_CHANNEL_ID,
    validate_ask_clip_proposals,
    verify_owner_hashtag_save_approval,
    verify_vtt_source_provenance,
)
from modules.ai_intelligence.video_indexer.src.studio_ask_uitars_workflow import run_studio_ask_uitars_workflow
from modules.ai_intelligence.video_indexer.tests.test_studio_ask_uitars_8step_workflow import (
    HASHTAGS_ONLY_ASK_ANSWER,
    RECORDED_ASK_ANSWER,
    RECORDED_T75G_VTT,
    FakeAskIndexer,
    FakeStudioDriver,
    _configure_isolated_operator_queue,
    _grant_scoped_operator_metadata_policy,
    _make_owner_save_approval,
    _make_vtt_provenance,
)


def test_caller_authorize_hashtag_save_fails_closed_without_scoped_operator_video_policy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Finding (1): caller boolean + caller JSON file NEVER authorize writes without OperatorCommandQueue video_policy."""
    _configure_isolated_operator_queue(monkeypatch, tmp_path, yt_automation_enabled=True, stop_active=False)
    drv = FakeStudioDriver()
    valid_approval = _make_owner_save_approval(drv)

    # 1. Empty OperatorCommandQueue (no set_video_policy directive), EVEN with save_allowlist + owner_approval -> blocked
    r_no_policy = asyncio.run(run_studio_ask_uitars_workflow(
        drv, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
        save_approval_receipt=valid_approval, sleep_sec=0.0,
    ))
    assert r_no_policy["ok"] is False and r_no_policy["status"] == "owner_save_authority_unverified"
    assert drv.dom_stage_writes == 0 and drv.save_clicks == 0

    # 2. Policy scoped to DIFFERENT video_id -> blocked
    _grant_scoped_operator_metadata_policy(
        monkeypatch, tmp_path, channel_id=FOUNDUPS_CHANNEL_ID, video_id="GzYcbrJ9q7w", description_mode="auto"
    )
    d_wrong_vid = FakeStudioDriver()
    r_wrong_vid = asyncio.run(run_studio_ask_uitars_workflow(
        d_wrong_vid, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
        save_approval_receipt=_make_owner_save_approval(d_wrong_vid), sleep_sec=0.0,
    ))
    assert r_wrong_vid["ok"] is False and r_wrong_vid["status"] == "owner_save_authority_unverified"
    assert d_wrong_vid.dom_stage_writes == 0 and d_wrong_vid.save_clicks == 0

    # 3. Policy has description_mode='preserve' -> blocked
    _grant_scoped_operator_metadata_policy(
        monkeypatch, tmp_path, channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE", description_mode="preserve"
    )
    d_preserve = FakeStudioDriver()
    r_preserve = asyncio.run(run_studio_ask_uitars_workflow(
        d_preserve, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert r_preserve["ok"] is False and r_preserve["status"] == "owner_save_authority_unverified"
    assert d_preserve.dom_stage_writes == 0 and d_preserve.save_clicks == 0

    # 4. Scoped policy granted, but public automation gate closed (STOP active or YT_AUTOMATION_ENABLED=false) -> blocked
    _grant_scoped_operator_metadata_policy(
        monkeypatch, tmp_path, channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE", description_mode="auto"
    )
    monkeypatch.setenv("YT_AUTOMATION_ENABLED", "false")
    d_gate_off = FakeStudioDriver()
    r_gate_off = asyncio.run(run_studio_ask_uitars_workflow(
        d_gate_off, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert r_gate_off["ok"] is False and r_gate_off["status"] == "owner_save_authority_unverified"
    assert d_gate_off.dom_stage_writes == 0 and d_gate_off.save_clicks == 0

    # 5. CLI --authorize-hashtag-save + --owner-save-approval-file WITHOUT OperatorCommandQueue policy -> exit 1, 0 writes
    _configure_isolated_operator_queue(monkeypatch, tmp_path, yt_automation_enabled=True, stop_active=False)
    fake_m2j = FakeStudioDriver(channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="GzYcbrJ9q7w")
    approval_file = tmp_path / "caller_forged_approval.json"
    approval_file.write_text(json.dumps(_make_owner_save_approval(fake_m2j)), encoding="utf-8")
    monkeypatch.setattr(action_surface, "_connect_attached_driver", lambda _b: fake_m2j)
    monkeypatch.setattr(
        "modules.ai_intelligence.video_indexer.src.studio_ask_uitars_workflow.StudioAskUITarsWorkflowRunner._ask_indexer",
        lambda _self: FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
    )
    monkeypatch.setattr(
        "sys.argv",
        [
            "cli.py", "--channel", "move2japan", "--video-id", "GzYcbrJ9q7w",
            "--uitars-8step", "--authorize-hashtag-save",
            "--owner-save-approval-file", str(approval_file),
            "--receipt-dir", str(tmp_path),
        ],
    )
    assert indexer_cli.main() == 1 and fake_m2j.dom_stage_writes == 0 and fake_m2j.save_clicks == 0

    # 6. CLI --authorize-hashtag-save WITH active scoped OperatorCommandQueue policy succeeds and settles claim
    _grant_scoped_operator_metadata_policy(
        monkeypatch, tmp_path, channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="GzYcbrJ9q7w", description_mode="auto"
    )
    monkeypatch.setattr(
        "sys.argv",
        [
            "cli.py", "--channel", "move2japan", "--video-id", "GzYcbrJ9q7w",
            "--uitars-8step", "--authorize-hashtag-save", "--receipt-dir", str(tmp_path),
        ],
    )
    assert indexer_cli.main() == 0 and fake_m2j.save_clicks == 1

    # 7. Supplementary receipt validators remain fail-closed when supplied
    for override in ({"synthesized_from_cli": True}, {"principal": "caller"}, {"expected_baseline_digest": "0" * 64}):
        ok, _ = verify_owner_hashtag_save_approval(
            {**valid_approval, **override}, channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE",
            baseline_metadata_digest=valid_approval["expected_baseline_digest"],
        )
        assert ok is False


@pytest.mark.parametrize("phase", ["before_stage_dom_write", "before_save_click"])
@pytest.mark.parametrize("mutated_field", ["title", "description", "visibility", "made_for_kids"])
def test_atomic_baseline_field_protection_before_every_write(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, phase: str, mutated_field: str
) -> None:
    """Finding (2): concurrent title, description, visibility, or audience edit right before ANY write fails closed."""
    _grant_scoped_operator_metadata_policy(
        monkeypatch, tmp_path, channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE", description_mode="auto"
    )

    class AtomicRaceDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            if phase == "before_stage_dom_write" and "expectedDraft = arguments[0]" in script:
                if mutated_field == "title":
                    self.staged_title = "Concurrent owner title edit"
                elif mutated_field == "description":
                    self.staged_description = "Concurrent owner description edit"
                elif mutated_field == "visibility":
                    self.visibility = "Private"
                elif mutated_field == "made_for_kids":
                    self.made_for_kids = True
            if phase == "before_save_click" and "expectedPreSaveGuard = arguments[0]" in script:
                if mutated_field == "title":
                    self.staged_title = "Concurrent title edit right before Save click"
                elif mutated_field == "description":
                    self.staged_description = "Concurrent description edit right before Save click"
                elif mutated_field == "visibility":
                    self.visibility = "Unlisted"
                elif mutated_field == "made_for_kids":
                    self.made_for_kids = True
            return super().execute_script(script, *args)

    drv = AtomicRaceDriver()
    res = asyncio.run(run_studio_ask_uitars_workflow(
        drv, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert res["ok"] is False and drv.save_clicks == 0
    if phase == "before_stage_dom_write":
        assert res["status"] == "owner_concurrent_edit_before_stage" and drv.dom_stage_writes == 0
    else:
        assert res["status"] == "owner_concurrent_edit_before_save"


def test_unbound_vtt_and_rejected_or_inverted_clips_fail_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Findings (3) & (4): unbound/tampered VTT and rejected/inverted clip proposals fail closed."""
    valid_prov = _make_vtt_provenance(RECORDED_T75G_VTT)
    for bad_prov in (
        None,
        {**valid_prov, "approved_source": False},
        {**valid_prov, "source_video_id": "GzYcbrJ9q7w"},
        {**valid_prov, "channel_id": "UC-LSSlOZwpGIRIYihaz8zCw"},
        {**valid_prov, "vtt_sha256": "f" * 64},
    ):
        ok, _ = verify_vtt_source_provenance(
            RECORDED_T75G_VTT, bad_prov, channel_id=FOUNDUPS_CHANNEL_ID, source_video_id="t75gG4gMgVE"
        )
        assert ok is False
        gate = validate_ask_clip_proposals(
            channel_id=FOUNDUPS_CHANNEL_ID, source_video_id="t75gG4gMgVE",
            proposals=[{"start_timecode": "00:00", "end_timecode": "00:31"}],
            vtt_text=RECORDED_T75G_VTT, vtt_provenance=bad_prov, media_duration_sec=447.9,
        )
        assert gate["ok"] is False and gate["status"] == "vtt_provenance_unbound"

    # Workflow with clip proposals from Ask Studio but unbound VTT must NOT report success
    res_unbound = asyncio.run(run_studio_ask_uitars_workflow(
        FakeStudioDriver(), indexer=FakeAskIndexer(RECORDED_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        vtt_text=RECORDED_T75G_VTT, vtt_provenance=None, media_duration_sec=447.9, sleep_sec=0.0,
    ))
    assert res_unbound["ok"] is False and res_unbound["status"] == "vtt_provenance_unbound"

    # Inverted/malformed clip range emitted by Ask Studio is preserved and rejected (never silently dropped)
    clean_vtt = RECORDED_T75G_VTT.replace("\nChuckChuck third caption line triggers truncation hold", "")
    inverted_ans = "### Hashtags\n#Foundups\n\n### Clip Ideas\n1. 02:00–01:00 : Inverted range\n"
    res_inverted = asyncio.run(run_studio_ask_uitars_workflow(
        FakeStudioDriver(), indexer=FakeAskIndexer(inverted_ans),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        vtt_text=clean_vtt, vtt_provenance=_make_vtt_provenance(clean_vtt), media_duration_sec=447.9, sleep_sec=0.0,
    ))
    assert res_inverted["ok"] is False and res_inverted["status"] == "clip_proposals_rejected"

    # CLI --vtt-file without --vtt-provenance-file fails closed with exit 1
    vtt_file = tmp_path / "sample.vtt"
    vtt_file.write_text(RECORDED_T75G_VTT, encoding="utf-8")
    monkeypatch.setattr(action_surface, "_connect_attached_driver", lambda _b: FakeStudioDriver())
    monkeypatch.setattr(
        "sys.argv",
        ["cli.py", "--channel", "foundups", "--video-id", "t75gG4gMgVE", "--uitars-8step", "--vtt-file", str(vtt_file)],
    )
    assert indexer_cli.main() == 1


def test_step8_failed_return_to_details_reports_false_and_fails_closed() -> None:
    """Finding (5): failed Step 8 return navigation reports returned_to_details=False and fails closed."""
    class StuckOnClipsDriver(FakeStudioDriver):
        def get(self, url: str) -> None:
            if self.current_url.endswith("/clips"):
                return
            super().get(url)

        def execute_script(self, script: str, *args: Any) -> Any:
            if "unknown_nav_section" in script and str(args[0]) == "details" and self.current_url.endswith("/clips"):
                return {"ok": False, "reason": "nav_link_missing"}
            return super().execute_script(script, *args)

    drv = StuckOnClipsDriver()
    res = asyncio.run(run_studio_ask_uitars_workflow(
        drv, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=False, sleep_sec=0.0,
    ))
    assert res["ok"] is False and res["status"] == "step8_return_to_details_failed"
    assert res["steps"][-1]["step"] == 8 and res["steps"][-1]["returned_to_details"] is False


def test_step5_no_blind_retry_readback_mismatch_and_editor_violation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class UnconfirmedSaveDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            if "all_changes_saved_visible" in script:
                return {"save_disabled": False, "all_changes_saved_visible": False, "status_text": "Saving..."}
            return super().execute_script(script, *args)

    _grant_scoped_operator_metadata_policy(monkeypatch, tmp_path, channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE")
    d1 = UnconfirmedSaveDriver()
    r1 = asyncio.run(run_studio_ask_uitars_workflow(
        d1, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
        sleep_sec=0.0, max_save_confirm_polls=4,
    ))
    assert r1["ok"] is False and r1["status"] == "save_not_confirmed_no_blind_retry" and d1.save_clicks == 1

    class CorruptReturnDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            out = super().execute_script(script, *args)
            if "unknown_nav_section" in script and str(args[0]) == "details":
                self.staged_description = "server dropped hashtags"
            return out

    _grant_scoped_operator_metadata_policy(monkeypatch, tmp_path, channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE")
    d2 = CorruptReturnDriver()
    r2 = asyncio.run(run_studio_ask_uitars_workflow(
        d2, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert r2["ok"] is False and r2["status"] == "fresh_details_readback_mismatch"

    class DirtyEditorDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            if "timeline_present" in script:
                return {"url": self.current_url, "observed_controls": [], "timeline_present": True, "save_disabled": False, "mutations_clicked": 1}
            return super().execute_script(script, *args)

    r3 = asyncio.run(run_studio_ask_uitars_workflow(
        DirtyEditorDriver(), indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=False, sleep_sec=0.0,
    ))
    assert r3["ok"] is False and r3["status"] == "editor_readonly_violation"


def test_all_new_seo_skill_actions_and_cli_uitars_8step_flag(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    q_res = asyncio.run(execute_skill(action="ask_title_desc_question", title="VID_001", description="short", video_id="GzYcbrJ9q7w", channel_key="move2japan"))
    assert q_res["ok"] is True and q_res["ask_prompt"] == q_res["prompt"]

    st_res = asyncio.run(execute_skill(action="stage_hashtag_append_draft", channel_key="move2japan", video_id="GzYcbrJ9q7w", title="Rural Akiya", description="Base body", recommended_hashtags=["#Japan", "#Akiya"]))
    assert st_res["ok"] is True and st_res["appended_hashtags"] == ["#Japan", "#Akiya"]

    in_res = asyncio.run(execute_skill(action="normalize_studio_insights", channel_key="move2japan", video_id="GzYcbrJ9q7w", content_type="upload", raw_metrics={"views": "88", "likes": "Not enough data"}))
    assert in_res["ok"] is True and in_res["observation"]["metrics"]["views"] == 88 and in_res["observation"]["metrics"]["likes"] is None

    cl_res = asyncio.run(execute_skill(
        action="validate_ask_clip_proposals", channel_key="foundups", video_id="t75gG4gMgVE",
        proposals=[{"start_timecode": "00:00", "end_timecode": "00:31"}],
        vtt_text=RECORDED_T75G_VTT, vtt_provenance=_make_vtt_provenance(RECORDED_T75G_VTT), media_duration_sec=447.9,
    ))
    assert cl_res["ok"] is True and len(cl_res["admitted"]) == 1

    wf_res = asyncio.run(execute_skill(action="run_uitars_8step_workflow", driver=FakeStudioDriver(), indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER), channel_key="foundups", video_id="t75gG4gMgVE", content_type="upload", sleep_sec=0.0))
    assert wf_res["ok"] is True

    fake_drv = FakeStudioDriver(channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="GzYcbrJ9q7w")
    monkeypatch.setattr(action_surface, "_connect_attached_driver", lambda _b: fake_drv)
    monkeypatch.setattr("modules.ai_intelligence.video_indexer.src.studio_ask_uitars_workflow.StudioAskUITarsWorkflowRunner._ask_indexer", lambda _self: FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER))
    monkeypatch.setattr("sys.argv", ["cli.py", "--channel", "move2japan", "--video-id", "GzYcbrJ9q7w", "--uitars-8step", "--receipt-dir", str(tmp_path)])
    assert indexer_cli.main() == 0
    assert (tmp_path / "uitars_8step_GzYcbrJ9q7w.jsonl").is_file()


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
    typed_prompts: list[str] = []

    async def _fake_open_ready(video_id: str, **_: Any) -> str:
        return "ready"

    async def _fake_scrape(prompt: str = "", **_: Any) -> str:
        assert "t75gG4gMgVE" in prompt
        return HASHTAGS_ONLY_ASK_ANSWER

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

    res = asyncio.run(run_studio_ask_uitars_workflow(
        driver, indexer=real_indexer, channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups",
        video_id="t75gG4gMgVE", authorized_save=False, sleep_sec=0.0,
    ))
    assert res["ok"] is True and len(typed_prompts) == 1
    assert res["suggestion"]["prompt"] == typed_prompts[0]
