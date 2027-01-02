"""
Peak Window - US-audience peak publish slots for YouTube Shorts.

Canonical model
---------------
ALL shorts target the US audience, so the optimum publish times are defined
ONCE in US-Eastern (ET). Research-backed daily peaks for short-form watch time
on YouTube cluster around the morning commute, the lunch break, and the evening
prime-time window:

    morning ~08:00 ET  |  lunch ~12:00 ET  |  evening ~20:00 ET

The scheduler types a *bare* time string into YouTube Studio and never touches
Studio's timezone selector (verified: dom_automation.set_schedule_time types
the string directly; click_done guards against the timezone-select-button).
Studio therefore interprets the typed time in each ACCOUNT's own timezone.

So to publish at an ET target on a channel whose Studio account tz = X, we must
type the X-local wall-clock equivalent of the ET time. Example (DST-aware):

    08:00 ET on a Tokyo-Studio channel  -> type ~21:00 JST (summer) / ~22:00 (winter)
    08:00 ET on a New York-Studio channel -> type 08:00 (identity)

This module is the single, pure, unit-testable source of:
  1. the canonical ET peak slots (configurable via env SHORTS_PEAK_SLOTS_ET), and
  2. the ET -> channel-account-tz conversion (DST-aware via pytz).

Future WRE enhancement (extension seam)
---------------------------------------
The ET defaults below are RESEARCHED static defaults. A future WRE skill can
LEARN the optimum per-channel publish times from real engagement data
(impressions/CTR/retention by hour) and replace get_peak_slots_et() /
override the slots per channel. Keep that learner pure and feed it through the
same conversion path so the bare-time-in-account-tz contract is preserved.

WSP References:
- WSP 3: Functional Distribution (platform_integration owns publish-time policy)
- WSP 50/84: reuse pytz (already a repo dependency) instead of zoneinfo+tzdata
- WSP 22: ModLog documents the future-learns-optimum seam
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from random import Random
from typing import List

import pytz

# Canonical US-Eastern peak slots, in 24h "HH:MM" ET. Defined ONCE here.
# Override via env: SHORTS_PEAK_SLOTS_ET="08:00,12:00,20:00"
_DEFAULT_PEAK_SLOTS_ET: List[str] = ["08:00", "12:00", "20:00"]

# Canonical timezone the slots are expressed in.
PEAK_SLOTS_TZ = "America/New_York"

# Env var name (single knob) for overriding the ET peak slots.
PEAK_SLOTS_ENV = "SHORTS_PEAK_SLOTS_ET"


MOVE2JAPAN_CHANNEL_ID = "UC-LSSlOZwpGIRIYihaz8zCw"
ANTIFAFM_CHANNEL_ID = "UCVSmg5aOhP4tnQ9KFUg97qA"


def is_move2japan(channel_id: str) -> bool:
    return channel_id in (MOVE2JAPAN_CHANNEL_ID, "move2japan")


def is_antifafm(channel_id: str) -> bool:
    return channel_id in (ANTIFAFM_CHANNEL_ID, "antifafm")


@dataclass(frozen=True)
class ChannelInterval:
    """A stable per-channel plan. Only exact calendar reservations authorize a write."""

    channel_id: str
    hours: int
    cap: int
    first: datetime | None = None
    width: int = 0  # number of quarter-hour steps in the start window

    @property
    def slots(self):
        """Nominal grid for existing configuration readers. Allocation uses slots_on()."""
        return [f"{hour:02d}:00" for hour in range(0, 24, self.hours)]

    @property
    def minimum_minutes(self):
        return self.hours * 60 - (self.width // 2) * 15

    def _cycle(self, day):
        # Seed once per native channel and cycle date. The next day's first
        # choice bounds the final gap, even when a worker restarts overnight.
        def generator(on):
            return Random(f"{self.channel_id}/{on.isoformat()}")

        rng = generator(day)
        offset = rng.randint(0, self.width)
        tomorrow = generator(day + timedelta(days=1)).randint(0, self.width)
        count = 24 // self.hours
        swing = self.width // 2
        start = datetime.combine(day, self.first.time())
        zone = pytz.timezone(self.first.tzinfo.zone)
        for i in range(count):
            if i:
                reach = (count - i) * swing
                offset = rng.randint(max(0, offset - swing, tomorrow - reach),
                                     min(self.width, offset + swing, tomorrow + reach))
            wall = start + timedelta(hours=i * self.hours, minutes=offset * 15)
            try:
                yield zone.localize(wall, is_dst=None)
            except pytz.InvalidTimeError:
                continue

    def slots_on(self, et_day):
        """Project eligible cycles onto one US Eastern date, including rollover."""
        if not self.first:
            return self.slots
        if isinstance(et_day, datetime):
            et_day = et_day.date()
        eastern = pytz.timezone(PEAK_SLOTS_TZ)
        midnight = datetime.combine(et_day, datetime.min.time())
        local = self.first.tzinfo
        day = eastern.localize(midnight).astimezone(local).date() - timedelta(days=1)
        end = eastern.localize(midnight + timedelta(days=1)).astimezone(local).date()
        clocks = set()
        while day <= end:
            if day >= self.first.date():
                for instant in self._cycle(day):
                    at = instant.astimezone(eastern)
                    if at.date() == et_day:
                        clocks.add(at.strftime("%H:%M"))
            day += timedelta(days=1)
        return sorted(clocks)


def channel_interval(channel_id: str) -> ChannelInterval | None:
    """Explicit ET interval and daily limit for an enrolled Shorts calendar."""
    if not channel_id:
        return None
    from modules.infrastructure.shared_utilities.youtube_channel_registry import (
        get_channel_by_id, get_channel_by_key,
    )
    lookup = get_channel_by_id if channel_id.startswith("UC") else get_channel_by_key
    row = lookup(channel_id) or {}
    shorts = row.get("shorts") or {}
    if "interval_hours" not in shorts and "start_window" in shorts:
        raise ValueError("shorts.start_window requires interval_hours")
    if "interval_hours" not in shorts:
        return None
    hours = shorts["interval_hours"]
    if type(hours) is not int or hours < 3 or 24 % hours:
        raise ValueError("shorts.interval_hours must divide 24 and be at least 3")
    cap = max(0, min(24 // hours, shorts["max_per_day"]))
    if "start_window" not in shorts:
        return ChannelInterval(row["id"], hours, cap)
    window = shorts["start_window"]
    try:
        day = date.fromisoformat(window["first_date"])
        start, end = (datetime.combine(day, datetime.strptime(window[k], "%H:%M").time())
                      for k in ("earliest", "latest"))
        width = int((end - start).total_seconds() // 900)
        if (start.minute % 15 or end.minute % 15 or not 2 <= width < hours * 4
                or hours == 24 or width % 2 or not row["id"]):
            raise ValueError
        first = pytz.timezone(window["timezone"]).localize(start, is_dst=None)
    except (KeyError, TypeError, ValueError, AttributeError, pytz.InvalidTimeError) as exc:
        raise ValueError("invalid shorts.start_window") from exc
    return ChannelInterval(row["id"], hours, cap, first, width)


def require_same_date_cadence(channel_id: str, channel_tz: str, on_date: datetime) -> None:
    """Fail closed where the legacy date ledger cannot represent ET rollover."""
    if channel_interval(channel_id):
        raise ValueError("interval scheduling requires an exact calendar")
    if not is_move2japan(channel_id):
        return
    if not channel_tz:
        raise ValueError("Move2Japan cadence requires an explicit Studio timezone")
    source = pytz.timezone(PEAK_SLOTS_TZ)
    destination = pytz.timezone(channel_tz)
    for hour in range(8, 23, 2):
        instant = source.localize(datetime(on_date.year, on_date.month, on_date.day, hour))
        if instant.astimezone(destination).date() != on_date.date():
            raise ValueError("Move2Japan cadence blocked: Studio date rollover is not qualified")


def get_peak_slots_et(channel_id: str = "") -> List[str]:
    """
    Return the canonical ET peak slots as 24h "HH:MM" strings.

    Reads the env override SHORTS_PEAK_SLOTS_ET if present (comma-separated,
    e.g. "08:00,12:00,20:00"); otherwise returns the researched defaults.
    Malformed env values fall back to the defaults (fail-safe).
    """
    interval = channel_interval(channel_id)
    if interval:
        return interval.slots
    if is_move2japan(channel_id) or is_antifafm(channel_id):
        return [f"{hour:02d}:00" for hour in range(8, 23, 2)]
    raw = os.getenv(PEAK_SLOTS_ENV, "").strip()
    if not raw:
        return list(_DEFAULT_PEAK_SLOTS_ET)
    slots: List[str] = []
    for token in raw.split(","):
        token = token.strip()
        if not token:
            continue
        # Validate "HH:MM" before accepting.
        try:
            datetime.strptime(token, "%H:%M")
        except ValueError:
            return list(_DEFAULT_PEAK_SLOTS_ET)
        slots.append(token)
    return slots or list(_DEFAULT_PEAK_SLOTS_ET)


def _format_bare_time(dt: datetime) -> str:
    """
    Format a datetime as the bare 12h time string YouTube Studio accepts.

    e.g. "8:00 AM", "12:00 PM", "9:00 PM" (no leading zero on the hour),
    matching the existing jitter/typer convention in schedule_tracker.py.
    """
    hour = dt.hour % 12 or 12
    period = "AM" if dt.hour < 12 else "PM"
    return f"{hour}:{dt.minute:02d} {period}"


def convert_et_to_channel_tz(et_time: str, channel_tz: str, on_date: datetime) -> str:
    """
    Convert a canonical ET peak time to the channel account-tz wall-clock.

    DST-aware: the conversion uses ``on_date`` so summer/winter offsets are
    correct. The returned string is the *bare* 12h time to TYPE into Studio
    (Studio interprets it in the account's own tz).

    Args:
        et_time: ET slot as 24h "HH:MM" (e.g. "08:00") or 12h "8:00 AM".
        channel_tz: IANA tz of the channel's Studio account
                    (e.g. "America/New_York", "Asia/Tokyo").
        on_date: the calendar date the slot will publish on (for DST).

    Returns:
        Bare 12h time string in the channel account tz, e.g. "9:00 PM".

    Raises:
        pytz.UnknownTimeZoneError: if channel_tz is not a valid IANA zone.
        ValueError: if et_time cannot be parsed.
    """
    return _format_bare_time(_convert_et_instant(et_time, channel_tz, on_date, is_dst=False))


def convert_et_to_channel_datetime(et_time: str, channel_tz: str, on_date: datetime) -> datetime:
    """Convert the entire publishing instant, retaining local date rollover.

    Ambiguous/nonexistent ET wall times are unresolved, never guessed. Calendar
    allocation uses this owner; the legacy bare-time helper remains compatible.
    """
    return _convert_et_instant(et_time, channel_tz, on_date, is_dst=None)


def _convert_et_instant(et_time: str, channel_tz: str, on_date: datetime, *, is_dst: bool | None) -> datetime:
    # Parse the ET time-of-day (accept "HH:MM" 24h or "I:MM AM/PM" 12h).
    parsed = None
    for fmt in ("%H:%M", "%I:%M %p"):
        try:
            parsed = datetime.strptime(et_time.strip(), fmt)
            break
        except ValueError:
            continue
    if parsed is None:
        raise ValueError(f"Unparseable ET time: {et_time!r}")

    src_tz = pytz.timezone(PEAK_SLOTS_TZ)
    dst_tz = pytz.timezone(channel_tz)

    # Anchor the ET time-of-day to the publish date, localized in ET (DST-aware).
    naive = datetime(
        on_date.year, on_date.month, on_date.day, parsed.hour, parsed.minute
    )
    et_dt = src_tz.localize(naive, is_dst=is_dst)

    # Convert to the channel account tz; the wall-clock there is what we type.
    local_dt = et_dt.astimezone(dst_tz)
    return local_dt


def get_peak_slots_for_channel(channel_tz: str, on_date: datetime) -> List[str]:
    """
    Return the canonical ET peak slots converted to channel account-tz wall-clocks.

    Pure helper: maps each ET slot through convert_et_to_channel_tz for the given
    date (DST-aware). Order is preserved (morning/lunch/evening) so it lines up
    with the allocator's slot-index logic.
    """
    return [
        convert_et_to_channel_tz(et_time, channel_tz, on_date)
        for et_time in get_peak_slots_et()
    ]
