"""Content-free Studio observations for the WRE self-audit reader."""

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
    """Emit once on entry to a blocked state. Healthy progress ends the episode."""
    channel = channel if isinstance(channel, str) and re.fullmatch(r"UC[\w-]{22}", channel, re.ASCII) else None
    fields = dict(browser=browser, phase=phase, outcome=status_code(outcome), reason=status_code(reason),
                  visual=status_code(visual, "not_observed"), channel=channel, submitted=submitted, verified=verified)
    if episodes.get(phase) == fields:
        return
    episodes[phase] = fields
    logger.warning("%s%s", MARKER, json.dumps(dict(fields, observed_at=time.time()), separators=(",", ":")))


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


def report_schedule_stall(episodes, browser, outcome, results, submitted, verified):
    channels = results.get("channels") if isinstance(results, dict) else None
    rows = channels.values() if isinstance(channels, dict) else ()
    failed = next((row for row in rows if isinstance(row, dict)
                   and (row.get("hold_reason") or row.get("total_errors") or row.get("error"))), {})
    inventory = failed.get("inventory_failure")
    if not isinstance(inventory, dict):
        inventory = {}
    report_stall(episodes, browser, "scheduling", outcome,
                 reason=inventory.get("reason") or failed.get("hold_reason") or failed.get("reason"),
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
