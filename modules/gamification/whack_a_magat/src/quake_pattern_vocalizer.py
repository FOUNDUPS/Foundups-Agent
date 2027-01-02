# -*- coding: utf-8 -*-
"""
Multi-Act Pattern Vocalization Engine v6 for MAGADOOM (Quake III Arena x Duke Nukem 3D x Hell Drop).
Registers: Quake Herald, Higher Killing Spree Shout, Apocalypse Roar, Duke Cigar-Gravel Swagger
(+ pump-shotgun rack), Full 20-Line Duke Nukem 3D Finisher Arsenal, and Lower Hell Drop,
mastered with macro-dynamic contrast staging and Fletcher-Munson psychoacoustic loudness maximization.
WSP Compliance: WSP 3, WSP 11, WSP 62 (<500 LOC), WSP 71, WSP 84, WSP 90, WSP 91.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging, os, re, shutil, subprocess, sys, threading, wave
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

logger = logging.getLogger(__name__)
SAMPLE_RATE, CREATE_NO_WINDOW = 44100, getattr(subprocess, "CREATE_NO_WINDOW", 0)

try:
    import numpy as np
    from scipy import signal as sp_signal
    _HAS_DSP_LIBS = True
except Exception:  # pragma: no cover
    np, sp_signal, _HAS_DSP_LIBS = None, None, False  # type: ignore[assignment]

_PHONETIC_REPLACEMENTS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b0102\b"), "Zero One Zero Two"),
    (re.compile(r"\b012\b"), "Zero One Two"),
    (re.compile(r"\bUn Dao Du\b", re.IGNORECASE), "Un Dow Doo"),
    (re.compile(r"\bFound Ups\b", re.IGNORECASE), "Foundupps"),
    (re.compile(r"\bFoundups\b", re.IGNORECASE), "Foundupps"),
    (re.compile(r"\bAntifa F M\b", re.IGNORECASE), "Antifa F.M."),
    (re.compile(r"\bMove 2 Japan\b", re.IGNORECASE), "Move to Japan"),
    (re.compile(r"\bB F G 9000\b", re.IGNORECASE), "B.F.G. nine thousand"),
    (re.compile(r"\b24 hours\b", re.IGNORECASE), "twenty-four hours"),
    (re.compile(r"\b1 hour\b", re.IGNORECASE), "one hour"),
    (re.compile(r"(?<!\w)'em\b", re.IGNORECASE), "them"),
    (re.compile(r"\boutta\b", re.IGNORECASE), "out of"),
)
_BANNER_PREFIXES: Tuple[str, ...] = (
    "B F G 9000!", "APOCALYPSE!", "MEGA PUNISHMENT!", "DEVASTATOR!",
    "CRUSHING BLOW!", "TACTICAL NUKE!", "SHOTGUN BLAST!", "HUMILIATION!",
)
_LEADING_BANNERS: Tuple[str, ...] = (
    "GODLIKE! MONSTER WHACK!", "DOUBLE WHACK!", "MULTI WHACK!", "MEGA WHACK!",
    "ULTRA WHACK!", "MONSTER WHACK!", "LUDICROUS WHACK!", "FIRST BLOOD!",
)
_TRAILING_SPREES: Tuple[str, ...] = (
    "KILLING SPREE!", "WHACKING SPREE!", "RAMPAGE!", "DOMINATING!", "UNSTOPPABLE!",
    "GODLIKE!", "WICKED SICK!", "HOLY SHIT!", "IMMORTAL!", "CENTURY OF PAIN!",
)

# Complete Jon St. John Duke Nukem 3D Arsenal (20 iconic lines, rotated by combat category)
DUKE_NUKEM_ARSENAL: Dict[str, Tuple[str, ...]] = {
    "spree": (
        "Let God sort 'em out!",
        "Come get some!",
        "It's time to kick ass and chew bubble gum, and I'm all outta gum.",
        "Hail to the king, baby!",
        "Damn, I'm good!",
        "I've got balls of steel!",
        "All hail the king!",
    ),
    "multi": (
        "Kill 'em all, and let God sort 'em out!",
        "Damn, I'm good!",
        "Hail to the king, baby!",
        "Who wants some?!",
        "It's time to kick ass and chew bubble gum, and I'm all outta gum.",
        "Nobody steals our chicks, and lives!",
        "I've got balls of steel!",
    ),
    "heavy": (
        "Rest in pieces.",
        "Let God sort 'em out!",
        "Boom, baby!",
        "Burn, baby, burn!",
        "Blow it out your ass!",
        "Eat shit and die!",
        "Come get some!",
    ),
    "light": (
        "Groovy.",
        "Piece of cake.",
        "Shake it, baby.",
        "Who wants some?!",
        "Your face, your ass, what's the difference?",
        "You're an inspiration for birth control.",
    ),
}
ALL_DUKE_NUKEM_LINES: Tuple[str, ...] = tuple(dict.fromkeys(q for pool in DUKE_NUKEM_ARSENAL.values() for q in pool))
_ROTATION_LOCK = threading.Lock()
_CATEGORY_CURSORS: Dict[str, int] = {}


@dataclass(frozen=True)
class VocalAct:
    """Single dramatic act within a multi-register MAGADOOM vocalization."""
    role: str  # "herald" | "spree_high" | "apocalypse" | "duke_swagger" | "duke_finisher" | "hell_drop"
    plain_text: str
    sapi_xml: str
    pause_after_ms: int = 50
    add_shotgun_cock_after: bool = False


def normalize_for_vocalizer_phonetics(text: str) -> str:
    """Rewrite spoken ecosystem handles and contractions so SAPI5 pronounces every word cleanly."""
    out = str(text or "").strip()
    for pat, repl in _PHONETIC_REPLACEMENTS:
        out = pat.sub(repl, out)
    return out


def select_duke_nukem_line(script: str, *, rotation_index: Optional[int] = None) -> str:
    """Select an iconic Duke Nukem 3D one-liner matched to severity, rotating through all lines."""
    upper = str(script or "").upper()
    if any(sp in upper for sp in _TRAILING_SPREES):
        cat = "spree"
    elif "WHACK!" in upper:
        cat = "multi"
    elif any(k in upper for k in ("MEGA PUNISHMENT", "DEVASTATOR", "CRUSHING BLOW", "TACTICAL NUKE")):
        cat = "heavy"
    else:
        cat = "light"
    pool = DUKE_NUKEM_ARSENAL[cat]
    if rotation_index is not None:
        return pool[int(rotation_index) % len(pool)]
    with _ROTATION_LOCK:
        idx = _CATEGORY_CURSORS.get(cat, 0)
        _CATEGORY_CURSORS[cat] = idx + 1
    return pool[idx % len(pool)]


def _build_spree_high_xml(spree_banner: str) -> str:
    """Format higher-pitched classic FPS Killing Spree shout with rising climax on final word."""
    words = xml_escape(normalize_for_vocalizer_phonetics(spree_banner)).split()
    if len(words) >= 2:
        lead, tail = " ".join(words[:-1]), words[-1]
        return f'<rate absspeed="1"><pitch absmiddle="+5">{lead} <pitch absmiddle="+8"><emph>{tail}</emph></pitch></pitch></rate>'
    return f'<rate absspeed="1"><pitch absmiddle="+7"><emph>{words[0]}</emph></pitch></rate>'


def decompose_callout_into_acts(
    script: str, *, event_kind: str = "frag", mod_spoken: str = "Moderator",
    target_spoken: str = "Intruder", duke_line: Optional[str] = None, rotation_index: Optional[int] = 0,
) -> List[VocalAct]:
    """Decompose a MAGADOOM callout script into Quake x Higher Spree x Duke Nukem x Hell acts."""
    remaining = str(script or "").strip()
    if not remaining:
        return []
    acts, herald_parts, spree_banners = [], [], []
    rank_match = re.match(r"^(.+?ranked up to [A-Z0-9 ]+!(?:\s*Now [^!]+!)?)\s*(.*)$", remaining)
    if rank_match:
        herald_parts.append(f"Found Ups just announced! {rank_match.group(1).strip()}")
        remaining = rank_match.group(2).strip()

    changed = True
    while changed and remaining:
        changed = False
        for b in _LEADING_BANNERS:
            if remaining.upper().startswith(b):
                herald_parts.append(b)
                remaining = remaining[len(b) :].strip()
                changed = True
                break

    for sp in _TRAILING_SPREES:
        if remaining.upper().endswith(sp) and len(remaining) >= len(sp):
            spree_banners.append(sp)
            remaining = remaining[: -len(sp)].strip()
            break

    if herald_parts:
        herald_plain = " ".join(herald_parts)
        herald_phon = xml_escape(normalize_for_vocalizer_phonetics(herald_plain))
        herald_emph = re.sub(r"\b([A-Z]{4,}(?:\s+[A-Z]{4,})*!)", r"<emph>\1</emph>", herald_phon)
        acts.append(VocalAct("herald", herald_plain, f'<rate absspeed="5"><pitch absmiddle="-2">{herald_emph}</pitch></rate>', 48))

    for sp in spree_banners:
        acts.append(VocalAct("spree_high", sp, _build_spree_high_xml(sp), 46))

    hell_match = re.search(r"\s*See you in hell!?\s*$", remaining, flags=re.IGNORECASE)
    has_hell_drop = bool(hell_match)
    if hell_match:
        remaining = remaining[: hell_match.start()].strip()

    for banner in _BANNER_PREFIXES:
        if remaining.upper().startswith(banner):
            b_phon = xml_escape(normalize_for_vocalizer_phonetics(banner))
            acts.append(VocalAct("apocalypse", banner, f'<rate absspeed="1"><pitch absmiddle="-6"><emph>{b_phon}</emph></pitch></rate>', 46))
            remaining = remaining[len(banner) :].strip()
            break

    if remaining:
        duke_phon = xml_escape(normalize_for_vocalizer_phonetics(remaining))
        tgt_phon = xml_escape(normalize_for_vocalizer_phonetics(target_spoken))
        if tgt_phon and tgt_phon in duke_phon:
            duke_phon = duke_phon.replace(tgt_phon, f"<emph>{tgt_phon}</emph>", 1)
        acts.append(VocalAct("duke_swagger", remaining, f'<rate absspeed="3"><pitch absmiddle="-5">{duke_phon}</pitch></rate>', 32, True))

    if has_hell_drop or event_kind == "apocalypse":
        if spree_banners:
            bonus = duke_line or "Let God sort 'em out!"
            b_xml = xml_escape(normalize_for_vocalizer_phonetics(bonus))
            acts.append(VocalAct("duke_finisher", bonus, f'<rate absspeed="2"><pitch absmiddle="-7"><emph>{b_xml}</emph></pitch></rate>', 44))
        acts.append(VocalAct(
            "hell_drop", "See you in hell.",
            '<rate absspeed="0"><pitch absmiddle="-10">See you <silence msec="65"/> in <emph>hell.</emph></pitch></rate>', 0,
        ))
    elif acts and duke_line != "__NONE__":
        if not acts[-1].add_shotgun_cock_after:
            last = acts[-1]
            acts[-1] = VocalAct(last.role, last.plain_text, last.sapi_xml, last.pause_after_ms, True)
        finisher = duke_line or select_duke_nukem_line(script, rotation_index=rotation_index)
        fin_xml = xml_escape(normalize_for_vocalizer_phonetics(finisher))
        acts.append(VocalAct("duke_finisher", finisher, f'<rate absspeed="2"><pitch absmiddle="-8"><emph>{fin_xml}</emph></pitch></rate>', 0))
    return acts


def _find_ffmpeg_with_rubberband() -> Optional[str]:
    for cand in (shutil.which("ffmpeg"), r"C:\ffmpeg\bin\ffmpeg.exe"):
        if cand and Path(cand).is_file():
            return str(cand)
    return None


def _write_wav_f32(path: Path, samples: "np.ndarray", sr: int = SAMPLE_RATE) -> None:
    pcm16 = (np.clip(samples, -0.985, 0.985) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm16.tobytes())


def _read_wav_f32(path: Path) -> "np.ndarray":
    with wave.open(str(path), "rb") as wf:
        sr, ch, raw = wf.getframerate(), wf.getnchannels(), wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return sp_signal.resample_poly(arr, SAMPLE_RATE, sr).astype(np.float32) if sr != SAMPLE_RATE else arr


def _trim_silence(arr: "np.ndarray", thresh_db: float = -42.0, pad_ms: int = 12) -> "np.ndarray":
    if len(arr) == 0:
        return arr
    win = max(1, int(0.008 * SAMPLE_RATE))
    env = np.convolve(np.abs(arr), np.ones(win) / win, mode="same")
    idx = np.where(env > (10.0 ** (thresh_db / 20.0)))[0]
    if len(idx) == 0:
        return arr[: int(0.035 * SAMPLE_RATE)]
    pad = int((pad_ms / 1000.0) * SAMPLE_RATE)
    return arr[max(0, int(idx[0]) - pad) : min(len(arr), int(idx[-1]) + pad)]


def _synth_sapi_xml_batch(acts: Sequence[VocalAct], work_dir: Path) -> List[Path]:
    ps_exe = shutil.which("powershell.exe") or "powershell.exe"
    out_paths: List[Path] = []
    ps_lines = [
        "$v = New-Object -ComObject SAPI.SpVoice; $voices = $v.GetVoices();",
        "foreach ($tok in $voices) { if ($tok.GetDescription() -like '*David*') { $v.Voice = $tok; break } };",
        "$v.Volume = 100;",
    ]
    child_env = os.environ.copy()
    child_env["TEMP"] = child_env["TMP"] = str(work_dir)
    for idx, act in enumerate(acts):
        out_p = work_dir / f"act_raw_{idx}.wav"
        out_paths.append(out_p)
        child_env[f"MAGADOOM_XML_{idx}"], child_env[f"MAGADOOM_OUT_{idx}"] = act.sapi_xml, str(out_p)
        ps_lines.append(
            f"$fs = New-Object -ComObject SAPI.SpFileStream; $fs.Open($env:MAGADOOM_OUT_{idx}, 3); "
            f"$v.AudioOutputStream = $fs; [void]$v.Speak($env:MAGADOOM_XML_{idx}, 8); $fs.Close();"
        )
    proc = subprocess.run(
        [ps_exe, "-NoProfile", "-NonInteractive", "-Command", " ".join(ps_lines)],
        env=child_env, capture_output=True, timeout=15, check=False, creationflags=CREATE_NO_WINDOW,
    )
    if proc.returncode != 0 or any((not p.is_file() or p.stat().st_size <= 44) for p in out_paths):
        raise RuntimeError(f"SAPI XML batch failed (rc={proc.returncode})")
    return out_paths


def _rubberband_sculpt(
    ffmpeg_bin: str, in_wav: Path, out_wav: Path, *,
    semitones: float, tempo: float = 1.0, formant_dark_semitones: float = 0.0,
) -> "np.ndarray":
    rb_pitch = 2.0 ** ((semitones - formant_dark_semitones) / 12.0)
    chains = [
        f"aresample={SAMPLE_RATE}",
        f"rubberband=pitch={rb_pitch:.5f}:tempo={tempo:.5f}:formant=preserved:pitchq=quality:transients=crisp",
    ]
    if abs(formant_dark_semitones) > 0.05:
        dk = 2.0 ** (formant_dark_semitones / 12.0)
        chains.append(f"asetrate={SAMPLE_RATE}*{dk:.5f},aresample={SAMPLE_RATE},atempo={1.0 / dk:.5f}")
    chains.append(f"aformat=sample_fmts=s16:sample_rates={SAMPLE_RATE}:channel_layouts=mono")
    proc = subprocess.run(
        [ffmpeg_bin, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(in_wav), "-af", ",".join(chains), str(out_wav)],
        capture_output=True, timeout=12, check=False, creationflags=CREATE_NO_WINDOW,
    )
    if proc.returncode != 0 or not out_wav.is_file():
        raise RuntimeError(f"FFmpeg rubberband failed (rc={proc.returncode})")
    return _trim_silence(_read_wav_f32(out_wav))


def _apply_terminal_pitch_glide(x: "np.ndarray", shift_semitones: float) -> "np.ndarray":
    """Smooth terminal pitch glide: negative drops 'in hell.' deeper; positive lifts 'SPREEEE!' higher."""
    n = len(x)
    if n < int(0.18 * SAMPLE_RATE):
        return x
    split = int(n * 0.44)
    head, tail = x[:split], x[split:]
    m = len(tail)
    inst_rate = np.linspace(1.0, 2.0 ** (shift_semitones / 12.0), m, dtype=np.float64)
    out_len = max(8, int(round(m / float(np.mean(inst_rate)))))
    query = np.linspace(0.0, m - 1, out_len, dtype=np.float64)
    return np.concatenate([head, np.interp(query, np.arange(m, dtype=np.float64), tail).astype(np.float32)])


def _apply_terminal_hell_glide(x: "np.ndarray", drop_semitones: float = -1.7) -> "np.ndarray":
    return _apply_terminal_pitch_glide(x, drop_semitones)


def _psychoacoustic_loudness_maximize(
    x: "np.ndarray", *, target_rms_db: float = -9.5, ceiling: float = 0.96, boost_db: float = 4.5,
) -> "np.ndarray":
    """Perceived loudness illusion on PC speakers via upper-bass harmonics + Fletcher-Munson + RMS leveling."""
    if len(x) == 0:
        return x
    nyq = SAMPLE_RATE / 2.0
    low_band = sp_signal.sosfilt(sp_signal.butter(2, [75.0 / nyq, 175.0 / nyq], btype="bandpass", output="sos"), x)
    ear_band = sp_signal.sosfilt(sp_signal.butter(2, [2700.0 / nyq, 4300.0 / nyq], btype="bandpass", output="sos"), x)
    y = x + 0.42 * (np.tanh(2.3 * low_band) - low_band) + 0.32 * np.tanh(1.8 * ear_band)
    win = max(1, int(0.028 * SAMPLE_RATE))
    rms_env = np.sqrt(np.convolve(y * y, np.ones(win, dtype=np.float32) / win, mode="same") + 1e-7)
    desired_gain = np.clip(((10.0 ** (target_rms_db / 20.0)) / np.maximum(rms_env, 0.025)) ** 0.58, 0.55, 3.4)
    y = y * desired_gain * (10.0 ** (max(0.0, boost_db) / 20.0))
    c = max(0.25, min(0.985, float(ceiling)))
    return (c * np.tanh(y / c)).astype(np.float32)


def _master_register(
    x: "np.ndarray", *, drive: float = 1.55, sub_mix: float = 0.14, chest_hz: float = 120.0,
    chest_db: float = 5.0, presence_hz: float = 2500.0, presence_db: float = 4.8, air_db: float = 2.4,
    echo_ms: Tuple[int, ...] = (), echo_gains: Tuple[float, ...] = (),
    target_rms_db: float = -10.5, ceiling: float = 0.92, boost_db: float = 3.5,
) -> "np.ndarray":
    if len(x) == 0:
        return x
    nyq = SAMPLE_RATE / 2.0
    x = x / max(float(np.max(np.abs(x))), 1e-4) * 0.84
    y = sp_signal.sosfilt(sp_signal.butter(2, 55.0 / nyq, btype="highpass", output="sos"), x)
    b1, a1 = sp_signal.iirpeak(chest_hz / nyq, Q=1.0)
    y = y + ((10.0 ** (chest_db / 20.0)) - 1.0) * sp_signal.lfilter(b1, a1, y)
    b2, a2 = sp_signal.iirpeak(presence_hz / nyq, Q=1.1)
    y = y + ((10.0 ** (presence_db / 20.0)) - 1.0) * sp_signal.lfilter(b2, a2, y)
    y = y + ((10.0 ** (air_db / 20.0)) - 1.0) * sp_signal.sosfilt(sp_signal.butter(1, 4200.0 / nyq, btype="highpass", output="sos"), y)
    if sub_mix > 0.0:
        fund = sp_signal.sosfilt(sp_signal.butter(2, [65.0 / nyq, 230.0 / nyq], btype="bandpass", output="sos"), x)
        zc = (fund[:-1] <= 0.0) & (fund[1:] > 0.0)
        parity = np.ones(len(fund), dtype=np.float32)
        parity[1:] = np.where((np.cumsum(zc) % 2) == 1, -1.0, 1.0)
        y = y + sub_mix * sp_signal.sosfilt(sp_signal.butter(2, 145.0 / nyq, btype="lowpass", output="sos"), np.abs(fund) * parity) * 1.45
    y = (np.tanh(drive * np.maximum(y, 0.0)) + np.tanh((drive * 0.82) * np.minimum(y, 0.0))).astype(np.float32)
    if echo_ms and echo_gains:
        out = y.copy()
        dark_y = sp_signal.sosfilt(sp_signal.butter(1, 2800.0 / nyq, btype="lowpass", output="sos"), y)
        for d_ms, g in zip(echo_ms, echo_gains):
            d_s = int((d_ms / 1000.0) * SAMPLE_RATE)
            if d_s > 0:
                pad = np.zeros(len(out) + d_s, dtype=np.float32)
                pad[: len(out)] += out
                pad[d_s : d_s + len(y)] += dark_y * float(g)
                out = pad
        y = out
    return _psychoacoustic_loudness_maximize(y, target_rms_db=target_rms_db, ceiling=ceiling, boost_db=boost_db)


def _subtle_sub_impact(dur_s: float = 0.18, f0: float = 78.0, f1: float = 34.0, gain: float = 0.52) -> "np.ndarray":
    n = int(dur_s * SAMPLE_RATE)
    t = np.linspace(0.0, dur_s, n, endpoint=False)
    ph = 2.0 * np.pi * np.cumsum(f0 * ((f1 / f0) ** (t / dur_s))) / SAMPLE_RATE
    thump = sp_signal.sosfilt(sp_signal.butter(2, 250.0 / (SAMPLE_RATE / 2.0), btype="lowpass", output="sos"), np.random.default_rng(77).standard_normal(n).astype(np.float32)) * np.exp(-35.0 * t)
    env = np.minimum(1.0, t / 0.005) * np.exp(-4.8 * t / dur_s)
    return (np.tanh(1.7 * (np.sin(ph) + 0.55 * np.sin(2.0 * ph) + 0.45 * thump)) * env * gain).astype(np.float32)


def _realistic_shotgun_cock(peak: float = 0.84) -> "np.ndarray":
    n = int(0.18 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.18, n, endpoint=False)
    nyq = SAMPLE_RATE / 2.0
    raw = np.random.default_rng(1996).standard_normal(n).astype(np.float32)
    click_hi = sp_signal.sosfilt(sp_signal.butter(2, [1450.0 / nyq, 6800.0 / nyq], btype="bandpass", output="sos"), raw)
    clack_lo = sp_signal.sosfilt(sp_signal.butter(2, [280.0 / nyq, 1150.0 / nyq], btype="bandpass", output="sos"), raw)
    e1 = np.where(t >= 0.005, np.exp(-88.0 * np.maximum(0.0, t - 0.005)), 0.0)
    e2 = np.where(t >= 0.084, 1.35 * np.exp(-72.0 * np.maximum(0.0, t - 0.084)), 0.0)
    return (np.tanh(2.4 * (0.78 * click_hi + 0.58 * clack_lo) * (e1 + e2)) * peak).astype(np.float32)


def _mix_underlay(voice: "np.ndarray", sfx: "np.ndarray", offset: int = 0) -> "np.ndarray":
    out = np.zeros(max(len(voice), offset + len(sfx)), dtype=np.float32)
    out[: len(voice)] += voice
    out[offset : offset + len(sfx)] += sfx
    return np.clip(out, -0.985, 0.985)


def synthesize_pattern_vocalized_callout(
    *, script: str, event_kind: str, mod_spoken: str, target_spoken: str,
    dest_path: Path, work_dir: Path, duke_line: Optional[str] = None,
    volume: float = 1.0, loudness_boost_db: float = 4.8, priority: int = 2,
) -> bool:
    """Render Multi-Act Quake x Higher Killing Spree x Duke Nukem 3D x Hell Drop WAV on Windows."""
    if sys.platform != "win32" or not _HAS_DSP_LIBS:
        return False
    ffmpeg_bin = _find_ffmpeg_with_rubberband()
    if not ffmpeg_bin:
        return False
    acts = decompose_callout_into_acts(
        script, event_kind=event_kind, mod_spoken=mod_spoken,
        target_spoken=target_spoken, duke_line=duke_line, rotation_index=None,
    )
    if not acts:
        return False
    tier_scale = 0.78 if priority <= 1 else (0.91 if priority == 2 else 1.0)
    vol = max(0.05, min(2.0, float(volume))) * tier_scale
    boost = max(0.0, min(12.0, float(loudness_boost_db)))
    try:
        raw_paths = _synth_sapi_xml_batch(acts, work_dir)
        timeline: List["np.ndarray"] = []
        silence = lambda ms: np.zeros(int((ms / 1000.0) * SAMPLE_RATE), dtype=np.float32)
        for idx, (act, raw_p) in enumerate(zip(acts, raw_paths)):
            sculpted_p = work_dir / f"act_rb_{idx}.wav"
            if act.role == "herald":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-1.9, tempo=1.09, formant_dark_semitones=-0.65)
                seg = _master_register(seg, drive=1.45, sub_mix=0.07, chest_db=4.2, presence_db=4.8, echo_ms=(42, 84), echo_gains=(0.18, 0.08), target_rms_db=-13.8, ceiling=0.74, boost_db=max(1.5, boost - 2.2))
                seg = _mix_underlay(seg, _subtle_sub_impact(0.14, f0=95.0, f1=46.0, gain=0.30), offset=0)
            elif act.role == "spree_high":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=+1.8, tempo=0.95, formant_dark_semitones=-0.35)
                seg = _apply_terminal_pitch_glide(seg, shift_semitones=+1.5)
                seg = _master_register(seg, drive=1.82, sub_mix=0.0, chest_hz=155.0, chest_db=3.8, presence_hz=3150.0, presence_db=6.4, air_db=3.6, echo_ms=(48, 96, 144), echo_gains=(0.24, 0.13, 0.06), target_rms_db=-8.8, ceiling=0.97, boost_db=boost + 0.8)
                seg = _mix_underlay(seg, _subtle_sub_impact(0.16, f0=115.0, f1=54.0, gain=0.38), offset=0)
            elif act.role == "apocalypse":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-3.8, tempo=0.95, formant_dark_semitones=-1.0)
                seg = _master_register(seg, drive=1.95, sub_mix=0.22, chest_hz=106.0, chest_db=6.6, presence_db=5.8, echo_ms=(72, 144), echo_gains=(0.28, 0.14), target_rms_db=-8.6, ceiling=0.98, boost_db=boost + 1.0)
                seg = _mix_underlay(seg, _subtle_sub_impact(0.24, f0=82.0, f1=33.0, gain=0.52), offset=0)
            elif act.role == "duke_swagger":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-2.5, tempo=1.05, formant_dark_semitones=-0.85)
                seg = _master_register(seg, drive=1.85, sub_mix=0.16, chest_hz=126.0, chest_db=6.2, presence_hz=2350.0, presence_db=5.8, target_rms_db=-10.8, ceiling=0.88, boost_db=boost - 0.5)
            elif act.role == "duke_finisher":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-3.9, tempo=1.01, formant_dark_semitones=-1.0)
                seg = _master_register(seg, drive=1.94, sub_mix=0.24, chest_hz=108.0, chest_db=7.0, presence_hz=2550.0, presence_db=6.0, target_rms_db=-8.8, ceiling=0.98, boost_db=boost + 0.9)
            else:
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-6.1, tempo=0.95, formant_dark_semitones=-1.35)
                if "hell" in act.plain_text.lower():
                    seg = _apply_terminal_hell_glide(seg, drop_semitones=-1.7)
                seg = _master_register(seg, drive=2.0, sub_mix=0.30, chest_hz=88.0, chest_db=7.6, presence_hz=2450.0, presence_db=5.8, echo_ms=(90, 180), echo_gains=(0.24, 0.11), target_rms_db=-8.5, ceiling=0.98, boost_db=boost + 1.1)
                seg = _mix_underlay(seg, _subtle_sub_impact(0.30, f0=58.0, f1=27.0, gain=0.48), offset=max(0, int(len(seg) * 0.44)))
            timeline.append(seg)
            if act.add_shotgun_cock_after:
                timeline.extend((silence(38), _realistic_shotgun_cock(peak=0.92), silence(62)))
            elif act.pause_after_ms > 0 and idx < (len(acts) - 1):
                timeline.append(silence(act.pause_after_ms))
        master = np.concatenate(timeline) * vol
        if vol > 1.0:
            master = (0.985 * np.tanh(master / 0.985)).astype(np.float32)
        _write_wav_f32(dest_path, master, sr=SAMPLE_RATE)
        return dest_path.is_file() and dest_path.stat().st_size > 44
    except Exception as err:
        logger.warning("[QUAKE-VOCALIZER] Pattern vocalization fallback (%s)", type(err).__name__)
        return False
