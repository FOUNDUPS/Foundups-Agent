"""Qualified, bounded reads of the existing Studio scheduled-content list.

An upload-date column is never schedule evidence. A visibility slot or an
explicitly schedule-labeled date cell supplies one. Failed reads do not claim zero.
"""

from __future__ import annotations

import re
from modules.infrastructure.foundups_selenium.src.youtube_verification import VerificationHandoff
from datetime import datetime
from urllib.parse import urlsplit

MAX_PAGES = 100
_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
_DATE = re.compile(r"\b([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})\b")
_TIME = re.compile(r"\b(\d{1,2}:\d{2}\s*[AP]M)\b", re.I)

# One read binds rows, applied chips, native receiving channel and URL together.
_SHADOW_QUERY_SCRIPT = r"""
const visible = el => !!el && !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
// Same open-shadow traversal as the existing shadow_dom_finder/Skillz owner;
// keep one synchronous snapshot so a later account/filter read cannot bless
// earlier rows from another receiving page.
function all(root, selector) {
    if (!root) return [];
    const out = Array.from(root.querySelectorAll(selector));
    if (root.shadowRoot) out.push(...all(root.shadowRoot, selector));
    for (const node of root.querySelectorAll('*')) {
        if (node.shadowRoot) out.push(...all(node.shadowRoot, selector));
    }
    return Array.from(new Set(out));
}
const first = (root, selector) => all(root, selector).find(visible) || null;
"""

_STUDIO_MENU_STATE_SCRIPT = r"""
function studioOpenMenus(channel) {
    const parent = n => n.parentElement || n.getRootNode().host;
    const rendered = n => {
        for (let p = n; p; p = parent(p)) {
            if (p.matches('[hidden],[inert],[aria-hidden="true"]') ||
                getComputedStyle(p).display === 'none' || getComputedStyle(p).visibility !== 'visible') return false;
        }
        return [...n.getClientRects()].some(r => r.width > 0 && r.height > 0);
    };
    function isStaticNavigation(menu) {
        if (!channel || !menu.matches('nav,#main-menu,tp-yt-paper-listbox') ||
            ['fixed', 'absolute'].includes(getComputedStyle(menu).position)) return false;
        let drawer = null;
        for (let p = menu; p; p = parent(p)) {
            if (p.matches('dialog,[popover],[aria-modal="true"],[role="dialog"],tp-yt-iron-dropdown,ytcp-menu-service')) return false;
            if (p.matches('ytcp-navigation-drawer')) { drawer = p; break; }
        }
        if (!drawer) return false;
        const links = all(menu, 'a[href]').filter(rendered);
        const base = '/channel/' + channel;
        const paths = links.map(a => a.origin === 'https://studio.youtube.com' ? a.pathname : '');
        const editor = location.pathname?.match(/^\/video\/([\w-]{11})\/edit$/);
        if (editor && paths.includes(editor[0]) && paths.every(p => p.startsWith('/video/' + editor[1] + '/'))) {
            return all(drawer,'a[href]').some(a => rendered(a) && a.origin === 'https://studio.youtube.com' &&
                (a.pathname === base || a.pathname === base + '/videos' || a.pathname.startsWith(base + '/videos/')));
        }
        return paths.includes(base) && paths.some(p => p.startsWith(base + '/videos/')) &&
            paths.every(p => p === base || p.startsWith(base + '/'));
    }
    return all(document, 'tp-yt-paper-listbox,[role="listbox"],[role="menu"]').filter(menu =>
        (rendered(menu) || all(menu, '[role="option"],[role="menuitem"],button,tp-yt-paper-item').some(rendered))
        && !isStaticNavigation(menu));
}
"""

FILTER_STATE_SCRIPT = _SHADOW_QUERY_SCRIPT + r"""
const filter = first(document, 'ytcp-video-filter');
return {chipTexts: all(filter, 'ytcp-chip').filter(visible).map(el => (el.innerText || el.textContent || '').trim()), url: window.location.href};
"""

