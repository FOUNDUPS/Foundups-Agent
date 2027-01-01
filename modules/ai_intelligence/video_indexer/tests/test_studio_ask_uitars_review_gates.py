# -*- coding: utf-8 -*-
"""Independent review-return negative gates for YT-VIDEO-LAB-20261224#S19 (YT-S19-PR2668-509F3C-REVIEW-RETURN-20270101)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict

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
    _make_owner_save_approval,
    _make_vtt_provenance,
)


def test_caller_authorize_hashtag_save_fails_closed_without_verified_owner_approval(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    drv = FakeStudioDriver()
    valid_approval = _make_owner_save_approval(drv)

    # 1. authorized_save=True with allowlist ONLY (no owner approval receipt) -> blocked
    r_missing = asyncio.run(run_studio_ask_uitars_workflow(
        drv, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")], sleep_sec=0.0,
    ))
    assert r_missing["ok"] is False and r_missing["status"] == "owner_save_authority_unverified" and drv.save_clicks == 0

    # 2. Invalid variants: CLI-synthesized, wrong principal, wrong baseline digest, wrong video, expired
    for override in (
        {"synthesized_from_cli": True},
        {"principal": "caller"},
        {"approved_by_owner": False},
        {"expected_baseline_digest": "0" * 64},
        {"video_id": "GzYcbrJ9q7w"},
        {"expires_at_utc": "2020-01-01T00:00:00+00:00"},
    ):
        bad_receipt = {**valid_approval, **override}
        ok, _ = verify_owner_hashtag_save_approval(
            bad_receipt, channel_id=FOUNDUPS_CHANNEL_ID, video_id="t75gG4gMgVE",
            baseline_metadata_digest=valid_approval["expected_baseline_digest"],
        )
        assert ok is False
        d_bad = FakeStudioDriver()
        r_bad = asyncio.run(run_studio_ask_uitars_workflow(
            d_bad, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
            channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
            authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
            save_approval_receipt=bad_receipt, sleep_sec=0.0,
        ))
        assert r_bad["ok"] is False and r_bad["status"] == "owner_save_authority_unverified" and d_bad.save_clicks == 0

    # 3. CLI --authorize-hashtag-save without --owner-save-approval-file fails closed with exit 1
    fake_m2j = FakeStudioDriver(channel_id="UC-LSSlOZwpGIRIYihaz8zCw", video_id="GzYcbrJ9q7w")
    monkeypatch.setattr(action_surface, "_connect_attached_driver", lambda _b: fake_m2j)
    monkeypatch.setattr(
        "modules.ai_intelligence.video_indexer.src.studio_ask_uitars_workflow.StudioAskUITarsWorkflowRunner._ask_indexer",
        lambda _self: FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
    )
    monkeypatch.setattr(
        "sys.argv",
        ["cli.py", "--channel", "move2japan", "--video-id", "GzYcbrJ9q7w", "--uitars-8step", "--authorize-hashtag-save"],
    )
    assert indexer_cli.main() == 1 and fake_m2j.save_clicks == 0

    # 4. CLI --authorize-hashtag-save WITH verified --owner-save-approval-file succeeds
    approval_file = tmp_path / "owner_approval.json"
    approval_file.write_text(json.dumps(_make_owner_save_approval(fake_m2j)), encoding="utf-8")
    monkeypatch.setattr(
        "sys.argv",
        [
            "cli.py", "--channel", "move2japan", "--video-id", "GzYcbrJ9q7w",
            "--uitars-8step", "--authorize-hashtag-save",
            "--owner-save-approval-file", str(approval_file),
            "--receipt-dir", str(tmp_path),
        ],
    )
    assert indexer_cli.main() == 0 and fake_m2j.save_clicks == 1


@pytest.mark.parametrize("mutated_field", ["description", "visibility", "made_for_kids"])
def test_concurrent_description_visibility_and_audience_edit_after_stage_before_save_fails_closed(
    mutated_field: str,
) -> None:
    class RaceBeforeSaveDriver(FakeStudioDriver):
        def __init__(self, field: str) -> None:
            super().__init__()
            self._race_field = field
            self.made_for_kids = False

        def execute_script(self, script: str, *args: Any) -> Any:
            out = super().execute_script(script, *args)
            if "studioDetailAction" in script and "audience_ready" in script and isinstance(out, dict):
                out["made_for_kids"] = self.made_for_kids
            if "expectedDraft = arguments[0]" in script:
                # Simulate concurrent owner edit AFTER Step 4 draft staging and BEFORE Step 5 Save click
                if self._race_field == "description":
                    self.staged_description = "Concurrent owner description edit right before Save"
                elif self._race_field == "visibility":
                    self.visibility = "Private"
                elif self._race_field == "made_for_kids":
                    self.made_for_kids = True
            return out

    drv = RaceBeforeSaveDriver(mutated_field)
    res = asyncio.run(run_studio_ask_uitars_workflow(
        drv, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
        save_approval_receipt=_make_owner_save_approval(drv), sleep_sec=0.0,
    ))
    assert res["ok"] is False and res["status"] == "owner_concurrent_edit_before_save" and drv.save_clicks == 0


def test_unbound_vtt_and_rejected_clips_fail_closed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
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
    drv = FakeStudioDriver()
    res = asyncio.run(run_studio_ask_uitars_workflow(
        drv, indexer=FakeAskIndexer(RECORDED_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        vtt_text=RECORDED_T75G_VTT, vtt_provenance=None, media_duration_sec=447.9, sleep_sec=0.0,
    ))
    assert res["ok"] is False and res["status"] == "vtt_provenance_unbound"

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
    class StuckOnClipsDriver(FakeStudioDriver):
        def get(self, url: str) -> None:
            if self.current_url.endswith("/clips"):
                return  # Simulate browser navigation failure leaving session stuck on /clips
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


def test_step5_no_blind_retry_readback_mismatch_and_editor_violation() -> None:
    class UnconfirmedSaveDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            if "all_changes_saved_visible" in script:
                return {"save_disabled": False, "all_changes_saved_visible": False, "status_text": "Saving..."}
            return super().execute_script(script, *args)

    d1 = UnconfirmedSaveDriver()
    r1 = asyncio.run(run_studio_ask_uitars_workflow(
        d1, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
        save_approval_receipt=_make_owner_save_approval(d1), sleep_sec=0.0, max_save_confirm_polls=4,
    ))
    assert r1["ok"] is False and r1["status"] == "save_not_confirmed_no_blind_retry" and d1.save_clicks == 1

    class CorruptReturnDriver(FakeStudioDriver):
        def execute_script(self, script: str, *args: Any) -> Any:
            out = super().execute_script(script, *args)
            if "unknown_nav_section" in script and str(args[0]) == "details":
                self.staged_description = "server dropped hashtags"
            return out

    d2 = CorruptReturnDriver()
    r2 = asyncio.run(run_studio_ask_uitars_workflow(
        d2, indexer=FakeAskIndexer(HASHTAGS_ONLY_ASK_ANSWER),
        channel_id=FOUNDUPS_CHANNEL_ID, channel_key="foundups", video_id="t75gG4gMgVE",
        authorized_save=True, save_allowlist=[(FOUNDUPS_CHANNEL_ID, "t75gG4gMgVE")],
        save_approval_receipt=_make_owner_save_approval(d2), sleep_sec=0.0,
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
