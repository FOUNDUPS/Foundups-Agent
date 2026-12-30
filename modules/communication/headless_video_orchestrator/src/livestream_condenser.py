# -*- coding: utf-8 -*-
"""Autonomous 2-pass livestream-to-condensed-upload pipeline (S06-CONDENSE).

Pass 1 (Macro Story & Rights Gate):
  - Verifies first-party channel ownership declaratively (zero hardcoded channel IDs) before download.
  - Fuses verbatim JSON3/SRT/Whisper captions (`local_archive_parsers.parse_json_file`) with acoustic
    music-vs-talk classification (`audio_content_classifier`) to strip music/chant blocks and TTS errors.
Pass 2 (Micro Hasan-Style Dead-Space Jump-Cutter & Studio Stage):
  - Cuts dead air / typing / waiting gaps >= `min_pause_cut_sec` (`0.42s`) with `breath_pad_sec` (`90ms`)
    natural breath padding and `30ms` audio micro-fades (`afade`).
  - Renders `1280x720` `16:9` 30fps H.264/AAC condensed uploads (full-frame for landscape sources, or
    split-stage `9:16` feed + live Act/Verbatim HUD for vertical mobile streams) with dynamic `1.07x`
    emphasis punch-ins, stitched losslessly per act via `stitch_multi_act_story` (`-14 LUFS`).
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Callable, Mapping, Optional, Sequence

from .condensed_stage_renderer import (
    DEFAULT_SIGNAL_KEYWORDS,
    plan_condensed_acts,
    render_condensed_livestream,
)
from .historical_emergence import resolve_sequence_channel_id
from .media_signal_audit import (
    _decode_pcm_samples,
    probe_media_artifact,
    run_media_cmd,
)

_SUBPROCESS_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_VIDEO_ID_RE = re.compile(r"^[\w-]{11}$", re.ASCII)
_TTS_ERROR_MARKERS = (
    "sorry, i'm having issues right now",
    "could not understand what you said",
    "our systems are experiencing heavy load",
    "please try again later",
)


@dataclass(frozen=True)
class JumpCutSpan:
    """Single tight spoken jump-cut interval in source timeline seconds."""

    start_sec: float
    end_sec: float
    rms: float
    peak_emphasis: bool = False
    verbatim_quote: str = ""

    @property
    def duration_sec(self) -> float:
        return round(max(0.0, self.end_sec - self.start_sec), 3)


def resolve_ytdlp_binary(explicit_path: Optional[str] = None) -> str:
    """Locate a working yt-dlp executable without mutating the repo virtualenv."""
    candidates: list[str] = []
    for raw in (explicit_path, os.environ.get("YT_DLP_PATH"), shutil.which("yt-dlp")):
        if raw:
            candidates.append(str(raw))
    roaming = Path.home() / "AppData/Roaming/Python"
    if roaming.is_dir():
        for exe in sorted(roaming.glob("Python*/Scripts/yt-dlp.exe"), reverse=True):
            candidates.append(str(exe))
    local_prog = Path.home() / "AppData/Local/Programs/Python"
    if local_prog.is_dir():
        for exe in sorted(local_prog.glob("Python*/Scripts/yt-dlp.exe"), reverse=True):
            candidates.append(str(exe))

    seen: set[str] = set()
    for cand in candidates:
        norm = str(Path(cand))
        if norm in seen or not Path(cand).is_file():
            continue
        seen.add(norm)
        try:
            proc = subprocess.run(
                [cand, "--version"],
                capture_output=True, text=True, timeout=10, creationflags=_SUBPROCESS_FLAGS,
            )
            if proc.returncode == 0 and (proc.stdout or "").strip():
                return cand
        except OSError:
            continue
    raise FileNotFoundError("No working yt-dlp executable found on host")


def acquire_owned_livestream(
    video_id: str,
    *,
    channel_key: Optional[str] = None,
    expected_channel_id: Optional[str] = None,
    cache_dir: str | Path = "memory/video_cache",
    max_dim: int = 1280,
    ffmpeg_location: Optional[str] = None,
    ytdlp_path: Optional[str] = None,
    metadata_fetcher: Optional[Callable[[str], Mapping[str, Any]]] = None,
    allow_studio_dom_export: bool = False,
    should_stop: Optional[Callable[[], bool]] = None,
) -> dict[str, Any]:
    """Verify first-party ownership and cache <=max_dim H.264/AAC MP4 + JSON3 captions on PC."""
    vid = str(video_id or "").strip()
    if not _VIDEO_ID_RE.fullmatch(vid):
        raise ValueError(f"Invalid YouTube video_id: {video_id!r}")
    if max_dim < 360 or max_dim > 1920:
        raise ValueError("max_dim must be in [360, 1920]")

    owner_channel_id = resolve_sequence_channel_id(
        {"channel_key": channel_key or "", "channel_id": expected_channel_id or ""}
    )
    cache_root = Path(cache_dir).resolve()
    cache_root.mkdir(parents=True, exist_ok=True)
    mp4_path = cache_root / f"{vid}.mp4"

    def _is_auth_gate_msg(msg: str) -> bool:
        low = (msg or "").lower()
        return "sign in to confirm" in low or "--cookies" in low

    exe: Optional[str] = None
    if metadata_fetcher is not None:
        info = dict(metadata_fetcher(vid))
    else:
        exe = resolve_ytdlp_binary(ytdlp_path)
        proc = subprocess.run(
            [exe, "--no-warnings", "-J", "--no-download", f"https://www.youtube.com/watch?v={vid}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, creationflags=_SUBPROCESS_FLAGS,
        )
        if proc.returncode != 0:
            err_tail = (proc.stderr or "")[-400:]
            if allow_studio_dom_export and channel_key and _is_auth_gate_msg(err_tail):
                from .live_stream_harvester import export_own_video_via_studio_dom

                return export_own_video_via_studio_dom(
                    vid, channel_key=channel_key, expected_channel_id=owner_channel_id,
                    cache_dir=cache_root, should_stop=should_stop,
                )
            raise RuntimeError(f"yt-dlp metadata preflight failed for {vid}: {err_tail}")
        info = json.loads(proc.stdout)

    actual_ch = str(info.get("channel_id") or "").strip()
    if actual_ch != owner_channel_id:
        raise PermissionError(
            f"channel_mismatch: video {vid} belongs to {actual_ch!r}, expected owned {owner_channel_id!r}"
        )
    availability = str(info.get("availability") or "public").strip().lower()
    if availability not in {"public", ""}:
        raise PermissionError(f"non_public_source_excluded: {vid} availability={availability!r}")

    need_download = not mp4_path.is_file() or mp4_path.stat().st_size == 0
    if not need_download:
        cur_v = (probe_media_artifact(mp4_path).get("video") or {})
        if max(int(cur_v.get("width") or 0), int(cur_v.get("height") or 0)) < min(720, max_dim):
            need_download = True

    if need_download:
        if exe is None:
            exe = resolve_ytdlp_binary(ytdlp_path)
        fmt = (
            f"bestvideo[width<={max_dim}][height<={max_dim}][vcodec^=avc1][protocol^=m3u8]+bestaudio[protocol^=m3u8]/"
            f"bestvideo[width<={max_dim}][height<={max_dim}][vcodec^=avc1][protocol^=m3u8]+bestaudio[ext=m4a]/"
            f"bestvideo[width<={max_dim}][height<={max_dim}][vcodec^=avc1][ext=mp4]+bestaudio[ext=m4a]/"
            f"best[width<={max_dim}][height<={max_dim}][ext=mp4]/best[width<={max_dim}][height<={max_dim}]"
        )
        cmd = [
            exe, "--no-warnings", "--force-overwrites", "-N", "12",
            "--write-auto-subs", "--sub-langs", "en.*", "--sub-format", "json3/vtt",
            "-f", fmt, "--merge-output-format", "mp4",
            "-o", str(cache_root / "%(id)s.%(ext)s"),
        ]
        ff_dir = ffmpeg_location or (str(Path(shutil.which("ffmpeg")).parent) if shutil.which("ffmpeg") else None)
        if ff_dir:
            cmd.extend(["--ffmpeg-location", ff_dir])
        cmd.append(f"https://www.youtube.com/watch?v={vid}")
        try:
            run_media_cmd(cmd, timeout=900)
        except Exception as dl_exc:
            if allow_studio_dom_export and channel_key and _is_auth_gate_msg(str(dl_exc)):
                from .live_stream_harvester import export_own_video_via_studio_dom

                return export_own_video_via_studio_dom(
                    vid, channel_key=channel_key, expected_channel_id=owner_channel_id,
                    cache_dir=cache_root, should_stop=should_stop,
                )
            raise

    probe = probe_media_artifact(mp4_path)
    v_info = probe.get("video") or {}
    w, h = int(v_info.get("width") or 0), int(v_info.get("height") or 0)
    cap_candidates = sorted(cache_root.glob(f"{vid}*.json3")) + sorted(cache_root.glob(f"{vid}*.vtt"))
    return {
        "video_id": vid,
        "channel_id": owner_channel_id,
        "title": str(info.get("title") or "").strip(),
        "media_path": str(mp4_path),
        "sha256": probe["sha256"],
        "duration_sec": probe["container_duration_sec"],
        "width": w,
        "height": h,
        "orientation": "portrait" if h > w else "landscape",
        "caption_path": str(cap_candidates[0]) if cap_candidates else None,
    }


def _load_verbatim_caption_segments(caption_path: Optional[str | Path], video_id: str) -> list[dict[str, Any]]:
    if not caption_path or not Path(caption_path).is_file():
        return []
    from modules.ai_intelligence.video_indexer.src.local_archive_parsers import parse_json_file

    _, segs = parse_json_file(Path(caption_path), f"cap_{video_id}", video_id, None, "", False)
    out: list[dict[str, Any]] = []
    for s in segs:
        if s.t_start is None:
            continue
        t0 = float(s.t_start)
        t1 = float(s.t_end) if s.t_end is not None and s.t_end > t0 else t0 + 3.0
        out.append({"start_sec": t0, "end_sec": t1, "text": str(s.text or "").strip()})
    return out


def _clean_spoken_words(text: str) -> str:
    cleaned = re.sub(r"\[(?:music|applause|laughter)\]|♪+", " ", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip()


def _classify_music_windows(
    samples: Sequence[int],
    sr: int,
    caption_segs: Sequence[Mapping[str, Any]],
    *,
    window_sec: float = 6.0,
    strip_music: bool = True,
) -> list[bool]:
    total_dur = len(samples) / float(sr)
    n_win = max(1, int(math.ceil(total_dur / window_sec)))
    if not strip_music:
        return [False] * n_win

    acc_extract = acc_decide = np_mod = None
    try:
        import numpy as _np
        from modules.ai_intelligence.audio_content_classifier.src.audio_content_classifier import (
            _decide as _acc_decide,
            extract_acoustic_features as _acc_extract,
        )
        np_mod, acc_extract, acc_decide = _np, _acc_extract, _acc_decide
    except Exception:
        pass

    is_music: list[bool] = []
    for idx in range(n_win):
        w0 = idx * window_sec
        w1 = min(total_dur, (idx + 1) * window_sec)
        overlapping = [c for c in caption_segs if float(c["end_sec"]) > w0 and float(c["start_sec"]) < w1]
        music_tags = sum(1 for c in overlapping if "[music]" in c["text"].lower() or "♪" in c["text"])
        spoken_words = sum(len(_clean_spoken_words(c["text"]).split()) for c in overlapping)

        if overlapping and music_tags >= 1 and spoken_words < 9:
            is_music.append(True)
            continue
        if spoken_words >= 4 and music_tags == 0:
            is_music.append(False)
            continue

        if np_mod is not None and acc_extract is not None and acc_decide is not None:
            s0, s1 = int(w0 * sr), min(len(samples), int(w1 * sr))
            if s1 - s0 >= sr:
                arr = np_mod.asarray(samples[s0:s1], dtype=np_mod.float32) / 32768.0
                try:
                    res = acc_decide(acc_extract(arr, sample_rate=sr))
                    if res.label == "music" and res.confidence >= 0.74 and (not caption_segs or spoken_words < 4):
                        is_music.append(True)
                        continue
                except Exception:
                    pass
        is_music.append(False)
    return is_music


def analyze_speech_and_dead_space(
    media_path: str | Path,
    *,
    video_id: str = "unknown0000",
    caption_path: Optional[str | Path] = None,
    strip_music: bool = True,
    min_pause_cut_sec: float = 0.42,
    breath_pad_sec: float = 0.09,
    min_utterance_sec: float = 0.35,
    acoustic_window_sec: float = 6.0,
) -> dict[str, Any]:
    """Strip music/TTS-error regions and jump-cut dead air >= min_pause_cut_sec."""
    if min_pause_cut_sec < 0.15 or breath_pad_sec < 0.0:
        raise ValueError("min_pause_cut_sec must be >= 0.15 and breath_pad_sec >= 0")

    target = Path(media_path).resolve()
    sr, _, samples = _decode_pcm_samples(target, sample_rate=16000, mono=True)
    if not samples:
        raise ValueError(f"Decoded audio is empty: {target}")
    total_dur = len(samples) / float(sr)
    captions = _load_verbatim_caption_segments(caption_path, video_id)

    tts_error_ranges = [
        (max(0.0, float(c["start_sec"]) - 0.15), min(total_dur, float(c["end_sec"]) + 0.15))
        for c in captions
        if any(m in c["text"].lower() for m in _TTS_ERROR_MARKERS)
    ]
    explicit_music_ranges = [
        (float(c["start_sec"]), float(c["end_sec"]))
        for c in captions
        if ("[music]" in c["text"].lower() or "♪" in c["text"])
        and len(_clean_spoken_words(c["text"]).split()) <= 2
    ]
    music_flags = _classify_music_windows(
        samples, sr, captions, window_sec=acoustic_window_sec, strip_music=strip_music
    )

    step_sec = 0.025
    hop = max(1, int(round(sr * step_sec)))
    n_frames = max(1, len(samples) // hop)
    rms_frames: list[float] = []
    talk_rms_pool: list[float] = []
    for i in range(n_frames):
        chunk = samples[i * hop : (i + 1) * hop]
        rms = math.sqrt(sum((x / 32768.0) ** 2 for x in chunk) / len(chunk)) if chunk else 0.0
        rms_frames.append(rms)
        w_idx = min(len(music_flags) - 1, int((i * step_sec) // acoustic_window_sec))
        if not music_flags[w_idx]:
            talk_rms_pool.append(rms)

    pool = sorted(talk_rms_pool or rms_frames)
    p20 = pool[int(0.20 * (len(pool) - 1))]
    p75 = pool[int(0.75 * (len(pool) - 1))]
    p90 = pool[int(0.90 * (len(pool) - 1))]
    speech_thresh = max(0.0028, min(p90 * 0.25, max(p20 * 2.1, p90 * 0.08)))
    spoken_cap_ranges = [
        (max(0.0, float(c["start_sec"]) - 0.35), min(total_dur, float(c["end_sec"]) + 0.35))
        for c in captions
        if _clean_spoken_words(c["text"])
    ]
    enforce_cap_bleed_gate = len(spoken_cap_ranges) >= 12

    raw_islands: list[list[float]] = []
    in_speech = False
    seg_start = 0.0
    for i, rms in enumerate(rms_frames):
        t = i * step_sec
        w_idx = min(len(music_flags) - 1, int(t // acoustic_window_sec))
        in_err = any(e0 <= t <= e1 for e0, e1 in tts_error_ranges)
        in_exp_mus = strip_music and any(m0 <= t <= m1 for m0, m1 in explicit_music_ranges)
        bleed_only = (
            enforce_cap_bleed_gate
            and rms < p75
            and not any(c0 <= t <= c1 for c0, c1 in spoken_cap_ranges)
        )
        active = (
            (not music_flags[w_idx])
            and (not in_exp_mus)
            and (not in_err)
            and (not bleed_only)
            and (rms >= speech_thresh)
        )
        if active and not in_speech:
            in_speech = True
            seg_start = max(0.0, t - breath_pad_sec)
        elif not active and in_speech:
            in_speech = False
            seg_end = min(total_dur, t + breath_pad_sec)
            raw_islands.append([seg_start, seg_end])
    if in_speech:
        raw_islands.append([seg_start, total_dur])

    merged: list[list[float]] = []
    for s0, s1 in raw_islands:
        if merged and (s0 - merged[-1][1]) < min_pause_cut_sec:
            merged[-1][1] = max(merged[-1][1], s1)
        else:
            merged.append([s0, s1])

    split_intervals = _split_long_utterances(merged, rms_frames, step_sec, max_span_sec=14.0)
    valid_intervals = [
        (round(s0, 3), round(s1, 3))
        for s0, s1 in split_intervals
        if (s1 - s0) >= min_utterance_sec
    ]
    span_rms_vals: list[float] = []
    temp_spans: list[tuple[float, float, float, str]] = []
    for s0, s1 in valid_intervals:
        f0 = max(0, int(s0 / step_sec))
        f1 = min(len(rms_frames), max(f0 + 1, int(math.ceil(s1 / step_sec))))
        mean_r = sum(rms_frames[f0:f1]) / (f1 - f0)
        span_rms_vals.append(mean_r)
        ov_text = " ".join(
            _clean_spoken_words(c["text"])
            for c in captions
            if float(c["end_sec"]) > s0 and float(c["start_sec"]) < s1
        )
        ov_text = re.sub(r"\s+", " ", ov_text).strip()
        temp_spans.append((s0, s1, mean_r, ov_text[:200]))

    med_rms = sorted(span_rms_vals)[len(span_rms_vals) // 2] if span_rms_vals else 0.01
    spans = [
        JumpCutSpan(
            start_sec=s0,
            end_sec=s1,
            rms=round(r, 5),
            peak_emphasis=((s1 - s0) >= 2.2 and r >= med_rms * 1.18),
            verbatim_quote=q,
        )
        for s0, s1, r, q in temp_spans
    ]
    music_frame_count = sum(
        1
        for i in range(n_frames)
        if music_flags[min(len(music_flags) - 1, int((i * step_sec) // acoustic_window_sec))]
        or (strip_music and any(m0 <= (i * step_sec) <= m1 for m0, m1 in explicit_music_ranges))
    )
    music_sec = round(music_frame_count * step_sec, 3)
    kept_sec = round(sum(sp.duration_sec for sp in spans), 3)
    dead_removed = round(max(0.0, total_dur - min(total_dur, music_sec) - kept_sec), 3)
    return {
        "raw_duration_sec": round(total_dur, 3),
        "music_stripped_sec": min(round(total_dur, 3), music_sec),
        "dead_space_removed_sec": dead_removed,
        "speech_kept_sec": kept_sec,
        "speech_threshold_rms": round(speech_thresh, 5),
        "captions_count": len(captions),
        "spans": spans,
    }


def _split_long_utterances(
    intervals: Sequence[Sequence[float]],
    rms_frames: Sequence[float],
    step_sec: float,
    *,
    max_span_sec: float = 14.0,
) -> list[tuple[float, float]]:
    """Split continuous monologues > max_span_sec at natural breath dips for HUD & zoom pacing."""
    out: list[tuple[float, float]] = []
    for s0, s1 in intervals:
        cur = float(s0)
        end = float(s1)
        while (end - cur) > max_span_sec:
            win_lo = cur + max_span_sec * 0.62
            win_hi = min(end - 2.0, cur + max_span_sec)
            f_lo = max(0, int(win_lo / step_sec))
            f_hi = min(len(rms_frames) - 1, max(f_lo, int(win_hi / step_sec)))
            best_f = min(range(f_lo, f_hi + 1), key=lambda idx: rms_frames[idx]) if f_hi >= f_lo else f_lo
            cut_t = round(max(cur + 3.0, min(end - 2.0, best_f * step_sec)), 3)
            out.append((cur, cut_t))
            cur = cut_t
        out.append((cur, end))
    return out


__all__ = [
    "DEFAULT_SIGNAL_KEYWORDS",
    "JumpCutSpan",
    "acquire_owned_livestream",
    "analyze_speech_and_dead_space",
    "plan_condensed_acts",
    "render_condensed_livestream",
    "resolve_ytdlp_binary",
]
