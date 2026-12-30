# -*- coding: utf-8 -*-
"""Governed AntifaFM 300-song catalog discovery & non-repeating rotation ledger (S09A).

Discovers owned Suno/FFCPLN audio tracks in ``antifafm_broadcaster/data/suno_audio_cache``
and joins ``ffcpln_lyrics.db`` + ``lyrics_cache.db`` for track metadata and timed karaoke
lyrics without paid API calls or browser automation. Enforces ``RIGHTS_VERIFIED`` provenance
for 012-owned tracks and tracks per-format rotation so all ~300 songs are systematically
produced into videos before repeating.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
from typing import Any, Dict, List, Optional, Sequence, Tuple

from modules.infrastructure.shared_utilities.runtime_artifact_safety import (
    runtime_operation_lock,
)

from .media_signal_audit import probe_media_artifact

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_BROADCASTER_DATA = (
    REPO_ROOT / "modules" / "platform_integration" / "antifafm_broadcaster" / "data"
)
DEFAULT_AUDIO_CACHE_DIR = DEFAULT_BROADCASTER_DATA / "suno_audio_cache"
DEFAULT_FFCPLN_DB = DEFAULT_BROADCASTER_DATA / "ffcpln_lyrics.db"
DEFAULT_LYRICS_CACHE_DB = DEFAULT_BROADCASTER_DATA / "lyrics_cache.db"
DEFAULT_ROTATION_LEDGER = REPO_ROOT / "memory" / "video_lab" / "antifafm_song_rotation.json"
ALLOWED_FORMATS = {"lego_short", "lego_landscape", "clip_short", "clip_landscape"}


@dataclass(frozen=True)
class AntifaFMSongRecord:
    """Single rights-verified AntifaFM/Suno song ready for video assembly."""

    song_id: str
    title: str
    artist: str
    style: str
    audio_path: str
    duration_sec: float
    lyrics_text: str
    timed_lyrics: Tuple[Tuple[float, str], ...]
    lyric_source: str
    lyric_confidence: Optional[float]
    rights_state: str = "RIGHTS_VERIFIED"
    audio_rights_basis: str = "012_owned_suno_antifafm_catalog"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _norm_title_key(value: str) -> str:
    cleaned = re.sub(r"\((?:remastered|remix|v\d+[^)]*)\)", "", value or "", flags=re.I)
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()
    return cleaned


def _clean_lyric_lines(raw_text: str) -> List[str]:
    lines: List[str] = []
    for raw in (raw_text or "").splitlines():
        line = re.sub(r"\[[^\]]*\]", "", raw).strip()
        if not line or line.lower() in {"to clipboard", "instrumental"}:
            continue
        lines.append(line[:110])
    return lines


def _proportional_timed_lyrics(lines: Sequence[str], duration_sec: float) -> Tuple[Tuple[float, str], ...]:
    if not lines:
        return ()
    eff_dur = max(12.0, float(duration_sec or 120.0))
    start_floor = min(2.0, eff_dur * 0.05)
    usable = max(4.0, eff_dur - start_floor - 1.5)
    step = usable / float(len(lines))
    return tuple((round(start_floor + idx * step, 3), text) for idx, text in enumerate(lines))


def _load_ffcpln_db_rows(db_path: Path) -> Dict[str, Dict[str, Any]]:
    if not db_path.is_file():
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if {"song_lyrics_map", "unique_lyrics"} <= tables:
            rows = conn.execute(
                """
                SELECT m.song_id, m.title, m.artist, m.confidence, m.style, m.duration_sec, u.lyrics
                FROM song_lyrics_map m
                LEFT JOIN unique_lyrics u ON m.lyrics_hash = u.lyrics_hash
                """
            ).fetchall()
            for sid, title, artist, conf, style, dur, lyrics in rows:
                if not sid:
                    continue
                out[str(sid).strip()] = {
                    "title": str(title or "").strip(),
                    "artist": str(artist or "UnDaoDu").strip() or "UnDaoDu",
                    "confidence": float(conf) if isinstance(conf, (int, float)) else None,
                    "style": str(style or "").strip(),
                    "duration_sec": float(dur or 0.0),
                    "lyrics": str(lyrics or ""),
                }
    finally:
        conn.close()
    return out


def _load_ms_lyrics_cache(db_path: Path) -> Dict[str, Tuple[Tuple[float, str], ...]]:
    if not db_path.is_file():
        return {}
    by_norm_title: Dict[str, Tuple[Tuple[float, str], ...]] = {}
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "modules_lyrics_cache" not in tables:
            return {}
        rows = conn.execute(
            "SELECT title, lyrics_json FROM modules_lyrics_cache WHERE line_count > 0"
        ).fetchall()
        for title, raw_json in rows:
            key = _norm_title_key(str(title or ""))
            if not key or not raw_json:
                continue
            try:
                parsed = json.loads(raw_json)
            except ValueError:
                continue
            if not isinstance(parsed, list):
                continue
            cues: List[Tuple[float, str]] = []
            for item in parsed:
                if isinstance(item, (list, tuple)) and len(item) >= 2:
                    try:
                        sec = max(0.0, float(item[0]) / 1000.0)
                    except (TypeError, ValueError):
                        continue
                    txt = re.sub(r"\[[^\]]*\]", "", str(item[1] or "")).strip()
                    if txt:
                        cues.append((round(sec, 3), txt[:110]))
            if cues:
                cues.sort(key=lambda c: c[0])
                by_norm_title[key] = tuple(cues)
    finally:
        conn.close()
    return by_norm_title


def discover_antifafm_songs(
    *,
    audio_cache_dir: Optional[str | Path] = None,
    ffcpln_db_path: Optional[str | Path] = None,
    lyrics_cache_db_path: Optional[str | Path] = None,
    probe_missing_durations: bool = False,
) -> List[AntifaFMSongRecord]:
    """Return deterministic catalog of local rights-verified AntifaFM/Suno MP3s."""
    cache_dir = Path(audio_cache_dir or DEFAULT_AUDIO_CACHE_DIR).resolve()
    if not cache_dir.is_dir():
        return []
    ffcpln_map = _load_ffcpln_db_rows(Path(ffcpln_db_path or DEFAULT_FFCPLN_DB))
    ms_cache = _load_ms_lyrics_cache(Path(lyrics_cache_db_path or DEFAULT_LYRICS_CACHE_DB))

    records: List[AntifaFMSongRecord] = []
    for mp3_path in sorted(cache_dir.glob("*.mp3")):
        if not mp3_path.is_file() or mp3_path.stat().st_size <= 0:
            continue
        song_id = mp3_path.stem
        meta = ffcpln_map.get(song_id) or {}
        raw_title = str(meta.get("title") or "").strip()
        is_placeholder_title = not raw_title or raw_title.startswith("Song_")
        title = raw_title if raw_title else f"antifaFM Track {song_id[:8]}"
        artist = str(meta.get("artist") or "UnDaoDu").strip() or "UnDaoDu"
        style = str(meta.get("style") or "antifaFM Radio").strip()
        dur = float(meta.get("duration_sec") or 0.0)
        if dur <= 0.0 and probe_missing_durations:
            try:
                dur = float(probe_media_artifact(mp3_path).get("container_duration_sec") or 0.0)
            except Exception:
                dur = 0.0
        lyrics_text = str(meta.get("lyrics") or "").strip()
        norm_key = _norm_title_key(title) if not is_placeholder_title else ""
        ms_cues = ms_cache.get(norm_key) if norm_key else None

        if ms_cues:
            timed = ms_cues
            lyric_source = "whisper_stt_ms"
        else:
            lines = _clean_lyric_lines(lyrics_text)
            if lines:
                timed = _proportional_timed_lyrics(lines, dur if dur > 0 else 120.0)
                lyric_source = "ffcpln_lyrics_proportional"
            else:
                timed = ()
                lyric_source = "instrumental_or_untranscribed"

        records.append(
            AntifaFMSongRecord(
                song_id=song_id,
                title=title,
                artist=artist,
                style=style,
                audio_path=str(mp3_path),
                duration_sec=round(dur, 3),
                lyrics_text=lyrics_text,
                timed_lyrics=timed,
                lyric_source=lyric_source,
                lyric_confidence=meta.get("confidence"),
            )
        )

    def _rank(rec: AntifaFMSongRecord) -> Tuple[int, int, str, str]:
        src_rank = (
            0
            if rec.lyric_source == "whisper_stt_ms"
            else 1
            if rec.lyric_source == "ffcpln_lyrics_proportional"
            else 2
        )
        placeholder_rank = 1 if rec.title.startswith(("Song_", "antifaFM Track ")) else 0
        return (src_rank, placeholder_rank, rec.title.casefold(), rec.song_id)

    records.sort(key=_rank)
    return records


class AntifaFMSongRotationLedger:
    """Durable non-repeating rotation ledger across the ~300-song AntifaFM catalog."""

    def __init__(self, path: Optional[str | Path] = None) -> None:
        self.path = Path(path or DEFAULT_ROTATION_LEDGER).resolve()
        self._lock_id = os.path.normcase(str(self.path))

    def _read_unlocked(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"version": 1, "epoch": 1, "produced": {}}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("produced"), dict):
            raise ValueError("corrupt_antifafm_song_rotation_ledger")
        return data

    def _write_unlocked(self, state: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        raw = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode("utf-8")
        tmp = self.path.with_suffix(f"{self.path.suffix}.tmp")
        with tmp.open("wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        tmp.replace(self.path)

    def select_next_song(
        self,
        songs: Sequence[AntifaFMSongRecord],
        *,
        format_kind: str = "lego_short",
        allow_epoch_rollover: bool = True,
    ) -> AntifaFMSongRecord:
        if format_kind not in ALLOWED_FORMATS:
            raise ValueError(f"Unsupported format_kind: {format_kind}")
        if not songs:
            raise ValueError("Song catalog is empty")
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            epoch = int(state.get("epoch") or 1)
            produced_for_fmt = state["produced"].get(format_kind) or {}
            for song in songs:
                entry = produced_for_fmt.get(song.song_id)
                if not isinstance(entry, dict) or int(entry.get("epoch") or 0) < epoch:
                    return song
            if not allow_epoch_rollover:
                raise StopIteration(f"All {len(songs)} catalog songs produced in epoch {epoch} for {format_kind}")
            state["epoch"] = epoch + 1
            self._write_unlocked(state)
            return songs[0]

    def record_production(
        self,
        *,
        song_id: str,
        format_kind: str,
        output_video_sha256: str,
        output_path: str | Path,
        youtube_video_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if format_kind not in ALLOWED_FORMATS:
            raise ValueError(f"Unsupported format_kind: {format_kind}")
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            epoch = int(state.get("epoch") or 1)
            bucket = dict(state["produced"].get(format_kind) or {})
            receipt = {
                "song_id": song_id,
                "format_kind": format_kind,
                "epoch": epoch,
                "output_video_sha256": output_video_sha256,
                "output_filename": Path(output_path).name,
                "youtube_video_id": youtube_video_id,
                "recorded_at": _utc_now(),
            }
            bucket[song_id] = receipt
            state["produced"][format_kind] = bucket
            self._write_unlocked(state)
            return receipt
