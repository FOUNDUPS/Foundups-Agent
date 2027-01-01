# -*- coding: utf-8 -*-
"""Reusable Low-Compute 8-Step UI-TARS & Studio DOM Workflow Runner (YT-VIDEO-LAB-20261224#S19)."""

from __future__ import annotations

import asyncio
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Tuple
from urllib.parse import urlsplit

from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
    DETAIL_SNAPSHOT_SCRIPT,
    VideoPolicyBlocked,
    detail_identity,
)

from .studio_ask_uitars_contract import (
    build_channel_studio_ask_prompt,
    capture_baseline_snapshot_digest,
    is_owner_title_locked,
    normalize_studio_insights_observation,
    parse_ask_studio_hashtags_and_clips,
    parse_vtt_cues,
    stage_description_hashtag_append,
    validate_ask_clip_proposals,
    validate_public_ask_prompt_and_copy,
)
from .studio_ask_uitars_dom_scripts import (
    CLICK_SAVE_ONCE_SCRIPT,
    CLIPS_MENU_READONLY_SCRIPT,
    EDITOR_READONLY_SCRIPT,
    INSIGHTS_READONLY_SCRIPT,
    LEFT_NAV_CLICK_SCRIPT,
    SAVE_CONFIRMATION_SCRIPT,
    STAGE_DESCRIPTION_DRAFT_SCRIPT,
    STEP1_AUTH_STATE_SCRIPT,
)


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _visual_label_via_uitars(driver: Any, *, step_name: str, verifier_fn: Optional[Callable[[str], str]]) -> str:
    """Optional low-compute UI-TARS semantic check; degrades gracefully to 'dom_semantic_only' when offline."""
    if callable(verifier_fn):
        try:
            return str(verifier_fn(step_name) or "unknown")
        except Exception:
            return "unavailable"
    if os.getenv("YT_STUDIO_UITARS_VISUAL_CHECK", "0").strip().lower() not in {"1", "true", "yes", "on"}:
        return "dom_semantic_only"
    try:
        from modules.infrastructure.foundups_vision.src.ui_tars_bridge import _read_studio_crop

        shot = driver.execute_cdp_cmd("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
        png = base64.b64decode(shot["data"], validate=True)
        return _read_studio_crop(png, "details_fields" if step_name in {"step2", "step4"} else "editor")
    except Exception:
        return "unavailable"


async def _execute_public_prompt_on_studio_indexer(
    indexer: Any, *, video_id: str, prompt_text: str, channel_id: str
) -> str:
    """Submit the exact validated public prompt via StudioAskIndexer's live-proven Ask Studio panel hooks."""
    if callable(getattr(indexer, "query_public_prompt", None)):
        return str(await indexer.query_public_prompt(video_id=video_id, prompt=prompt_text, channel_id=channel_id) or "")

    open_ready = getattr(indexer, "_open_ask_studio_ready", None)
    first_el = getattr(indexer, "_first_element", None)
    selectors = getattr(indexer, "ASK_STUDIO_SELECTORS", None)
    if callable(open_ready) and callable(first_el) and isinstance(selectors, Mapping):
        start_mono = time.monotonic()
        _, total_budget = (
            indexer._effective_timeouts("upload")
            if callable(getattr(indexer, "_effective_timeouts", None))
            else (150.0, 240.0)
        )
        total_deadline = start_mono + float(total_budget)
        indexer._created_handles = []
        try:
            ready_state = await open_ready(video_id, start_monotonic=start_mono, total_deadline=total_deadline)
            if ready_state != "ready" or time.monotonic() >= total_deadline:
                return ""
            prompt_box = first_el(selectors["prompt_box"])
            stream = first_el(selectors["response_stream"])
            if prompt_box is None or stream is None:
                return ""
            baseline_ans = (
                indexer._current_extracted_answer(prompt_text)
                if callable(getattr(indexer, "_current_extracted_answer", None))
                else ""
            )
            indexer._type_prompt_human(prompt_box, prompt_text)
            if callable(getattr(indexer, "_human_delay", None)):
                await indexer._human_delay(0.5, 0.1)
            indexer._submit_ask_prompt(prompt_box)
            ans = await indexer._scrape_ask_response(
                prompt=prompt_text,
                start_monotonic=start_mono,
                total_deadline=total_deadline,
                baseline_answer=baseline_ans,
            )
            if callable(getattr(indexer, "_is_refusal", None)) and indexer._is_refusal(ans):
                return ""
            return str(ans or "")
        finally:
            if callable(getattr(indexer, "_cleanup_created_tabs", None)):
                indexer._cleanup_created_tabs()

    ask_res = await indexer.ask_about_video(video_id, prompt=prompt_text, channel_id=channel_id)
    return str(getattr(ask_res, "response_text", None) or getattr(ask_res, "raw_response", "") or "")


class StudioAskUITarsWorkflowRunner:
    """Executes the bounded 8-step Studio Ask / SEO / Insights / Editor / Clips workflow on an attached driver."""

    def __init__(
        self,
        driver: Any,
        *,
        indexer: Optional[Any] = None,
        visual_verifier: Optional[Callable[[str], str]] = None,
        receipt_dir: Optional[Path] = None,
        sleep_sec: float = 0.25,
        max_save_confirm_polls: int = 12,
    ) -> None:
        self.driver = driver
        self._indexer = indexer
        self._visual_verifier = visual_verifier
        self._receipt_dir = Path(receipt_dir) if receipt_dir is not None else None
        self._sleep_sec = max(0.0, float(sleep_sec))
        self._max_save_confirm_polls = max(1, int(max_save_confirm_polls))

    def _ask_indexer(self) -> Any:
        if self._indexer is not None:
            return self._indexer
        from .studio_ask_indexer import StudioAskIndexer

        self._indexer = StudioAskIndexer(driver=self.driver)
        return self._indexer

    async def run_workflow(
        self,
        *,
        channel_id: str,
        video_id: str,
        channel_key: str = "",
        content_format: str = "long_form",
        age_window: str = "7d",
        prompt_mode: str = "hashtags_and_clips",
        custom_public_prompt: Optional[str] = None,
        authorized_save: bool = False,
        save_allowlist: Iterable[Tuple[str, str]] = (),
        proposed_title: Optional[str] = None,
        owner_title_locked: Optional[bool] = None,
        vtt_text: str = "",
        media_duration_sec: float = 0.0,
        audio_mode: str = "narration_only",
        authorized_music_asset_id: Optional[str] = None,
        consumed_lineages: Iterable[str] = (),
    ) -> Dict[str, Any]:
        """Run all 8 steps sequentially with strict fail-closed identity, privacy, and save/readback gates."""
        steps: List[Dict[str, Any]] = []
        target_url = f"https://studio.youtube.com/video/{video_id}/edit"

        def _finish(ok: bool, status: str, **extra: Any) -> Dict[str, Any]:
            receipt = {
                "schema": "studio_ask_uitars_workflow_receipt.v1",
                "recorded_at_utc": _now_utc_iso(),
                "ok": ok,
                "status": status,
                "channel_id": channel_id,
                "channel_key": channel_key,
                "video_id": video_id,
                "steps": steps,
                **extra,
            }
            if self._receipt_dir is not None:
                self._receipt_dir.mkdir(parents=True, exist_ok=True)
                out_file = self._receipt_dir / f"uitars_8step_{video_id}.jsonl"
                with out_file.open("a", encoding="utf-8", newline="\n") as fh:
                    fh.write(json.dumps(receipt, ensure_ascii=False) + "\n")
            return receipt

        # STEP 1: Signed-in session & exact channel/video identity verification.
        if getattr(self.driver, "current_url", "") != target_url:
            self.driver.get(target_url)
            if self._sleep_sec:
                await asyncio.sleep(self._sleep_sec)

        auth_state = self.driver.execute_script(STEP1_AUTH_STATE_SCRIPT) or {}
        if auth_state.get("google_push_signin_required"):
            steps.append({"step": 1, "ok": False, "status": "google_push_signin_unavailable", "observed": auth_state})
            return _finish(False, "google_push_signin_unavailable")
        if auth_state.get("signed_out"):
            steps.append({"step": 1, "ok": False, "status": "session_unauthenticated", "observed": auth_state})
            return _finish(False, "session_unauthenticated")

        snap1 = self.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        try:
            obs_ch, obs_vid = detail_identity(snap1, channel_id, video_id)
        except VideoPolicyBlocked:
            steps.append({
                "step": 1, "ok": False, "status": "wrong_channel_or_video",
                "expected": {"channel_id": channel_id, "video_id": video_id},
                "observed_channel_id": (snap1 or {}).get("channel_id") if isinstance(snap1, Mapping) else None,
            })
            return _finish(False, "wrong_channel_or_video")
        steps.append({"step": 1, "ok": True, "status": "identity_verified", "channel_id": obs_ch, "video_id": obs_vid})

        # STEP 2: Video Details baseline snapshot (no metadata change).
        if snap1.get("save_disabled") is not True or snap1.get("prompt_open") is not False:
            steps.append({"step": 2, "ok": False, "status": "editor_not_clean_at_baseline"})
            return _finish(False, "editor_not_clean_at_baseline")

        baseline_raw = {
            "channel_id": obs_ch, "video_id": obs_vid,
            "title": str(snap1.get("title") or ""),
            "description": str(snap1.get("description") or ""),
            "visibility": str(auth_state.get("visibility") or "Unknown"),
        }
        baseline_summary = capture_baseline_snapshot_digest(baseline_raw)
        steps.append({
            "step": 2, "ok": True, "status": "baseline_captured",
            "before_metadata_digest": baseline_summary["metadata_digest"],
            "baseline": baseline_summary,
            "uitars_visual": _visual_label_via_uitars(self.driver, step_name="step2", verifier_fn=self._visual_verifier),
        })

        # STEP 3: Banner Ask Studio public-source-only prompt & separate suggestion provenance.
        if not auth_state.get("ask_studio_visible", False):
            steps.append({"step": 3, "ok": False, "status": "ask_studio_unavailable"})
            return _finish(False, "ask_studio_unavailable")

        try:
            prompt_text = (
                str(custom_public_prompt).strip()
                if custom_public_prompt is not None
                else build_channel_studio_ask_prompt(
                    channel_id=channel_id, channel_key=channel_key,
                    video_id=video_id, title=baseline_raw["title"], mode=prompt_mode,
                )
            )
            ok_prompt, prompt_reasons = validate_public_ask_prompt_and_copy(prompt_text)
            if not ok_prompt:
                raise ValueError(",".join(prompt_reasons))
        except ValueError as exc:
            reason = str(exc)
            code = (
                "disallowed_domain_move2japan_com" if "disallowed_domain_move2japan_com" in reason
                else ("private_context_rejected" if "private_context_rejected" in reason else f"invalid_prompt:{reason}")
            )
            steps.append({"step": 3, "ok": False, "status": code, "detail": reason})
            return _finish(False, code)

        indexer = self._ask_indexer()
        raw_answer = await _execute_public_prompt_on_studio_indexer(
            indexer, video_id=video_id, prompt_text=prompt_text, channel_id=channel_id
        )
        try:
            if callable(getattr(indexer, "_close_ask_studio_panel", None)):
                indexer._close_ask_studio_panel()
        except Exception:
            pass

        if not isinstance(raw_answer, str) or not raw_answer.strip():
            steps.append({"step": 3, "ok": False, "status": "ask_studio_empty_response"})
            return _finish(False, "ask_studio_empty_response")

        parsed_ask = parse_ask_studio_hashtags_and_clips(raw_answer)
        suggestion_record = {
            "stage": "suggestion",
            "prompt": prompt_text,
            "prompt_sha256": hashlib.sha256(prompt_text.encode("utf-8")).hexdigest(),
            "response_sha256": hashlib.sha256(raw_answer.encode("utf-8")).hexdigest(),
            "recommended_hashtags": parsed_ask["hashtags"],
            "clip_proposals": parsed_ask["clip_proposals"],
        }
        steps.append({"step": 3, "ok": True, "status": "suggestion_recorded", "suggestion": suggestion_record})

        # STEP 4: Re-verify Details baseline & stage append-only description hashtags BEFORE Save.
        snap4_pre = self.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        auth4 = self.driver.execute_script(STEP1_AUTH_STATE_SCRIPT) or {}
        try:
            detail_identity(snap4_pre, channel_id, video_id)
        except VideoPolicyBlocked:
            steps.append({"step": 4, "ok": False, "status": "wrong_channel_or_video_before_draft"})
            return _finish(False, "wrong_channel_or_video_before_draft", suggestion=suggestion_record)

        staged = stage_description_hashtag_append(
            channel_id=channel_id,
            channel_key=channel_key,
            video_id=video_id,
            baseline_snapshot=baseline_raw,
            current_snapshot={
                "channel_id": snap4_pre.get("channel_id"), "video_id": video_id,
                "title": snap4_pre.get("title"),
                "description": snap4_pre.get("description"),
                "visibility": auth4.get("visibility"),
            },
            recommended_hashtags=parsed_ask["hashtags"],
            proposed_title=proposed_title,
            owner_title_locked=owner_title_locked,
        )
        if not staged.get("ok"):
            steps.append({"step": 4, "ok": False, "status": staged["status"], "detail": staged})
            return _finish(False, str(staged["status"]), suggestion=suggestion_record)

        allow_pair = (channel_id, video_id) in set(save_allowlist or ())
        can_save = bool(authorized_save and allow_pair and staged.get("changed") is True)
        dom_stage_info: Dict[str, Any] = {"ok": False}
        if staged.get("changed") and can_save:
            dom_stage_info = self.driver.execute_script(STAGE_DESCRIPTION_DRAFT_SCRIPT, staged["draft_description"]) or {}
            if not dom_stage_info.get("ok") or dom_stage_info.get("readback_text") != staged["draft_description"]:
                steps.append({"step": 4, "ok": False, "status": "draft_textbox_readback_mismatch", "dom": dom_stage_info})
                return _finish(False, "draft_textbox_readback_mismatch", suggestion=suggestion_record)

        steps.append({
            "step": 4, "ok": True, "status": staged["status"], "stage": staged["stage"],
            "appended_hashtags": staged["appended_hashtags"], "expected_char_count": staged["expected_char_count"],
            "staged_in_dom": bool(dom_stage_info.get("ok")),
            "save_enabled_before_click": bool(dom_stage_info.get("save_enabled", False)),
            "owner_title_locked": is_owner_title_locked(
                channel_id=channel_id, video_id=video_id, channel_key=channel_key, explicit_lock=owner_title_locked
            ),
        })

        # STEP 5: Single Save & bounded read-only confirmation + fresh return Details readback.
        after_metadata_digest = baseline_summary["metadata_digest"]
        provider_readback_verified = False
        if not staged.get("changed"):
            steps.append({"step": 5, "ok": True, "status": "skipped_no_new_unique_hashtags", "save_clicked": False})
        elif not can_save:
            steps.append({
                "step": 5, "ok": True, "status": "held_draft_only_no_provider_save",
                "save_clicked": False, "authorized_save": bool(authorized_save), "in_save_allowlist": allow_pair,
            })
        else:
            snap5_pre = self.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
            try:
                detail_identity(snap5_pre, channel_id, video_id)
            except VideoPolicyBlocked:
                steps.append({"step": 5, "ok": False, "status": "wrong_channel_or_video_before_save"})
                return _finish(False, "wrong_channel_or_video_before_save")
            if snap5_pre.get("title") != baseline_raw["title"]:
                steps.append({"step": 5, "ok": False, "status": "title_changed_unexpectedly_before_save"})
                return _finish(False, "title_changed_unexpectedly_before_save")

            click_res = self.driver.execute_script(CLICK_SAVE_ONCE_SCRIPT) or {}
            if not click_res.get("clicked"):
                steps.append({"step": 5, "ok": False, "status": f"save_not_clicked:{click_res.get('reason')}"})
                return _finish(False, "save_click_failed")

            confirm_res: Dict[str, Any] = {}
            for _ in range(self._max_save_confirm_polls):
                if self._sleep_sec:
                    await asyncio.sleep(self._sleep_sec)
                confirm_res = self.driver.execute_script(SAVE_CONFIRMATION_SCRIPT) or {}
                if confirm_res.get("save_disabled"):
                    break
            if not confirm_res.get("save_disabled"):
                steps.append({"step": 5, "ok": False, "status": "save_not_confirmed_no_blind_retry", "confirm": confirm_res})
                return _finish(False, "save_not_confirmed_no_blind_retry")

            self.driver.execute_script(LEFT_NAV_CLICK_SCRIPT, "insights")
            if self._sleep_sec:
                await asyncio.sleep(self._sleep_sec)
            nav_back = self.driver.execute_script(LEFT_NAV_CLICK_SCRIPT, "details") or {}
            if not nav_back.get("ok"):
                self.driver.get(target_url)
            if self._sleep_sec:
                await asyncio.sleep(self._sleep_sec)

            fresh_snap = self.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
            fresh_auth = self.driver.execute_script(STEP1_AUTH_STATE_SCRIPT) or {}
            try:
                detail_identity(fresh_snap, channel_id, video_id)
            except VideoPolicyBlocked:
                steps.append({"step": 5, "ok": False, "status": "wrong_channel_or_video_after_return"})
                return _finish(False, "wrong_channel_or_video_after_return")

            persisted_desc = str(fresh_snap.get("description") or "")
            persisted_title = str(fresh_snap.get("title") or "")
            persisted_vis = str(fresh_auth.get("visibility") or "")
            tail_str = " ".join(staged["appended_hashtags"])
            if (
                fresh_snap.get("save_disabled") is not True
                or persisted_desc != staged["draft_description"]
                or not persisted_desc.endswith(tail_str)
                or persisted_title != baseline_raw["title"]
                or persisted_vis != baseline_raw["visibility"]
            ):
                steps.append({"step": 5, "ok": False, "status": "fresh_details_readback_mismatch"})
                return _finish(False, "fresh_details_readback_mismatch")

            after_metadata_digest = capture_baseline_snapshot_digest({
                "channel_id": channel_id, "video_id": video_id,
                "title": persisted_title, "description": persisted_desc, "visibility": persisted_vis,
            })["metadata_digest"]
            provider_readback_verified = True
            steps.append({
                "step": 5, "ok": True, "status": "saved_and_fresh_readback_verified", "stage": "saved_verified",
                "save_clicked_count": 1, "persisted_char_count": len(persisted_desc),
                "ending_hashtags": staged["appended_hashtags"], "after_metadata_digest": after_metadata_digest,
                "uitars_visual": _visual_label_via_uitars(self.driver, step_name="step5", verifier_fn=self._visual_verifier),
            })

        # STEP 6: Read-only Insights inspection.
        self.driver.execute_script(LEFT_NAV_CLICK_SCRIPT, "insights")
        if self._sleep_sec:
            await asyncio.sleep(self._sleep_sec)
        raw_insights = self.driver.execute_script(INSIGHTS_READONLY_SCRIPT) or {}
        normalized_insights = normalize_studio_insights_observation(
            channel_id=channel_id, video_id=video_id,
            content_format=content_format, age_window=age_window,
            raw_metrics=raw_insights.get("raw_metrics") or {},
        )
        steps.append({
            "step": 6, "ok": True, "status": "insights_inspected_readonly",
            "visible_tabs": raw_insights.get("visible_tabs", []),
            "advanced_mode_visible": bool(raw_insights.get("advanced_mode_visible")),
            "insights": normalized_insights,
        })

        # STEP 7: Read-only Editor inspection.
        self.driver.execute_script(LEFT_NAV_CLICK_SCRIPT, "editor")
        if self._sleep_sec:
            await asyncio.sleep(self._sleep_sec)
        editor_obs = self.driver.execute_script(EDITOR_READONLY_SCRIPT) or {}
        if int(editor_obs.get("mutations_clicked") or 0) != 0 or editor_obs.get("save_disabled") is not True:
            steps.append({"step": 7, "ok": False, "status": "editor_readonly_violation", "observed": editor_obs})
            return _finish(False, "editor_readonly_violation")
        steps.append({"step": 7, "ok": True, "status": "editor_inspected_readonly", "observed": editor_obs})

        # STEP 8: Clips & Shorts menu inspection + return to Details + VTT/rights/duplicate clip validation.
        self.driver.execute_script(LEFT_NAV_CLICK_SCRIPT, "clips")
        if self._sleep_sec:
            await asyncio.sleep(self._sleep_sec)
        clips_obs = self.driver.execute_script(CLIPS_MENU_READONLY_SCRIPT) or {}
        nav_return = self.driver.execute_script(LEFT_NAV_CLICK_SCRIPT, "details") or {}
        if not nav_return.get("ok") and urlsplit(str(getattr(self.driver, "current_url", ""))).path != f"/video/{video_id}/edit":
            self.driver.get(target_url)

        clip_gate = validate_ask_clip_proposals(
            channel_id=channel_id,
            source_video_id=video_id,
            proposals=parsed_ask["clip_proposals"],
            vtt_cues=parse_vtt_cues(vtt_text) if vtt_text else [],
            media_duration_sec=media_duration_sec,
            audio_mode=audio_mode,
            authorized_music_asset_id=authorized_music_asset_id,
            consumed_lineages=consumed_lineages,
        )
        steps.append({
            "step": 8, "ok": True, "status": "clips_inspected_and_proposals_gated",
            "menu_observed": clips_obs, "clip_validation": clip_gate, "returned_to_details": True,
        })

        return _finish(
            True, "workflow_completed",
            before_metadata_digest=baseline_summary["metadata_digest"],
            after_metadata_digest=after_metadata_digest,
            provider_readback_verified=provider_readback_verified,
            suggestion=suggestion_record,
            insights=normalized_insights,
            clip_validation=clip_gate,
        )


async def run_studio_ask_uitars_workflow(driver: Any, **kwargs: Any) -> Dict[str, Any]:
    """Convenience entrypoint for WRE skill and CLI callers."""
    runner = StudioAskUITarsWorkflowRunner(
        driver,
        indexer=kwargs.pop("indexer", None),
        visual_verifier=kwargs.pop("visual_verifier", None),
        receipt_dir=kwargs.pop("receipt_dir", None),
        sleep_sec=kwargs.pop("sleep_sec", 0.25),
        max_save_confirm_polls=kwargs.pop("max_save_confirm_polls", 12),
    )
    return await runner.run_workflow(**kwargs)
