# -*- coding: utf-8 -*-
"""Declarative Video Lab daily content feeder policy, candidate selector & lineage ledger (S09B).

Resolves per-channel daily content generation strategy strictly from declarative config
(``config/video_lab_feeder_policy.json`` + optional registry ``video_lab`` block), with zero
hardcoded channel exclusions in Python. Tracks 1/day per-channel mint quotas and segment/song
lineage deduplication in ``memory/video_lab/daily_feeder_ledger.json``.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import pytz

from modules.communication.headless_video_orchestrator.src.antifafm_song_catalog import (
    AntifaFMSongRotationLedger,
    discover_antifafm_songs,
)
from modules.communication.headless_video_orchestrator.src.historical_emergence import (
    build_digestion_candidates_from_index,
    validate_historical_sequence_manifest,
)
from modules.infrastructure.shared_utilities.runtime_artifact_safety import (
    runtime_operation_lock,
)

from .cutaway_clip_classifier import CutawayClipsInventory, load_cutaway_policy

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_POLICY_PATH = Path(__file__).resolve().parent.parent / "config" / "video_lab_feeder_policy.json"
DEFAULT_FEEDER_LEDGER = REPO_ROOT / "memory" / "video_lab" / "daily_feeder_ledger.json"
DEFAULT_INDEX_ROOT = REPO_ROOT / "memory" / "video_index"
DEFAULT_VIDEO_CACHE_DIR = REPO_ROOT / "memory" / "video_cache"
DEFAULT_MALL_CATALOG = REPO_ROOT / "public" / "member" / "mall-video-catalog.json"
_VID_RE = re.compile(r"^[\w-]{11}$", re.ASCII)


def load_feeder_policy(policy_path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Load declarative ``video_lab_feeder_policy.v1`` configuration."""
    p = Path(policy_path) if policy_path is not None else DEFAULT_POLICY_PATH
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != "video_lab_feeder_policy.v1":
        raise ValueError(f"Invalid video_lab_feeder_policy schema at {p}")
    return data


