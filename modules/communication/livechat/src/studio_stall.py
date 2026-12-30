"""Content-free Studio observations for the WRE self-audit reader."""

from contextvars import ContextVar
from threading import Lock
import json
import logging
import math
import os
import re
import time

logger = logging.getLogger(__name__)
MARKER = "[STUDIO-STALL] "


def status_code(value, default="unknown"):
    return value if isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value) else default


def report_stall(episodes, browser, phase, outcome, *, reason=None, visual=None, channel=None,
                 submitted=None, verified=None):
    """Emit one report per episode. Return True on an unchanged blocked observation."""
    channel = channel if isinstance(channel, str) and re.fullmatch(r"UC[\w-]{22}", channel, re.ASCII) else None
    fields = dict(browser=browser, phase=phase, outcome=status_code(outcome), reason=status_code(reason),
                  visual=status_code(visual, "not_observed"), channel=channel, submitted=submitted, verified=verified)
    if episodes.get(phase) == fields:
        return True
    episodes[phase] = fields
    logger.warning("%s%s", MARKER, json.dumps(dict(fields, observed_at=time.time()), separators=(",", ":")))
    return False


def read_stall(line):
    """Accept only the dedicated logger's whole structured record in the run log."""
    parts = line.split(" - ", 3)
    if len(parts) != 4 or parts[1:3] != [__name__, "WARNING"] or not parts[3].startswith(MARKER):
        return None
    try:
        row = json.loads(parts[3][len(MARKER):])
    except ValueError:
        return None
    return validate_stall(row)


def schedule_receipts(row):
    """Credit only independent saves for this channel's submitted videos."""
    submitted = {v for v in (row.get("submitted_ids") or []) if isinstance(v, str) and v}
    owner = row.get("channel_id")
    if not owner or row.get("requested_channel_id") != owner:
        return submitted, set()
    verified = {v["video_id"] for v in (row.get("scheduled") or []) if isinstance(v, dict)
                and v.get("channel_id") == owner and isinstance(v.get("video_id"), str)
                and v["video_id"] in submitted and v.get("independent") is True and not v.get("dry_run")}
    return submitted, verified


def report_schedule_stall(episodes, browser, outcome, results, submitted, verified):
    channels = results.get("channels") if isinstance(results, dict) else None
    rows = [r for r in channels.values() if isinstance(r, dict)] if isinstance(channels, dict) else []

    def pending(row):
        submitted, verified = schedule_receipts(row)
        return bool(submitted - verified)

    # A sibling's earlier auxiliary error must not mask the actual interrupted editor.
    failed = (next((r for r in rows if pending(r)), None)
              or next((r for r in rows if r.get("editor_hold") and r.get("hold_reason")), None)
              or next((r for r in rows if r.get("hold_reason") or r.get("inventory_failure")), None)
              or next((r for r in rows if r.get("total_errors") or r.get("error")), {}))
    inventory = failed.get("inventory_failure")
    if not isinstance(inventory, dict):
        inventory = {}
    return report_stall(episodes, browser, "scheduling", outcome,
                 reason=(failed.get("hold_reason") or inventory.get("reason")
                         or ("submission_readback_pending" if pending(failed) else failed.get("reason"))
                         or outcome),
                 visual=inventory.get("visual"), channel=failed.get("requested_channel_id") or failed.get("channel_id"),
                 submitted=submitted, verified=verified)


def index_failure(result):
    """Classify the aggregate indexer's actual failure shapes without copying error text."""
    if not isinstance(result, dict) or result.get("error"):
        return "index_worker_failed", None
    if result.get("skipped") is True:
        return None
    channels = result.get("channels")
    if not isinstance(channels, dict):
        return None if result.get("deferred") else ("index_result_unverified", None)
    for channel_id, channel in channels.items():
        if not isinstance(channel, dict):
            return "index_result_unverified", channel_id
        if channel.get("error") or channel.get("pass_errors"):
            return "index_pass_failed", channel.get("channel_id") or channel_id
        failed = channel.get("failed", 0)
        if type(failed) is not int or failed < 0:
            return "index_result_unverified", channel_id
        if failed:
            return "index_video_failed", channel.get("channel_id") or channel_id
    return None