SCHEDULED_PAGE_SCRIPT = _SHADOW_QUERY_SCRIPT + r"""
const list = first(document, 'ytcp-video-section-content#video-list, ytcp-video-section-content');
const rows = all(list, 'ytcp-video-row').filter(visible);
const filter = first(document, 'ytcp-video-filter');
const chips = all(filter, 'ytcp-chip').filter(visible);
const footer = first(document, 'ytcp-table-footer') || document;
const next = first(footer, "button[aria-label='Navigate to the next page'], #navigate-after");
const previous = first(footer, "button[aria-label='Navigate to the previous page'], #navigate-before");
const nativeLocations = [
    window.ytcfg && typeof window.ytcfg.get === 'function' ? window.ytcfg.get('CHANNEL_ID') : null,
    window.yt && window.yt.config_ ? window.yt.config_.CHANNEL_ID : null
];
const nativeIds = Array.from(new Set(nativeLocations.filter(value => typeof value === 'string' && value.length > 0)));
const text = list ? (list.innerText || '') : '';
const loading = all(list, '[aria-busy="true"], tp-yt-paper-spinner[active]').some(visible);
const painted = n => n && n.getBoundingClientRect().height > 0 && getComputedStyle(n).visibility === 'visible';
const emptyHeaders = all(
    list,
    '.video-table-content .no-content .no-content-header-with-filter, ' +
    '.video-table-content .no-content .no-content-header, ' +
    '.no-content-header-with-filter, .no-content-header'
).filter(painted);
const noPaging = !all(document, 'ytcp-table-footer,#navigate-after,#navigate-before').some(painted)
    && ![next, previous].some(painted);
const route = new URL(window.location.href);
const globalEmpty = !loading && rows.length === 0 && noPaging && painted(list) && painted(filter)
    && emptyHeaders.length === 1
    && ['No matching videos', 'No content available'].includes(emptyHeaders[0].innerText.trim())
    && [...route.searchParams.keys()].every(k => k === 'filter' || k === 'sort') && !route.hash;

return {
    native_filtered_empty: globalEmpty,
    list_present: !!list,
    filter_present: !!filter,
    native_channel_count: nativeIds.length,
    next_control_native_id: !!next && next.id === 'navigate-after',
    next_control_legacy_button: !!next && next.matches("button[aria-label='Navigate to the next page']"),
    next_control: arguments[0] === true ? next : null,
    channel_id: nativeIds.length === 1 ? nativeIds[0] : null,
    url: window.location.href,
    chip_texts: chips.map(el => (el.innerText || el.textContent || '').trim()),
    search_text: (first(filter, 'input#text-input') || {}).value || '',
    loading: loading,
    empty: rows.length === 0 && !!list && /(^|\n)\s*(No videos found|No matching videos|No content available|No videos)\s*(\n|$)/i.test(text),
    next_page: next && visible(next) ? !(next.disabled || next.hasAttribute('disabled') || next.getAttribute('aria-disabled') === 'true') : null,
    previous_page: previous && visible(previous) ? !(previous.disabled || previous.hasAttribute('disabled') || previous.getAttribute('aria-disabled') === 'true') : null,
    rows: rows.map(row => {
        const link = first(row, 'a#video-title, a[href*="/video/"]');
        const href = link ? link.getAttribute('href') || '' : '';
        const match = href.match(/\/video\/([^/?]+)/);
        const visibility = first(row, '.cell-body.tablecell-visibility, .tablecell-visibility');
        const date = first(row, 'div.tablecell-date');
        const video = row.video, slots = video?.scheduledPublishingDetails?.scheduledPublishings;
        const slot = match && video?.videoId === match[1] && Array.isArray(slots) && slots.length === 1
            && slots[0]?.action === 'SCHEDULED_PUBLISHING_ACTION_SET_PUBLIC'
            && slots[0].status === 'SCHEDULED_PUBLISHING_STATUS_SCHEDULED' ? slots[0] : null;
        return {video_id: match ? match[1] : '', title: link ? (link.textContent || '').trim() : '',
            schedule_text: visibility ? (visibility.innerText || visibility.textContent || '').trim() : '',
            publish_seconds: slot?.scheduledTimeSeconds, local_zone: slot && Intl.DateTimeFormat().resolvedOptions().timeZone,
            date_text: date ? (date.innerText || date.textContent || '').trim() : '',
            date_label: date ? [date.getAttribute('aria-label'), date.getAttribute('title')].filter(Boolean).join('\n') : ''};
    })
};
"""


def failed_inventory(channel_id: str, reason: str) -> dict:
    """Create an unknown result, including for navigation failures."""
    return {"status": "failed", "channel_id": channel_id, "channel_verified": False,
            "filter_verified": False, "start_verified": False, "pagination_complete": False,
            "pages_read": 0, "rows_seen": 0, "rows_parsed": 0,
            "observed_scheduled_count": 0, "total_scheduled": None,
            "videos": [], "unparsed_rows": [], "issues": [reason]}


def _channel_matches(page: dict, channel_id: str) -> bool:
    try:
        url = urlsplit(page.get("url", ""))
        parts = url.path.strip("/").split("/")
        return (url.scheme == "https" and url.netloc == "studio.youtube.com"
                and parts[:3] == ["channel", channel_id, "videos"]
                and len(parts) == 4 and parts[3] in {"short", "upload"}
                and page.get("channel_id") == channel_id)
    except (TypeError, ValueError):
        return False