def resolve_channel_feeder_profile(
    channel_entry: Mapping[str, Any],
    *,
    policy: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Resolve effective feeder profile for ``channel_entry`` without hardcoded channel names."""
    pol = dict(policy) if isinstance(policy, Mapping) else load_feeder_policy()
    defaults = dict(pol.get("defaults") or {})
    ch_key = str(channel_entry.get("key") or "").strip().lower()
    ch_pol = dict(((pol.get("channels") or {}).get(ch_key)) or {})
    reg_override = dict(channel_entry.get("video_lab") or {}) if isinstance(channel_entry.get("video_lab"), Mapping) else {}

    merged: Dict[str, Any] = {**defaults, **ch_pol, **reg_override}
    merged["channel_key"] = ch_key
    merged["channel_id"] = str(channel_entry.get("id") or "").strip()
    merged["timezone"] = str(channel_entry.get("timezone") or "UTC").strip() or "UTC"
    merged["enabled"] = bool(merged.get("enabled", False))
    merged["max_per_day"] = max(1, int(merged.get("max_per_day", 1) or 1))
    merged["min_unlisted_buffer"] = max(0, int(merged.get("min_unlisted_buffer", 3) or 0))
    merged["max_unlisted_backlog"] = max(1, int(merged.get("max_unlisted_backlog", 12) or 12))
    merged["max_failures_per_day"] = max(1, int(merged.get("max_failures_per_day", 3) or 3))
    merged["failure_backoff_base_sec"] = max(60, int(merged.get("failure_backoff_base_sec", 1800) or 1800))
    merged["min_free_disk_gb"] = max(0.0, float(merged.get("min_free_disk_gb", 8.0) or 0.0))

    made_for_kids = (channel_entry.get("shorts") or {}).get("made_for_kids") if isinstance(channel_entry.get("shorts"), Mapping) else None
    if made_for_kids is True and merged.get("allow_kids_lane") is not True:
        merged["enabled"] = False
        merged["reason"] = str(merged.get("reason") or "made_for_kids_requires_explicit_kids_lane")
    return merged


def _local_day_key(channel_tz: str, now_utc: Optional[datetime] = None) -> str:
    ref = now_utc.astimezone(timezone.utc) if isinstance(now_utc, datetime) and now_utc.tzinfo else (now_utc.replace(tzinfo=timezone.utc) if isinstance(now_utc, datetime) else datetime.now(timezone.utc))
    try:
        return ref.astimezone(pytz.timezone(channel_tz or "UTC")).strftime("%Y-%m-%d")
    except Exception:
        return ref.astimezone(pytz.UTC).strftime("%Y-%m-%d")


class DailyFeederLedger:
    """Durable 1/day per-channel mint quota & segment/song lineage deduplication ledger."""

    def __init__(self, path: Optional[str | Path] = None) -> None:
        self.path = Path(path or DEFAULT_FEEDER_LEDGER).resolve()
        self._lock_id = os.path.normcase(str(self.path))

    def _read_unlocked(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"version": 1, "channels": {}}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("channels"), dict):
            raise ValueError("corrupt_daily_feeder_ledger")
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

    def can_mint_today(self, channel_key: str, *, max_per_day: int = 1, channel_tz: str = "UTC", now_utc: Optional[datetime] = None) -> Tuple[bool, int, str]:
        day_key, key = _local_day_key(channel_tz, now_utc), str(channel_key or "").strip().lower()
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            ch = self._read_unlocked()["channels"].get(key) or {}
            cnt = sum(1 for r in (ch.get("history") or ()) if isinstance(r, dict) and r.get("day_key") == day_key and r.get("status") != "failed")
        return (cnt < max(1, int(max_per_day)), cnt, day_key)

    def is_lineage_consumed(self, channel_key: str, lineage_key: str) -> bool:
        key = str(channel_key or "").strip().lower()
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            return lineage_key in ((self._read_unlocked()["channels"].get(key) or {}).get("consumed_lineages") or {})

    def unscheduled_mint_count(self, channel_key: str) -> int:
        key = str(channel_key or "").strip().lower()
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            hist = ((self._read_unlocked()["channels"].get(key) or {}).get("history")) or ()
            return sum(1 for r in hist if isinstance(r, dict) and r.get("status") == "uploaded_unlisted")

    def known_output_sha256s(self) -> Tuple[str, ...]:
        shas: List[str] = []
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            for ch in (self._read_unlocked()["channels"] or {}).values():
                for row in ((ch.get("history") or ()) if isinstance(ch, dict) else ()):
                    sha = str((row or {}).get("output_video_sha256") or "").strip().lower()
                    if sha and sha not in shas:
                        shas.append(sha)
        return tuple(shas)

    def is_in_failure_backoff(
        self, channel_key: str, *, max_failures_per_day: int = 3, channel_tz: str = "UTC", now_utc: Optional[datetime] = None
    ) -> Tuple[bool, Optional[str]]:
        key, day_key = str(channel_key or "").strip().lower(), _local_day_key(channel_tz, now_utc)
        now_ts = (now_utc or datetime.now(timezone.utc)).timestamp()
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            brk = ((self._read_unlocked()["channels"].get(key) or {}).get("breaker")) or {}
        if brk.get("day_key") == day_key and int(brk.get("failures_today") or 0) >= max(1, int(max_failures_per_day)):
            return (True, "daily_failure_cap_reached")
        if float(brk.get("cooldown_until_ts") or 0.0) > now_ts:
            return (True, "failure_backoff_active")
        return (False, None)

    def record_failure(
        self, channel_key: str, *, error: str, base_backoff_sec: int = 1800,
        channel_tz: str = "UTC", now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        key, day_key = str(channel_key or "").strip().lower(), _local_day_key(channel_tz, now_utc)
        ref = now_utc or datetime.now(timezone.utc)
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            ch = dict(state["channels"].get(key) or {"consumed_lineages": {}, "history": []})
            prev = dict(ch.get("breaker") or {})
            consec = int(prev.get("consecutive_failures") or 0) + 1
            today_cnt = (int(prev.get("failures_today") or 0) + 1) if prev.get("day_key") == day_key else 1
            cooldown_s = min(21600, max(60, int(base_backoff_sec)) * (2 ** min(4, consec - 1)))
            brk = {
                "day_key": day_key, "failures_today": today_cnt, "consecutive_failures": consec,
                "cooldown_until_ts": round(ref.timestamp() + cooldown_s, 3),
                "last_error": str(error)[:240], "recorded_at": ref.isoformat(),
            }
            state["channels"][key] = {**ch, "breaker": brk}
            self._write_unlocked(state)
            return brk

    def record_mint(
        self, channel_key: str, *, lineage_key: str, job_id: str, strategy: str, source_id: str,
        output_video_sha256: str, output_path: str | Path, content_type: str = "short",
        youtube_video_id: Optional[str] = None, status: str = "staged_local",
        channel_tz: str = "UTC", now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        key, day_key = str(channel_key or "").strip().lower(), _local_day_key(channel_tz, now_utc)
        now_iso = (now_utc or datetime.now(timezone.utc)).isoformat()
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            ch = dict(state["channels"].get(key) or {"consumed_lineages": {}, "history": []})
            consumed, hist = dict(ch.get("consumed_lineages") or {}), list(ch.get("history") or [])
            receipt = {
                "job_id": job_id, "channel_key": key, "day_key": day_key, "lineage_key": lineage_key,
                "strategy": strategy, "source_id": source_id, "content_type": content_type,
                "output_video_sha256": output_video_sha256, "output_filename": Path(output_path).name,
                "youtube_video_id": youtube_video_id, "status": status, "recorded_at": now_iso,
            }
            consumed[lineage_key] = receipt
            hist.append(receipt)
            ch.pop("breaker", None)
            state["channels"][key] = {**ch, "consumed_lineages": consumed, "history": hist[-365:]}
            self._write_unlocked(state)
            return receipt


def _clean_index_title(raw_title: str, index_doc: Optional[Mapping[str, Any]], vid: str) -> str:
    if isinstance(index_doc, Mapping):
        raw_ans = (index_doc.get("gemini_summary") or {}).get("ask_response")
        if isinstance(raw_ans, str) and raw_ans.strip().startswith("{"):
            try:
                sug = str(json.loads(raw_ans).get("suggested_title") or "").strip()
                if len(sug) >= 10:
                    return " ".join(sug.split())
            except ValueError:
                pass
    lines = [ln.strip() for ln in (raw_title or "").splitlines() if ln.strip() and ln.strip().lower() not in {"title (required)", "a/b testing", "description", "suggested hashtags"}]
    cleaned = re.sub(r"(?i)^highlights?\s+\d{1,2}:\d{2}(?::\d{2})?\s*[-–—]\s*\d{1,2}:\d{2}(?::\d{2})?\s+from\s+", "", " ".join(lines)).strip()
    return cleaned if cleaned else f"Archive Cut {vid}"


def _text_blob_for_video(title: str, index_doc: Optional[Mapping[str, Any]]) -> str:
    parts = [title or ""]
    if isinstance(index_doc, Mapping):
        parts.append(str(index_doc.get("title") or ""))
        for t in ((index_doc.get("metadata") or {}).get("topics") or ()):
            parts.append(str(t))
        raw_ans = ((index_doc.get("gemini_summary") or {}).get("ask_response"))
        if isinstance(raw_ans, str):
            parts.append(raw_ans)
    return " ".join(parts).lower()


def _matches_any_keyword(blob: str, keywords: Sequence[str]) -> List[str]:
    low = blob.lower()
    return [kw for kw in keywords if kw and kw.lower() in low]


def _load_mall_catalog_by_lane(catalog_path: Path) -> Dict[str, List[Dict[str, Any]]]:
    if not catalog_path.is_file():
        return {}
    try:
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: Dict[str, List[Dict[str, Any]]] = {}
    for lane in (raw if isinstance(raw, list) else ()):
        if isinstance(lane, dict) and lane.get("foundup_id") and isinstance(lane.get("videos"), list):
            out[str(lane["foundup_id"]).strip().lower()] = [
                v for v in lane["videos"] if isinstance(v, dict) and _VID_RE.fullmatch(str(v.get("video_id") or ""))
            ]
    return out


def _candidate_windows_for_video(
    vid: str,
    title: str,
    duration_sec: float,
    index_doc: Optional[Mapping[str, Any]],
    target_dur: float,
    *,
    content_type: str = "short",
    upload_window_span_sec: float = 600.0,
) -> List[Tuple[float, float, str]]:
    eff_total = max(target_dur, float(duration_sec or 180.0))
    if content_type == "upload":
        win_span = max(90.0, float(upload_window_span_sec or 600.0))
        if eff_total <= win_span * 1.25:
            return [(0.0, round(eff_total, 3), title or f"0102 Archive Mashup {vid}")]
        wins_up: List[Tuple[float, float, str]] = []
        if isinstance(index_doc, Mapping):
            try:
                dig = build_digestion_candidates_from_index(
                    index_doc, source_video_id=vid, total_duration_sec=eff_total, short_target_sec=min(60.0, target_dur)
                )
                for act in (dig.get("longform_acts") or dig.get("short_candidates") or ()):
                    st_a = max(0.0, float(act["start_sec"]))
                    end_a = min(eff_total, max(float(act["end_sec"]), st_a + win_span))
                    if end_a - st_a >= 45.0:
                        wins_up.append((round(st_a, 3), round(end_a, 3), str(act.get("topic") or title)))
            except Exception:
                pass
        cursor = 0.0
        part_num = 1
        while cursor + 60.0 < eff_total:
            w_end = round(min(eff_total, cursor + win_span), 3)
            label = title if part_num == 1 else f"{title} (Part {part_num})"
            wins_up.append((round(cursor, 3), w_end, label))
            cursor = w_end
            part_num += 1
        return wins_up or [(0.0, round(min(eff_total, win_span), 3), title or f"0102 Archive Mashup {vid}")]

    if isinstance(index_doc, Mapping):
        try:
            dig = build_digestion_candidates_from_index(
                index_doc, source_video_id=vid, total_duration_sec=eff_total, short_target_sec=target_dur
            )
            wins = [
                (float(c["start_sec"]), float(c["end_sec"]), str(c.get("topic") or title))
                for c in (dig.get("short_candidates") or ())
                if float(c["end_sec"]) - float(c["start_sec"]) >= 8.0
            ]
            if wins:
                return wins
        except Exception:
            pass
    end_s = round(min(eff_total, max(12.0, target_dur)), 3)
    return [(0.0, end_s, title or f"Archive Cut {vid}")]


def discover_channel_mint_candidate(
    channel_entry: Mapping[str, Any],
    *,
    policy: Optional[Mapping[str, Any]] = None,
    ledger: Optional[DailyFeederLedger] = None,
    index_root: Optional[str | Path] = None,
    video_cache_dir: Optional[str | Path] = None,
    catalog_path: Optional[str | Path] = None,
    song_data_root: Optional[str | Path] = None,
    song_rotation_ledger_path: Optional[str | Path] = None,
    cutaway_inventory_path: Optional[str | Path] = None,
) -> Optional[Dict[str, Any]]:
    """Select the next non-repeating daily content candidate for ``channel_entry``."""
    profile = resolve_channel_feeder_profile(channel_entry, policy=policy)
    if not profile["enabled"]:
        return None
    ch_key = profile["channel_key"]
    strategy = str(profile.get("source_strategy") or "").strip()
    led = ledger or DailyFeederLedger()
    eff_content_type = str(profile.get("content_type") or "short").strip().lower()
    target_dur = float(
        profile.get("upload_target_duration_sec" if eff_content_type == "upload" else "short_target_duration_sec")
        or (180.0 if eff_content_type == "upload" else 48.0)
    )
    upload_win_span = float(profile.get("upload_window_span_sec") or max(target_dur * 2.5, 600.0))

    if strategy == "antifafm_song_catalog":
        s_kw: Dict[str, Any] = {"probe_missing_durations": False}
        if song_data_root is not None:
            s_root = Path(song_data_root)
            s_kw.update(
                audio_cache_dir=s_root / "suno_audio_cache",
                ffcpln_db_path=s_root / "ffcpln_lyrics.db",
                lyrics_cache_db_path=s_root / "lyrics_cache.db",
            )
        songs = discover_antifafm_songs(**s_kw)
        if not songs:
            return None
        rot = AntifaFMSongRotationLedger(song_rotation_ledger_path)
        song = rot.select_next_song(songs, format_kind="lego_short", allow_epoch_rollover=True)
        lineage = f"song:{song.song_id}:lego_short"
        if led.is_lineage_consumed(ch_key, lineage):
            for alt in songs:
                alt_lin = f"song:{alt.song_id}:lego_short"
                if not led.is_lineage_consumed(ch_key, alt_lin):
                    song, lineage = alt, alt_lin
                    break
        return {
            "strategy": strategy, "target_channel_key": ch_key, "target_channel_id": profile["channel_id"],
            "source_channel_key": ch_key, "source_id": song.song_id, "lineage_key": lineage,
            "title_seed": f"{song.title} — {song.artist}", "topic_tags": [song.style or "antifaFM", " LEGO Music Video"],
            "visual_mode": str(profile.get("default_visual_mode") or "lego_stepped"),
            "pc_media_ready": Path(song.audio_path).is_file(), "media_path": song.audio_path,
            "start_sec": 0.0, "end_sec": target_dur, "content_type": str(profile.get("content_type") or "short"),
            "song_record": song,
        }

    idx_dir = Path(index_root) if index_root is not None else DEFAULT_INDEX_ROOT
    cache_dir = Path(video_cache_dir) if video_cache_dir is not None else DEFAULT_VIDEO_CACHE_DIR
    cat_file = Path(catalog_path) if catalog_path is not None else (
        REPO_ROOT / str(profile.get("catalog_path") or "public/member/mall-video-catalog.json")
    )
    mall_by_lane = _load_mall_catalog_by_lane(cat_file)
    src_channels = [str(c).strip().lower() for c in (profile.get("source_channels") or [ch_key]) if str(c).strip()]
    kw_filter = [str(k).strip().lower() for k in (profile.get("topic_keywords") or ()) if str(k).strip()]
    sub_routes = list(profile.get("subchannel_topic_routes") or ())

    # Collect ordered (priority_tier, source_channel, video_id, title, duration_sec, index_doc, matched_tags)
    raw_pool: List[Tuple[int, str, str, str, float, Optional[Dict[str, Any]], List[str]]] = []
    seen_vids: set[Tuple[str, str]] = set()

    if strategy == "historical_emergence_and_archive":
        hist_rel = profile.get("historical_manifest") or "memory/video_lab/historical_emergence_targets.json"
        hist_p = Path(hist_rel) if Path(str(hist_rel)).is_absolute() else (REPO_ROOT / str(hist_rel))
        if not hist_p.is_file() and (cache_dir.parent / "video_lab" / Path(str(hist_rel)).name).is_file():
            hist_p = cache_dir.parent / "video_lab" / Path(str(hist_rel)).name
        if hist_p.is_file():
            try:
                val = validate_historical_sequence_manifest(json.loads(hist_p.read_text(encoding="utf-8")))
                for rec in val["recordings"]:
                    vid = rec["video_id"]
                    jf = idx_dir / val["channel_key"] / f"{vid}.json"
                    idoc = json.loads(jf.read_text(encoding="utf-8")) if jf.is_file() else None
                    seen_vids.add((val["channel_key"], vid))
                    raw_pool.append((0, val["channel_key"], vid, _clean_index_title(rec["title"], idoc, vid), float(rec["duration_sec"] or 300.0), idoc, ["0102 Emergence"]))
            except Exception:
                pass

    top_cohort_rank: Dict[str, int] = {}
    if strategy == "top_view_cohort_highlights":
        for sc in src_channels:
            cf = idx_dir / sc / "_rsi_view_cohort.json"
            if cf.is_file():
                try:
                    cdata = json.loads(cf.read_text(encoding="utf-8"))
                    for rank_i, tvid in enumerate(cdata.get("top_video_ids") or ()):
                        if _VID_RE.fullmatch(str(tvid or "")):
                            top_cohort_rank[str(tvid)] = rank_i
                except (OSError, ValueError):
                    pass

    for sc in src_channels:
        sc_dir = idx_dir / sc
        if sc_dir.is_dir():
            for jf in sorted(sc_dir.glob("*.json")):
                if jf.name.startswith("_") or not _VID_RE.fullmatch(jf.stem):
                    continue
                vid = jf.stem
                if (sc, vid) in seen_vids:
                    continue
                try:
                    idoc = json.loads(jf.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if not isinstance(idoc, dict):
                    continue
                vtitle = _clean_index_title(str(idoc.get("title") or ""), idoc, vid)
                has_ask = (((idoc.get("metadata") or {}).get("provenance") or {}).get("provider") == "youtube_studio_ask")
                cam_pen = 45 if (len(vtitle) < 12 or re.match(r"^(?:dji|img|mov|vid|mvi)[\s_-]*\d+$", vtitle, re.I)) else 0
                base_tier = ((1 if has_ask else 25) if sc == ch_key else (2 if has_ask else 26)) + cam_pen
                tier = (top_cohort_rank[vid] if vid in top_cohort_rank else ((20 if has_ask else 50) + cam_pen)) if strategy == "top_view_cohort_highlights" else base_tier
                seen_vids.add((sc, vid))
                raw_pool.append((tier, sc, vid, vtitle, float(idoc.get("duration_sec") or 180.0), idoc, []))

        for cv in mall_by_lane.get(sc, ()):
            vid = str(cv["video_id"])
            if (sc, vid) in seen_vids:
                continue
            vtitle = str(cv.get("title") or vid).strip()
            dur = float(cv.get("duration_seconds") or 180.0)
            tier = top_cohort_rank.get(vid, 60) if strategy == "top_view_cohort_highlights" else (3 if sc == ch_key else 4)
            seen_vids.add((sc, vid))
            raw_pool.append((tier, sc, vid, vtitle, dur, None, []))

    # Prefer videos already cached in memory/video_cache/<vid>.mp4 so cuts execute immediately offline
    cut_pol = load_cutaway_policy(policy)
    cut_inv_ids = (
        CutawayClipsInventory(cutaway_inventory_path or cut_pol["inventory_path"]).cutaway_video_ids()
        if cut_pol["enabled"]
        else set()
    )
    min_primary_dur = float(cut_pol["min_standalone_upload_duration_sec"]) if cut_pol["enabled"] else 0.0
    scored_candidates: List[Tuple[int, int, Dict[str, Any]]] = []
    for order_i, (tier, sc, vid, vtitle, dur, idoc, base_tags) in enumerate(raw_pool):
        if vid in cut_inv_ids or (min_primary_dur > 0.0 and 0.0 < float(dur or 0.0) < min_primary_dur):
            continue
        blob = _text_blob_for_video(vtitle, idoc)
        routed_away = False
        for route in sub_routes:
            if isinstance(route, Mapping) and _matches_any_keyword(blob, route.get("topic_keywords") or ()):
                routed_away = True
                break
        if routed_away:
            continue
        matched_kws = base_tags
        if kw_filter:
            matched_kws = _matches_any_keyword(blob, kw_filter)
            if not matched_kws:
                continue
        pc_mp4 = cache_dir / f"{vid}.mp4"
        pc_ready = pc_mp4.is_file() and pc_mp4.stat().st_size > 0
        cap_files = sorted(cache_dir.glob(f"{vid}*.json3")) + sorted(cache_dir.glob(f"{vid}*.vtt"))
        cap_path = str(cap_files[0]) if cap_files else None
        for st_s, end_s, seg_topic in _candidate_windows_for_video(
            vid, vtitle, dur, idoc, target_dur, content_type=eff_content_type, upload_window_span_sec=upload_win_span,
        ):
            lin_prefix = "upload" if eff_content_type == "upload" else "clip"
            lineage = f"{lin_prefix}:{vid}:{int(round(st_s))}:{int(round(end_s))}"
            if led.is_lineage_consumed(ch_key, lineage):
                continue
            scored_candidates.append((
                0 if pc_ready else 1,
                tier * 10000 + order_i,
                {
                    "strategy": strategy, "target_channel_key": ch_key, "target_channel_id": profile["channel_id"],
                    "source_channel_key": sc, "source_id": vid, "lineage_key": lineage,
                    "title_seed": seg_topic or vtitle, "source_title": vtitle,
                    "topic_tags": list(dict.fromkeys(matched_kws or [ch_key]))[:5],
                    "pc_media_ready": pc_ready, "media_path": str(pc_mp4), "caption_path": cap_path,
                    "start_sec": st_s, "end_sec": end_s, "target_duration_sec": target_dur,
                    "strip_music": bool(profile.get("strip_music", True)), "content_type": eff_content_type,
                    "index_doc": idoc,
                },
            ))
            break

    if not scored_candidates:
        return None
    scored_candidates.sort(key=lambda r: (r[0], r[1]))
    return scored_candidates[0][2]
