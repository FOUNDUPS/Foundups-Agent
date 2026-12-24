"""Content-free Studio observations for the WRE self-audit reader."""

from contextvars import ContextVar
from threading import Lock
import json
import logging
import math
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


async def supervise_studio(dae):
    """Remain independent of the telemetry writer and never claim a second browser."""
    import asyncio
    service = dae.heartbeat_service
    started = time.monotonic()
    while True:
        await asyncio.sleep(service.heartbeat_interval)
        for activity in tuple(getattr(dae, "_studio_activity", {}).values()):
            if getattr(dae, "_live_stream_pending", False) or getattr(dae, "_live_chat_active", False):
                continue
            await activity.check({}, lambda: getattr(service, "last_pulse_at", started), service.heartbeat_interval)