def _filter_matches(page: dict) -> bool:
    chips = page.get("chip_texts")
    if not isinstance(chips, list) or len(chips) != 1 or page.get("search_text"):
        return False
    # No URL-only proof, mixed visibility, extra title/search filter or unchecked
    # click acknowledgement can certify a whole-channel scheduled inventory.
    chip = " ".join(str(chips[0]).casefold().split())
    return chip in {"has schedule", "scheduled", "visibility: has schedule",
                    "visibility: scheduled", "visibility has schedule", "visibility scheduled"}


def _date_value(text: str) -> str | None:
    for pattern in ("%b %d, %Y", "%B %d, %Y"):
        try:
            date = datetime.strptime(" ".join(text.split()), pattern)
            return f"{date:%b} {date.day}, {date.year}"
        except ValueError:
            pass
    return None


def _time_value(text: str) -> str | None:
    try:
        time = datetime.strptime(re.sub(r"\s*([AP]M)$", r" \1", text.upper()), "%I:%M %p")
        return f"{time.hour % 12 or 12}:{time.minute:02d} {'AM' if time.hour < 12 else 'PM'}"
    except ValueError:
        return None


def _slot(text: str) -> tuple[str, str] | None:
    dates, times = _DATE.findall(text), _TIME.findall(text)
    if len(dates) != 1 or len(times) != 1:
        return None
    date, time = _date_value(dates[0]), _time_value(times[0])
    return (date, time) if date and time else None


def parse_scheduled_row(row: dict) -> dict | None:
    """Validate exact identity and an explicitly scheduled slot, never upload date."""
    if (not isinstance(row, dict) or not isinstance(row.get("video_id"), str)
            or not _VIDEO_ID.fullmatch(row["video_id"])):
        return None
    values = [row.get(key, "") for key in ("schedule_text", "date_text", "date_label")]
    if any(not isinstance(value, str) or len(value) > 4096 for value in values):
        return None
    visibility, date_text, date_label = [value.replace("\u202f", " ").replace("\u00a0", " ") for value in values]
    if not re.match(r"\s*Scheduled\b", visibility, re.I):
        return None
    if visibility == "Scheduled" and row.get("publish_seconds") and not date_label:
        # Keep the native instant's zone through receipt validation and tracker reload.
        import pytz
        seconds = row["publish_seconds"]
        if type(seconds) not in (int, str) or not str(seconds).isascii() or not str(seconds).isdigit():
            return None
        try:
            zone = pytz.timezone(row["local_zone"])
            instant = datetime.fromtimestamp(int(seconds), zone)
            zone.localize(instant.replace(tzinfo=None), is_dst=None)
        except (ValueError, KeyError, OSError, OverflowError, TypeError, AttributeError, pytz.InvalidTimeError):
            return None
        lines = date_text.splitlines()
        day = f"{instant:%b} {instant.day}, {instant.year}"
        if len(lines) != 2 or lines[1] != "Scheduled" or instant.second or _date_value(lines[0]) != day:
            return None
        return {"video_id": row["video_id"], "title": str(row.get("title", ""))[:256],
                "date": day, "time": instant.strftime("%I:%M %p").lstrip("0"), "date_text": date_text,
                "date_label": date_label, "visibility_text": visibility, "schedule_source": "native_publish_time",
                "publish_seconds": seconds, "local_zone": zone.zone, "timezone": zone.zone}
    candidates = [(visibility, "visibility_cell")]
    # Modern Date cells may supply a schedule only when their OWN text/tooltip
    # explicitly says Scheduled. A generic date next to Scheduled is insufficient.
    if not re.search(r"\b(uploaded|published)\b", date_text + " " + date_label, re.I):
        if re.match(r"\s*Scheduled\b", date_text, re.I):
            candidates.append((date_text, "schedule_labeled_date_cell"))
        if re.match(r"\s*Scheduled\b", date_label, re.I):
            candidates.append((date_label if _slot(date_label) else date_label + "\n" + date_text,
                               "schedule_labeled_date_cell"))
    parsed = [(slot, source) for text, source in candidates if (slot := _slot(text)) is not None]
    if not parsed or len({slot for slot, _ in parsed}) != 1:
        return None
    (date, time), source = parsed[0]
    if (any(_date_value(text) != date for text in _DATE.findall(visibility))
            or any(_time_value(text) != time for text in _TIME.findall(visibility))):
        return None
    # A displayed timezone suffix must not be discarded then reinterpreted in
    # the configured account zone. Unsupported explicit zones need observation.
    if any(re.search(r'\b(?:UTC|GMT|PST|PDT|EST|EDT|CST|CDT|MST|MDT|JST|KST|IST|CET|CEST)\b|\b[A-Za-z_]+/[A-Za-z_]+\b', text, re.I)
           for text, _ in candidates):
        return None
    return {"video_id": row["video_id"], "title": str(row.get("title", ""))[:256],
            "date": date, "time": time, "date_text": date_text, "date_label": date_label,
            "visibility_text": visibility, "schedule_source": source}


