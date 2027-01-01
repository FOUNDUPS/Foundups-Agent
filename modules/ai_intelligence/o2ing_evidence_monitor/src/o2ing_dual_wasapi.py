# -*- coding: utf-8 -*-
"""Multi-Role Synchronized Dual-Bus WASAPI Capture (`O2ING-SIGNAL-ARTIFACT-20261227#S06`).

Captures BOTH active speaker loopback (`tts_output`, selecting whichever active Windows `eRender`
endpoint—`eConsole`, `eMultimedia`, or `eCommunications`—carries live audio signal) AND dedicated
microphone input (`spoken_input`, selecting the active `eCapture` endpoint such as wireless headset
mic) simultaneously in parallel worker threads without blocking the daemon `asyncio` loop.

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 71: Local-only PCM capture; zero external upload.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import sys
import threading
import time
from typing import List, Optional, Tuple
import uuid

import numpy as np


def _downsample_16k_mono(raw_frames: np.ndarray, src_rate: int, channels: int) -> np.ndarray:
    arr = np.asarray(raw_frames, dtype=np.float32)
    if channels > 1 and arr.size >= channels:
        usable = (arr.size // channels) * channels
        arr = arr[:usable].reshape(-1, channels).mean(axis=1)
    else:
        arr = arr.reshape(-1)
    if src_rate == 16000 or arr.size == 0:
        return arr.astype(np.float32)
    if src_rate == 48000 and arr.size >= 3:
        usable = (arr.size // 3) * 3
        return arr[:usable].reshape(-1, 3).mean(axis=1).astype(np.float32)
    target_len = max(1, int(round(arr.size * (16000.0 / float(src_rate)))))
    x_old = np.linspace(0.0, 1.0, num=arr.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
    return np.interp(x_new, x_old, arr).astype(np.float32)


def capture_wasapi_endpoint_sync(
    *,
    data_flow: int,
    role: int,
    duration_sec: float,
) -> Optional[Tuple[np.ndarray, str, int, int, int, int]]:
    """Capture `duration_sec` from Windows WASAPI (`data_flow=0` loopback render, `1` capture mic)."""
    if not sys.platform.startswith("win"):
        return None

    class _GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", ctypes.c_uint32),
            ("Data2", ctypes.c_uint16),
            ("Data3", ctypes.c_uint16),
            ("Data4", ctypes.c_ubyte * 8),
        ]

        @classmethod
        def parse(cls, s: str) -> "_GUID":
            b = uuid.UUID(s).bytes_le
            return cls(
                int.from_bytes(b[0:4], "little"),
                int.from_bytes(b[4:6], "little"),
                int.from_bytes(b[6:8], "little"),
                (ctypes.c_ubyte * 8)(*b[8:16]),
            )

    class _WFX(ctypes.Structure):
        _fields_ = [
            ("wFormatTag", wintypes.WORD),
            ("nChannels", wintypes.WORD),
            ("nSamplesPerSec", wintypes.DWORD),
            ("nAvgBytesPerSec", wintypes.DWORD),
            ("nBlockAlign", wintypes.WORD),
            ("wBitsPerSample", wintypes.WORD),
            ("cbSize", wintypes.WORD),
        ]

    class _PKEY(ctypes.Structure):
        _fields_ = [("fmtid", _GUID), ("pid", wintypes.DWORD)]

    class _PVAR(ctypes.Structure):
        _fields_ = [
            ("vt", wintypes.USHORT),
            ("r1", wintypes.USHORT),
            ("r2", wintypes.USHORT),
            ("r3", wintypes.USHORT),
            ("pwszVal", wintypes.LPWSTR),
            ("pad", ctypes.c_uint64),
        ]

    ole32 = ctypes.oledll.ole32
    ole32.CoInitializeEx(None, 0)
    p_enum = ctypes.c_void_p()
    p_dev = ctypes.c_void_p()
    p_store = ctypes.c_void_p()
    p_cli = ctypes.c_void_p()
    p_cap = ctypes.c_void_p()
    stream_flags = 0x00020000 if data_flow == 0 else 0x0
    try:
        if (
            ole32.CoCreateInstance(
                ctypes.byref(_GUID.parse("{BCDE0395-E52F-467C-8E3D-C4579291692E}")),
                None,
                23,
                ctypes.byref(_GUID.parse("{A95664D2-9614-4F35-A746-DE8DB63617E6}")),
                ctypes.byref(p_enum),
            )
            != 0
        ):
            return None
        vt_e = ctypes.cast(ctypes.cast(p_enum, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        if (
            ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(vt_e[4])(
                p_enum, int(data_flow), int(role), ctypes.byref(p_dev)
            )
            != 0
        ):
            return None
        vt_d = ctypes.cast(ctypes.cast(p_dev, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        friendly = f"WASAPI_flow{data_flow}_role{role}"
        if ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p))(vt_d[4])(p_dev, 0, ctypes.byref(p_store)) == 0 and p_store.value:
            vt_s = ctypes.cast(ctypes.cast(p_store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            pv = _PVAR()
            pkey = _PKEY(_GUID.parse("{a45c254e-df1c-4efd-8020-67d146a850e0}"), 14)
            if ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_PKEY), ctypes.POINTER(_PVAR))(vt_s[5])(p_store, ctypes.byref(pkey), ctypes.byref(pv)) == 0 and pv.pwszVal:
                friendly = str(pv.pwszVal)

        if (
            ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(vt_d[3])(
                p_dev, ctypes.byref(_GUID.parse("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}")), 23, None, ctypes.byref(p_cli)
            )
            != 0
        ):
            return None
        vt_c = ctypes.cast(ctypes.cast(p_cli, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        pwfx = ctypes.POINTER(_WFX)()
        if ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.POINTER(_WFX)))(vt_c[8])(p_cli, ctypes.byref(pwfx)) != 0:
            return None
        rate = int(pwfx.contents.nSamplesPerSec)
        ch = int(pwfx.contents.nChannels)
        bits = int(pwfx.contents.wBitsPerSample)
        align = int(pwfx.contents.nBlockAlign)
        if (
            ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, wintypes.DWORD, ctypes.c_longlong, ctypes.c_longlong, ctypes.POINTER(_WFX), ctypes.c_void_p)(vt_c[3])(
                p_cli, 0, stream_flags, 2_500_000, 0, pwfx, None
            )
            != 0
        ):
            return None
        if (
            ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))(vt_c[14])(
                p_cli, ctypes.byref(_GUID.parse("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")), ctypes.byref(p_cap)
            )
            != 0
        ):
            return None
        vt_cap = ctypes.cast(ctypes.cast(p_cap, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        fn_next = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.UINT))(vt_cap[5])
        fn_get = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.POINTER(ctypes.c_ubyte)),
            ctypes.POINTER(wintypes.UINT),
            ctypes.POINTER(wintypes.DWORD),
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.POINTER(ctypes.c_uint64),
        )(vt_cap[3])
        fn_rel = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.UINT)(vt_cap[4])
        fn_start = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt_c[10])
        fn_stop = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt_c[11])

        chunks: List[np.ndarray] = []
        discont = 0
        fn_start(p_cli)
        t_end = time.monotonic() + max(0.25, float(duration_sec))
        while time.monotonic() < t_end:
            pkt = wintypes.UINT(0)
            fn_next(p_cap, ctypes.byref(pkt))
            if pkt.value == 0:
                time.sleep(0.02)
                continue
            while pkt.value > 0:
                dptr = ctypes.POINTER(ctypes.c_ubyte)()
                nf = wintypes.UINT(0)
                fl = wintypes.DWORD(0)
                dp = ctypes.c_uint64(0)
                qp = ctypes.c_uint64(0)
                if fn_get(p_cap, ctypes.byref(dptr), ctypes.byref(nf), ctypes.byref(fl), ctypes.byref(dp), ctypes.byref(qp)) != 0:
                    break
                if fl.value & 0x1:
                    discont += 1
                if nf.value > 0:
                    if fl.value & 0x2:
                        chunks.append(np.zeros(int(nf.value) * ch, dtype=np.float32))
                    else:
                        raw = ctypes.string_at(dptr, int(nf.value) * align)
                        if bits == 32:
                            chunks.append(np.frombuffer(raw, dtype=np.float32).copy())
                        else:
                            chunks.append(np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0)
                fn_rel(p_cap, nf.value)
                fn_next(p_cap, ctypes.byref(pkt))
        fn_stop(p_cli)
        full = np.concatenate(chunks) if chunks else np.zeros(int(16000 * duration_sec), dtype=np.float32)
        mono16 = _downsample_16k_mono(full, rate, ch)
        return (mono16, friendly, rate, ch, bits, discont)
    except Exception:
        return None
    finally:
        for ptr in (p_cap, p_cli, p_store, p_dev, p_enum):
            if ptr.value:
                vt = ctypes.cast(ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
                ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(ptr)


def capture_synchronized_dual_wasapi_pair(
    duration_sec: float,
) -> Tuple[
    Optional[Tuple[np.ndarray, str, int, int, int, int]],
    Optional[Tuple[np.ndarray, str, int, int, int, int]],
]:
    """Simultaneously capture best active render loopback (`eConsole`/`eCommunications`) + dedicated mic."""
    results: dict = {"out_console": None, "out_comm": None, "in_mic": None}

    def _run(slot: str, flow: int, role: int) -> None:
        results[slot] = capture_wasapi_endpoint_sync(data_flow=flow, role=role, duration_sec=duration_sec)

    t1 = threading.Thread(target=_run, args=("out_console", 0, 0), daemon=True)
    t2 = threading.Thread(target=_run, args=("out_comm", 0, 2), daemon=True)
    t3 = threading.Thread(target=_run, args=("in_mic", 1, 2), daemon=True)
    for t in (t1, t2, t3):
        t.start()
    for t in (t1, t2, t3):
        t.join(timeout=duration_sec + 1.5)

    c0 = results["out_console"]
    c2 = results["out_comm"]
    best_out = c0
    if c2 is not None:
        p0 = float(np.max(np.abs(c0[0]))) if (c0 is not None and c0[0].size) else 0.0
        p2 = float(np.max(np.abs(c2[0]))) if c2[0].size else 0.0
        if best_out is None or p2 > p0 * 1.25:
            best_out = c2
    return (best_out, results["in_mic"])