def validate_stall(row):
    if not isinstance(row, dict) or set(row) != {
        "browser", "phase", "outcome", "reason", "visual", "channel", "observed_at", "submitted", "verified",
    }:
        return None
    if row["browser"] not in ("chrome", "edge") or row["phase"] not in ("comments", "scheduling", "indexing"):
        return None
    if any(status_code(row[k], None) is None for k in ("outcome", "reason", "visual")):
        return None
    if any(n is not None and (type(n) is not int or n < 0) for n in (row["submitted"], row["verified"])):
        return None
    if row["channel"] is not None and not (isinstance(row["channel"], str) and re.fullmatch(r"UC[\w-]{22}", row["channel"], re.ASCII)):
        return None
    stamp = row["observed_at"]
    return row if type(stamp) in (int, float) and math.isfinite(stamp) and 0 < stamp < 1e11 else None



# The DAEmon emits telemetry. AutoModeratorDAE owns this per-browser response.
_active_studio = ContextVar("active_studio_work", default=None)


class StudioActivity:
    """Only a distinct stage on a bound video counts as progress. Re-polls do not."""

    def __init__(self, browser, phase, stop):
        from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import DAEVitals

        self.vitals = DAEVitals()
        self.vitals.record_activity_start(phase)
        self.browser, self.phase, self.stop = browser, phase, stop
        self.seen = set()
        self.lock = Lock()
        self.owner = None
        self.inspected = self.finished = False
        self.stage = "starting"
        self.started = time.monotonic()

    def mark(self, channel, video, stage, observer):
        with self.lock:
            token = (channel, video, stage)
            if token in self.seen or self.inspected or self.finished:
                return
            self.seen.add(token)
            self.stage = stage
            self.owner = (channel, observer)
            self.vitals.heartbeat()

    def snapshot(self):
        with self.lock:
            return dict(phase=self.phase, stage=self.stage, changes=len(self.seen),
                        silent_seconds=round(self.vitals.seconds_since_heartbeat, 1),
                        inspection_requested=self.inspected)

    async def check(self, episodes, last_pulse, interval):
        """Read a scoped control once, discard a late answer and request a cooperative hold."""
        import asyncio
        def missed():
            return time.monotonic() - max(last_pulse(), self.started) > 2 * interval

        with self.lock:
            pulse_lost = missed()
            if self.finished or self.inspected or not (pulse_lost or self.vitals.is_stalled()) or self.stop.is_set():
                return
            channel, observer = self.owner or (None, None)
            sequence = len(self.seen)
        visual = "unavailable"
        if observer is not None:
            try:
                visual = await asyncio.wait_for(asyncio.to_thread(observer), timeout=12)
            except Exception:
                visual = "unavailable"
        with self.lock:
            if self.finished or self.stop.is_set() or sequence != len(self.seen) or self.inspected:
                return
            # UI-TARS may finish after the writer recovers. Check the live pulse again.
            pulse_lost = missed()
            if not pulse_lost and not self.vitals.is_stalled():
                return
            self.inspected = True
            self.stop.set()
            report_stall(episodes, self.browser, self.phase, "operator_handoff_required",
                         reason="heartbeat_missing" if pulse_lost else "progress_stalled",
                         visual=visual, channel=channel)


def studio_halted():
    activity = _active_studio.get()
    return activity is not None and (activity.finished or activity.stop.is_set())


def handoff_on_draft_change(session) -> None:
    """Pause the active Studio activity and persist a foreign_draft handoff for 012."""
    activity = _active_studio.get()
    if activity is None or activity.finished:
        return
    activity.stop.set()
    handle = getattr(session, "window_handle", None)
    if isinstance(handle, str) and handle:
        from .operator_command_queue import OperatorCommandQueue
        OperatorCommandQueue(None).pause_studio(
            activity.browser,
            session.channel_id,
            session.video_id,
            handle,
            reason="foreign_draft",
        )


def studio_step(channel, video, stage, observer=None):
    activity = _active_studio.get()
    if activity is not None:
        activity.mark(channel, video, stage, observer)