def _first_calendar_frame(driver, page, channel_id, handle):
    """A new chip can paint before Studio replaces the prior filter's rows."""
    from selenium.webdriver.support.ui import WebDriverWait

    def prior_rows(snapshot):
        return any(isinstance(row, dict) and isinstance(row.get("schedule_text"), str)
                   and re.match(r"^\s*(?:Public|Unlisted|Private|Draft)\b", row["schedule_text"], re.I)
                   for row in snapshot.get("rows") or ())

    if (not isinstance(page, dict) or page.get("list_present") is not True
            or not _channel_matches(page, channel_id) or not _filter_matches(page) or not prior_rows(page)):
        return page
    path = urlsplit(page["url"]).path

    def settled(_):
        if not handle or driver.current_window_handle != handle:
            raise ValueError("calendar_tab_changed")
        frame = driver.execute_script(SCHEDULED_PAGE_SCRIPT)
        if (driver.current_window_handle != handle or not isinstance(frame, dict)
                or not _channel_matches(frame, channel_id) or not _filter_matches(frame)
                or urlsplit(frame["url"]).path != path):
            raise ValueError("calendar_scope_changed")
        if frame.get("loading") is not False or prior_rows(frame):
            return False
        return frame if frame.get("rows") or frame.get("empty") is True else False

    return WebDriverWait(driver, 8).until(settled)


def _qualified_page(dom, channel_id: str, page_number: int, result: dict,
                    *, content_type: str | None = None) -> dict | None:
    try:
        first_handle = getattr(dom.driver, 'current_window_handle', None) if page_number == 1 else None
        page = dom.driver.execute_script(SCHEDULED_PAGE_SCRIPT)
        if page_number == 1:
            page = _first_calendar_frame(dom.driver, page, channel_id, first_handle)
    except VerificationHandoff:
        raise
    except Exception:
        result["issues"].append("page_read_failed")
        return None
    if not isinstance(page, dict) or not _channel_matches(page, channel_id):
        result["channel_verified"] = False
        result["issues"].append("receiving_channel_unverified")
        return None
    if content_type is not None:
        if content_type not in {"short", "upload"} or urlsplit(page.get("url", "")).path != f"/channel/{channel_id}/videos/{content_type}":
            result["channel_verified"] = False
            result["issues"].append("content_route_unverified")
            return None
    if not _filter_matches(page):
        result["filter_verified"] = False
        result["issues"].append("scheduled_filter_unverified")
        return None
    rows = page.get("rows")
    if page.get("loading") is not False or not isinstance(rows, list) or len(rows) > 1000:
        result["issues"].append("page_rows_unqualified")
        return None
    result.update(channel_verified=True, filter_verified=True, pages_read=page_number)
    if (page_number == 1 and page.get("native_filtered_empty") is True and page.get("empty") is True
            and not rows and page.get("previous_page") is None and page.get("next_page") is None):
        # Studio omits pagination entirely on its explicit filtered-empty surface.
        # Read a second frame on the same tab before qualifying an empty calendar.
        import time
        time.sleep(.25)
        try:
            stable = (isinstance(first_handle, str) and bool(first_handle)
                      and dom.driver.current_window_handle == first_handle
                      and dom.driver.execute_script(SCHEDULED_PAGE_SCRIPT) == page
                      and dom.driver.current_window_handle == first_handle)
        except VerificationHandoff:
            raise
        except Exception:
            stable = False
        if not stable:
            result["issues"].append("empty_calendar_changed")
            return None
        page = dict(page, previous_page=False, next_page=False)
    if page_number == 1:
        if page.get("previous_page") is not False:
            result["issues"].append("pagination_start_unverified")
            return None
        result["start_verified"] = True
    elif page.get("previous_page") is not True:
        result["issues"].append("pagination_progress_unverified")
        return None
    return page


def _append_page_rows(page: dict, result: dict, seen: set, seen_pages: set) -> bool:
    rows = page["rows"]
    fingerprint = tuple((str(row.get("video_id", ""))[:512], str(row.get("schedule_text", ""))[:4097])
                        if isinstance(row, dict) else ("invalid_row", "") for row in rows)
    if fingerprint in seen_pages:
        result["issues"].append("repeated_video_or_page")
        return False
    seen_pages.add(fingerprint)
    result["rows_seen"] += len(rows)
    if not rows and page.get("empty") is not True:
        result["issues"].append("empty_state_unverified")
        return False
    repeated = False
    for row_index, row in enumerate(rows):
        parsed = parse_scheduled_row(row)
        if parsed is None:
            result["unparsed_rows"].append({"reason": "scheduled_slot_unparsed", "row_index": result["rows_seen"] - len(rows) + row_index,
                **({key: str(row.get(key, ""))[:4096] for key in ("video_id", "schedule_text", "date_text", "date_label")} if isinstance(row, dict) else {})})
            continue
        if parsed["video_id"] in seen:
            repeated = True
            continue
        seen.add(parsed["video_id"])
        result["videos"].append(parsed)
    if repeated:
        result["issues"].append("repeated_video_or_page")
    return not repeated


