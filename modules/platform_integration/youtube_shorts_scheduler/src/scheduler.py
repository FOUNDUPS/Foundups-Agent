"""
YouTube Shorts Scheduler - Main Orchestrator

WSP 80 DAE pattern for automated Shorts scheduling.
Connects to Chrome (9222) or Edge (9223) debug sessions.
"""

import asyncio
import copy
import logging
import threading
import time
from contextlib import contextmanager
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from urllib.parse import urlsplit

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.common.exceptions import WebDriverException, TimeoutException

from .channel_config import get_channel_config, CHANNELS
from .dom_automation import YouTubeStudioDOM
from .schedule_tracker import ScheduleTracker
from .peak_window import get_peak_slots_et
from .schedule_dba import record_schedule_outcome
from .index_weave import (
    load_index_json,
    save_index_json,
    update_index_after_schedule,
    build_index_metadata_context,
)
from .content_generator import (
    generate_clickbait_title,
    get_standard_description,
    generate_description_with_context,
)
from modules.infrastructure.foundups_selenium.src.youtube_verification import VerificationHandoff

# Content-channel mismatch gate (WSP 97 truth signaling)
try:
    from modules.platform_integration.youtube_shorts_scheduler.skillz.gemma_content_type_classifier.executor import classify_content
    CLASSIFIER_AVAILABLE = True
except ImportError:
    CLASSIFIER_AVAILABLE = False
    classify_content = None

logger = logging.getLogger(__name__)
_ACTIVE_SCHEDULE_CHANNELS = set()
_ACTIVE_SCHEDULE_GUARD = threading.Lock()


@contextmanager
def scheduling_channel_lock(channel_id, content_type: str = "short"):
    """One native-channel owner across CLI, browser threads and storage roots."""
    from .schedule_tracker import channel_calendar_lock
    lock_id = channel_id if content_type == "short" else f"{channel_id}:{content_type}"
    with _ACTIVE_SCHEDULE_GUARD:
        if lock_id in _ACTIVE_SCHEDULE_CHANNELS:
            raise TimeoutError('scheduling_channel_busy')
        _ACTIVE_SCHEDULE_CHANNELS.add(lock_id)
    try:
        with channel_calendar_lock(channel_id, content_type):
            yield
    finally:
        with _ACTIVE_SCHEDULE_GUARD:
            _ACTIVE_SCHEDULE_CHANNELS.discard(lock_id)
SELECTED_BATCH_MAX_PAGES = 100


