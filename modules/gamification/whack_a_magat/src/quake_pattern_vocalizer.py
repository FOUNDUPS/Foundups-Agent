# -*- coding: utf-8 -*-
"""
Multi-Act Pattern Vocalization Engine for MAGADOOM (Quake III Arena x Duke Nukem x Hell Drop).
Decomposes MAGADOOM callouts into 4 dramatic registers: Quake Herald, Apocalypse Roar,
Duke Nukem Close-Mic Cigar-Gravel Swagger (+ shotgun rack), and Lower Hell / Duke Finisher Drop.
WSP Compliance: WSP 3, WSP 11, WSP 62 (<500 LOC), WSP 71, WSP 84, WSP 90, WSP 91.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging, os, re, shutil, subprocess, sys, wave
from pathlib import Path
from typing import List, Optional, Sequence, Tuple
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
    (re.compile(r"\bUn Dao Du\b", re.IGNORECASE), "Un Dow Doo"),
    (re.compile(r"\bFound Ups\b", re.IGNORECASE), "Foundupps"),
    (re.compile(r"\bFoundups\b", re.IGNORECASE), "Foundupps"),
    (re.compile(r"\bAntifa F M\b", re.IGNORECASE), "Antifa F.M."),
    (re.compile(r"\bMove 2 Japan\b", re.IGNORECASE), "Move to Japan"),
    (re.compile(r"\bB F G 9000\b", re.IGNORECASE), "B.F.G. nine thousand"),
    (re.compile(r"\b24 hours\b", re.IGNORECASE), "twenty-four hours"),
    (re.compile(r"\b1 hour\b", re.IGNORECASE), "one hour"),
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
    "KILLING SPREE!", "RAMPAGE!", "DOMINATING!", "UNSTOPPABLE!",
    "GODLIKE!", "WICKED SICK!", "IMMORTAL!", "CENTURY OF PAIN!",
)


@dataclass(frozen=True)
class VocalAct:
    """Single dramatic act within a multi-register MAGADOOM vocalization."""
    role: str
    plain_text: str
    sapi_xml: str
    pause_after_ms: int = 55
    add_shotgun_cock_after: bool = False


def normalize_for_vocalizer_phonetics(text: str) -> str:
    """Rewrite spoken ecosystem handles and acronyms so SAPI5 never spells 'U-P-S' or 'day-oh'."""
    out = str(text or "").strip()
    for pat, repl in _PHONETIC_REPLACEMENTS:
        out = pat.sub(repl, out)
    return out


def _duke_finisher_for_script(script: str) -> str:
    upper = script.upper()
    if any(k in upper for k in ("GODLIKE", "LUDICROUS", "MONSTER", "CENTURY", "IMMORTAL")):
        return "Hail to the king, baby."
    if any(k in upper for k in ("KILLING SPREE", "RAMPAGE", "DOMINATING", "UNSTOPPABLE")):
        return "Come get some."
    if "WHACK!" in upper:
        return "Damn, I'm good."
    if "MEGA PUNISHMENT" in upper or "DEVASTATOR" in upper:
        return "Rest in pieces."
    if "TACTICAL NUKE" in upper or "CRUSHING BLOW" in upper:
        return "Come get some."
    if "SHOTGUN BLAST" in upper:
        return "Groovy."
    return "Hail to the king, baby."


def decompose_callout_into_acts(
    script: str, *, event_kind: str = "frag",
    mod_spoken: str = "Moderator", target_spoken: str = "Intruder",
) -> List[VocalAct]:
    """Decompose a MAGADOOM callout script into typed Quake x Duke Nukem x Hell vocal acts."""
    remaining = str(script or "").strip()
    if not remaining:
        return []
    acts: List[VocalAct] = []
    herald_parts: List[str] = []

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
            herald_parts.append(sp)
            remaining = remaining[: -len(sp)].strip()
            break

    if herald_parts:
        herald_plain = " ".join(herald_parts)
        herald_phon = xml_escape(normalize_for_vocalizer_phonetics(herald_plain))
        herald_emph = re.sub(r"\b([A-Z]{4,}(?:\s+[A-Z]{4,})*!)", r"<emph>\1</emph>", herald_phon)
        acts.append(VocalAct(
            role="herald", plain_text=herald_plain,
            sapi_xml=f'<rate absspeed="5"><pitch absmiddle="-3">{herald_emph}</pitch></rate>',
            pause_after_ms=55,
        ))

    has_hell_drop = False
    hell_match = re.search(r"\s*See you in hell!?\s*$", remaining, flags=re.IGNORECASE)
    if hell_match:
        has_hell_drop = True
        remaining = remaining[: hell_match.start()].strip()

    for banner in _BANNER_PREFIXES:
        if remaining.upper().startswith(banner):
            b_phon = xml_escape(normalize_for_vocalizer_phonetics(banner))
            acts.append(VocalAct(
                role="apocalypse", plain_text=banner,
                sapi_xml=f'<rate absspeed="1"><pitch absmiddle="-6"><emph>{b_phon}</emph></pitch></rate>',
                pause_after_ms=48,
            ))
            remaining = remaining[len(banner) :].strip()
            break

    if remaining:
        duke_phon = xml_escape(normalize_for_vocalizer_phonetics(remaining))
        tgt_phon = xml_escape(normalize_for_vocalizer_phonetics(target_spoken))
        if tgt_phon and tgt_phon in duke_phon:
            duke_phon = duke_phon.replace(tgt_phon, f"<emph>{tgt_phon}</emph>", 1)
        acts.append(VocalAct(
            role="duke_swagger", plain_text=remaining,
            sapi_xml=f'<rate absspeed="3"><pitch absmiddle="-5">{duke_phon}</pitch></rate>',
            pause_after_ms=30, add_shotgun_cock_after=True,
        ))

    if has_hell_drop or event_kind == "apocalypse":
        acts.append(VocalAct(
            role="hell_drop", plain_text="See you in hell.",
            sapi_xml='<rate absspeed="0"><pitch absmiddle="-10">See you <silence msec="65"/> in <emph>hell.</emph></pitch></rate>',
            pause_after_ms=0,
        ))
    elif acts:
        if not acts[-1].add_shotgun_cock_after:
            last = acts[-1]
            acts[-1] = VocalAct(last.role, last.plain_text, last.sapi_xml, last.pause_after_ms, True)
        finisher = _duke_finisher_for_script(script)
        fin_escaped = xml_escape(finisher)
        acts.append(VocalAct(
            role="duke_finisher", plain_text=finisher,
            sapi_xml=f'<rate absspeed="2"><pitch absmiddle="-8"><emph>{fin_escaped}</emph></pitch></rate>',
            pause_after_ms=0,
        ))
    return acts


def _find_ffmpeg_with_rubberband() -> Optional[str]:
    for cand in (shutil.which("ffmpeg"), r"C:\ffmpeg\bin\ffmpeg.exe"):
        if cand and Path(cand).is_file():
            return str(cand)
    return None


def _write_wav_f32(path: Path, samples: "np.ndarray", sr: int = SAMPLE_RATE) -> None:
    pcm16 = (np.clip(samples, -0.98, 0.98) * 32767.0).astype(np.int16)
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


def _apply_terminal_hell_glide(x: "np.ndarray", drop_semitones: float = -1.7) -> "np.ndarray":
    """Smooth downward terminal pitch contour on 'in hell.' so the final word drops deeper into the abyss."""
    n = len(x)
    if n < int(0.18 * SAMPLE_RATE):
        return x
    split = int(n * 0.44)
    head, tail = x[:split], x[split:]
    m = len(tail)
    inst_rate = np.linspace(1.0, 2.0 ** (drop_semitones / 12.0), m, dtype=np.float64)
    out_len = int(round(m / float(np.mean(inst_rate))))
    query = np.linspace(0.0, m - 1, out_len, dtype=np.float64)
    glided_tail = np.interp(query, np.arange(m, dtype=np.float64), tail).astype(np.float32)
    return np.concatenate([head, glided_tail])


def _master_register(
    x: "np.ndarray", *, drive: float = 1.55, sub_mix: float = 0.14, chest_hz: float = 120.0,
    chest_db: float = 5.0, presence_hz: float = 2500.0, presence_db: float = 4.8, air_db: float = 2.4,
    echo_ms: Tuple[int, ...] = (), echo_gains: Tuple[float, ...] = (),
) -> "np.ndarray":
    if len(x) == 0:
        return x
    x = x / max(float(np.max(np.abs(x))), 1e-4) * 0.84
    y = sp_signal.sosfilt(sp_signal.butter(2, 50.0 / (SAMPLE_RATE / 2.0), btype="highpass", output="sos"), x)
    b1, a1 = sp_signal.iirpeak(chest_hz / (SAMPLE_RATE / 2.0), Q=1.0)
    y = y + ((10.0 ** (chest_db / 20.0)) - 1.0) * sp_signal.lfilter(b1, a1, y)
    b2, a2 = sp_signal.iirpeak(presence_hz / (SAMPLE_RATE / 2.0), Q=1.1)
    y = y + ((10.0 ** (presence_db / 20.0)) - 1.0) * sp_signal.lfilter(b2, a2, y)
    sos_air = sp_signal.butter(1, 4200.0 / (SAMPLE_RATE / 2.0), btype="highpass", output="sos")
    y = y + ((10.0 ** (air_db / 20.0)) - 1.0) * sp_signal.sosfilt(sos_air, y)

    if sub_mix > 0.0:
        fund = sp_signal.sosfilt(sp_signal.butter(2, [65.0 / (SAMPLE_RATE / 2.0), 230.0 / (SAMPLE_RATE / 2.0)], btype="bandpass", output="sos"), x)
        zc = (fund[:-1] <= 0.0) & (fund[1:] > 0.0)
        parity = np.ones(len(fund), dtype=np.float32)
        parity[1:] = np.where((np.cumsum(zc) % 2) == 1, -1.0, 1.0)
        sos_lp = sp_signal.butter(2, 140.0 / (SAMPLE_RATE / 2.0), btype="lowpass", output="sos")
        y = y + sub_mix * sp_signal.sosfilt(sos_lp, np.abs(fund) * parity) * 1.45

    y = (np.tanh(drive * np.maximum(y, 0.0)) + np.tanh((drive * 0.82) * np.minimum(y, 0.0))).astype(np.float32)
    if echo_ms and echo_gains:
        out = y.copy()
        dark_y = sp_signal.sosfilt(sp_signal.butter(1, 2600.0 / (SAMPLE_RATE / 2.0), btype="lowpass", output="sos"), y)
        for d_ms, g in zip(echo_ms, echo_gains):
            d_s = int((d_ms / 1000.0) * SAMPLE_RATE)
            if d_s > 0:
                pad = np.zeros(len(out) + d_s, dtype=np.float32)
                pad[: len(out)] += out
                pad[d_s : d_s + len(y)] += dark_y * float(g)
                out = pad
        y = out
    return (y / max(float(np.max(np.abs(y))), 1e-4) * 0.91).astype(np.float32)


def _subtle_sub_impact(dur_s: float = 0.18, f0: float = 68.0, f1: float = 30.0, gain: float = 0.48) -> "np.ndarray":
    n = int(dur_s * SAMPLE_RATE)
    t = np.linspace(0.0, dur_s, n, endpoint=False)
    ph = 2.0 * np.pi * np.cumsum(f0 * ((f1 / f0) ** (t / dur_s))) / SAMPLE_RATE
    rng = np.random.default_rng(77)
    thump = sp_signal.sosfilt(sp_signal.butter(2, 230.0 / (SAMPLE_RATE / 2.0), btype="lowpass", output="sos"), rng.standard_normal(n).astype(np.float32)) * np.exp(-36.0 * t)
    env = np.minimum(1.0, t / 0.005) * np.exp(-5.0 * t / dur_s)
    return (np.tanh(1.6 * (np.sin(ph) + 0.48 * thump)) * env * gain).astype(np.float32)


def _realistic_shotgun_cock() -> "np.ndarray":
    dur = 0.18
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    raw = np.random.default_rng(1996).standard_normal(n).astype(np.float32)
    click_hi = sp_signal.sosfilt(sp_signal.butter(2, [1450.0 / (SAMPLE_RATE / 2.0), 6600.0 / (SAMPLE_RATE / 2.0)], btype="bandpass", output="sos"), raw)
    clack_lo = sp_signal.sosfilt(sp_signal.butter(2, [280.0 / (SAMPLE_RATE / 2.0), 1100.0 / (SAMPLE_RATE / 2.0)], btype="bandpass", output="sos"), raw)
    e1 = np.where(t >= 0.005, np.exp(-88.0 * np.maximum(0.0, t - 0.005)), 0.0)
    e2 = np.where(t >= 0.084, 1.32 * np.exp(-72.0 * np.maximum(0.0, t - 0.084)), 0.0)
    return (np.tanh(2.25 * (0.76 * click_hi + 0.56 * clack_lo) * (e1 + e2)) * 0.56).astype(np.float32)


def _mix_underlay(voice: "np.ndarray", sfx: "np.ndarray", offset: int = 0) -> "np.ndarray":
    out = np.zeros(max(len(voice), offset + len(sfx)), dtype=np.float32)
    out[: len(voice)] += voice
    out[offset : offset + len(sfx)] += sfx
    return np.clip(out, -0.96, 0.96)


def synthesize_pattern_vocalized_callout(
    *, script: str, event_kind: str, mod_spoken: str, target_spoken: str, dest_path: Path, work_dir: Path,
) -> bool:
    """Render full Multi-Act Quake III Arena x Duke Nukem x Hell Drop WAV on Windows."""
    if sys.platform != "win32" or not _HAS_DSP_LIBS:
        return False
    ffmpeg_bin = _find_ffmpeg_with_rubberband()
    if not ffmpeg_bin:
        return False
    acts = decompose_callout_into_acts(script, event_kind=event_kind, mod_spoken=mod_spoken, target_spoken=target_spoken)
    if not acts:
        return False

    try:
        raw_paths = _synth_sapi_xml_batch(acts, work_dir)
        timeline: List["np.ndarray"] = []
        silence = lambda ms: np.zeros(int((ms / 1000.0) * SAMPLE_RATE), dtype=np.float32)

        for idx, (act, raw_p) in enumerate(zip(acts, raw_paths)):
            sculpted_p = work_dir / f"act_rb_{idx}.wav"
            if act.role == "herald":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-2.1, tempo=1.10, formant_dark_semitones=-0.7)
                seg = _master_register(seg, drive=1.48, sub_mix=0.08, chest_db=4.5, presence_db=5.0, echo_ms=(42, 84), echo_gains=(0.20, 0.09))
                seg = _mix_underlay(seg, _subtle_sub_impact(0.14, f0=92.0, f1=44.0, gain=0.33), offset=0)
            elif act.role == "apocalypse":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-3.8, tempo=0.95, formant_dark_semitones=-1.0)
                seg = _master_register(seg, drive=1.92, sub_mix=0.22, chest_hz=106.0, chest_db=6.6, presence_db=5.5, echo_ms=(72, 144), echo_gains=(0.28, 0.14))
                seg = _mix_underlay(seg, _subtle_sub_impact(0.24, f0=74.0, f1=29.0, gain=0.46), offset=0)
            elif act.role == "duke_swagger":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-2.4, tempo=1.06, formant_dark_semitones=-0.85)
                seg = _master_register(seg, drive=1.85, sub_mix=0.16, chest_hz=128.0, chest_db=6.2, presence_hz=2300.0, presence_db=5.6)
            elif act.role == "duke_finisher":
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-4.0, tempo=1.02, formant_dark_semitones=-1.0)
                seg = _master_register(seg, drive=1.90, sub_mix=0.22, chest_hz=108.0, chest_db=6.8, presence_hz=2400.0, presence_db=5.6)
            else:
                seg = _rubberband_sculpt(ffmpeg_bin, raw_p, sculpted_p, semitones=-6.1, tempo=0.95, formant_dark_semitones=-1.35)
                if "hell" in act.plain_text.lower():
                    seg = _apply_terminal_hell_glide(seg, drop_semitones=-1.7)
                seg = _master_register(seg, drive=1.98, sub_mix=0.30, chest_hz=88.0, chest_db=7.6, presence_hz=2450.0, presence_db=5.6, echo_ms=(90, 180), echo_gains=(0.24, 0.11))
                seg = _mix_underlay(seg, _subtle_sub_impact(0.30, f0=48.0, f1=25.0, gain=0.44), offset=max(0, int(len(seg) * 0.44)))

            timeline.append(seg)
            if act.add_shotgun_cock_after:
                timeline.extend((silence(28), _realistic_shotgun_cock(), silence(58)))
            elif act.pause_after_ms > 0 and idx < (len(acts) - 1):
                timeline.append(silence(act.pause_after_ms))

        _write_wav_f32(dest_path, np.concatenate(timeline), sr=SAMPLE_RATE)
        return dest_path.is_file() and dest_path.stat().st_size > 44
    except Exception as err:
        logger.warning("[QUAKE-VOCALIZER] Pattern vocalization fallback (%s)", type(err).__name__)
        return False
