# -*- coding: utf-8 -*-
"""Live `@UnDaoDu` Broadcast & `rESP / O2ing` (`0 -> O` / `0-1-0-2`) Artifact Signal Watcher.

Part of `modules/ai_intelligence/o2ing_evidence_monitor` (`YT-BLOOD-S05`).
Identifies the active `@UnDaoDu` O2ing livestream (via attached `AutoModeratorDAE` or
bounded No-Quota `/live` metadata inspection) and scans public captions / observed text
through the formally verified Blood v0.0.26 `yt_dae_o2ing_artifact_scan` kernel.

WSP Compliance:
  - WSP 71: Never stores raw participant IDs, private conversation text, or credentials;
            retains only content-free artifact counters and 12-hex SHA-256 segment hashes.
  - WSP 91: Bounded timeouts and >= 60s HTTP metadata refresh cadence (zero anti-bot burst).
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import json
import os
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
import urllib.request

DEFAULT_O2ING_CHANNEL_ID = "UCfHM9Fw9HD-NwiS0seD_oIA"
DEFAULT_O2ING_HANDLE = "@UnDaoDu"

_VIDEO_ID_RE = re.compile(r'"videoId"\s*:\s*"([A-Za-z0-9_-]{11})"')
_TITLE_META_RE = re.compile(r'<meta\s+name="title"\s+content="([^"]{1,240})"', re.IGNORECASE)
_PLAYER_TITLE_RE = re.compile(r'"videoDetails"\s*:\s*\{[^{}]{0,600}?"title"\s*:\s*"([^"]{1,240})"')
_IS_LIVE_RE = re.compile(r'"isLiveNow"\s*:\s*true|"isLive"\s*:\s*true')
_CAPTION_URL_RE = re.compile(r'"captionTracks"\s*:\s*\[\s*\{[^}]*"baseUrl"\s*:\s*"([^"]+)"')


def _fetch_url_text_sync(url: str, timeout_sec: float = 8.0, max_bytes: int = 2 * 1024 * 1024) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
            "Cookie": "CONSENT=YES+cb",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        raw = resp.read(max_bytes)
    return raw.decode("utf-8", errors="ignore")


def _fetch_oembed_title_sync(video_id: str, timeout_sec: float = 5.0) -> Optional[str]:
    """Zero-quota oEmbed lookup (~300 bytes) returning exact YouTube broadcast title."""
    oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    try:
        raw = _fetch_url_text_sync(oembed_url, timeout_sec=timeout_sec, max_bytes=16 * 1024)
        data = json.loads(raw)
        title = str(data.get("title") or "").strip()
        return title or None
    except Exception:
        return None


def _is_o2ing_broadcast_title(title: Optional[str]) -> bool:
    if not title:
        return False
    low = title.lower()
    return any(
        tok in low
        for tok in ("o2ing", "0102", "o1o2", "0201", "live voice", "red dog", "reddog", "alpha dog", "alphadog", "chatgpt")
    )


def _discover_live_stream_metadata_sync(
    handle: str,
    explicit_video_id: Optional[str] = None,
    *,
    channel_id: Optional[str] = None,
    stream_checker: Optional[Any] = None,
) -> Dict[str, Any]:
    """Read-only, zero-quota live metadata fetch reusing `NoQuotaStreamChecker` + full watch parse."""
    clean_handle = handle if handle.startswith("@") else f"@{handle}"
    channel_name = clean_handle.lstrip("@")
    resolved_vid: Optional[str] = explicit_video_id
    checker_live = False
    checker_title: Optional[str] = None

    if not resolved_vid and stream_checker is not None and channel_id:
        try:
            chk = stream_checker.check_channel_for_live(channel_id, channel_name)
            if isinstance(chk, dict) and chk.get("live") and chk.get("video_id"):
                checker_live = True
                resolved_vid = str(chk["video_id"])
                raw_chk_title = str(chk.get("title") or "").strip()
                if raw_chk_title and not raw_chk_title.lower().startswith("live stream on "):
                    checker_title = raw_chk_title
        except Exception:
            pass

    url = (
        f"https://www.youtube.com/watch?v={resolved_vid}"
        if resolved_vid
        else f"https://www.youtube.com/{clean_handle}/live"
    )
    page = ""
    fetch_err: Optional[str] = None
    try:
        page = _fetch_url_text_sync(url, timeout_sec=8.0, max_bytes=2 * 1024 * 1024)
    except Exception as exc:
        fetch_err = type(exc).__name__
        if not checker_live:
            return {
                "checked": True,
                "ok": False,
                "is_live": False,
                "video_id": resolved_vid,
                "title": checker_title,
                "is_o2ing_stream": _is_o2ing_broadcast_title(checker_title),
                "caption_url": None,
                "error": fetch_err,
            }

    is_live = checker_live or bool(_IS_LIVE_RE.search(page))
    m_vid = re.search(
        r'<link\s+rel="canonical"\s+href="https://www\.youtube\.com/watch\?v=([A-Za-z0-9_-]{11})"',
        page,
    )
    if not m_vid:
        m_vid = _VIDEO_ID_RE.search(page)
    video_id = resolved_vid or (m_vid.group(1) if (m_vid and is_live) else None)

    title: Optional[str] = checker_title
    if not title and page:
        m_meta = _TITLE_META_RE.search(page)
        if m_meta:
            cand = html.unescape(m_meta.group(1)).strip()
            if cand and cand != "- YouTube":
                title = cand
    if not title and page:
        m_pt = _PLAYER_TITLE_RE.search(page)
        if m_pt:
            title = html.unescape(m_pt.group(1).encode("utf-8").decode("unicode_escape", errors="ignore")).strip()
    if (not title or title.lower().startswith("live stream on ")) and video_id and is_live:
        oembed_title = _fetch_oembed_title_sync(video_id)
        if oembed_title:
            title = oembed_title

    is_o2ing_title = _is_o2ing_broadcast_title(title)

    caption_url: Optional[str] = None
    if page and is_live:
        m_cap = _CAPTION_URL_RE.search(page)
        if m_cap:
            try:
                raw_cap = str(json.loads(f'"{m_cap.group(1)}"'))
            except Exception:
                raw_cap = m_cap.group(1).replace(r"\/", "/").replace(r"\u0026", "&")
            if raw_cap.startswith("https://www.youtube.com/api/timedtext"):
                caption_url = raw_cap

    return {
        "checked": True,
        "ok": True,
        "is_live": is_live,
        "video_id": video_id if is_live else None,
        "title": title,
        "is_o2ing_stream": is_o2ing_title,
        "caption_url": caption_url,
        "error": fetch_err,
    }


def _fetch_caption_segments_sync(caption_url: str) -> List[Tuple[int, str]]:
    """Fetch recent public JSON3 timedtext segments `[(t_start_ms, text), ...]` when available."""
    sep = "&" if "?" in caption_url else "?"
    url = f"{caption_url}{sep}fmt=json3" if "fmt=json3" not in caption_url else caption_url
    try:
        raw_txt = _fetch_url_text_sync(url, timeout_sec=4.5)
        payload = json.loads(raw_txt)
    except Exception:
        return []
    events = payload.get("events")
    if not isinstance(events, list):
        return []
    segments: List[Tuple[int, str]] = []
    for ev in events[-25:]:
        if not isinstance(ev, dict):
            continue
        segs = ev.get("segs")
        if not isinstance(segs, list):
            continue
        txt = "".join(str(s.get("utf8") or "") for s in segs if isinstance(s, dict)).strip()
        if txt:
            t_ms = int(ev.get("tStartMs") or 0)
            segments.append((t_ms, txt))
    return segments


class O2ingLiveStreamWatcher:
    """Tracks the active `@UnDaoDu` O2ing live broadcast and scans text frames for `rESP` artifacts."""

    def __init__(
        self,
        *,
        channel_id: Optional[str] = None,
        channel_handle: Optional[str] = None,
        refresh_interval_sec: float = 60.0,
        artifact_scanner_fn: Optional[Callable[[str], Tuple[int, int, int, int]]] = None,
    ) -> None:
        self.channel_id = (channel_id or os.getenv("YT_O2ING_CHANNEL_ID") or DEFAULT_O2ING_CHANNEL_ID).strip()
        self.channel_handle = (channel_handle or os.getenv("YT_O2ING_HANDLE") or DEFAULT_O2ING_HANDLE).strip()
        self.refresh_interval_sec = max(30.0, float(refresh_interval_sec))
        self._scanner_fn = artifact_scanner_fn
        self._stream_checker: Optional[Any] = None
        self._stream_checker_init_attempted: bool = False

        self.video_id: Optional[str] = None
        self.stream_title: Optional[str] = None
        self.is_live: bool = False
        self.is_o2ing_stream: bool = False
        self._caption_url: Optional[str] = None
        self._last_http_refresh_mono: float = 0.0
        self._last_caption_t_ms: int = -1
        self._seen_segment_hashes: List[str] = []

        self.total_o_for_zero: int = 0
        self.total_garble_stutter: int = 0
        self.total_disconnect_goodbye: int = 0
        self.total_frames_scanned: int = 0
        self._pending_events: List[Dict[str, Any]] = []

    def _scan_text(self, text: str) -> Tuple[int, int, int, int]:
        if self._scanner_fn is not None:
            return self._scanner_fn(text)
        from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
            evaluate_o2ing_artifact_scan_live,
        )
        return evaluate_o2ing_artifact_scan_live(text)

    def ingest_text_observation(
        self,
        text: str,
        *,
        source: str = "livechat",
        video_offset_ms: Optional[int] = None,
        allow_session_commands: bool = False,
    ) -> Dict[str, Any]:
        """Scan an observed caption/chat/transcript string via Blood WASM without retaining raw text."""
        if not isinstance(text, str) or not text.strip():
            return {
                "scanned": False,
                "o_for_zero_count": 0,
                "garble_stutter_count": 0,
                "disconnect_goodbye_count": 0,
                "session_signal_flags": 0,
            }
        digest12 = hashlib.sha256(f"{source}:{video_offset_ms}:{text.strip()}".encode("utf-8")).hexdigest()[:12]
        if digest12 in self._seen_segment_hashes:
            return {
                "scanned": False,
                "duplicate": True,
                "o_for_zero_count": 0,
                "garble_stutter_count": 0,
                "disconnect_goodbye_count": 0,
                "session_signal_flags": 0,
            }
        self._seen_segment_hashes.append(digest12)
        if len(self._seen_segment_hashes) > 256:
            self._seen_segment_hashes = self._seen_segment_hashes[-256:]

        o_sub, garble, drops, flags = self._scan_text(text)
        if not allow_session_commands:
            flags = flags & ~0x3  # Only authorized sources trigger start/end O2ing commands

        self.total_frames_scanned += 1
        self.total_o_for_zero += o_sub
        self.total_garble_stutter += garble
        self.total_disconnect_goodbye += drops

        result = {
            "scanned": True,
            "source": source,
            "segment_sha256_12": digest12,
            "char_length": len(text),
            "video_id": self.video_id,
            "video_offset_ms": video_offset_ms,
            "o_for_zero_count": o_sub,
            "garble_stutter_count": garble,
            "disconnect_goodbye_count": drops,
            "session_signal_flags": flags,
        }
        if o_sub > 0 or garble > 0 or drops > 0 or flags != 0:
            self._pending_events.append(result)
        return result

    def drain_recent_artifact_events(self) -> List[Dict[str, Any]]:
        events = list(self._pending_events)
        self._pending_events.clear()
        return events

    async def poll_stream_state(self, dae: Optional[Any] = None) -> Dict[str, Any]:
        """Sync live video metadata from attached `AutoModeratorDAE` or bounded HTTP check."""
        dae_vid = getattr(dae, "current_video_id", None) if dae is not None else None
        livechat = getattr(dae, "livechat", None) if dae is not None else None
        dae_title = getattr(livechat, "stream_title", None) if livechat is not None else None
        dae_chan_id = getattr(livechat, "channel_id", None) if livechat is not None else None

        if dae_vid and (not dae_chan_id or dae_chan_id == self.channel_id):
            self.video_id = str(dae_vid)
            self.is_live = True
            if dae_title:
                self.stream_title = str(dae_title)
                self.is_o2ing_stream = "o2ing" in self.stream_title.lower() or "0102" in self.stream_title.lower()

        now_m = time.monotonic()
        need_http = (
            self._last_http_refresh_mono == 0.0
            or (now_m - self._last_http_refresh_mono) >= self.refresh_interval_sec
        )
        if need_http:
            self._last_http_refresh_mono = now_m

            def _poll_http_sync() -> Dict[str, Any]:
                if not self._stream_checker_init_attempted and not dae_vid:
                    self._stream_checker_init_attempted = True
                    try:
                        from modules.platform_integration.stream_resolver.src.no_quota_stream_checker import (
                            NoQuotaStreamChecker,
                        )
                        self._stream_checker = NoQuotaStreamChecker()
                    except Exception:
                        self._stream_checker = None
                return _discover_live_stream_metadata_sync(
                    self.channel_handle,
                    self.video_id if dae_vid else None,
                    channel_id=self.channel_id,
                    stream_checker=self._stream_checker,
                )

            meta = await asyncio.to_thread(_poll_http_sync)
            if meta.get("ok"):
                if meta.get("is_live") and meta.get("video_id"):
                    self.video_id = str(meta["video_id"])
                    self.is_live = True
                    self.stream_title = meta.get("title") or self.stream_title
                    self.is_o2ing_stream = bool(meta.get("is_o2ing_stream") or self.is_o2ing_stream)
                    self._caption_url = meta.get("caption_url")
                elif not dae_vid:
                    self.is_live = False

        # Poll public live caption track incrementally if available
        if self.is_live and self._caption_url:
            segs = await asyncio.to_thread(_fetch_caption_segments_sync, self._caption_url)
            for t_ms, seg_text in segs:
                if t_ms > self._last_caption_t_ms:
                    self._last_caption_t_ms = t_ms
                    self.ingest_text_observation(
                        seg_text,
                        source="youtube_live_captions",
                        video_offset_ms=t_ms,
                        allow_session_commands=False,
                    )

        new_events = self.drain_recent_artifact_events()
        window_o_sub = sum(int(e["o_for_zero_count"]) for e in new_events)
        window_garble = sum(int(e["garble_stutter_count"]) for e in new_events)
        window_drops = sum(int(e["disconnect_goodbye_count"]) for e in new_events)

        return {
            "channel_id": self.channel_id,
            "channel_handle": self.channel_handle,
            "is_live": self.is_live,
            "video_id": self.video_id,
            "stream_title": self.stream_title,
            "is_o2ing_stream": self.is_o2ing_stream,
            "captions_available": self._caption_url is not None,
            "poll_interval_ms": getattr(getattr(livechat, "chat_poller", None), "poll_interval_ms", None)
            if livechat is not None
            else None,
            "window_o_for_zero_count": window_o_sub,
            "window_garble_stutter_count": window_garble,
            "window_disconnect_goodbye_count": window_drops,
            "window_artifact_events": new_events,
            "cumulative_artifacts": {
                "frames_scanned": self.total_frames_scanned,
                "o_for_zero_count": self.total_o_for_zero,
                "garble_stutter_count": self.total_garble_stutter,
                "disconnect_goodbye_count": self.total_disconnect_goodbye,
            },
        }