def begin_studio(dae, browser, phase, stop):
    import threading
    activity = StudioActivity(browser, phase, stop if stop is not None else threading.Event())
    if not hasattr(dae, "_studio_activity"):
        dae._studio_activity = {}
    dae._studio_activity[browser] = activity
    activity.context = _active_studio.set(activity)
    return activity


def finish_studio(dae, activity):
    if getattr(dae, "_studio_activity", {}).get(activity.browser) is activity:
        dae._studio_activity.pop(activity.browser)
    _active_studio.reset(activity.context)
    # Invalidate an in-flight visual observation. Never stop a later activity.
    with activity.lock:
        activity.owner = None
        activity.finished = True


def returned_studio_catalog(handoff, *, should_stop=None) -> bool:
    """Verify 012 returned the original tab to the clean target Shorts catalog."""
    if not isinstance(handoff, dict) or (callable(should_stop) and should_stop()):
        return False
    browser = handoff.get("browser")
    channel_id = handoff.get("channel_id")
    handle = handoff.get("handle")
    if browser not in ("chrome", "edge") or not isinstance(channel_id, str) or not isinstance(handle, str) or not handle:
        return False

    from modules.infrastructure.dependency_launcher.src import dae_dependencies as deps
    from modules.infrastructure.foundups_selenium.src import youtube_verification as verification
    from modules.platform_integration.youtube_shorts_scheduler.src import channel_config as catalog

    port, connect_fn = {
        "chrome": (deps.CHROME_DEBUG_PORT, deps.connect_chrome_with_retry),
        "edge": (deps.EDGE_DEBUG_PORT, deps.connect_edge_with_retry),
    }[browser]
    if verification.VerificationGate(port)._path().exists():
        return False
    pages = [
        p for p in verification._page_targets(port)
        if p.get("type") == "page"
        and not any(m in str(p.get("url") or "").lower() for m in ("chrome://glic", "chrome-untrusted://glic", "gemini.google.com/glic", "/glic"))
    ]
    if len(pages) != 1 or pages[0].get("id") != handle:
        return False
    url = str(pages[0].get("url") or "")
    if verification._auth_page(url) or not catalog.is_index_catalog_url(url, channel_id, "short"):
        return False

    driver = connect_fn(max_retries=1, relaunch_on_fail=False)
    if driver is None:
        return False
    try:
        if (callable(should_stop) and should_stop()) or driver.current_window_handle != handle:
            return False
        if catalog._studio_source(driver, handle, {channel_id: {"id": channel_id}}) != (channel_id, url, "catalog"):
            return False
        clean_dom = driver.execute_script(
            """
            const open = [...document.querySelectorAll('dialog[open],[role="dialog"],[aria-modal="true"],tp-yt-paper-dialog,tp-yt-iron-dropdown')]
                .some(el => el.getClientRects?.().length && getComputedStyle(el).display !== 'none');
            return !open && Boolean(document.querySelector('ytcp-video-section-content, ytcp-video-row'));
            """
        )
        if clean_dom is not True:
            return False
        if catalog.studio_channel_label(driver, channel_id, handle, url, role="shorts") is not None:
            return False
        return not (callable(should_stop) and should_stop())
    finally:
        try:
            driver.service.stop()
        except Exception:
            pass


