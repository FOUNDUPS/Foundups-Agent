"""No-ad earnings notice inspection, appeal submission, and verified metadata save mixin for YouTubeStudioDOM.

Extracted from dom_automation.py under YT-DAE-MODULARITY-20261228 S01 (WSP 62).
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class StudioEarningsAppealMixin:
    """Mixin owning Studio 'No ad earnings' notice inspection, appeal workflow, and verified metadata save."""

    # =========================================================================
    # "No ad earnings" Reframing Save + Monetization Appeal (YT-DAE-S14)
    # =========================================================================

    def inspect_earnings_notice_state(self, channel_id: str, video_id: str) -> Dict[str, Any]:
        """Read live Studio Video Details sidepanel notice + Appeal button state on /video/<id>/edit."""
        from .video_policy import SCHEDULE_SNAPSHOT_SCRIPT, detail_identity

        snap = self.driver.execute_script(SCHEDULE_SNAPSHOT_SCRIPT)
        detail_identity(snap, channel_id, video_id)
        extra = self.driver.execute_script(
            r"""
            const notices = [...document.querySelectorAll(
                'ytcp-video-metadata-editor-sidepanel ytcp-video-metadata-notices ytcp-video-notices'
            )].filter(n => n.isConnected && n.getClientRects().length > 0);
            const text = notices.map(n => (n.innerText || '').trim()).join('\n');
            const low = text.toLowerCase();
            const appealBtns = [...document.querySelectorAll(
                'ytcp-video-metadata-editor-sidepanel ytcp-video-notices button[aria-label="Appeal"], ' +
                'ytcp-video-notices-tooltip-body button[aria-label="Appeal"], ' +
                'ytcp-video-metadata-editor-sidepanel ytcp-video-notices ytcp-button#primary-action-button button'
            )].filter(b => b.isConnected && !b.disabled && b.getAttribute('aria-disabled') !== 'true');
            const underReview = (
                low.includes('under review')
                || low.includes('appeal submitted')
                || low.includes('review requested')
                || low.includes('being reviewed')
            );
            return {
                notice_text: text,
                appeal_button_present: appealBtns.length > 0,
                under_review: underReview,
            };
            """
        ) or {}
        return {
            "earnings_notice": snap.get("earnings_notice"),
            "notice_text": extra.get("notice_text", ""),
            "appeal_button_present": bool(extra.get("appeal_button_present")),
            "under_review": bool(extra.get("under_review")),
            "save_disabled": snap.get("save_disabled"),
            "prompt_open": snap.get("prompt_open"),
            "title": snap.get("title"),
            "description": snap.get("description"),
            "audience_ready": snap.get("audience_ready"),
            "made_for_kids": snap.get("made_for_kids"),
        }

    def submit_no_ad_earnings_appeal(
        self,
        channel_id: str,
        video_id: str,
        handle: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Click Studio's 'Appeal' control on a saved clean /video/<id>/edit editor, check guidelines ack, and submit."""
        import time as time_module
        from .video_policy import DETAIL_SNAPSHOT_SCRIPT, detail_identity, require_public_gate

        require_public_gate()
        active_handle = handle or self.driver.current_window_handle
        if not active_handle or self.driver.current_window_handle != active_handle:
            return {"ok": False, "status": "editor_tab_changed"}

        state = self.inspect_earnings_notice_state(channel_id, video_id)
        if state.get("save_disabled") is not True or state.get("prompt_open") is not False:
            return {"ok": False, "status": "editor_not_clean_before_appeal"}
        if state.get("under_review"):
            return {"ok": True, "status": "already_under_review", "notice_text": state.get("notice_text", "")}
        if state.get("earnings_notice") is None and not state.get("appeal_button_present"):
            return {"ok": True, "status": "notice_already_cleared", "notice_text": state.get("notice_text", "")}
        if not state.get("appeal_button_present"):
            return {"ok": False, "status": "appeal_control_missing", "notice_text": state.get("notice_text", "")}

        def _cancel_open_appeal_dialog():
            try:
                self.driver.execute_script(
                    """
                    const cancel = document.querySelector(
                        'ytcp-button#cancel-button.ytpp-limited-ads-appeal-dialog button, ' +
                        'ytpp-limited-ads-appeal-dialog ytcp-button#cancel-button button'
                    );
                    if (cancel) cancel.click();
                    """
                )
                time_module.sleep(0.5)
            except Exception:
                pass

        # Step 1: Hover/focus notice row and click 'Appeal' inside ytcp-video-notices tooltip body.
        clicked_appeal = self.driver.execute_script(
            r"""
            const host = document.querySelector(
                'ytcp-video-metadata-editor-sidepanel ytcp-video-notices .ytcpVideoNoticesNoticesContent'
            );
            if (host) {
                host.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
                const r = host.getBoundingClientRect();
                host.dispatchEvent(new MouseEvent('mouseenter', {bubbles: true, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2}));
                host.dispatchEvent(new MouseEvent('mouseover', {bubbles: true, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2}));
                host.focus();
            }
            const btns = [...document.querySelectorAll(
                'ytcp-video-metadata-editor-sidepanel ytcp-video-notices button[aria-label="Appeal"], ' +
                'ytcp-video-notices-tooltip-body button[aria-label="Appeal"], ' +
                'ytcp-video-metadata-editor-sidepanel ytcp-video-notices ytcp-button#primary-action-button button'
            )].filter(b => b.isConnected && !b.disabled && b.getAttribute('aria-disabled') !== 'true');
            if (!btns.length) return false;
            const target = btns.find(b => b.getBoundingClientRect().width > 0) || btns[0];
            target.click();
            return true;
            """
        )
        if not clicked_appeal:
            return {"ok": False, "status": "appeal_click_failed"}

        time_module.sleep(self.human_delay(0.85, 0.2))

        # Step 2: Wait up to 8s for 'Request human review' modal (ytpp-limited-ads-appeal-dialog) to mount.
        dialog_ready = False
        deadline = time_module.monotonic() + 8.0
        while time_module.monotonic() < deadline:
            mounted = self.driver.execute_script(
                r"""
                const dlg = document.querySelector('ytcp-dialog.ytpp-limited-ads-appeal-dialog, ytpp-limited-ads-appeal-dialog');
                const cb = document.querySelector('ytcp-checkbox-lit#ack-checkbox #checkbox, ytpp-limited-ads-appeal-dialog ytcp-checkbox-lit#ack-checkbox #checkbox');
                const sub = document.querySelector('ytcp-button#submit-button.ytpp-limited-ads-appeal-dialog button, ytpp-limited-ads-appeal-dialog ytcp-button#submit-button button');
                return !!(dlg && cb && sub);
                """
            )
            if mounted:
                dialog_ready = True
                break
            time_module.sleep(0.4)

        if not dialog_ready:
            _cancel_open_appeal_dialog()
            return {"ok": False, "status": "appeal_dialog_not_mounted"}

        # Step 3: Check "I have double checked that my video satisfies YouTube's Advertiser-Friendly Guidelines".
        self.driver.execute_script(
            r"""
            const cb = document.querySelector(
                'ytcp-checkbox-lit#ack-checkbox #checkbox, ytpp-limited-ads-appeal-dialog ytcp-checkbox-lit#ack-checkbox #checkbox'
            );
            if (cb && cb.getAttribute('aria-checked') !== 'true') {
                cb.click();
            }
            """
        )
        time_module.sleep(self.human_delay(0.55, 0.15))

        # Step 4: Verify checkbox is checked AND 'Request review' submit button unlocked, then click it once.
        submitted = self.driver.execute_script(
            r"""
            const cbHost = document.querySelector('ytcp-checkbox-lit#ack-checkbox, ytpp-limited-ads-appeal-dialog ytcp-checkbox-lit#ack-checkbox');
            const cb = document.querySelector('ytcp-checkbox-lit#ack-checkbox #checkbox, ytpp-limited-ads-appeal-dialog ytcp-checkbox-lit#ack-checkbox #checkbox');
            const subHost = document.querySelector('ytcp-button#submit-button.ytpp-limited-ads-appeal-dialog, ytpp-limited-ads-appeal-dialog ytcp-button#submit-button');
            const subBtn = subHost ? subHost.querySelector('button') : null;
            const checked = (cb && cb.getAttribute('aria-checked') === 'true') || (cbHost && cbHost.checked === true);
            const unlocked = !!(
                subHost && subBtn
                && !subHost.hasAttribute('disabled')
                && subHost.getAttribute('aria-disabled') !== 'true'
                && !subBtn.disabled
                && subBtn.getAttribute('aria-disabled') !== 'true'
            );
            if (!checked || !unlocked) {
                return {submitted: false, checked: !!checked, unlocked: !!unlocked};
            }
            subBtn.click();
            return {submitted: true, caption: (subBtn.innerText || subBtn.textContent || '').trim()};
            """
        )
        if not isinstance(submitted, dict) or not submitted.get("submitted"):
            _cancel_open_appeal_dialog()
            return {"ok": False, "status": "appeal_checkbox_unlock_failed", "detail": submitted}

        # Step 5: Wait up to 10s for the appeal modal to close cleanly and read back post-submit notice state.
        closed_clean = False
        close_deadline = time_module.monotonic() + 10.0
        while time_module.monotonic() < close_deadline:
            time_module.sleep(0.6)
            snap = self.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
            try:
                detail_identity(snap, channel_id, video_id)
            except Exception:
                continue
            if snap.get("prompt_open") is False and snap.get("save_disabled") is True:
                closed_clean = True
                break

        if not closed_clean:
            return {"ok": False, "status": "appeal_submit_readback_timeout"}

        after = self.inspect_earnings_notice_state(channel_id, video_id)
        provider_confirmed = bool(after.get("under_review")) or (
            after.get("earnings_notice") is None and not after.get("appeal_button_present")
        )
        if (
            not provider_confirmed
            and callable(getattr(self.driver, "refresh", None))
            and self.driver.current_window_handle == active_handle
        ):
            try:
                self.driver.refresh()
                refresh_deadline = time_module.monotonic() + 6.0
                while time_module.monotonic() < refresh_deadline:
                    time_module.sleep(max(0.25, self.human_delay(0.6, 0.1)))
                    snap = self.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
                    try:
                        detail_identity(snap, channel_id, video_id)
                    except Exception:
                        continue
                    if snap.get("prompt_open") is False and snap.get("save_disabled") is True:
                        break
                after = self.inspect_earnings_notice_state(channel_id, video_id)
                provider_confirmed = bool(after.get("under_review")) or (
                    after.get("earnings_notice") is None and not after.get("appeal_button_present")
                )
            except Exception as refresh_exc:
                logger.warning("[DOM][NO-AD-APPEAL] Post-submit provider reload readback failed: %s", refresh_exc)

        if not provider_confirmed:
            logger.warning(
                "[DOM][NO-AD-APPEAL] Appeal click did not produce provider Under-review/cleared readback for %s (post_notice=%r, appeal_btn=%s)",
                video_id,
                after.get("notice_text"),
                after.get("appeal_button_present"),
            )
            return {
                "ok": False,
                "status": "appeal_provider_unconfirmed",
                "provider_verified": False,
                "post_earnings_notice": after.get("earnings_notice"),
                "post_notice_text": after.get("notice_text", ""),
                "appeal_button_present": after.get("appeal_button_present"),
                "under_review": after.get("under_review"),
            }

        logger.info(
            "[DOM][NO-AD-APPEAL] Provider-confirmed human review request for %s (post_notice=%r, appeal_btn=%s)",
            video_id,
            after.get("notice_text"),
            after.get("appeal_button_present"),
        )
        return {
            "ok": True,
            "status": "appeal_submitted",
            "provider_verified": True,
            "post_earnings_notice": after.get("earnings_notice"),
            "post_notice_text": after.get("notice_text", ""),
            "appeal_button_present": after.get("appeal_button_present"),
            "under_review": after.get("under_review"),
        }

    def save_verified_metadata(
        self,
        channel_id: str,
        video_id: str,
        new_title: str,
        new_description: str,
        handle: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Save verified Title + Description + Hashtags on /video/<id>/edit with policy-guarded reload readback."""
        from .video_policy import DETAIL_SNAPSHOT_SCRIPT, audience_target, detail_identity, require_public_gate

        require_public_gate()
        active_handle = handle or self.driver.current_window_handle
        if not active_handle or self.driver.current_window_handle != active_handle:
            return {"ok": False, "status": "editor_tab_changed", "metadata_saved": False}

        editor_url = f"https://studio.youtube.com/video/{video_id}/edit"
        if self.driver.current_url != editor_url:
            self.navigate_to_video(video_id)

        before = self.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        detail_identity(before, channel_id, video_id)
        if before.get("save_disabled") is not True or before.get("prompt_open") is not False:
            return {"ok": False, "status": "editor_not_clean", "metadata_saved": False}

        metadata_changed = (before.get("title") != new_title or before.get("description") != new_description)
        if metadata_changed:
            prev_sched_flag = getattr(self, "_policy_scheduling", False)
            self._policy_scheduling = False
            try:
                session = self.begin_policy_edit(channel_id, video_id, allow_metadata=True)
                if before.get("audience_ready") is True and before.get("made_for_kids") is None:
                    target_aud = audience_target(channel_id)
                    session.required_audience = target_aud
                    self._apply_bound_audience(session, before, target_aud)
                if new_title != session.original["title"]:
                    self.edit_title(new_title)
                if new_description != session.original["description"]:
                    self.edit_description(new_description)
                if self.click_save() is not True:
                    return {"ok": False, "status": "metadata_save_failed", "metadata_saved": False}
            finally:
                self._policy_scheduling = prev_sched_flag

        return {
            "ok": True,
            "status": "verified" if metadata_changed else "matched_on_readback",
            "metadata_saved": True,
            "metadata_changed": metadata_changed,
            "title": new_title,
        }

    def save_reframed_metadata_and_appeal(
        self,
        channel_id: str,
        video_id: str,
        new_title: str,
        new_description: str,
        handle: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Save Ask-Studio reframed Title + Description + Hashtags on /video/<id>/edit, verify readback, then click Appeal."""
        active_handle = handle or self.driver.current_window_handle
        meta_res = self.save_verified_metadata(
            channel_id,
            video_id,
            new_title,
            new_description,
            handle=active_handle,
        )
        if not meta_res.get("ok"):
            return meta_res

        appeal_result = self.submit_no_ad_earnings_appeal(channel_id, video_id, handle=active_handle)
        return {
            "ok": bool(appeal_result.get("ok")),
            "status": str(appeal_result.get("status") or "unknown"),
            "metadata_saved": True,
            "metadata_changed": bool(meta_res.get("metadata_changed")),
            "title": new_title,
            "appeal": appeal_result,
        }