def collect_scheduled_inventory(
    dom, channel_id: str, *, max_pages: int = MAX_PAGES, content_type: str | None = None
) -> dict:
    """Read current filtered list; never navigate an account or alter content."""
    result = failed_inventory(channel_id, "not_read")
    result["issues"] = []
    if (not isinstance(channel_id, str) or not channel_id or type(max_pages) is not int
            or not 1 <= max_pages <= MAX_PAGES
            or (content_type is not None and content_type not in {"short", "upload"})):
        result["issues"] = ["inventory_request_invalid"]
        return result
    seen, seen_pages = set(), set()
    original = getattr(dom.driver, "current_window_handle", None)
    for page_number in range(1, max_pages + 1):
        page = _qualified_page(dom, channel_id, page_number, result, content_type=content_type)
        if (page is not None and getattr(dom.driver, "current_window_handle", None) != original):
            result["issues"].append("calendar_tab_changed")
            break
        if page is None or not _append_page_rows(page, result, seen, seen_pages):
            break
        next_page = page.get("next_page")
        if type(next_page) is not bool:
            result["issues"].append("pagination_unknown")
            break
        if not next_page:
            result["pagination_complete"] = True
            break
        if not page["rows"]:
            result["issues"].append("empty_page_has_successor")
            break
        if page_number == max_pages:
            result["issues"].append("page_limit")
            break
        try:
            dom.click_next_page(expected_page=page)
        except VerificationHandoff:
            raise
        except Exception:
            result["issues"].append("pagination_failed")
            break
    result["rows_parsed"] = len(result["videos"])
    result["observed_scheduled_count"] = len(result["videos"])
    if result["unparsed_rows"]:
        result["issues"].append("unparsed_scheduled_rows")
    complete = result["pagination_complete"] and not result["issues"]
    result["status"] = "complete" if complete else ("partial" if result["pages_read"] else "failed")
    result["total_scheduled"] = len(result["videos"]) if complete else None
    return result


def qualified_inventory(inventory: object, channel_id: str, videos: list | None = None) -> bool:
    """Guard destructive absence-based consumers against incomplete/mismatched reads."""
    if not isinstance(channel_id, str) or not channel_id or not isinstance(inventory, dict):
        return False
    rows = inventory.get("videos")
    if not isinstance(rows, list):
        return False
    ids = []
    for row in rows:
        if not isinstance(row, dict) or row.get("schedule_source") not in {"visibility_cell", "schedule_labeled_date_cell", "native_publish_time"}:
            return False
        parsed = parse_scheduled_row({**row, "schedule_text": row.get("visibility_text", "")})
        if parsed is None or any(row.get(key) != parsed.get(key)
                                 for key in ("video_id", "date", "time", "schedule_source", "timezone")):
            return False
        ids.append(row["video_id"])
    return (len(set(ids)) == len(ids) and inventory.get("status") == "complete" and inventory.get("channel_id") == channel_id
            and inventory.get("channel_verified") is True and inventory.get("filter_verified") is True
            and inventory.get("start_verified") is True and inventory.get("pagination_complete") is True and inventory.get("issues") == []
            and inventory.get("unparsed_rows") == [] and isinstance(rows, list)
            and type(inventory.get("pages_read")) is int and 1 <= inventory["pages_read"] <= MAX_PAGES
            and type(inventory.get("rows_seen")) is int and inventory["rows_seen"] == len(rows)
            and type(inventory.get("rows_parsed")) is int and inventory["rows_parsed"] == len(rows)
            and type(inventory.get("total_scheduled")) is int and inventory["total_scheduled"] == len(rows)
            and (videos is None or videos == rows))


def verified_empty_unlisted(dom, channel_id, *, content_type: str = "short"):
    """A missing scrape is ambiguous. Require the same explicit empty content filter twice."""
    import time
    if content_type not in {"short", "upload"}:
        return False
    driver = dom.driver
    handle = driver.current_window_handle
    page = driver.execute_script(SCHEDULED_PAGE_SCRIPT)
    if not isinstance(handle, str) or not handle or not isinstance(page, dict) or not _channel_matches(page, channel_id):
        return False
    chips = page.get("chip_texts")
    if (urlsplit(page["url"]).path != f"/channel/{channel_id}/videos/{content_type}"
            or not isinstance(chips, list) or len(chips) != 1 or not isinstance(chips[0], str)
            or " ".join(chips[0].casefold().split()) not in {"unlisted", "visibility: unlisted", "visibility unlisted"}
            or page.get("search_text") != "" or page.get("rows") != [] or page.get("loading") is not False
            or page.get("empty") is not True or page.get("native_filtered_empty") is not True
            or page.get("previous_page") is not None or page.get("next_page") is not None):
        return False
    time.sleep(.25)
    return (driver.current_window_handle == handle and driver.execute_script(SCHEDULED_PAGE_SCRIPT) == page
            and driver.current_window_handle == handle)