def _pivot_off_non_comment_channel_if_needed(driver, browser: str, active_cid: str) -> str | None:
    """When a browser sits idle on a comments=False or COPPA kids channel, switch to its primary comment channel."""
    import asyncio
    import concurrent.futures

    if browser not in ("chrome", "edge") or not re.fullmatch(r"UC[\w-]{22}", str(active_cid or "")):
        return None
    try:
        from modules.infrastructure.shared_utilities.youtube_channel_registry import (
            get_channels_readonly,
            group_channels_by_browser_readonly,
            is_coppa_kids_channel,
        )
        all_by_browser = group_channels_by_browser_readonly(role=None)
        browser_roster = list(all_by_browser.get(browser, ()))
        active_entry = next((ch for ch in browser_roster if ch.get("id") == active_cid), None)
        if active_entry is None:
            active_entry = next((ch for ch in get_channels_readonly() if ch.get("id") == active_cid), None)
        if not isinstance(active_entry, dict):
            return None
        comments_enabled = bool((active_entry.get("roles") or {}).get("comments", True))
        is_kids = is_coppa_kids_channel(channel_id=active_cid, channel_entry=active_entry)
        if comments_enabled and not is_kids:
            return None

        active_sec = int((active_entry.get("browser") or {}).get("account_section", 0))
        candidates = [
            ch for ch in browser_roster
            if ch.get("id")
            and ch.get("id") != active_cid
            and bool((ch.get("roles") or {}).get("comments", True))
            and not is_coppa_kids_channel(channel_entry=ch)
        ]
        if not candidates:
            return None
        candidates.sort(
            key=lambda ch: 0 if int((ch.get("browser") or {}).get("account_section", 0)) == active_sec else 1
        )
        target_ch = candidates[0]
        target_name = str(target_ch.get("studio_label") or target_ch.get("name") or "").strip()
        if not target_name:
            return None

        from modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill import (
            TarsAccountSwapper,
        )

        async def _do_swap():
            swapper = TarsAccountSwapper(driver, ui_tars_verify=False)
            return await swapper.swap_to(target_name, navigate_to_comments=True)

        try:
            asyncio.get_running_loop()
            loop_running = True
        except RuntimeError:
            loop_running = False

        if loop_running:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                swapped = bool(pool.submit(asyncio.run, _do_swap()).result(timeout=45))
        else:
            swapped = bool(asyncio.run(_do_swap()))
        return target_name if swapped else None
    except Exception:
        return None