class YouTubeShortsScheduler:
    """
    Main orchestrator for YouTube Shorts scheduling automation.

    Supports:
    - Move2Japan (Chrome 9222)
    - UnDaoDu (Chrome 9222)
    - FoundUps (Edge 9223)
    - antifaFM (Edge 9223)

    Usage:
        scheduler = YouTubeShortsScheduler("move2japan")
        await scheduler.run_scheduling_cycle(max_videos=10)
    """

    def __init__(
        self,
        channel_key: str,
        storage_dir: Optional[Path] = None,
        dry_run: bool = False,
        *,
        content_type: str = "short",
    ):
        """
        Initialize scheduler for a channel.

        Args:
            channel_key: registered Shorts/Videos channel key
            storage_dir: Optional custom storage directory
            dry_run: If True, don't actually make changes
            content_type: "short" or "upload"
        """
        if content_type not in {"short", "upload"}:
            raise ValueError(f"Unsupported content_type: {content_type}")
        self.content_type = content_type
        self.channel_key = channel_key.lower()
        self.config = get_channel_config(self.channel_key)

        if not self.config:
            raise ValueError(f"Unknown channel: {channel_key}")

        self.channel_id = self.config["id"]
        self.channel_name = self.config["name"]
        self.chrome_port = self.config["chrome_port"]
        # Canonical US-Eastern peak slots (morning/lunch/evening), env-configurable
        # via SHORTS_PEAK_SLOTS_ET. Defined ONCE in peak_window; these are ET and
        # get converted to the channel's Studio-account tz at allocation time.
        self.time_slots = get_peak_slots_et(self.channel_id)
        # Channel Studio-account timezone (registry field). Used to convert the
        # ET peak slot to the local wall-clock the bare-time typer must enter.
        self.channel_tz = self.config.get("timezone")
        self.max_per_day = self.config["max_per_day"]
        self.dry_run = dry_run

        # Initialize tracker (content_type-scoped persistence)
        if content_type == "short":
            self.tracker = ScheduleTracker(self.channel_id, storage_dir, persist=not dry_run)
        else:
            self.tracker = ScheduleTracker(
                self.channel_id, storage_dir, persist=not dry_run, content_type=content_type
            )

        # Driver and DOM (initialized on connect)
        self.driver = None
        self.dom = None

        logger.info(f"[SCHEDULER] Initialized for {self.channel_name} (port {self.chrome_port})")

    # =========================================
    # OBSERVE-MODE acoustic music/talk label (SHORTS_MUSIC_LABEL_OBSERVE_PHASE1)
    # =========================================
    def _observe_audio_label_log(self, video_id: Optional[str]) -> None:
        """READ-ONLY: log the acoustic audio_label if PHASE 2 indexing wrote one.

        PHASE 2 indexing (flag YT_AUDIO_LABEL_OBSERVE) may store an acoustic
        audio_label as a SIBLING of content_category in the index artifact. This
        helper reads that artifact read-only and, if a label is present, emits a
        [MUSIC-OBSERVE] log so 012 can observe acoustic-vs-LLM agreement.

        OBSERVE CONTRACT: this method ALWAYS returns None and NEVER raises. It has
        no return value the scheduling loop can branch on, so it is structurally
        incapable of changing any scheduling decision. It only emits a log line.
        """
        if not video_id:
            return None
        try:
            observe_idx = load_index_json(channel_key=self.channel_key, video_id=video_id)
            if isinstance(observe_idx, dict):
                meta = observe_idx.get("metadata") or {}
                label = meta.get("audio_label")
                if label:
                    logger.info(
                        "[MUSIC-OBSERVE] %s audio_label=%s content_category=%s",
                        video_id,
                        label,
                        meta.get("content_category"),
                    )
        except Exception as exc:
            logger.debug(f"[SCHEDULER] [MUSIC-OBSERVE] read skipped (continuing): {exc}")
        return None

    # =========================================
    # BROWSER CONNECTION
    # =========================================

    def connect_browser(self) -> bool:
        """
        Connect to existing Chrome/Edge debug session.

        HARDENED (2026-02-22): Uses retry helpers with DevTools verification.

        Returns:
            True if connected successfully
        """
        try:
            from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
                connect_chrome_with_retry,
                connect_edge_with_retry,
            )

            if self.chrome_port == 9223:
                # Edge browser for FoundUps
                logger.info("[SCHEDULER] Connecting to Edge with retry...")
                self.driver = connect_edge_with_retry(max_retries=3, retry_delay=2.0)
                if self.driver is None:
                    logger.error("[SCHEDULER] Edge connection failed after retries")
                    return False
                logger.info(f"[SCHEDULER] Connected to Edge on port {self.chrome_port} (with retry)")
            else:
                # Chrome browser for Move2Japan/UnDaoDu
                logger.info("[SCHEDULER] Connecting to Chrome with retry...")
                self.driver = connect_chrome_with_retry(max_retries=3, retry_delay=2.0)
                if self.driver is None:
                    logger.error("[SCHEDULER] Chrome connection failed after retries")
                    return False
                logger.info(f"[SCHEDULER] Connected to Chrome on port {self.chrome_port} (with retry)")

            # Initialize DOM automation layer
            self.dom = YouTubeStudioDOM(self.driver, capture_diagnostics=not self.dry_run)
            return True

        except WebDriverException as e:
            logger.error(f"[SCHEDULER] Failed to connect: {e}")
            return False

    def disconnect(self):
        """Disconnect from browser (doesn't close it)."""
        if self.driver:
            try:
                # Don't quit - just disconnect
                self.driver = None
                self.dom = None
                logger.info("[SCHEDULER] Disconnected from browser")
            except Exception as e:
                logger.warning(f"[SCHEDULER] Disconnect error: {e}")

    def close(self):
        """
        Close browser and release for rotation.

        Unlike disconnect(), this actually quits the browser session
        so it can be reused by other DAEs (browser rotation).
        """
        if self.driver:
            try:
                # Actually quit the browser to release it
                self.driver.quit()
                logger.info("[SCHEDULER] Browser closed and released for rotation")
            except Exception as e:
                logger.warning(f"[SCHEDULER] Close error (browser may already be closed): {e}")
            finally:
                self.driver = None
                self.dom = None
        else:
            logger.debug("[SCHEDULER] No browser to close")

    def reconnect_browser(self, max_retries: int = 3) -> bool:
        """
        Reconnect to browser with retry logic.

        Used when WebDriver connection becomes stale or crashes.

        Args:
            max_retries: Maximum reconnection attempts

        Returns:
            True if reconnected successfully
        """
        import time

        for attempt in range(max_retries):
            logger.info(f"[SCHEDULER] Reconnection attempt {attempt + 1}/{max_retries}")

            # Clean up existing connection
            self.disconnect()
            time.sleep(1)  # Brief pause before reconnect

            # Try to connect
            if self.connect_browser():
                # Verify connection is healthy
                if self.dom and self.dom.check_driver_health(thorough=True):
                    logger.info("[SCHEDULER] Reconnection successful")
                    return True
                else:
                    logger.warning("[SCHEDULER] Reconnected but health check failed")

            time.sleep(2 * (attempt + 1))  # Exponential backoff

        logger.error(f"[SCHEDULER] Failed to reconnect after {max_retries} attempts")
        return False

    def ensure_healthy_connection(self) -> bool:
        """
        Ensure WebDriver connection is healthy, reconnect if needed.

        Returns:
            True if connection is healthy (or reconnected successfully)
        """
        if getattr(self, 'request_driver', None) is not None:
            self._guard_stream_request()
            return bool(self.dom and self.driver is self.request_driver
                        and self.dom.driver is self.request_driver
                        and self.dom.check_driver_health(thorough=True))
        if not self.driver or not self.dom:
            logger.warning("[SCHEDULER] No driver/DOM - attempting reconnect")
            return self.reconnect_browser()

        # Check health
        if not self.dom.check_driver_health(thorough=True):
            logger.warning("[SCHEDULER] Driver unhealthy - attempting reconnect")
            return self.reconnect_browser()

        return True

    def _guard_stream_request(self, session=None):
        """Revalidate frozen scope, cancellation and driver without reconnecting."""
        from .video_policy import PreSaveAuditBlocked
        stop = getattr(self, 'stop_event', None)
        if stop is not None and stop.is_set():
            raise PreSaveAuditBlocked('stream_schedule_stopped')
        request = getattr(self, 'stream_schedule_request', None)
        if request is None:
            return
        from modules.communication.livechat.src.automation_gates import _env_truthy, stop_active
        if (not _env_truthy('YT_SHORTS_SCHEDULING_ENABLED', 'true')
                or not _env_truthy('YT_AUTOMATION_ENABLED', 'true') or stop_active('scheduling')):
            raise PreSaveAuditBlocked('stream_schedule_gate_closed')
        if (request.get('channel_id') != self.channel_id
                or not isinstance(request.get('expires_at_unix'), (int, float))
                or time.time() >= request['expires_at_unix']
                or not isinstance(request.get('stream_title'), str)
                or not request['stream_title']
                or getattr(self, 'request_driver', None) is not self.driver
                or not self.dom or self.dom.driver is not self.driver):
            raise PreSaveAuditBlocked('stream_schedule_scope_expired_or_changed')
        allowed_ids = request.get('video_ids', [])
        if request.get('first_test_only') is True:
            allowed_ids = allowed_ids[:1]
            if session is not None and session.allow_metadata is not False:
                raise PreSaveAuditBlocked('stream_first_test_requires_metadata_preservation')
        if session is not None and (session.channel_id != self.channel_id
                or session.original.get('title') != request['stream_title']
                or session.video_id == request.get('parent_video_id')
                or session.video_id not in allowed_ids):
            raise PreSaveAuditBlocked('stream_schedule_child_changed')

    # =========================================
    # SCHEDULING WORKFLOW
    # =========================================

    def _navigate_stream_unlisted(self):
        """Use the existing filtered URL on the frozen request's browser only."""
        self._guard_stream_request()
        try:
            self.dom.navigate_to_shorts(self.channel_id, visibility='UNLISTED')
        except VerificationHandoff:
            raise
        except TimeoutException:
            # The existing helper waits for a row. A truly empty list has none;
            # let the strict inventory reader evaluate its explicit empty state.
            logger.info('[SCHEDULER] Row wait elapsed; inventory still requires qualified readback')
        self._guard_stream_request()

    def discover_stream_title_batch(self, title):
        """Read all exact-title Unlisted Shorts; caller owns browser/stream binding."""
        from .schedule_inventory import collect_unlisted_title_inventory
        self._navigate_stream_unlisted()
        return collect_unlisted_title_inventory(self.dom, self.channel_id, title)

    async def run_scheduling_cycle(
        self, max_videos: int = 0, update_metadata: bool = True,
        video_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Schedule a batch, or preview it without retaining simulated reservations."""
        if type(max_videos) is not int or max_videos < 0:
            raise ValueError('max_videos must be a nonnegative integer')
        original_tracker = self.tracker
        if not self.dry_run:
            ct = getattr(self, "content_type", "short")
            with scheduling_channel_lock(self.channel_id, ct):
                from .schedule_tracker import TRACKER_DIR
                if not self.tracker.persist or self.tracker.storage_dir.resolve() != TRACKER_DIR.resolve():
                    raise ValueError('live_calendar_requires_canonical_persistence')
                self._guard_stream_request()
                self.tracker.calendar_ready = False
                try:
                    self.tracker._load()
                    routine = video_ids is None and getattr(self, "stream_schedule_request", None) is None
                    if not (routine and self._resume_routine_calendar()) and not await self._sync_scheduled_videos():
                        return {'channel_id': self.channel_id, 'status': 'blocked',
                                'reason': 'calendar_inventory_or_legacy_claim_unresolved',
                                'hold_reason': getattr(self, '_calendar_hold_reason', None) or 'calendar_inventory_unverified',
                                'total_scheduled': 0, 'scheduled': [], 'submitted_ids': [],
                                'batch_complete': False, 'errors': [{'error': 'calendar_not_qualified'}]}
                    self.dom.begin_policy_cycle()
                    result = await self._run_scheduling_cycle(max_videos, update_metadata, video_ids)
                    attempted = set(result.get("reserved_ids", ())) | set(result.get("submitted_ids", ()))
                    verified = {row["video_id"] for row in result.get("scheduled", ())
                                if row.get("independent") is True and row.get("channel_id") == self.channel_id}
                    result["saved_state_verified"] = bool(verified) and attempted == verified
                    if result["saved_state_verified"]:
                        result["status"] = "verified"
                    elif not attempted and result.get("total_errors") == 0 and result.get("unlisted_inventory", {}).get("complete"):
                        result["status"] = "no_eligible_candidates"
                    else:
                        result["status"] = "unknown" if attempted else "blocked"
                    return result
                finally:
                    self.tracker.calendar_ready = False
                    if self.dom:
                        self.dom._policy_confirm_schedule = False
                        self.dom._policy_before_schedule_submit = None
                        self.dom._policy_on_schedule_submitting = None
        if self.dry_run:
            self.tracker = copy.deepcopy(original_tracker)
            self.tracker.persist = False
        try:
            return await self._run_scheduling_cycle(max_videos, update_metadata, video_ids)
        finally:
            self.tracker = original_tracker

    async def _run_scheduling_cycle(
        self,
        max_videos: int = 0,
        update_metadata: bool = True,
        video_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Run a full scheduling cycle.

        1. Navigate to unlisted Shorts
        2. For each video:
           a. Update title/description if needed
           b. Schedule to next available slot
        3. Track all scheduled videos

        Args:
            max_videos: Maximum videos to process (0 = unlimited, process all)
            update_metadata: Whether to update titles/descriptions
            video_ids: Exact recording batch in publishing order; None processes the pending queue.

        Returns:
            Summary dict with scheduled_count, errors, etc.
        """
        if video_ids is not None:
            video_ids = list(dict.fromkeys(video_ids))
            if not video_ids:
                raise ValueError("An explicit recording batch must contain video IDs")
        if not self.driver:
            raise RuntimeError("Not connected to browser. Call connect_browser() first.")

        # Ensure healthy connection before starting (reconnect if stale)
        if not self.ensure_healthy_connection():
            raise RuntimeError("WebDriver connection is unhealthy and reconnection failed")

        import time as _time
        cycle_start = _time.time()

        results = {
            "channel": self.channel_name,
            "channel_id": self.channel_id,
            "started_at": datetime.now().isoformat(),
            "scheduled": [],
            "errors": [],
            "skipped": [],
            "attempted_video_ids": [],
            "submitted_ids": [],
            "reserved_ids": [],
        }

        # Pre-cycle schedule report
        self.tracker.log_schedule_report()

        # SHORTS_SCHEDULE_INCLUDE_PRIVATE_PHASE1: resolve the visibility targets.
        # Default is UNLISTED-only. When YT_SCHEDULE_INCLUDE_PRIVATE=1 the cycle
        # ALSO makes a PRIVATE pass. Scheduling a PRIVATE video uses the
        # PUBLISH_FROM_PRIVATE schedule radio -> the video PUBLISHES PUBLIC at its
        # slot. This is an OUTWARD-FACING action, so it is DEFAULT-OFF and 012 must
        # opt in deliberately (each private schedule is logged with a
        # [PRIVATE->PUBLIC] breadcrumb below).
        visibility_targets = self._resolve_visibility_targets()
        results["visibility_targets"] = visibility_targets

        try:
            # Run the existing navigate + batch loop ONCE PER TARGET. The single
            # self.tracker is shared across passes, so the per-day cap (3), the
            # peak window/tz, and the rotation budget are shared: UNLISTED fills
            # the available slots first, then PRIVATE continues into whatever
            # remains (no per-channel budget doubling).
            for target in visibility_targets:
                remaining = max_videos - len(results["attempted_video_ids"]) if max_videos else 0
                if max_videos and remaining <= 0:
                    break
                selection = {}
                if video_ids is not None:
                    pending = [v for v in video_ids if v not in results['attempted_video_ids']]
                    if not pending:
                        break
                    selection['video_ids'] = pending
                aborted = await self._run_visibility_pass(
                    target=target,
                    max_videos=remaining,
                    update_metadata=update_metadata,
                    results=results,
                    **selection,
                )
                if aborted:
                    # Navigation/filter failure for this target — stop the cycle.
                    break

        except VerificationHandoff:
            raise
        except Exception as e:
            logger.error(f"[SCHEDULER] Cycle error: {e}")
            results["errors"].append({"error": str(e)})

        cycle_elapsed = _time.time() - cycle_start
        results["finished_at"] = datetime.now().isoformat()
        results["total_scheduled"] = len(results["scheduled"])
        results["total_errors"] = len(results["errors"])
        results["total_skipped"] = len(results["skipped"])
        results["cycle_seconds"] = round(cycle_elapsed, 1)
        if video_ids is not None:
            completed = {row['video_id'] for row in results['scheduled']}
            results['requested_video_ids'] = video_ids
            results['unresolved_video_ids'] = [vid for vid in video_ids if vid not in completed]
            results['batch_complete'] = not results['unresolved_video_ids']
            results['preview_scope'] = 'selected_batch' if self.dry_run else None

        # End-of-cycle report
        n_ok = results["total_scheduled"]
        n_err = results["total_errors"]
        n_skip = results["total_skipped"]
        logger.info(f"[SCHEDULER] ╔══ CYCLE COMPLETE: {self.channel_name} ══╗")
        logger.info(f"[SCHEDULER] ║ Scheduled: {n_ok:>4} videos")
        logger.info(f"[SCHEDULER] ║ Errors:    {n_err:>4}")
        logger.info(f"[SCHEDULER] ║ Skipped:   {n_skip:>4}")
        logger.info(f"[SCHEDULER] ║ Duration:  {cycle_elapsed:>7.1f}s")
        if n_ok > 0:
            avg = cycle_elapsed / n_ok
            logger.info(f"[SCHEDULER] ║ Avg/video: {avg:>7.1f}s")
            # Date spread
            dates_used = set(v["date"] for v in results["scheduled"])
            logger.info(f"[SCHEDULER] ║ Dates:     {len(dates_used):>4} unique days")
            for d in sorted(dates_used):
                vids_on_day = [v for v in results["scheduled"] if v["date"] == d]
                times = ", ".join(v["time"] for v in vids_on_day)
                logger.info(f"[SCHEDULER] ║   {d}: {times}")
        logger.info(f"[SCHEDULER] ╚{'═' * 42}╝")

        # Post-cycle schedule report (updated totals)
        self.tracker.log_schedule_report()

        # Post-cycle audit: verify scheduled state matches YouTube reality
        # Enable with YT_SCHEDULER_POST_AUDIT=true (default: false — opt-in)
        if (not self.dry_run and not getattr(self, 'stream_schedule_request', None)
                and not results['submitted_ids']
                and os.getenv("YT_SCHEDULER_POST_AUDIT", "false").lower() in ("1", "true", "yes")):
            try:
                from .schedule_auditor import ScheduleAuditor
                auditor = ScheduleAuditor(self.channel_key, self.driver)
                auto_heal = os.getenv("YT_SCHEDULER_AUDIT_AUTO_HEAL", "true").lower() in ("1", "true", "yes")
                # A bounded clip request cannot authorize channel-wide repairs.
                if video_ids is not None:
                    auto_heal = False
                audit_report = auditor.run_audit(auto_heal=auto_heal)
                results["audit"] = {
                    "status": audit_report.get("status", "failed"),
                    "healthy": audit_report.get("healthy"),
                    "total_scheduled": audit_report.get("total_scheduled"),
                    "observed_scheduled_count": audit_report.get("observed_scheduled_count", 0),
                    "false_positives": len(audit_report.get("false_positives", [])),
                    "time_collisions": len(audit_report.get("time_collisions", [])),
                    "healed": len(audit_report.get("healed", [])),
                }
                if audit_report.get("status") != "complete":
                    logger.warning("[SCHEDULER] Post-cycle audit incomplete; total and calendar health unknown")
                elif audit_report.get("healthy") is False:
                    logger.warning(
                        f"[SCHEDULER] Post-cycle audit found issues: "
                        f"{len(audit_report.get('false_positives', []))} false positives, "
                        f"{len(audit_report.get('time_collisions', []))} time collisions"
                    )
                    # G4: Emit breadcrumb for AI Overseer sentinel detection (Phase 3)
                    try:
                        from modules.communication.livechat.src.breadcrumb_telemetry import get_breadcrumb_telemetry
                        telemetry = get_breadcrumb_telemetry()
                        telemetry.store_breadcrumb(
                            source_dae="youtube_shorts_scheduler",
                            event_type="schedule_audit_unhealthy",
                            message=f"Schedule audit failed for {self.channel_key}",
                            phase="POST_AUDIT",
                            metadata={
                                "channel_key": self.channel_key,
                                "channel_id": self.channel_id,
                                "false_positives": len(audit_report.get("false_positives", [])),
                                "time_collisions": len(audit_report.get("time_collisions", [])),
                                "missing_from_tracker": len(audit_report.get("missing_from_tracker", [])),
                                "auto_heal": auto_heal,
                                "healed": len(audit_report.get("healed", [])),
                            },
                        )
                    except Exception as bc_err:
                        logger.debug(f"[SCHEDULER] Breadcrumb emission failed: {bc_err}")
            except Exception as e:
                logger.debug(f"[SCHEDULER] Post-cycle audit skipped: {e}")

        return results

    def _resolve_visibility_targets(self) -> List[str]:
        """Resolve which list-visibility filters the cycle should process.

        SHORTS_SCHEDULE_INCLUDE_PRIVATE_PHASE1.

        Default: ["UNLISTED"] (unchanged behaviour). When the OUTWARD-FACING flag
        YT_SCHEDULE_INCLUDE_PRIVATE is enabled (=="1"), a PRIVATE pass is appended:
        ["UNLISTED", "PRIVATE"]. UNLISTED is always processed first so it consumes
        the rotation budget before any private->public publishing occurs.

        Scheduling a PRIVATE video uses the PUBLISH_FROM_PRIVATE radio, which
        PUBLISHES it PUBLIC at the slot — hence default-OFF and deliberate opt-in.
        """
        if getattr(self, 'stream_schedule_request', None) is not None:
            return ['UNLISTED']
        if os.getenv("YT_SCHEDULE_INCLUDE_PRIVATE", "0") == "1":
            logger.warning(
                "[SCHEDULER] YT_SCHEDULE_INCLUDE_PRIVATE=1 — PRIVATE pass ENABLED. "
                "Scheduling a PRIVATE Short PUBLISHES it PUBLIC at its slot "
                "(PUBLISH_FROM_PRIVATE). Each one is logged [PRIVATE->PUBLIC]."
            )
            return ["UNLISTED", "PRIVATE"]
        return ["UNLISTED"]

    def _scrape_videos_for_visibility(self, target: str) -> List[Dict[str, str]]:
        """Scrape the Shorts row list under the ACTIVE visibility filter.

        SHORTS_SCHEDULE_INCLUDE_PRIVATE_PHASE1.

        UNLISTED delegates to the unchanged DOM helper
        ``self.dom.get_unlisted_videos()`` (which enforces the UNLISTED filter and
        rejects Scheduled rows). The DOM layer has no PRIVATE row-scraper (it is
        UNLISTED-hardcoded by design), so for the PRIVATE pass the scheduler scrapes
        the rows itself via the driver — mirroring the strict row scan but keyed on
        ``private`` — WITHOUT modifying the DOM/URL layer. The PRIVATE filter is
        navigated + enforced by the existing generic
        ``navigate_to_shorts_with_fallback(..., "PRIVATE")`` before this is called.
        """
        target = (target or "UNLISTED").upper()
        if target == "UNLISTED":
            return self.dom.get_unlisted_videos()

        # PRIVATE pass: scheduler-side scrape under the already-applied PRIVATE
        # filter. Pattern mirrors dom_automation.get_unlisted_videos but keyed on
        # 'private' and excludes any row that already shows a schedule.
        try:
            scraped = self.driver.execute_script(
                """
                const rows = document.querySelectorAll('ytcp-video-row');
                const out = [];
                for (const row of rows) {
                    const text = (row.textContent || '').toLowerCase();
                    const hasPrivate = /\\bprivate\\b/.test(text);
                    const hasScheduled = /\\bscheduled\\b/.test(text) || text.includes('has schedule');
                    if (!hasPrivate) continue;
                    if (hasScheduled) continue;
                    const link = row.querySelector("a[href*='/video/']");
                    if (!link) continue;
                    const href = link.getAttribute('href') || '';
                    const m = href.match(/\\/video\\/([^/?]+)/);
                    if (!m) continue;
                    out.push({
                        video_id: m[1],
                        title: (link.textContent || '').trim(),
                        href: href,
                    });
                }
                return out;
                """
            ) or []
        except Exception as exc:
            logger.error(f"[SCHEDULER] Private row scrape failed: {exc}")
            return []

        videos = [
            {
                "video_id": item.get("video_id"),
                "title": item.get("title", ""),
                "href": item.get("href", ""),
            }
            for item in scraped
            if item.get("video_id")
        ]
        logger.info(f"[SCHEDULER] Private scrape: {len(videos)} videos under PRIVATE filter")
        return videos

    async def _collect_selected_rows(self, target, video_ids, results):
        """Reuse Studio pagination to bind an exact batch before any edits."""
        wanted = set(video_ids)
        found = {}
        seen_pages = set()
        for _ in range(SELECTED_BATCH_MAX_PAGES):
            rows = self._scrape_videos_for_visibility(target)
            signature = tuple(sorted(row.get('video_id', '') for row in rows))
            if signature in seen_pages:
                results['errors'].append({'error': 'Selected batch pagination stalled', 'visibility': target})
                return None
            seen_pages.add(signature)
            for row in rows:
                if row.get('video_id') in wanted:
                    found[row['video_id']] = row
            if wanted.issubset(found) or not self.dom.has_next_page():
                return [found[vid] for vid in video_ids if vid in found]
            self.dom.click_next_page()
            await asyncio.sleep(1)
        results['errors'].append({'error': 'Selected batch pagination limit reached', 'visibility': target})
        return None

    def _skip_studio_notice(self, video_id, results):
        from .video_policy import scheduling_notice
        from modules.ai_intelligence.video_indexer.skillz.transcript_ask.executor import assess_editor
        from modules.ai_intelligence.video_indexer.src.copy_review import review_enabled
        def remember(title, body, notice):
            reason = assess_editor(self.channel_id, video_id, title, body, notice=notice)
            if reason:
                results.setdefault("metadata_review", {})[video_id] = reason
                logger.info("[SCHEDULER] Studio review queued reason=%s", reason,
                            extra={"youtube_channel": self.channel_id})
        reason, visual = scheduling_notice(self.driver, self.channel_id, video_id,
                                           on_observation=remember if review_enabled() else None)
        from modules.communication.livechat.src.studio_stall import studio_step
        from .video_policy import observe_stalled_editor
        handle = self.driver.current_window_handle
        studio_step(self.channel_id, video_id, "notice_held" if reason else "editor_checked",
                    lambda: observe_stalled_editor(self.driver, self.channel_id, video_id, handle))
        if not reason:
            return False
        results["skipped"].append({"video_id": video_id, "reason": reason, "visual": visual})
        if not self.dry_run:
            try:
                from .dae_vitals import record_archived_census_disposition
                record_archived_census_disposition(
                    self.channel_key,
                    self.channel_id,
                    video_id,
                    "quarantined",
                    reason=str(reason),
                    content_type=getattr(self, "content_type", "short"),
                    scheduler_mem_dir=getattr(self.tracker, "storage_dir", None),
                )
            except Exception:
                pass
        logger.info("[SCHEDULER] Unlisted candidate skipped before edits reason=%s observation=%s",
                    reason, visual, extra={"youtube_channel": self.channel_id})
        return True

    async def _check_or_reframe_studio_notice(self, video_id, results) -> bool:
        """When 'No ad earnings' is detected and explicitly opted in (non-COPPA), reframe via Ask Studio + hashtags + click Appeal."""
        from modules.ai_intelligence.video_indexer.src.copy_review import no_ad_appeal_enabled
        if self.dry_run or not no_ad_appeal_enabled(channel_id=self.channel_id, channel_key=self.channel_key):
            return self._skip_studio_notice(video_id, results)

        from .video_policy import observe_stalled_editor, scheduling_notice
        from modules.ai_intelligence.video_indexer.skillz.transcript_ask.executor import assess_editor
        from modules.ai_intelligence.video_indexer.src.copy_review import review_enabled
        from modules.communication.livechat.src.studio_stall import studio_step

        def remember(title, body, notice):
            obs_reason = assess_editor(self.channel_id, video_id, title, body, notice=notice)
            if obs_reason:
                results.setdefault("metadata_review", {})[video_id] = obs_reason
                logger.info("[SCHEDULER] Studio review queued reason=%s", obs_reason,
                            extra={"youtube_channel": self.channel_id})

        reason, visual = scheduling_notice(
            self.driver,
            self.channel_id,
            video_id,
            on_observation=remember if review_enabled() else None,
        )
        handle = self.driver.current_window_handle
        if not reason:
            studio_step(
                self.channel_id,
                video_id,
                "editor_checked",
                lambda: observe_stalled_editor(self.driver, self.channel_id, video_id, handle),
            )
            return False

        if reason == "no_ad_earnings":
            from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import (
                execute_no_ad_reframe_and_appeal,
            )
            appeal_res = await execute_no_ad_reframe_and_appeal(
                self.driver,
                channel_id=self.channel_id,
                channel_key=self.channel_key,
                video_id=video_id,
                content_type=getattr(self, "content_type", "short"),
            )
            results.setdefault("no_ad_appeals", {})[video_id] = appeal_res
            logger.info(
                "[SCHEDULER][NO-AD] %s Ask Studio reframe + Appeal outcome=%s",
                video_id,
                appeal_res.get("status"),
                extra={"youtube_channel": self.channel_id},
            )
            reason, visual = scheduling_notice(self.driver, self.channel_id, video_id)
            if not reason:
                studio_step(
                    self.channel_id,
                    video_id,
                    "editor_checked",
                    lambda: observe_stalled_editor(self.driver, self.channel_id, video_id, handle),
                )
                return False
            if appeal_res.get("ok"):
                skip_reason = "no_ad_earnings_appeal_pending"
                try:
                    recheck_sec = max(300.0, float(os.getenv("YT_NO_AD_APPEAL_RECHECK_SEC", "14400")))
                except ValueError:
                    recheck_sec = 14400.0
            else:
                skip_reason = str(reason)
                recheck_sec = 3600.0
        else:
            skip_reason = str(reason)
            recheck_sec = None

        studio_step(
            self.channel_id,
            video_id,
            "notice_held",
            lambda: observe_stalled_editor(self.driver, self.channel_id, video_id, handle),
        )
        results["skipped"].append({"video_id": video_id, "reason": skip_reason, "visual": visual})
        try:
            from .dae_vitals import record_archived_census_disposition
            record_archived_census_disposition(
                self.channel_key,
                self.channel_id,
                video_id,
                "quarantined",
                reason=skip_reason,
                content_type=getattr(self, "content_type", "short"),
                scheduler_mem_dir=getattr(self.tracker, "storage_dir", None),
                recheck_after_seconds=recheck_sec,
            )
        except Exception:
            pass
        logger.info(
            "[SCHEDULER] Unlisted candidate deferred reason=%s observation=%s",
            skip_reason,
            visual,
            extra={"youtube_channel": self.channel_id},
        )
        return True

    async def _run_visibility_pass(
        self,
        target: str,
        max_videos: int,
        update_metadata: bool,
        results: Dict[str, Any],
        video_ids: Optional[List[str]] = None,
    ) -> bool:
        """Run the navigate + continuous batch loop for ONE visibility target.

        SHORTS_SCHEDULE_INCLUDE_PRIVATE_PHASE1: extracted verbatim from the
        original UNLISTED-only cycle body, with the hard-coded "UNLISTED" literal
        replaced by ``target`` and the row scrape delegated to
        ``_scrape_videos_for_visibility(target)``. The per-day cap, peak window/tz,
        and rotation budget come from the shared ``self.tracker`` and are therefore
        shared across targets.

        Returns:
            True if the pass aborted on a navigation/filter failure (caller should
            stop the cycle), False otherwise.
        """
        is_private = (target or "").upper() == "PRIVATE"

        # Step 1: Navigate to the target-visibility Shorts (with fallback).
        logger.info(f"[SCHEDULER] Navigating to {target} Shorts for {self.channel_name}")
        self._guard_stream_request()
        selected_rows = None
        request = getattr(self, 'stream_schedule_request', None)
        if request is not None:
            if target != 'UNLISTED':
                from .video_policy import PreSaveAuditBlocked
                raise PreSaveAuditBlocked('stream_schedule_visibility_changed')
            fresh = self.discover_stream_title_batch(request['stream_title'])
            if (fresh.get('complete') is not True or not video_ids
                    or not set(video_ids) <= set(fresh['video_ids'])
                    or not set(video_ids) <= set(request['video_ids'])):
                results['errors'].append({'error': 'Frozen selection not completely observed'})
                return True
            # Fresh discovery may include newer matching clips. Only the frozen
            # selected IDs enter this pass; exact detail identity is checked later.
            selected_rows = [{'video_id': vid, 'title': request['stream_title']} for vid in video_ids]
        else:
            ct = getattr(self, "content_type", "short")
            nav_kw = {"content_type": ct} if ct != "short" else {}
            if not self.dom.navigate_to_shorts_with_fallback(self.channel_id, target, **nav_kw):
                logger.error(f"[SCHEDULER] Failed to navigate to {target} {ct}")
                results["errors"].append({"error": f"Navigation to {target} Shorts failed"})
                return True
            filter_state = self.dom.read_visibility_filter_state()
            logger.info(
                f"[SCHEDULER] List filter state: detected={filter_state.get('detected')} "
                f"chips={filter_state.get('chip_texts')}"
            )
            if filter_state.get("detected") == "SCHEDULED":
                logger.error(f"[SCHEDULER] Aborting {target} pass — list is Scheduled")
                results["errors"].append({"error": "Wrong visibility filter: SCHEDULED"})
                return True
            await asyncio.sleep(2)
            self.dom.set_page_size(50)
            await asyncio.sleep(1)

            if (not self.dry_run and target == "UNLISTED" and video_ids is None
                    and os.getenv("YT_RECONCILE_ELAPSED_SHORTS") == "1"
                    and getattr(self, "_scheduled_inventory", None) and getattr(self, "_scheduled_handle", None)):
                from .schedule_inventory import collect_unlisted_inventory
                from modules.communication.livechat.src.operator_command_queue import (
                    OperatorCommandQueue, get_unresolved_scheduling_claims,
                )
                from modules.communication.livechat.src.operator_video_policy_owner import archive_elapsed_schedule
                stop = getattr(self, "stop_event", None)
                receipt = collect_unlisted_inventory(self.dom, self.channel_id, should_stop=stop.is_set if stop else None)
                if not receipt["complete"] or self.driver.current_window_handle != self._scheduled_handle:
                    results["errors"].append({"error": "calendar_reconciliation_unverified"})
                    return True
                selected_rows = receipt["videos"]
                queue = OperatorCommandQueue(None)
                for claim in get_unresolved_scheduling_claims(self.channel_id):
                    self._guard_stream_request()
                    if self.driver.current_window_handle != self._scheduled_handle:
                        results["errors"].append({"error": "calendar_owner_changed"})
                        return True
                    if claim["video_id"] in receipt["video_ids"] and archive_elapsed_schedule(
                            queue, self.channel_id, claim, unlisted=receipt, scheduled=self._scheduled_inventory):
                        self._unresolved_schedule_ids.discard(claim["video_id"])
                        results.setdefault("elapsed_unlisted", []).append(claim["video_id"])
            if video_ids is not None:
                selected_rows = await self._collect_selected_rows(target, video_ids, results)
                if selected_rows is None:
                    return True

        # Step 2-4: CONTINUOUS PROCESSING LOOP (2026-01-28: Added for true "until complete")
        # Process batches of videos until none remain under this filter.
        batch_num = 0
        total_processed = 0
        ct_for_memex = getattr(self, "content_type", "short")
        memex_dir = getattr(self.tracker, "storage_dir", None)
        archived_census = None
        from .dae_vitals import runtime_feature_default
        trust_memex_census = runtime_feature_default("YT_TRUST_MEMEX_UNLISTED_CENSUS", True)
        if (
            trust_memex_census
            and not self.dry_run
            and target == "UNLISTED"
            and video_ids is None
            and getattr(self, "stream_schedule_request", None) is None
        ):
            try:
                from .dae_vitals import load_archived_unlisted_census
                archived_census = load_archived_unlisted_census(
                    self.channel_key,
                    self.channel_id,
                    content_type=ct_for_memex,
                    scheduler_mem_dir=memex_dir,
                )
                if archived_census and archived_census.get("eligible_videos"):
                    logger.info(
                        "[SCHEDULER][MEMEX] Loaded archived Unlisted census for %s (%d eligible, %d quarantined, age=%.0fs)",
                        self.channel_key,
                        len(archived_census["eligible_videos"]),
                        len(archived_census.get("quarantined") or {}),
                        archived_census.get("archive_age_seconds", 0.0),
                    )
            except Exception:
                archived_census = None

        while True:
                batch_num += 1
                logger.info(f"[SCHEDULER] === BATCH {batch_num} ===")

                # Step 2: Get videos for this batch under the active filter.
                if selected_rows is not None:
                    unlisted = list(selected_rows)
                elif (
                    batch_num == 1
                    and archived_census is not None
                    and archived_census.get("eligible_videos")
                    and trust_memex_census
                ):
                    unlisted = list(archived_census["eligible_videos"])
                    logger.info(
                        f"[SCHEDULER][MEMEX] Trusting archived Unlisted pool ({len(unlisted)} eligible candidates)"
                    )
                else:
                    unlisted = self._scrape_videos_for_visibility(target)
                    if (
                        not self.dry_run
                        and target == "UNLISTED"
                        and video_ids is None
                        and getattr(self, "stream_schedule_request", None) is None
                        and unlisted
                    ):
                        # Sample up to YT_RANDOM_EXTRA_PAGES additional pages when page 1 is dominated by one source stream
                        try:
                            from .dae_vitals import candidate_topic_cluster_key, save_archived_unlisted_census
                            extra_pages = max(0, min(3, int(os.getenv("YT_RANDOM_EXTRA_PAGES", "2"))))
                            clusters_p1 = {
                                candidate_topic_cluster_key(v, self.channel_key, fallback_idx=idx)
                                for idx, v in enumerate(unlisted)
                            }
                            if extra_pages > 0 and len(clusters_p1) <= 2 and hasattr(self.dom, "has_next_page") and self.dom.has_next_page():
                                pages_walked = 0
                                seen_vids = {v.get("video_id") for v in unlisted if v.get("video_id")}
                                while pages_walked < extra_pages and self.dom.has_next_page():
                                    self.dom.click_next_page()
                                    await asyncio.sleep(1.0)
                                    pages_walked += 1
                                    more = self._scrape_videos_for_visibility(target)
                                    for row in (more or ()):
                                        rvid = row.get("video_id")
                                        if rvid and rvid not in seen_vids:
                                            seen_vids.add(rvid)
                                            unlisted.append(row)
                                logger.info(
                                    "[SCHEDULER][DIVERSIFY] Sampled %d extra page(s) -> pool expanded to %d Unlisted candidates",
                                    pages_walked,
                                    len(unlisted),
                                )
                            save_archived_unlisted_census(
                                self.channel_key,
                                self.channel_id,
                                unlisted,
                                content_type=ct_for_memex,
                                complete=not bool(hasattr(self.dom, "has_next_page") and self.dom.has_next_page()),
                                scheduler_mem_dir=memex_dir,
                            )
                        except Exception as census_exc:
                            logger.debug(f"[SCHEDULER][MEMEX] Census save/expand skipped: {census_exc}")
                logger.info(f"[SCHEDULER] Found {len(unlisted)} {target} videos in batch {batch_num}")

                if not unlisted:
                    if batch_num == 1:
                        results["message"] = f"No {target} videos found"
                        if (not self.dry_run and target == "UNLISTED" and video_ids is None
                                and results.get("visibility_targets") == ["UNLISTED"]):
                            from .schedule_inventory import verified_empty_unlisted
                            ct = getattr(self, "content_type", "short")
                            empty_kw = {"content_type": ct} if ct != "short" else {}
                            if verified_empty_unlisted(self.dom, self.channel_id, **empty_kw):
                                results["unlisted_inventory"] = {"complete": True, "remaining": 0}
                                try:
                                    from .dae_vitals import save_archived_unlisted_census
                                    save_archived_unlisted_census(
                                        self.channel_key,
                                        self.channel_id,
                                        [],
                                        content_type=ct_for_memex,
                                        complete=True,
                                        scheduler_mem_dir=memex_dir,
                                    )
                                except Exception:
                                    pass
                    else:
                        results["message"] = f"All {target} videos processed after {batch_num - 1} batches"
                    logger.info(f"[SCHEDULER] No more {target} videos - continuous processing complete")
                    break

                # Anti-clustering & candidate randomization (YT-DAE-S13d):
                # Never schedule 10 clips of the same livestream/topic sequentially.
                quarantined_map = (archived_census or {}).get("quarantined") if isinstance(archived_census, dict) else {}
                allow_randomize_candidates = (
                    (video_ids is None or getattr(self, "_randomize_candidates", False))
                    and getattr(self, "stream_schedule_request", None) is None
                    and runtime_feature_default("YT_SCHEDULE_RANDOMIZE_CANDIDATES", True)
                )
                if allow_randomize_candidates and len(unlisted) > 1:
                    try:
                        from .dae_vitals import diversify_unlisted_candidates
                        unlisted = diversify_unlisted_candidates(
                            unlisted,
                            channel_key=self.channel_key,
                            tracker=self.tracker,
                            quarantined=quarantined_map,
                        )
                        logger.info(
                            "[SCHEDULER][DIVERSIFY] Interleaved %d candidates across topic/source clusters",
                            len(unlisted),
                        )
                    except Exception as div_exc:
                        logger.debug(f"[SCHEDULER][DIVERSIFY] Candidate diversification skipped: {div_exc}")

                # Step 4: Process each video in this batch
                processed = 0
                slots_exhausted = False  # 2026-01-29: Track if slots ran out (fixes infinite loop bug)
                # max_videos=0 means unlimited (process all)
                videos_to_process = unlisted if (max_videos == 0 or not self.dry_run) else unlisted[:max_videos - total_processed]
                total_to_process = len(videos_to_process)
                logger.info(f"[SCHEDULER] Processing {total_to_process} videos (max_videos={max_videos}, batch={batch_num})")

                for video in videos_to_process:
                    self._guard_stream_request()
                    if max_videos > 0 and total_processed >= max_videos:
                        break

                    video_id = video.get("video_id")
                    original_title = video.get("title", "")
                    if not self.dry_run:
                        from .video_policy import scheduling_policy, VideoPolicyBlocked
                        try:
                            scheduling_policy(self.channel_id, video_id,
                                              getattr(self.dom, "_policy_cycle_attempts", 0))
                        except VideoPolicyBlocked:
                            results["skipped"].append({"video_id": video_id, "reason": "operator_policy_blocked"})
                            return True

                    # MEMEX QUARANTINE FAST-SKIP: Do not re-open /video/<id>/edit for quarantined IDs
                    if not self.dry_run and video_ids is None and isinstance(quarantined_map, dict) and video_id in quarantined_map:
                        q_reason = (quarantined_map.get(video_id) or {}).get("reason") or "quarantined"
                        logger.info(f"[SCHEDULER][MEMEX] Fast-skipping quarantined candidate {video_id} ({q_reason})")
                        results["skipped"].append({"video_id": video_id, "reason": f"memex_quarantined:{q_reason}"})
                        continue

                    # RESUME CAPABILITY: Skip already-scheduled videos
                    if (video_id in self.tracker.reservations
                            or video_id in getattr(self, '_unresolved_schedule_ids', set())):
                        results['skipped'].append({'video_id': video_id, 'reason': 'schedule_outcome_unknown'})
                        continue
                    if video_id and self.tracker.is_video_scheduled(video_id):
                        logger.info(f"[SCHEDULER] Skipping (already scheduled): {video_id}")
                        results["skipped"].append({
                            "video_id": video_id,
                            "reason": "Already scheduled",
                        })
                        continue

                    # CONTENT-CHANNEL GATE: detect FFCPLN content on non-FFCPLN channels (WSP 97).
                    # PHASE 1 DECOUPLING: this gate is now READ-ONLY. It reads an EXISTING
                    # index artifact (produced outside the scheduler, #819) to refine the
                    # classification with transcript context. It no longer deletes the
                    # artifact or re-indexes via Gemini (no scheduler-owned indexing, no
                    # GeminiVideoAnalyzer coupling). If the artifact is absent, the gate
                    # falls back to the title-only classification result.
                    if CLASSIFIER_AVAILABLE and self.channel_key in ["undaodu", "foundups"]:
                        try:
                            classification = classify_content(title=original_title, channel=self.channel_key)
                            content_type = classification.get("content_type", "")
                            if content_type in ["ffcpln_music", "ffcpln_news"]:
                                # Title suggests FFCPLN - refine using the existing artifact (read-only).
                                logger.warning(
                                    f"[SCHEDULER] [GATE] FFCPLN classification on {self.channel_key} - checking index (read-only)"
                                )
                                existing_idx = load_index_json(channel_key=self.channel_key, video_id=video_id)
                                if isinstance(existing_idx, dict):
                                    audio = existing_idx.get("audio") or {}
                                    transcript = audio.get("transcript_summary", "")
                                    reclassification = classify_content(
                                        title=original_title,
                                        channel=self.channel_key,
                                        transcript=transcript,
                                    )
                                    new_content_type = reclassification.get("content_type", "")
                                    logger.info(f"[SCHEDULER] [GATE] Refined classification: {new_content_type}")
                                    if new_content_type in ["ffcpln_music", "ffcpln_news"]:
                                        # Still FFCPLN after reading the artifact - actually wrong channel.
                                        logger.warning(f"[SCHEDULER] [GATE] Still FFCPLN after artifact read - SKIPPING")
                                        results["skipped"].append({
                                            "video_id": video_id,
                                            "reason": f"Content mismatch confirmed: {new_content_type} on {self.channel_key}",
                                            "classification": reclassification,
                                        })
                                        if not self.dry_run:
                                            try:
                                                from .dae_vitals import record_archived_census_disposition
                                                record_archived_census_disposition(
                                                    self.channel_key,
                                                    self.channel_id,
                                                    video_id,
                                                    "quarantined",
                                                    reason=f"content_mismatch:{new_content_type}",
                                                    content_type=ct_for_memex,
                                                    scheduler_mem_dir=memex_dir,
                                                )
                                            except Exception:
                                                pass
                                        continue
                                    # Reclassification passed - proceed with scheduling.
                                    logger.info(f"[SCHEDULER] [GATE] Reclassified as {new_content_type} - proceeding")
                                else:
                                    logger.debug(
                                        f"[SCHEDULER] [GATE] No index artifact for {video_id} - using title-only classification"
                                    )
                        except Exception as e:
                            logger.debug(f"[SCHEDULER] Classification gate error (continuing): {e}")

                    # OBSERVE-MODE acoustic music/talk label (SHORTS_MUSIC_LABEL_OBSERVE_PHASE1).
                    # READ-ONLY observation: emits a [MUSIC-OBSERVE] log iff PHASE 2 indexing
                    # wrote an acoustic audio_label sibling into the artifact metadata. The
                    # helper returns None ALWAYS -- it carries NO value the loop can branch on,
                    # so it is structurally incapable of changing any scheduling decision.
                    self._observe_audio_label_log(video_id)

                    import time as time_module
                    video_start = time_module.time()
                    logger.info(
                        f"[SCHEDULER] ▶ Video [{processed+1}/{total_to_process}] "
                        f"batch={batch_num} | {video_id} | {original_title[:50]}"
                    )

                    results['attempted_video_ids'].append(video_id)
                    try:
                        # Get next available slot (randomized across multi-day window in routine live scheduling)
                        use_random_slot = (
                            not self.dry_run
                            and (video_ids is None or getattr(self, "_randomize_slots", False))
                            and getattr(self, "stream_schedule_request", None) is None
                            and hasattr(self.tracker, "allocate_randomized_slot")
                            and getattr(self.tracker, "calendar_ready", False) is True
                            and runtime_feature_default("YT_SCHEDULE_RANDOMIZE_SLOTS", True)
                        )
                        if use_random_slot:
                            slot = self.tracker.allocate_randomized_slot(
                                self.time_slots,
                                self.max_per_day,
                                channel_tz=self.channel_tz,
                            )
                        else:
                            slot = self.tracker.get_next_available_slot(
                                self.time_slots,
                                self.max_per_day,
                                channel_tz=self.channel_tz,
                            )

                        if not slot:
                            logger.warning("[SCHEDULER] No available slots in date range - slots exhausted")
                            results["skipped"].append({
                                "video_id": video_id,
                                "reason": "No available slots",
                            })
                            slots_exhausted = True  # 2026-01-29: Signal outer loop to exit
                            break

                        date_str, time_str = slot

                        if self.dry_run:
                            logger.info(f"[DRY RUN] Would schedule {video_id} for {date_str} at {time_str}")
                            # SHORTS_SCHEDULE_INCLUDE_PRIVATE_PHASE1: surface the
                            # outward private->public action in dry-run too.
                            if is_private:
                                logger.warning(
                                    f"[PRIVATE->PUBLIC] {video_id} scheduled to publish "
                                    f"{date_str} {time_str} (dry_run)"
                                )
                            results["scheduled"].append({
                                "video_id": video_id,
                                "date": date_str,
                                "time": time_str,
                                "dry_run": True,
                            })
                            self.tracker.increment(date_str, video_id)
                            processed += 1
                            total_processed += 1
                            continue

                        # Navigate to video edit page
                        self._guard_stream_request()
                        self.dom.navigate_to_video(video_id)
                        await asyncio.sleep(1.5)

                        if video_ids is not None:
                            page = urlsplit(self.driver.current_url)
                            if (page.scheme != 'https' or page.netloc != 'studio.youtube.com'
                                    or page.path != f'/video/{video_id}/edit'):
                                raise ValueError('Selected clip edit page identity mismatch')

                        edit_vis = self.dom.read_edit_page_visibility()
                        if video_ids is not None and edit_vis != target.lower():
                            raise ValueError('Selected clip visibility changed or is unverified')
                        if edit_vis == "scheduled":
                            logger.warning(
                                f"[SCHEDULER] SKIP {video_id}: edit page visibility is Scheduled "
                                f"(wrong Shorts filter or already published to schedule)"
                            )
                            results["skipped"].append({
                                "video_id": video_id,
                                "reason": "Already Scheduled on YouTube (not Unlisted)",
                            })
                            continue
                        # SHORTS_SCHEDULE_INCLUDE_PRIVATE_PHASE1: accept 'private' on
                        # the edit page when this is the PRIVATE pass, so a private
                        # video isn't rejected as "wrong visibility". Otherwise the
                        # guard is unchanged (unlisted/unknown only).
                        allowed_vis = ("unlisted", "unknown")
                        if is_private:
                            allowed_vis = ("unlisted", "unknown", "private")
                        if edit_vis not in allowed_vis:
                            expected = "Private" if is_private else "Unlisted"
                            logger.warning(
                                f"[SCHEDULER] SKIP {video_id}: visibility={edit_vis} (expected {expected})"
                            )
                            results["skipped"].append({
                                "video_id": video_id,
                                "reason": f"Wrong visibility on edit page: {edit_vis}",
                            })
                            continue

                        if (not is_private and request is None and await self._check_or_reframe_studio_notice(video_id, results)):
                            continue

                        # Update metadata if requested
                        self.dom.begin_policy_edit(self.channel_id, video_id, allow_metadata=update_metadata)
                        self._guard_stream_request(self.dom._policy_edit())
                        self.dom._policy_timezone = self.channel_tz
                        self.dom._policy_calendar_required = True
                        self.dom._policy_confirm_schedule = request is None and not is_private
                        def reserve_before_submit(session):
                            self._guard_stream_request(session)
                            self.tracker.reserve_slot(session.video_id, date_str, time_str, self.channel_tz)
                            # Reservation precedes the existing durable Save claim/effect.
                            # Any failure from here remains uncertain, never retryable.
                            results['reserved_ids'].append(session.video_id)
                        self.dom._policy_before_schedule_submit = reserve_before_submit
                        self.dom._policy_on_schedule_submitting = lambda session: results['submitted_ids'].append(session.video_id)
                        if update_metadata:
                            metadata_updated = await self._update_video_metadata(
                                video_id=video_id,
                                original_title=original_title,
                                date_str=date_str,
                                time_str=time_str,
                            )
                            if video_ids is not None and metadata_updated is not True:
                                raise ValueError('Selected clip metadata update failed')

                        # Schedule the video
                        self._guard_stream_request(self.dom._policy_edit())
                        from modules.communication.livechat.src.studio_stall import studio_step
                        from .video_policy import observe_stalled_editor
                        tab = self.driver.current_window_handle
                        studio_step(self.channel_id, video_id, "schedule_requested",
                                    lambda vid=video_id, h=tab: observe_stalled_editor(self.driver, self.channel_id, vid, h))
                        success = self.dom.schedule_video(date_str, time_str)

                        if video_id in results['submitted_ids']:
                            receipt = getattr(self.dom._policy_edit(), 'verified_schedule', None)
                            if isinstance(receipt, dict) and receipt.get('video_id') == video_id:
                                self.tracker.record_verified_schedule(receipt)
                                try:
                                    from .dae_vitals import record_archived_census_disposition
                                    record_archived_census_disposition(
                                        self.channel_key,
                                        self.channel_id,
                                        video_id,
                                        "scheduled",
                                        reason="verified_schedule",
                                        content_type=ct_for_memex,
                                        scheduler_mem_dir=memex_dir,
                                    )
                                except Exception:
                                    pass
                                studio_step(self.channel_id, video_id, "schedule_verified")
                                if not any(row['video_id'] == video_id for row in results['scheduled']):
                                    results['scheduled'].append(receipt)
                                logger.info('[SCHEDULER] Confirmed saved slot for %s at %s Eastern',
                                            video_id, receipt['schedule_et'], extra={"youtube_channel": self.channel_id})
                            results.setdefault('submission_attempts', []).append({
                                'video_id': video_id, 'date': date_str, 'time': time_str,
                                'outcome': 'verified' if any(r['video_id'] == video_id for r in results['scheduled'])
                                           else 'unknown', 'workflow_returned': bool(success),
                            })
                            if not self.dom.schedule_editor_clean_after_submit():
                                results['editor_hold'] = True
                                results['hold_reason'] = (getattr(self.dom, '_schedule_readback_hold', None)
                                                          or 'submission_readback_pending')
                                return True
                        else:
                            results['errors'].append({'video_id': video_id,
                                                      'error': 'schedule_not_submitted'})
                            return True

                        processed += 1
                        total_processed += 1

                        # Human-like delay between videos
                        await asyncio.sleep(self.dom.human_delay(3.0, 1.0))

                    except VerificationHandoff:
                        raise
                    except Exception as e:
                        logger.error(f"[SCHEDULER] Error processing {video_id}: {e}")
                        results["errors"].append({
                            "video_id": video_id,
                            "error": str(e),
                        })
                        if not self.dry_run:
                            # Preserve this editor/draft and all unknown claims.
                            return True

                # End of batch - navigate back to unlisted list for next batch (2026-01-28)
                logger.info(f"[SCHEDULER] Batch {batch_num} complete: {processed} videos processed")

                # An explicit recording batch is a fixed snapshot, not an open
                # queue. Never pull in unrelated uploads or retry partial writes.
                if selected_rows is not None:
                    break

                # 2026-01-31: Detect stale-unlisted videos (tracker says scheduled, YouTube says unlisted).
                # If ALL videos in a batch were skipped as "already scheduled" but YouTube still
                # shows them as unlisted, the prior scheduling action failed silently.
                # FIX: Purge false-positive IDs from tracker so the NEXT batch retries them.
                # Safety: only do this ONCE per cycle to prevent infinite purge-retry loops.
                batch_all_skipped = (processed == 0 and total_to_process > 0)
                if batch_all_skipped:
                    stale_ids = [
                        v.get("video_id") for v in videos_to_process
                        if v.get("video_id") and self.tracker.is_video_scheduled(v["video_id"])
                    ]
                    if stale_ids and not getattr(self, '_stale_purged', False):
                        logger.warning(
                            f"[SCHEDULER] All {total_to_process} videos in batch {batch_num} "
                            f"were already in tracker but STILL unlisted on YouTube — "
                            f"prior scheduling failed. Purging {len(stale_ids)} false positives "
                            f"from tracker: {stale_ids}"
                        )
                        # Purge each stale ID from the tracker so next iteration retries them
                        for stale_id in stale_ids:
                            self.tracker.remove_video(stale_id)
                        # Remove skipped entries for these IDs so they're re-processed
                        results["skipped"] = [
                            s for s in results["skipped"]
                            if s.get("video_id") not in stale_ids
                        ]
                        self._stale_purged = True  # One purge per cycle — prevent infinite loop
                        # DON'T break — let the loop retry these videos in the next batch
                        logger.info("[SCHEDULER] Tracker purged — retrying stale videos in next batch...")
                        # Navigate back so next iteration re-fetches
                    elif stale_ids and getattr(self, '_stale_purged', False):
                        # Already purged once this cycle, still stuck — break to avoid infinite loop
                        logger.error(
                            f"[SCHEDULER] Stale videos STILL failing after purge+retry: {stale_ids}. "
                            f"Breaking to prevent infinite loop."
                        )
                        results["message"] = (
                            f"Stopped: {len(stale_ids)} videos failed scheduling twice — "
                            f"possible DOM/YouTube issue"
                        )
                        break
                    else:
                        # All skipped but none are in tracker (shouldn't happen) — break safely
                        logger.warning(
                            f"[SCHEDULER] Batch {batch_num}: 0 processed, {total_to_process} videos, "
                            f"no stale IDs found — breaking"
                        )
                        break

                # 2026-01-29: Exit outer loop if slots exhausted (fixes infinite loop bug)
                if slots_exhausted:
                    results["message"] = f"All scheduling slots filled after {batch_num} batches ({total_processed} videos scheduled)"
                    logger.info(f"[SCHEDULER] Slots exhausted - stopping continuous processing")
                    break

                # If max_videos limit reached, stop
                if max_videos > 0 and total_processed >= max_videos:
                    logger.info(f"[SCHEDULER] Reached max_videos limit ({max_videos}), stopping")
                    break

                # Preview leaves rows unchanged. Re-reading them would mistake
                # simulated reservations for stale tracker entries and retry.
                if self.dry_run:
                    results["preview_scope"] = "first_visible_batch_per_visibility"
                    break

                # Navigate back to the target-visibility Shorts/Videos list for next batch
                ct = getattr(self, "content_type", "short")
                nav_kw = {"content_type": ct} if ct != "short" else {}
                logger.info(f"[SCHEDULER] Navigating back to {target} {ct} for next batch...")
                if not self.dom.navigate_to_shorts_with_fallback(self.channel_id, target, **nav_kw):
                    logger.warning("[SCHEDULER] Could not navigate back, attempting back button...")
                    self.dom.click_back_to_shorts_list()
                await asyncio.sleep(2)
                # Loop continues to get next batch

        # Pass completed normally (not aborted).
        return False

    def _resume_routine_calendar(self):
        """Use the saved tracker for ordinary runs, as before stream-selected batches."""
        if os.getenv("YT_SCHEDULER_DO_SYNC", "false").lower() in ("1", "true", "yes"):
            return False
        from modules.communication.livechat.src.operator_command_queue import get_unresolved_scheduling_claims
        pending = {row["video_id"] for row in get_unresolved_scheduling_claims(self.channel_id)}
        if not pending.issubset(self.tracker.reservations):
            return False
        if self.tracker.resume_calendar(self.channel_tz) is not True:
            return False
        self._unresolved_schedule_ids = pending
        self._calendar_hold_reason = self._scheduled_inventory = None
        logger.info("[SCHEDULER] Resuming routine scheduling from the saved channel tracker")
        return True

    async def _sync_scheduled_videos(self):
        """Read Studio for selected batches, explicit sync or incomplete local history."""
        self._calendar_hold_reason = None
        self._unresolved_schedule_ids = set()
        try:
            from .content_page_scheduler import ContentPageScheduler
            from .schedule_inventory import qualified_inventory
            from modules.communication.livechat.src.operator_command_queue import get_unresolved_scheduling_claims

            ct = getattr(self, "content_type", "short")
            nav_kw = {"content_type": ct} if ct != "short" else {}
            if ContentPageScheduler(self.driver, self.dom).navigate_to_scheduled(self.channel_key, **nav_kw) is not True:
                return False
            inventory = self.dom.read_scheduled_inventory(self.channel_id, **nav_kw)
            if not qualified_inventory(inventory, self.channel_id):
                logger.warning("[SCHEDULER] Scheduled inventory incomplete; tracker sync refused")
                return False
            covered = {v['video_id'] for v in inventory['videos']} | set(self.tracker.reservations)
            from .schedule_dba import elapsed_schedule_claims
            claims = get_unresolved_scheduling_claims(self.channel_id)
            self._unresolved_schedule_ids = {c['video_id'] for c in claims}
            missing = [c for c in claims if c['video_id'] not in covered]
            elapsed = elapsed_schedule_claims(self.channel_id, missing)
            if any(c['video_id'] not in elapsed for c in missing) and ct != 'short':
                sibling_cps = ContentPageScheduler(self.driver, self.dom)
                if sibling_cps.navigate_to_scheduled(self.channel_key) is True:
                    sibling_inv = self.dom.read_scheduled_inventory(self.channel_id)
                    if qualified_inventory(sibling_inv, self.channel_id):
                        covered |= {v['video_id'] for v in sibling_inv['videos']}
                        missing = [c for c in claims if c['video_id'] not in covered]
                        elapsed = elapsed_schedule_claims(self.channel_id, missing)
                if sibling_cps.navigate_to_scheduled(self.channel_key, **nav_kw) is not True:
                    return False
            if elapsed:
                logger.info('[SCHEDULER] %d past requests isolated from future allocation. '
                            'Their video claims remain unresolved.', len(elapsed))
            if any(c['video_id'] not in elapsed for c in missing):
                self._calendar_hold_reason = 'legacy_unknown_schedule_slot'
                logger.warning('[SCHEDULER] Legacy unknown schedule has no recoverable occupied slot')
                return False
            if not self.tracker.sync_from_youtube(inventory['videos'], inventory=inventory):
                return False
            self.tracker.bind_calendar_timezone(self.channel_tz)
            self._scheduled_inventory = inventory
            self._scheduled_handle = (self.driver.current_window_handle if elapsed
                                      and os.getenv("YT_RECONCILE_ELAPSED_SHORTS") == "1" else None)
            return True
        except VerificationHandoff:
            raise
        except Exception as e:
            logger.warning('[SCHEDULER] Calendar preflight refused: %s', type(e).__name__)
            return False

    async def _update_video_metadata(
        self,
        *,
        video_id: str,
        original_title: str,
        date_str: str,
        time_str: str,
        rsi_enhance: bool = False,
    ):
        """Apply matched analyzer evidence, otherwise preserve existing metadata."""
        try:
            session = self.dom._policy_edit()
            if session.video_id != video_id or session.channel_id != self.channel_id:
                return False
            original_title = session.original["title"]
            if os.getenv("YT_SCHEDULER_INDEX_WEAVE_ENABLED", "true").lower() not in ("1", "true", "yes"):
                logger.info("[SCHEDULER] index_context=disabled for %s", video_id)
                return True  # Metadata preservation, not template substitution.
            original_description = session.original["description"]
            if not isinstance(original_description, str):
                return False  # Cannot safely preserve an unread description.
            ct = getattr(self, "content_type", "short") or "short"
            ctx_kw: Dict[str, Any] = {}
            if rsi_enhance:
                ctx_kw["rsi_enhance"] = True
            if ct != "short":
                ctx_kw["content_type"] = ct
            from modules.ai_intelligence.video_indexer.src.copy_review import seo_enhance_enabled
            from .video_policy import is_highlight_title
            orig_is_highlight = is_highlight_title(original_title)
            if orig_is_highlight and not self.dry_run and getattr(self, "driver", None) is not None:
                existing_idx = load_index_json(channel_key=self.channel_key, video_id=video_id)
                from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import (
                    StudioAskIndexer,
                    _extract_verified_reframe_payload,
                )
                if StudioAskIndexer._is_real_webdriver(self.driver) and not _extract_verified_reframe_payload(
                    existing_idx or {}, video_id, self.channel_key
                ):
                    try:
                        from modules.ai_intelligence.video_indexer.src.video_index_store import VideoIndexStore
                        from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_id
                        ask_owner = StudioAskIndexer(driver=self.driver)
                        ask_owner._current_content_type = ct
                        ask_res = await ask_owner.ask_about_video(
                            video_id,
                            channel_entry=get_channel_by_id(self.channel_id),
                            channel_id=self.channel_id,
                        )
                        if ask_res.success:
                            idx_store = VideoIndexStore(base_path=str(get_index_base_dir() / self.channel_key))
                            idx_store.save_index(
                                video_id,
                                ask_owner._ask_result_to_index_data(
                                    ask_res, channel_key=self.channel_key, content_type=ct
                                ),
                            )
                            try:
                                ask_owner._close_ask_studio_panel()
                            except Exception:
                                pass
                    except Exception as ask_exc:
                        logger.warning("[SCHEDULER][HIGHLIGHT] Ask Studio pre-schedule title/desc acquisition skipped for %s: %s", video_id, ask_exc)
            inform_title_flag = (
                os.getenv("YT_SCHEDULER_INDEX_INFORM_TITLE", "false").lower() in ("1", "true", "yes")
                or seo_enhance_enabled()
                or bool(rsi_enhance)
                or orig_is_highlight
            )
            ctx = build_index_metadata_context(
                channel_key=self.channel_key, video_id=video_id,
                original_title=original_title, base_description=original_description,
                inform_title=inform_title_flag,
                enhance_description=os.getenv("YT_SCHEDULER_INDEX_ENHANCE_DESCRIPTION", "true").lower() in ("1", "true", "yes"),
                **ctx_kw,
            )
            if ctx is None:
                logger.info("[SCHEDULER] index_context=missing_or_ineligible for %s", video_id)
                return True
            logger.info("[SCHEDULER] index_context=present for %s", video_id)
            if ctx.new_title != original_title:
                self.dom.edit_title(ctx.new_title)
            if ctx.new_description != original_description:
                self.dom.edit_description(ctx.new_description)
            if (ct == "short"
                    and os.getenv("YT_SHORTS_RELATED_VIDEO_ENABLED", "0").strip().lower() in {"1", "true", "yes", "on"}
                    and hasattr(self.dom, "link_short_related_video")):
                try:
                    from modules.ai_intelligence.video_indexer.src.copy_review import select_related_longform_video
                    short_idx = load_index_json(channel_key=self.channel_key, video_id=video_id)
                    rel = select_related_longform_video(
                        self.channel_key, video_id, short_idx, short_title=ctx.new_title or original_title
                    )
                    if isinstance(rel, dict) and rel.get("related_video_id"):
                        if self.dom.link_short_related_video(rel["related_video_id"], rel.get("related_title", "")):
                            logger.info(
                                "[SCHEDULER] Linked Short %s -> Long-Form Related Video %s",
                                video_id,
                                rel["related_video_id"],
                            )
                except Exception as rel_exc:
                    logger.debug("[SCHEDULER] Related video hook skipped for %s: %s", video_id, rel_exc)
            if os.getenv("YT_SCHEDULER_VERIFY_MODE", "none").strip().lower() == "wre-tars":
                from .video_policy import PreSaveAuditBlocked, observe_editor_fields
                handle = getattr(session, "window_handle", None) or getattr(self.driver, "current_window_handle", None)
                verdict = observe_editor_fields(self.driver, self.channel_id, video_id, handle)
                logger.info("[SCHEDULER] UI-TARS editor field check for %s: %s", video_id, verdict)
                if verdict in {"title_empty", "description_empty", "both_empty"}:
                    raise PreSaveAuditBlocked("presave_audit:ui_tars_" + verdict)
            return True
        except Exception as exc:
            from .video_policy import PreSaveAuditBlocked
            if isinstance(exc, PreSaveAuditBlocked):
                raise
            logger.warning("[SCHEDULER] Metadata update failed: %s", exc)
            return False

    # =========================================
    # UTILITY METHODS
    # =========================================

    def get_schedule_summary(self) -> Dict:
        """Get current schedule summary."""
        return self.tracker.get_summary()

    async def preview_slots(self, count: int = 10) -> List[Dict]:
        """
        Preview next available slots without scheduling.

        Args:
            count: Number of slots to preview

        Returns:
            List of {date, time, slot_number} dicts
        """
        slots = []
        temp_tracker = self.tracker.preview_copy()

        for i in range(count):
            slot = temp_tracker.get_next_available_slot(
                self.time_slots,
                self.max_per_day,
                channel_tz=self.channel_tz,
            )
            if slot:
                date_str, time_str = slot
                slots.append({
                    "date": date_str,
                    "time": time_str,
                    "slot_number": i + 1,
                })
                temp_tracker.increment(date_str)
            else:
                break

        return slots

    # =========================================
    # INDEXING-ONLY MODE (Occam's Razor)
    # =========================================

    async def run_indexing_cycle(
        self,
        max_videos: int = 50,
        video_type: str = "all",  # "shorts", "videos", "all"
        sort_oldest: bool = True,
    ) -> Dict[str, Any]:
        """
        Run a READ-ONLY artifact/context VALIDATION pass (no live YouTube mutation).

        DEPRECATED / READ-ONLY (Phase 1 decoupling): historically this method wove
        metadata and called self.dom.edit_title / edit_description / save_video,
        which silently mutated production metadata under the guise of "indexing".
        That coupling is removed. The scheduler is a READ-ONLY CONSUMER of the
        video index artifact (produced OUTSIDE the scheduler by the Studio Ask /
        video_indexer SKILLz action, #819). The scheduler does NOT create/refresh
        the artifact and does NOT write live metadata here.

        This method now ONLY:
        - Navigates to the content list and the video edit page (read navigation).
        - Calls the PURE build_index_metadata_context() to confirm whether an index
          artifact is present and to compute the would-be context (no DOM, no write).
        - Records presence/absence per video in the results.

        It MUST NOT call self.dom.edit_title / edit_description / schedule_video /
        save_video. The live metadata WRITE happens ONLY on the explicit
        scheduling/publish path (run_scheduling_cycle).

        Args:
            max_videos: Maximum videos to validate
            video_type: "shorts", "videos", or "all"
            sort_oldest: If True, sort by oldest first

        Returns:
            Summary dict with indexed_count (artifact-present count), errors, etc.
        """
        if not self.driver:
            raise RuntimeError("Not connected to browser. Call connect_browser() first.")

        # Ensure healthy connection before starting (reconnect if stale)
        if not self.ensure_healthy_connection():
            raise RuntimeError("WebDriver connection is unhealthy and reconnection failed")

        results = {
            "channel": self.channel_name,
            "mode": "index_only",
            "started_at": datetime.now().isoformat(),
            "indexed": [],
            "errors": [],
            "skipped": [],
        }

        try:
            # Step 1: Navigate to channel videos (Content page)
            logger.info(f"[INDEXER] Navigating to {video_type} for {self.channel_name}")

            # Use /videos/upload for all videos, /videos/short for shorts
            if video_type == "shorts":
                content_url = f"https://studio.youtube.com/channel/{self.channel_id}/videos/short"
            else:
                content_url = f"https://studio.youtube.com/channel/{self.channel_id}/videos/upload"

            self.driver.get(content_url)
            await asyncio.sleep(3)

            # Step 2: Sort by oldest if requested
            if sort_oldest:
                logger.info("[INDEXER] Sorting by oldest first...")
                try:
                    sorted_ok = self.driver.execute_script("""
                        const sortButtons = document.querySelectorAll(
                            'ytcp-dropdown-trigger, button[aria-label*="Sort"], #sort-menu-button'
                        );
                        for (const btn of sortButtons) {
                            if (btn.textContent.toLowerCase().includes('date') ||
                                btn.getAttribute('aria-label')?.toLowerCase().includes('sort')) {
                                btn.click();
                                return 'clicked';
                            }
                        }
                        return 'not_found';
                    """)
                    if sorted_ok == 'clicked':
                        await asyncio.sleep(1)
                        self.driver.execute_script("""
                            const items = document.querySelectorAll('tp-yt-paper-item, ytcp-text-menu-item');
                            for (const item of items) {
                                if (item.textContent.toLowerCase().includes('oldest')) {
                                    item.click();
                                    return true;
                                }
                            }
                            return false;
                        """)
                        await asyncio.sleep(2)
                        logger.info("[INDEXER] ✓ Sorted by oldest")
                except Exception as e:
                    logger.warning(f"[INDEXER] Sort failed (using default): {e}")

            # Step 3: Get video list
            videos = self.dom.get_unlisted_videos() if video_type == "shorts" else self._get_all_videos()
            logger.info(f"[INDEXER] Found {len(videos)} videos to index")

            if not videos:
                results["message"] = "No videos found"
                return results

            # Step 4: Process each video (index only, NO scheduling)
            processed = 0
            for video in videos[:max_videos]:
                if processed >= max_videos:
                    break

                video_id = video.get("video_id")
                original_title = video.get("title", "")

                logger.info(f"[INDEXER] Processing: {video_id} - {original_title[:40]}...")

                try:
                    if self.dry_run:
                        logger.info(f"[DRY RUN] Would validate index for {video_id}")
                        results["indexed"].append({"video_id": video_id, "dry_run": True})
                        processed += 1
                        continue

                    # Navigate to video edit page (read navigation only).
                    self.dom.navigate_to_video(video_id)
                    await asyncio.sleep(1.5)

                    # READ-ONLY: confirm whether an index artifact exists for this
                    # video and compute the would-be context, WITHOUT touching the DOM
                    # (no edit_title/edit_description) and WITHOUT creating/refreshing
                    # the artifact (no ensure_index_json / Gemini / save_video).
                    description_template = self.config.get("description_template", "ffcpln")
                    base_description = get_standard_description(description_template)
                    ctx = build_index_metadata_context(
                        channel_key=self.channel_key,
                        video_id=video_id,
                        original_title=original_title,
                        base_description=base_description,
                        inform_title=False,
                        enhance_description=True,
                    )

                    if ctx is not None:
                        results["indexed"].append({
                            "video_id": video_id,
                            "title": original_title[:50],
                            "artifact_present": True,
                        })
                        logger.info(f"[INDEXER] Artifact present (read-only validated): {video_id}")
                    else:
                        # Artifact absent -> skip enhancement (NOT index now). No mutation.
                        results["skipped"].append({
                            "video_id": video_id,
                            "reason": "No index artifact (read-only validation; not indexing now)",
                        })
                        logger.info(f"[INDEXER] No artifact for {video_id} - skipped (read-only)")

                    processed += 1

                    # Return to list for next video (read navigation only).
                    self.driver.get(content_url)
                    await asyncio.sleep(2)

                except Exception as e:
                    logger.error(f"[INDEXER] Error processing {video_id}: {e}")
                    results["errors"].append({"video_id": video_id, "error": str(e)})

            results["indexed_count"] = len(results["indexed"])
            results["error_count"] = len(results["errors"])
            results["completed_at"] = datetime.now().isoformat()

        except Exception as e:
            logger.error(f"[INDEXER] Cycle failed: {e}")
            results["fatal_error"] = str(e)

        return results

    def _get_all_videos(self) -> List[Dict]:
        """Get all videos from current content page (not just unlisted)."""
        videos = []
        try:
            rows = self.driver.find_elements("css selector", "ytcp-video-row")
            for row in rows:
                try:
                    link = row.find_element("css selector", "a[href*='/video/']")
                    href = link.get_attribute("href") or ""
                    title_el = row.find_element("css selector", "#video-title")
                    title = title_el.text if title_el else ""

                    import re
                    match = re.search(r'/video/([^/?]+)', href)
                    if match:
                        videos.append({
                            "video_id": match.group(1),
                            "title": title,
                        })
                except Exception:
                    continue
        except Exception as e:
            logger.warning(f"[INDEXER] Failed to get videos: {e}")
        return videos


# =========================================
# DAE ENTRY POINT
# =========================================

async def run_scheduler_dae(
    channel_key: str,
    max_videos: int = 0,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    DAE entry point for YouTube Shorts scheduling.

    Args:
        channel_key: "move2japan", "undaodu", "foundups", or "antifafm"
        max_videos: Maximum videos to schedule (0 = unlimited)
        dry_run: Preview mode without actual changes

    Returns:
        Scheduling results dict
    """
    # Phase -2: Ensure Chrome/Edge is running (same as comment engagement)
    try:
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import ensure_dependencies
        deps = await ensure_dependencies(require_lm_studio=False)
        if not deps.get('chrome') and not deps.get('edge'):
            logger.error("[SCHEDULER] Chrome/Edge not available after dependency check")
            return {
                "error": "Browser dependencies not available",
                "channel": channel_key,
            }
    except Exception as e:
        logger.warning(f"[SCHEDULER] Dependency launcher not available: {e}")
        # Continue anyway - might already be running

    scheduler = YouTubeShortsScheduler(channel_key, dry_run=dry_run)

    if not scheduler.connect_browser():
        return {
            "error": f"Failed to connect to browser for {channel_key}",
            "channel": channel_key,
        }

    try:
        results = await scheduler.run_scheduling_cycle(max_videos=max_videos)
        return results
    finally:
        # Use close() to actually quit browser and release for rotation
        scheduler.close()



async def run_indexer_dae(
    channel_key: str,
    max_videos: int = 50,
    video_type: str = "all",  # "shorts", "videos", "all"
    sort_oldest: bool = True,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    DAE entry point for a READ-ONLY artifact/context VALIDATION pass (Phase 1 decoupling).

    This delegates to run_indexing_cycle, which is a READ-ONLY CONSUMER of the
    video-index artifact produced OUTSIDE the scheduler (Studio Ask /
    video_indexer SKILLz action, #819). It does NOT write live metadata, does
    NOT weave into the live description, and does NOT schedule. Live metadata
    writes happen ONLY on the explicit scheduling path
    (run_scheduler_dae / run_scheduling_cycle).

    Args:
        channel_key: "move2japan", "undaodu", "foundups", or "antifafm"
        max_videos: Maximum videos to validate
        video_type: "shorts", "videos", or "all"
        sort_oldest: If True, process oldest videos first
        dry_run: Preview mode. Indexing makes no live changes regardless of
            this flag (it is read-only); the flag is passed through for parity
            with the scheduling path.

    Returns:
        Indexing results dict

    WSP Compliance:
        WSP 60: Memory artifacts in memory/video_index/{channel}/
        WSP 73: The Digital Twin block is applied on the explicit scheduling
            path (run_scheduling_cycle), NOT during indexing; indexing only
            reads/validates the artifact and never writes it to live metadata.
        WSP 80: DAE pattern for background indexing
    """
    scheduler = YouTubeShortsScheduler(channel_key, dry_run=dry_run)

    if not scheduler.connect_browser():
        return {
            "error": f"Failed to connect to browser for {channel_key}",
            "channel": channel_key,
        }

    try:
        results = await scheduler.run_indexing_cycle(
            max_videos=max_videos,
            video_type=video_type,
            sort_oldest=sort_oldest,
        )
        return results
    finally:
        # Use close() to actually quit browser and release for rotation
        scheduler.close()

# =========================================
# CLI INTERFACE
# =========================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="YouTube Shorts Scheduler")
    parser.add_argument(
        "channel",
        choices=sorted(CHANNELS),
        help="Channel to schedule for",
    )
    parser.add_argument(
        "--max",
        type=int,
        default=0,
        help="Maximum videos to schedule (0 = unlimited, process all)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview mode without changes",
    )
    parser.add_argument(
        "--preview-slots",
        type=int,
        default=0,
        help="Preview N available slots",
    )

    args = parser.parse_args()

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    if args.preview_slots > 0:
        # Preview mode
        scheduler = YouTubeShortsScheduler(args.channel, dry_run=True)
        slots = asyncio.run(scheduler.preview_slots(args.preview_slots))
        print(f"\nNext {len(slots)} available slots for {args.channel}:")
        for slot in slots:
            print(f"  {slot['slot_number']}. {slot['date']} at {slot['time']}")
    else:
        # Run scheduling
        results = asyncio.run(run_scheduler_dae(
            args.channel,
            max_videos=args.max,
            dry_run=args.dry_run,
        ))

        print(f"\n=== Scheduling Results for {results.get('channel', args.channel)} ===")
        print(f"Scheduled: {results.get('total_scheduled', 0)}")
        print(f"Errors: {results.get('total_errors', 0)}")

        if results.get("scheduled"):
            print("\nScheduled videos:")
            for v in results["scheduled"]:
                dry = " [DRY RUN]" if v.get("dry_run") else ""
                print(f"  - {v['video_id']}: {v['date']} at {v['time']}{dry}")

        if results.get("errors"):
            print("\nErrors:")
            for e in results["errors"]:
                print(f"  - {e}")