_VISIBILITY_SUBBADGES = frozenset({"18+ only", "age-restricted", "members only"})


def _visibility_cell_matches(schedule_text: object, visibility: str) -> bool:
    """Match a Studio Visibility cell against ``visibility``, allowing native audience sub-badges."""
    lines = [ln.strip().casefold() for ln in str(schedule_text or "").splitlines() if ln.strip()]
    if not lines or lines[0] != visibility.casefold():
        return False
    return len(lines) == 1 or (len(lines) == 2 and lines[1] in _VISIBILITY_SUBBADGES)


def _is_pending_upload_row(row: object, visibility: str = "unlisted") -> bool:
    """True for unprocessed 'Pending' or linkless aborted Studio upload rows under Unlisted."""
    if str(visibility or "").strip().casefold() != "unlisted" or not isinstance(row, dict):
        return False
    lines = [ln.strip().casefold() for ln in str(row.get("schedule_text") or "").splitlines() if ln.strip()]
    if lines == ["pending"]:
        return True
    return (
        row.get("video_id") == ""
        and not lines
        and not str(row.get("date_text") or "").strip()
        and row.get("publish_seconds") is None
        and isinstance(row.get("title"), str)
        and bool(row.get("title").strip())
    )


def collect_unlisted_title_inventory(
    dom, channel_id: str, title: str, *, max_pages: int = MAX_PAGES, content_type: str = "short"
) -> dict:
    """Complete exact-title selection under 012's rule, not lineage inference.

    Reuse the same native/list/filter/pagination snapshot as calendar reads.
    A partial scan never returns an executable subset or an older backlog.
    """
    return _collect_unlisted(dom, channel_id, title, max_pages=max_pages, all_shorts=False, content_type=content_type)


def collect_unlisted_inventory(
    dom, channel_id: str, *, max_pages: int = MAX_PAGES, should_stop=None, content_type: str = "short"
) -> dict:
    """Read every native Unlisted row for reconciliation. Partial pages authorize nothing."""
    return _collect_unlisted(dom, channel_id, None, max_pages=max_pages, all_shorts=True,
                             should_stop=should_stop, content_type=content_type)