def rectify_safe_studio_stall(browser: str, *, should_stop=None, driver=None) -> dict:
    """Auto-rectify safe machine Studio stalls while preserving 012 drafts fail-closed."""
    if browser not in ("chrome", "edge"):
        return {"rectified": False, "reason": "invalid_browser"}
    if callable(should_stop) and should_stop():
        return {"rectified": False, "reason": "deferred"}
    try:
        from .operator_command_queue import OperatorCommandQueue
        if OperatorCommandQueue(None).studio_handoff(browser) is not None:
            return {"rectified": False, "reason": "operator_handoff_active"}
    except Exception:
        pass

    owns_driver = False
    closed_aux_count = 0
    spawned_zero_page = False
    if driver is None:
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
            CHROME_DEBUG_PORT,
            EDGE_DEBUG_PORT,
            connect_chrome_with_retry,
            connect_edge_with_retry,
            open_devtools_page,
        )
        from modules.infrastructure.foundups_selenium.src.youtube_verification import (
            VerificationGate, _auth_page, _page_targets,
        )
        from .ooda_activity_signal import (
            close_passive_auxiliary_tabs,
            deduplicate_passive_studio_tabs,
            is_passive_auxiliary_tab_url,
        )
        port, connect_fn = {
            "chrome": (CHROME_DEBUG_PORT, connect_chrome_with_retry),
            "edge": (EDGE_DEBUG_PORT, connect_edge_with_retry),
        }[browser]
        try:
            if VerificationGate(port)._path().exists():
                return {"rectified": False, "reason": "verification_gate_active"}
            pages = [p for p in _page_targets(port) if p.get("type") == "page"]
        except Exception:
            auto_relaunch = os.getenv("YT_AUTO_RELAUNCH_STALLED_BROWSER", "true").strip().lower() in {
                "1", "true", "yes", "on"
            }
            if not auto_relaunch or (callable(should_stop) and should_stop()):
                return {"rectified": False, "reason": "cdp_targets_unavailable"}
            try:
                from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
                    launch_chrome,
                    launch_edge,
                )
                ready, detail = (
                    launch_edge() if browser == "edge" else launch_chrome(blank_window=True)
                )
                if not ready:
                    return {"rectified": False, "reason": f"cdp_relaunch_failed:{detail}"}
                time.sleep(2.0)
                if VerificationGate(port)._path().exists():
                    return {"rectified": False, "reason": "verification_gate_active"}
                pages = [p for p in _page_targets(port) if p.get("type") == "page"]
            except Exception:
                return {"rectified": False, "reason": "cdp_targets_unavailable"}
        if any(_auth_page(str(p.get("url") or "")) for p in pages):
            return {"rectified": False, "reason": "auth_page_open"}
        non_glic_pages = [
            p for p in pages
            if not any(m in str(p.get("url") or "").lower() for m in ("chrome://glic", "chrome-untrusted://glic", "gemini.google.com/glic", "/glic"))
        ]
        # Zero-page CDP recovery (e.g. Chrome :9222 running with only background glic target after window close)
        if len(non_glic_pages) == 0:
            if open_devtools_page(port, url="https://studio.youtube.com/"):
                spawned_zero_page = True
                time.sleep(1.2)
                try:
                    pages = [p for p in _page_targets(port) if p.get("type") == "page"]
                except Exception:
                    return {"rectified": False, "reason": "cdp_targets_unavailable"}
                if any(_auth_page(str(p.get("url") or "")) for p in pages):
                    return {"rectified": False, "reason": "auth_page_open"}
                non_glic_pages = [
                    p for p in pages
                    if not any(m in str(p.get("url") or "").lower() for m in ("chrome://glic", "chrome-untrusted://glic", "gemini.google.com/glic", "/glic"))
                ]

        studio_pages = [p for p in non_glic_pages if str(p.get("url") or "").startswith("https://studio.youtube.com/")]
        other_pages = [p for p in non_glic_pages if not str(p.get("url") or "").startswith("https://studio.youtube.com/")]
        if other_pages and not all(is_passive_auxiliary_tab_url(p.get("url")) for p in other_pages):
            return {"rectified": False, "reason": "studio_tab_ambiguous"}

        cold_newtab_recover = multi_studio_dedup = False
        if len(studio_pages) == 1:
            target_handle = studio_pages[0].get("id")
        elif len(studio_pages) > 1:
            target_handle, multi_studio_dedup = None, True
        elif len(studio_pages) == 0 and len(other_pages) >= 1 and all(
            is_passive_auxiliary_tab_url(p.get("url")) for p in other_pages
        ):
            target_handle, cold_newtab_recover = other_pages[0].get("id"), True
            other_pages = other_pages[1:]
        else:
            return {"rectified": False, "reason": "studio_tab_ambiguous"}
        driver = connect_fn(max_retries=1, relaunch_on_fail=False)
        if driver is None:
            return {"rectified": False, "reason": "driver_connect_failed"}
        owns_driver = True
        if multi_studio_dedup:
            dedup = deduplicate_passive_studio_tabs(driver, studio_pages)
            if not dedup.get("ok"):
                try:
                    driver.service.stop()
                except Exception:
                    pass
                return {"rectified": False, "reason": str(dedup.get("reason") or "studio_tab_ambiguous")}
            target_handle = dedup.get("handle")
        if other_pages and target_handle:
            aux_res = close_passive_auxiliary_tabs(driver, other_pages, keep_handle=str(target_handle))
            if not aux_res.get("ok"):
                try:
                    driver.service.stop()
                except Exception:
                    pass
                return {"rectified": False, "reason": str(aux_res.get("reason") or "studio_tab_ambiguous")}
            closed_aux_count = int(aux_res.get("closed") or 0)
        try:
            if target_handle and driver.current_window_handle != target_handle and target_handle in driver.window_handles:
                driver.switch_to.window(target_handle)
        except Exception:
            pass
        if cold_newtab_recover:
            try:
                driver.get("https://studio.youtube.com/")
                time.sleep(2.0)
            except Exception:
                pass

    try:
        if callable(should_stop) and should_stop():
            return {"rectified": False, "reason": "deferred"}
        url = str(getattr(driver, "current_url", "") or "")
        title = str(getattr(driver, "title", "") or "").strip()
        if not url.startswith("https://studio.youtube.com/"):
            return {"rectified": False, "reason": "non_studio_url", "url": url}

        # Case A: Video Details editor (/video/<11-char>/edit) -> strict fail-closed on drafts
        edit_match = re.match(r"^https://studio\.youtube\.com/video/([\w-]{11})/edit", url)
        if edit_match:
            from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import DETAIL_SNAPSHOT_SCRIPT
            from .ooda_activity_signal import (
                dismiss_passive_studio_promo_dialogs,
                try_discard_own_save_pending_draft,
            )

            dismissed_promos = dismiss_passive_studio_promo_dialogs(driver)
            snap = driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
            has_draft = driver.execute_script(
                """
                const panel = document.querySelector('#PAcreator_chat_streaming');
                if (panel && panel.querySelector('[aria-busy="true"]')) return true;
                const boxes = panel ? [...panel.querySelectorAll('textarea,[contenteditable="true"]')] : [];
                return boxes.some(b => b.getClientRects?.().length && ((b.value || b.textContent || '').trim() !== ''));
                """
            )
            discarded_own = False
            if (
                isinstance(snap, dict)
                and snap.get("save_disabled") is False
                and snap.get("prompt_open") is False
                and not bool(has_draft)
            ):
                discarded_own = try_discard_own_save_pending_draft(driver, snap, edit_match.group(1))
            if (
                not isinstance(snap, dict)
                or (snap.get("save_disabled") is not True and not discarded_own)
                or snap.get("prompt_open") is not False
                or bool(has_draft)
            ):
                return {"rectified": False, "reason": "unsaved_editor_draft_or_dialog", "url": url}

            cid = snap.get("channel_id") if isinstance(snap.get("channel_id"), str) else ""
            target_url = (
                f"https://studio.youtube.com/channel/{cid}/videos/short"
                if re.fullmatch(r"UC[\w-]{22}", cid)
                else "https://studio.youtube.com/"
            )
            driver.get(target_url)
            time.sleep(1.5)
            out = {
                "rectified": True,
                "action": "discarded_own_save_pending_draft" if discarded_own else "returned_from_clean_editor",
                "url": str(getattr(driver, "current_url", target_url) or target_url),
            }
            if dismissed_promos:
                out["dismissed_promo_dialogs"] = dismissed_promos
            return out

        # Case B: Studio 'Oops' Brand-Account URL/cookie mismatch page (zero user draft)
        from .ooda_activity_signal import is_studio_permission_oops_page

        is_oops = title.casefold() == "oops" or is_studio_permission_oops_page(driver)
        if is_oops:
            driver.get("https://studio.youtube.com/")
            for _ in range(12):
                time.sleep(0.35)
                cur_title = str(getattr(driver, "title", "") or "").strip().casefold()
                cur_url = str(getattr(driver, "current_url", "") or "")
                if cur_title != "oops" and re.match(r"^https://studio\.youtube\.com/channel/UC[\w-]{22}", cur_url):
                    return {"rectified": True, "action": "healed_oops_brand_mismatch", "url": cur_url}
            cur_title = str(getattr(driver, "title", "") or "").strip().casefold()
            cur_url = str(getattr(driver, "current_url", "") or "")
            if cur_title != "oops" and cur_url.startswith("https://studio.youtube.com/"):
                return {"rectified": True, "action": "healed_oops_brand_mismatch", "url": cur_url}
            return {"rectified": False, "reason": "oops_redirect_unresolved", "url": cur_url}

        # Case C: Clean Studio channel catalog / dashboard / inbox (e.g. left on /videos/upload)
        chan_match = re.match(r"^https://studio\.youtube\.com/channel/(UC[\w-]{22})", url)
        if chan_match:
            from .ooda_activity_signal import dismiss_passive_studio_promo_dialogs

            dismissed_promos = dismiss_passive_studio_promo_dialogs(driver)
            busy_or_draft = False
            try:
                busy_or_draft = bool(
                    driver.execute_script(
                        """
                        const modal = [...document.querySelectorAll('tp-yt-paper-dialog#dialog, dialog[open], [aria-modal="true"]')]
                            .some(el => el.getClientRects?.().length && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden' && ((el.innerText || '').trim() !== ''));
                        const activeInput = document.activeElement?.matches?.('input,textarea,[contenteditable="true"]')
                            && ((document.activeElement.value || document.activeElement.textContent || '').trim() !== '');
                        return Boolean(modal || activeInput);
                        """
                    )
                )
            except Exception:
                busy_or_draft = False
            if busy_or_draft:
                return {"rectified": False, "reason": "catalog_dialog_or_input_active", "url": url}

            extra_meta = {}
            if dismissed_promos:
                extra_meta["dismissed_promo_dialogs"] = dismissed_promos
            if closed_aux_count:
                extra_meta["closed_auxiliary_tabs"] = closed_aux_count
            if spawned_zero_page:
                extra_meta["spawned_zero_page"] = True
            active_cid = chan_match.group(1)
            pivoted_to = _pivot_off_non_comment_channel_if_needed(driver, browser, active_cid)
            if pivoted_to:
                cur_url = str(getattr(driver, "current_url", url) or url)
                return {
                    "rectified": True,
                    "action": "switched_off_non_comment_channel",
                    "from_channel_id": active_cid,
                    "to_channel": pivoted_to,
                    "url": cur_url,
                    **extra_meta,
                }
            action_name = "spawned_studio_tab_from_zero_page" if spawned_zero_page else "verified_clean_studio_surface"
            return {"rectified": True, "action": action_name, "url": url, **extra_meta}

        # Case D: Idle non-channel Studio subpage (e.g. /post/<id>/comments/inbox or Studio root) with zero active draft/dialog
        from .ooda_activity_signal import dismiss_passive_studio_promo_dialogs

        dismissed_sub_promos = dismiss_passive_studio_promo_dialogs(driver)
        sub_busy = False
        try:
            sub_busy = bool(
                driver.execute_script(
                    """
                    const shown = el => el.getClientRects?.().length && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden';
                    const modal = [...document.querySelectorAll('tp-yt-paper-dialog#dialog, dialog[open], [aria-modal="true"]')]
                        .some(el => shown(el) && ((el.innerText || '').trim() !== ''));
                    const draft = [...document.querySelectorAll('ytcp-comment-creator textarea, ytcp-comment-creator [contenteditable="true"], textarea, [contenteditable="true"]')]
                        .some(el => shown(el) && ((el.value || el.textContent || '').trim() !== ''));
                    return Boolean(modal || draft);
                    """
                )
            )
        except Exception:
            sub_busy = True
        if sub_busy:
            return {"rectified": False, "reason": "studio_subpage_dialog_or_draft_active", "url": url}

        driver.get("https://studio.youtube.com/")
        time.sleep(1.5)
        cur_url = str(getattr(driver, "current_url", "https://studio.youtube.com/") or "https://studio.youtube.com/")
        out_d = {"rectified": True, "action": "returned_from_idle_studio_subpage", "url": cur_url}
        if dismissed_sub_promos:
            out_d["dismissed_promo_dialogs"] = dismissed_sub_promos
        return out_d
    except Exception as exc:
        return {"rectified": False, "reason": f"rectify_error:{type(exc).__name__}"}
    finally:
        if owns_driver and driver is not None:
            try:
                driver.service.stop()
            except Exception:
                pass


async def supervise_studio(dae):
    """Remain independent of the telemetry writer and never claim a second browser."""
    import asyncio
    from .ooda_activity_signal import should_live_chat_defer_studio

    service = dae.heartbeat_service
    started = time.monotonic()
    while True:
        await asyncio.sleep(service.heartbeat_interval)
        for activity in tuple(getattr(dae, "_studio_activity", {}).values()):
            live_cid = dae._get_confirmed_live_channel() if hasattr(dae, "_get_confirmed_live_channel") else None
            if should_live_chat_defer_studio(
                activity.browser,
                live_stream_pending=bool(getattr(dae, "_live_stream_pending", False)),
                live_chat_active=bool(getattr(dae, "_live_chat_active", False)),
                confirmed_live_channel_id=live_cid,
            ):
                continue
            await activity.check({}, lambda: getattr(service, "last_pulse_at", started), service.heartbeat_interval)
