# -*- coding: utf-8 -*-
"""Verified Python <-> Blood v0.0.26 WASM Adapter for `seo_kernel.wasm`.

Enforces WSP 71 fail-closed SHA-256 + 0-host-import verification and provides
100% bit-identical pure-Python parity inside offline tests / `EffectGuard`.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

EXPECTED_SEO_WASM_SHA256 = "99c2fc790c6f13d0d3735bc90f951cc5f90843a566f33a4bb482887e16e7748a"
EXPECTED_SEO_WASM_BYTES = 3859
REQUIRED_SEO_EXPORTS = frozenset({
    "memory",
    "seo_root",
    "seo_score_metadata_packed",
    "seo_autoresearch_lift_packed",
    "seo_reschedule_priority",
})

MODULE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WASM_PATH = MODULE_ROOT / "wasm" / "seo_kernel.wasm"
RUNNER_MJS_PATH = Path(__file__).resolve().parent / "seo_wasm_runner.mjs"
_SUBPROCESS_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)

FLAG_LONG_FORM_UPLOAD = 1
FLAG_PLACEHOLDER_OR_HIGHLIGHT = 2
FLAG_GENERIC_TEMPLATE_SPAM = 4
FLAG_HAS_ASK_GROUNDING = 8
FLAG_TOPIC_ALIGNED = 16

ISSUE_PLACEHOLDER = 1
ISSUE_TEMPLATE_SPAM = 2
ISSUE_TITLE_HASHTAG_STUFFED = 4
ISSUE_TITLE_LENGTH = 8
ISSUE_DESC_THIN = 16
ISSUE_DESC_HASHTAG_EXCESS = 32
ISSUE_MISSING_CHAPTERS = 64
ISSUE_TOPIC_DRIFT = 128

TIER_CRITICAL_REWRITE = 0
TIER_UPGRADE_RECOMMENDED = 1
TIER_PASS = 2

LIFT_PENDING_24H = 0
LIFT_NEUTRAL = 1
LIFT_CONFIRMED = 2
LIFT_UNDERPERFORMED = 3

WIN_24H = 1
WIN_72H = 2
WIN_7D = 4

VERDICT_NAMES = {
    LIFT_PENDING_24H: "PENDING_24H",
    LIFT_NEUTRAL: "NEUTRAL",
    LIFT_CONFIRMED: "LIFT_CONFIRMED",
    LIFT_UNDERPERFORMED: "UNDERPERFORMED",
}


def _read_uleb128(data: bytes, offset: int) -> Tuple[int, int]:
    res, shift = 0, 0
    while True:
        b = data[offset]
        offset += 1
        res |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            return res, offset
        shift += 7


def verify_seo_wasm_artifact(wasm_path: Optional[Path] = None) -> Dict[str, Any]:
    target = Path(wasm_path) if wasm_path is not None else DEFAULT_WASM_PATH
    if target.is_symlink() or not target.is_file():
        raise ValueError(f"Missing regular WASM file: {target}")
    raw = target.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != EXPECTED_SEO_WASM_SHA256:
        raise ValueError(f"seo_kernel.wasm SHA-256 mismatch: expected {EXPECTED_SEO_WASM_SHA256}, got {sha}")
    if raw[:8] != b"\x00asm\x01\x00\x00\x00":
        raise ValueError("Invalid WASM binary header")
    pos, imports_cnt, exports = 8, 0, []
    while pos < len(raw):
        sec_id = raw[pos]
        pos += 1
        sec_len, pos = _read_uleb128(raw, pos)
        sec_end = pos + sec_len
        if sec_id == 2:
            cnt, _ = _read_uleb128(raw, pos)
            imports_cnt += cnt
        elif sec_id == 7:
            cnt, cur = _read_uleb128(raw, pos)
            for _ in range(cnt):
                nlen, cur = _read_uleb128(raw, cur)
                exports.append(raw[cur : cur + nlen].decode("utf-8"))
                cur += nlen + 1
                _, cur = _read_uleb128(raw, cur)
        pos = sec_end
    if imports_cnt != 0:
        raise ValueError(f"WSP 71 violation: expected 0 host imports, got {imports_cnt}")
    missing = sorted(REQUIRED_SEO_EXPORTS - set(exports))
    if missing:
        raise ValueError(f"seo_kernel.wasm missing exports: {missing}")
    return {"wasm_bytes": len(raw), "sha256": sha, "host_imports": 0, "exports": exports}


def py_score_seo_metadata(
    title_chars: int,
    title_hashtags: int,
    desc_chars: int,
    desc_hashtags: int,
    chapter_count: int,
    flags: int,
) -> Tuple[int, int, int]:
    """100% bit-identical Python parity oracle for `seo_score_metadata_packed`."""
    score = 5000
    issues = 0
    is_upload = (flags & FLAG_LONG_FORM_UPLOAD) != 0
    is_placeholder = (flags & FLAG_PLACEHOLDER_OR_HIGHLIGHT) != 0
    is_template_spam = (flags & FLAG_GENERIC_TEMPLATE_SPAM) != 0
    has_grounding = (flags & FLAG_HAS_ASK_GROUNDING) != 0
    topic_aligned = (flags & FLAG_TOPIC_ALIGNED) != 0

    if 28 <= title_chars <= 72:
        score += 1800
    elif 18 <= title_chars <= 95:
        score += 700
    else:
        issues |= ISSUE_TITLE_LENGTH
        score = score - 1400 if score >= 1400 else 0

    if title_hashtags == 0:
        score += 900
    elif title_hashtags == 1:
        score += 200
    else:
        issues |= ISSUE_TITLE_HASHTAG_STUFFED
        score = score - 2200 if score >= 2200 else 0

    if is_placeholder:
        issues |= ISSUE_PLACEHOLDER
        score = score - 3500 if score >= 3500 else 0
    if is_template_spam:
        issues |= ISSUE_TEMPLATE_SPAM
        score = score - 2800 if score >= 2800 else 0

    min_desc = 110 if is_upload else 55
    if desc_chars >= min_desc:
        score += 1200
    else:
        issues |= ISSUE_DESC_THIN
        score = score - 900 if score >= 900 else 0

    if 1 <= desc_hashtags <= 5:
        score += 600
    elif desc_hashtags > 5:
        issues |= ISSUE_DESC_HASHTAG_EXCESS
        score = score - 800 if score >= 800 else 0

    if is_upload:
        if chapter_count >= 3:
            score += 700
        else:
            issues |= ISSUE_MISSING_CHAPTERS
            score = score - 400 if score >= 400 else 0

    if has_grounding:
        if topic_aligned:
            score += 1200
        else:
            issues |= ISSUE_TOPIC_DRIFT
            score = score - 1100 if score >= 1100 else 0

    score = min(10000, score)
    if (is_placeholder or is_template_spam or title_hashtags >= 2) and score >= 4400:
        score = 4400

    tier = TIER_PASS if score >= 7500 else (TIER_UPGRADE_RECOMMENDED if score >= 4500 else TIER_CRITICAL_REWRITE)
    return (tier, issues, score)


def py_autoresearch_lift(
    elapsed_sec: int,
    views_before: int,
    age_days_x100_before: int,
    views_now: int,
) -> Tuple[int, int, int, int]:
    """100% bit-identical Python parity oracle for `seo_autoresearch_lift_packed`."""
    if elapsed_sec < 86400:
        return (LIFT_PENDING_24H, 0, 0, 0)
    win_mask = (WIN_24H | WIN_72H | WIN_7D) if elapsed_sec >= 604800 else (
        (WIN_24H | WIN_72H) if elapsed_sec >= 259200 else WIN_24H
    )
    pos_delta = max(0, int(views_now) - int(views_before))
    safe_age_x100 = max(100, int(age_days_x100_before))
    vpd_before_milli = max(250, (int(views_before) * 100000) // safe_age_x100)
    vpd_after_milli = (pos_delta * 86400 * 1000) // max(86400, int(elapsed_sec))
    raw_ratio_bp = (vpd_after_milli * 10000) // vpd_before_milli
    ratio_u16 = min(65535, raw_ratio_bp)
    if pos_delta > 0 and raw_ratio_bp >= 12500:
        verdict = LIFT_CONFIRMED
    elif elapsed_sec >= 604800 and raw_ratio_bp < 8000:
        verdict = LIFT_UNDERPERFORMED
    else:
        verdict = LIFT_NEUTRAL
    return (verdict, win_mask, ratio_u16, pos_delta)


def py_reschedule_priority(
    views: int,
    cutoff_views: int,
    age_days_x100: int,
    seo_score_bp: int,
    blocked_flag: int,
) -> int:
    """100% bit-identical Python parity oracle for `seo_reschedule_priority`."""
    if blocked_flag != 0 or age_days_x100 < 100:
        return 0
    eff_cutoff = max(1, int(cutoff_views))
    if views >= eff_cutoff:
        return 0
    view_gap_bp = ((eff_cutoff - views) * 10000) // eff_cutoff
    seo_gap_bp = 10000 - min(max(0, int(seo_score_bp)), 10000)
    maturity_bonus = min(int(age_days_x100) // 10, 3000)
    zero_view_bonus = 2500 if views == 0 else 0
    return 1 + view_gap_bp + seo_gap_bp + maturity_bonus + zero_view_bonus


class _SeoWasmWorker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen[str]] = None

    def call(self, payload: Dict[str, Any]) -> Any:
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                verify_seo_wasm_artifact()
                node_bin = shutil.which("node")
                if not node_bin:
                    raise RuntimeError("node runtime unavailable for seo_kernel.wasm")
                self._proc = subprocess.Popen(
                    [node_bin, str(RUNNER_MJS_PATH), str(DEFAULT_WASM_PATH), EXPECTED_SEO_WASM_SHA256, "--stream"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    encoding="utf-8",
                    creationflags=_SUBPROCESS_FLAGS,
                )
            assert self._proc.stdin and self._proc.stdout
            self._proc.stdin.write(json.dumps(payload) + "\n")
            self._proc.stdin.flush()
            line = self._proc.stdout.readline()
            resp = json.loads(line)
            if not resp.get("ok"):
                raise RuntimeError(resp.get("error") or "seo_kernel WASM error")
            return resp["result"]

    def close(self) -> None:
        with self._lock:
            if self._proc is not None:
                try:
                    if self._proc.stdin:
                        self._proc.stdin.close()
                    self._proc.wait(timeout=1.0)
                except Exception:
                    self._proc.kill()
                self._proc = None


_WORKER = _SeoWasmWorker()
atexit.register(_WORKER.close)


def _use_wasm(backend: str) -> bool:
    if backend == "wasm":
        return True
    if backend == "python":
        return False
    if os.getenv("PYTHON_DOTENV_DISABLED") == "1" or "PYTEST_CURRENT_TEST" in os.environ:
        return False
    return os.getenv("YT_BLOOD_WASM_LIVE", "1").strip().lower() in {"1", "true", "yes"}


def score_seo_metadata(
    title_chars: int,
    title_hashtags: int,
    desc_chars: int,
    desc_hashtags: int,
    chapter_count: int,
    flags: int,
    *,
    backend: str = "auto",
) -> Tuple[int, int, int]:
    if _use_wasm(backend):
        r = _WORKER.call({
            "op": "score_metadata",
            "title_chars": max(0, int(title_chars)),
            "title_hashtags": max(0, int(title_hashtags)),
            "desc_chars": max(0, int(desc_chars)),
            "desc_hashtags": max(0, int(desc_hashtags)),
            "chapter_count": max(0, int(chapter_count)),
            "flags": max(0, int(flags)),
        })
        return (int(r[0]), int(r[1]), int(r[2]))
    return py_score_seo_metadata(title_chars, title_hashtags, desc_chars, desc_hashtags, chapter_count, flags)


def evaluate_autoresearch_lift(
    elapsed_sec: int,
    views_before: int,
    age_days_x100_before: int,
    views_now: int,
    *,
    backend: str = "auto",
) -> Tuple[int, int, int, int]:
    if _use_wasm(backend):
        r = _WORKER.call({
            "op": "autoresearch_lift",
            "elapsed_sec": max(0, int(elapsed_sec)),
            "views_before": max(0, int(views_before)),
            "age_days_x100_before": max(0, int(age_days_x100_before)),
            "views_now": max(0, int(views_now)),
        })
        return (int(r[0]), int(r[1]), int(r[2]), int(r[3]))
    return py_autoresearch_lift(elapsed_sec, views_before, age_days_x100_before, views_now)


def compute_reschedule_priority(
    views: int,
    cutoff_views: int,
    age_days_x100: int,
    seo_score_bp: int,
    blocked_flag: int,
    *,
    backend: str = "auto",
) -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({
            "op": "reschedule_priority",
            "views": max(0, int(views)),
            "cutoff_views": max(0, int(cutoff_views)),
            "age_days_x100": max(0, int(age_days_x100)),
            "seo_score_bp": max(0, int(seo_score_bp)),
            "blocked_flag": 1 if blocked_flag else 0,
        }))
    return py_reschedule_priority(views, cutoff_views, age_days_x100, seo_score_bp, blocked_flag)