def _collect_unlisted(dom, channel_id, title, *, max_pages, all_shorts, should_stop=None, content_type="short"):
    from modules.infrastructure.foundups_selenium.src.youtube_verification import VerificationHandoff
    result = {'complete': False, 'video_ids': [], 'reason': 'inventory_unverified',
              'selection_basis': 'operator_title_rule', 'channel_id': channel_id,
              'diagnostics': {'pages_read': 0, 'rows_seen': 0}}
    if all_shorts:
        result['selection_basis'] = 'all_unlisted_shorts' if content_type == 'short' else 'all_unlisted_uploads'
    if content_type not in {'short', 'upload'}:
        result['reason'] = 'invalid_content_type'
        return result
    if ((not all_shorts and (not isinstance(title, str) or not title.strip() or len(title) > 100))
            or type(max_pages) is not int or not 1 <= max_pages <= MAX_PAGES):
        result['reason'] = 'invalid_title_selection'
        return result
    seen, selected, videos = set(), [], []
    for page_number in range(1, max_pages + 1):
        if should_stop and should_stop():
            return dict(result, reason='stopped')
        phase = 'snapshot'
        try:
            page = dom.driver.execute_script(SCHEDULED_PAGE_SCRIPT)
            if not isinstance(page, dict):
                result['reason'] = 'page_snapshot_invalid'
                return result
            if (
                page_number == 1
                and page.get('native_filtered_empty') is True
                and page.get('empty') is True
                and not (page.get('rows') or ())
                and page.get('previous_page') is None
                and page.get('next_page') is None
            ):
                import time
                first_handle = getattr(dom.driver, 'current_window_handle', None)
                time.sleep(0.25)
                if (
                    isinstance(first_handle, str)
                    and bool(first_handle)
                    and dom.driver.current_window_handle == first_handle
                    and dom.driver.execute_script(SCHEDULED_PAGE_SCRIPT) == page
                    and dom.driver.current_window_handle == first_handle
                ):
                    page = dict(page, previous_page=False, next_page=False)
            # Content-free observations help diagnose a real page without copying
            # channel/video identifiers, titles, search input or native page text.
            diagnostics = result['diagnostics']
            diagnostics.update(pages_read=page_number,
                list_present=page.get('list_present') is True,
                filter_present=page.get('filter_present') is True,
                native_channel_present=isinstance(page.get('channel_id'), str),
                channel_matches=_channel_matches(page, channel_id),
                shorts_route=urlsplit(page.get('url', '')).path == f'/channel/{channel_id}/videos/{content_type}',
                loading=page.get('loading') is not False,
                search_present=bool(page.get('search_text')),
                previous_page=page.get('previous_page') if type(page.get('previous_page')) is bool else None,
                next_page=page.get('next_page') if type(page.get('next_page')) is bool else None,
                chip_count=len(page['chip_texts']) if isinstance(page.get('chip_texts'), list) else None,
                row_count=len(page['rows']) if isinstance(page.get('rows'), list) else None,
                explicit_empty=page.get('empty') is True)
            diagnostics.update(next_control_native_id=page.get('next_control_native_id') is True,
                               next_control_legacy_button=page.get('next_control_legacy_button') is True)
            for valid, reason in (
                (diagnostics['channel_matches'], 'receiving_channel_unverified'),
                (diagnostics['shorts_route'], 'shorts_route_unverified'),
                (not diagnostics['loading'], 'page_loading'),
                (not diagnostics['search_present'], 'unexpected_search_filter'),
                (page.get('previous_page') is (page_number != 1), 'pagination_position_unverified'),
            ):
                if not valid:
                    result['reason'] = reason
                    return result
            chips = page.get('chip_texts')
            if (not isinstance(chips, list) or len(chips) != 1
                    or ' '.join(str(chips[0]).casefold().split()) not in
                    {'unlisted', 'visibility: unlisted', 'visibility unlisted'}):
                result['reason'] = 'unlisted_filter_unverified'
                return result
            rows = page.get('rows')
            if (not isinstance(rows, list) or len(rows) > 1000
                    or (not rows and page.get('empty') is not True)):
                result['reason'] = 'page_rows_unqualified'
                return result
            diagnostics['rows_seen'] += len(rows)
            for row in rows:
                if (
                    all_shorts
                    and content_type == 'upload'
                    and isinstance(row, dict)
                    and _is_pending_upload_row(row, 'unlisted')
                ):
                    draft_key = row.get('video_id') or f"draft:{row.get('title', '').strip()}"
                    if draft_key in seen or (row.get('video_id') and not _VIDEO_ID.fullmatch(row['video_id'])):
                        result['reason'] = 'unlisted_row_unqualified'
                        return result
                    seen.add(draft_key)
                    continue
                if (not isinstance(row, dict) or not isinstance(row.get('video_id'), str)
                        or not _VIDEO_ID.fullmatch(row['video_id']) or row['video_id'] in seen
                        or not isinstance(row.get('title'), str)):
                    result['reason'] = 'unlisted_row_unqualified'
                    return result
                if all_shorts and _is_pending_upload_row(row, 'unlisted'):
                    seen.add(row['video_id'])
                    continue
                if not _visibility_cell_matches(row.get('schedule_text', ''), 'unlisted'):
                    result['reason'] = 'unlisted_row_unqualified'
                    return result
                seen.add(row['video_id'])
                if all_shorts or row['title'] == title:
                    selected.append(row['video_id'])
                    videos.append(row)
            if page.get('next_page') is False:
                if all_shorts:
                    return dict(result, complete=True, videos=videos, video_ids=selected, reason='observed')
                return {**result, 'complete': True, 'video_ids': selected,
                        'reason': 'matched' if selected else 'no_matching_shorts'}
            if page.get('next_page') is not True or not rows:
                result['reason'] = 'pagination_unverified'
                return result
            phase = 'pagination'
            dom.click_next_page(expected_page=page)
        except VerificationHandoff:
            raise
        except Exception as exc:
            result['reason'] = 'pagination_failed' if phase == 'pagination' else 'inventory_read_failed'
            result['diagnostics']['failure_type'] = (type(exc).__name__ if type(exc).__name__ in
                {'TimeoutException', 'NoSuchElementException', 'StaleElementReferenceException',
                 'WebDriverException', 'RuntimeError', 'ValueError', 'TypeError', 'KeyError', 'AttributeError'}
                else 'other')
            return result
    result['reason'] = 'pagination_limit'
    return result


_PUBLIC_PAGE_SCRIPT = _SHADOW_QUERY_SCRIPT + r"""
const list = first(document, 'ytcp-video-section-content#video-list, ytcp-video-section-content');
const rows = all(list, 'ytcp-video-row').filter(visible);
const filter = first(document, 'ytcp-video-filter');
const chips = all(filter, 'ytcp-chip').filter(visible);
const footer = first(document, 'ytcp-table-footer') || document;
const next = first(footer, "button[aria-label='Navigate to the next page'], #navigate-after");
const previous = first(footer, "button[aria-label='Navigate to the previous page'], #navigate-before");
const nativeLocations = [
    window.ytcfg && typeof window.ytcfg.get === 'function' ? window.ytcfg.get('CHANNEL_ID') : null,
    window.yt && window.yt.config_ ? window.yt.config_.CHANNEL_ID : null
];
const nativeIds = Array.from(new Set(nativeLocations.filter(value => typeof value === 'string' && value.length > 0)));
const text = list ? (list.innerText || '') : '';
const loading = all(list, '[aria-busy="true"], tp-yt-paper-spinner[active]').some(visible);
return {
    channel_id: nativeIds.length === 1 ? nativeIds[0] : null,
    url: window.location.href,
    chip_texts: chips.map(el => (el.innerText || el.textContent || '').trim()),
    search_text: (first(filter, 'input#text-input') || {}).value || '',
    loading: loading,
    empty: rows.length === 0 && !!list && /(^|\n)\s*(No videos found|No matching videos|No content available|No videos)\s*(\n|$)/i.test(text),
    next_page: next && visible(next) ? !(next.disabled || next.hasAttribute('disabled') || next.getAttribute('aria-disabled') === 'true') : False,
    previous_page: previous && visible(previous) ? !(previous.disabled || previous.hasAttribute('disabled') || previous.getAttribute('aria-disabled') === 'true') : False,
    rows: rows.map(row => {
        const link = first(row, 'a#video-title, a[href*="/video/"]');
        const href = link ? link.getAttribute('href') || '' : '';
        const match = href.match(/\/video\/([^/?]+)/);
        const visibility = first(row, '.cell-body.tablecell-visibility, .tablecell-visibility');
        const date = first(row, 'div.tablecell-date');
        const views = first(row, 'div.tablecell-views, .cell-body.tablecell-views');
        const restrictions = first(row, 'div.tablecell-restrictions, .cell-body.tablecell-restrictions');
        const desc = first(row, '#description, .description, div.description');
        return {
            video_id: match ? match[1] : '',
            title: link ? (link.textContent || '').trim() : '',
            description_text: desc ? (desc.innerText || desc.textContent || '').trim() : '',
            schedule_text: visibility ? (visibility.innerText || visibility.textContent || '').trim() : '',
            date_text: date ? (date.innerText || date.textContent || '').trim() : '',
            date_label: date ? [date.getAttribute('aria-label'), date.getAttribute('title')].filter(Boolean).join('\n') : '',
            views_text: views ? (views.innerText || views.textContent || '').trim() : '',
            restrictions_text: restrictions ? (restrictions.innerText || restrictions.textContent || '').trim() : ''
        };
    })
};
""".replace("False", "false")


def collect_public_inventory(
    dom, channel_id: str, *, max_pages: int = MAX_PAGES, should_stop=None, content_type: str = "short"
) -> dict:
    """Read native Public rows (with views & date cells) for channel-relative RSI cohort analysis."""
    result = {
        "complete": False,
        "videos": [],
        "video_ids": [],
        "reason": "inventory_unverified",
        "channel_id": channel_id,
    }
    if content_type not in {"short", "upload"} or type(max_pages) is not int or not 1 <= max_pages <= MAX_PAGES:
        result["reason"] = "invalid_request"
        return result
    seen = set()
    for page_number in range(1, max_pages + 1):
        if should_stop and should_stop():
            return dict(result, reason="stopped")
        try:
            page = dom.driver.execute_script(_PUBLIC_PAGE_SCRIPT)
            if not isinstance(page, dict) or not _channel_matches(page, channel_id):
                result["reason"] = "receiving_channel_unverified"
                return result
            if urlsplit(page.get("url", "")).path != f"/channel/{channel_id}/videos/{content_type}":
                result["reason"] = "content_route_unverified"
                return result
            chips = page.get("chip_texts")
            if (not isinstance(chips, list) or len(chips) != 1
                    or " ".join(str(chips[0]).casefold().split()) not in {"public", "visibility: public", "visibility public"}
                    or page.get("search_text") or page.get("loading") is not False):
                result["reason"] = "public_filter_unverified"
                return result
            rows = page.get("rows")
            if not isinstance(rows, list) or len(rows) > 1000 or (not rows and page.get("empty") is not True):
                result["reason"] = "page_rows_unqualified"
                return result
            for row in rows:
                vid = row.get("video_id") if isinstance(row, dict) else ""
                if not isinstance(vid, str) or not _VIDEO_ID.fullmatch(vid) or vid in seen:
                    result["reason"] = "public_row_unqualified"
                    return result
                if not _visibility_cell_matches(row.get("schedule_text", ""), "public"):
                    result["reason"] = "public_row_unqualified"
                    return result
                seen.add(vid)
                result["videos"].append(row)
                result["video_ids"].append(vid)
            if page.get("next_page") is not True:
                return dict(result, complete=True, reason="observed")
            dom.click_next_page()
        except VerificationHandoff:
            raise
        except Exception:
            result["reason"] = "inventory_read_failed"
            return result
    result["reason"] = "pagination_limit"
    return result
