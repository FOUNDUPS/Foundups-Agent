# -*- coding: utf-8 -*-
"""Verified Python <-> Blood v0.0.26 WebAssembly / C-ABI Kernel Adapter (`YT-BLOOD-S01`..`S06`).

Enforces WSP 71 zero-import SHA-256 verification, WSP 62 (<1,000 LOC), and WSP 91 §3.0 bounded pipe cleanup
with 100% bit-identical pure-Python parity fallbacks for offline pytest and EffectGuard suites.
"""

from __future__ import annotations
import atexit, base64, ctypes, hashlib, json, os, queue, re, shutil, struct, subprocess, threading, time
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

_SUBPROCESS_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_STREAM_TIMEOUT_SEC = 5.0
_STREAM_CLOSE_TIMEOUT_SEC = 1.0
_STREAM_MAX_REPLY_BYTES = 65536


def _bounded_stream_io(action, *, timeout: float, cancel: Optional[threading.Event] = None):
    """Bound blocking pipe operations on Windows and POSIX; caller kills the child on failure."""
    outcome = queue.Queue(maxsize=1)

    def run():
        try:
            outcome.put_nowait((True, action()))
        except Exception as exc:
            outcome.put_nowait((False, exc))

    if cancel is not None and cancel.is_set():
        raise RuntimeError("Blood WASM stream cancelled")
    threading.Thread(target=run, name="blood-wasm-pipe", daemon=True).start()
    deadline = time.monotonic() + timeout
    while True:
        if cancel is not None and cancel.is_set():
            raise RuntimeError("Blood WASM stream cancelled")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Blood WASM stream I/O timed out")
        try:
            ok, result = outcome.get(timeout=min(remaining, 0.05))
        except queue.Empty:
            continue
        if cancel is not None and cancel.is_set():
            raise RuntimeError("Blood WASM stream cancelled")
        if not ok:
            raise result
        return result


EXPECTED_WASM_SHA256 = "9255feb8f5e2925b381e13263434177eda8e1e5679bc97de985b6a4d4157af77"
EXPECTED_WASM_BYTES = 37314
REQUIRED_WASM_EXPORTS = frozenset({
    "memory", "blood_alloc", "blood_free", "yt_dae_root",
    "yt_dae_rectify_packed", "yt_dae_scrape_gate_packed", "yt_dae_spool_packed",
    "yt_dae_pcm16_scan", "yt_dae_slot_solver", "yt_dae_presave_policy_gate",
    "yt_dae_reply_publishable", "yt_dae_quote_grounded", "yt_dae_review_gate",
    "yt_dae_view_cohort", "yt_dae_rsi_lift_window", "yt_dae_012_cooldown_packed",
    "yt_dae_o2ing_layer_localize_packed", "yt_dae_o2ing_artifact_scan",
    "yt_dae_o2ing_causal_window_assess_packed", "yt_dae_o2ing_sidecar_marker_flags",
    "yt_dae_o2ing_claim_transition_packed",
})

MODULE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WASM_PATH = MODULE_ROOT / "wasm" / "yt_dae_kernel.wasm"
RUNNER_MJS_PATH = Path(__file__).resolve().parent / "blood_wasm_runner.mjs"

RECTIFY_DEFER_LIVE, RECTIFY_COOLDOWN_ACTIVE, RECTIFY_HOLD_012_OR_UNVERIFIED, RECTIFY_CIRCUIT_TRIPPED, RECTIFY_AUTO_RESTART = 0, 1, 2, 3, 4
SCRAPE_ALLOW, SCRAPE_BLOCK_HUMAN_BREAK, SCRAPE_BLOCK_CAPTCHA, SCRAPE_BLOCK_RATELIMIT, SCRAPE_BLOCK_FALSE_LIVE, SCRAPE_BLOCK_CHANNEL_FLOOR = 0, 1, 2, 3, 4, 5
STAGE_COMPLETE_TIMEOUT, STAGE_CATALOG_ARCHIVE_INDEX, STAGE_UNLISTED_PRE_OPTIMIZE, STAGE_ASK_STUDIO_SEO = 0, 1, 2, 3
STAGE_COMMENT_REACTIONS_ONLY, STAGE_SCHEDULED_INDEX_AUDIT, STAGE_SCHEDULE_REFILL, STAGE_COMMENT_ENGAGEMENT = 4, 5, 6, 7
POLICY_PASS, POLICY_PUBLIC_GATE_CLOSED, POLICY_EARNINGS_NOTICE_BLOCKED, POLICY_METADATA_INCOMPLETE = 0, 1, 2, 3
POLICY_AUDIENCE_UNCONFIGURED, POLICY_COPPA_AUDIENCE_MISMATCH, POLICY_SCHEDULE_INVALID_OR_PAST = 4, 5, 6
REVIEW_PASSED, REVIEW_REJECTED, REVIEW_UNAVAILABLE_OR_INVALID = 0, 1, 2
RSI_WINDOW_IMMATURE, RSI_WINDOW_24H, RSI_WINDOW_7D, RSI_POSITIVE_LIFT = 0, 1, 2, 4
O12_CD_WORK, O12_CD_HOLD_EXISTING, O12_CD_MICRO_PAUSE, O12_CD_SHORT_TEA = 0, 1, 2, 3
O12_CD_MEDIUM_ERRAND, O12_CD_LONG_AWAY, O12_CD_CIRCADIAN_REST, O12_CD_OFF_DAY = 4, 5, 6, 7

_PROMPT_LEAK_TOKENS = (
    "<|", "|>", "<think", "</think", "[inst]", "[/inst]", "```",
    "private operator", "system prompt", "context_activated", "manifest.json",
    "my response was based", "text provided in the comment",
)
_QMAP = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "—": "-", "–": "-"})


def _validated_kernel_result(item: Mapping[str, Any], result: Any, pcm_payload: bytes = b"") -> Any:
    """Validate JSON representation and input-dependent PCM counts before recording success."""
    op = str(item.get("op") or "unknown")
    bit_widths = {
        "rectify": (8, 8, 48), "scrape_gate": (16, 48), "spool": (8, 8, 8, 8, 32),
        "pcm16_scan": (32, 32), "slot_solver": (31, 16, 16), "o12_cooldown": (8, 8, 48),
        "o2ing_localize": (8, 8, 8, 16, 24), "o2ing_artifact_scan": (16, 16, 16, 16),
        "o2ing_causal_window": (8, 8, 32), "o2ing_sidecar_flags": (32, 32),
        "o2ing_claim_transition": (8, 8, 16, 32),
    }
    if op == "slot_solver" and result is None:
        return result
    if op == "view_cohort":
        valid = isinstance(result, list) and len(result) == 2 and all(
            v is None or (type(v) is int and 0 < v < 0xFFFFFFFF) for v in result
        )
        if valid:
            low, high = result
            valid = (low in (None, 1) if high is None else low is not None and low <= high)
    elif op == "rsi_lift_window":
        valid = isinstance(result, list) and len(result) == 2 and all(
            type(v) is int and 0 <= v < (1 << 32) for v in result
        )
        if valid:
            flags, delta = result
            valid = flags in (0, 1, 3, 5, 7) and bool(flags & RSI_POSITIVE_LIFT) == (delta > 0)
    elif op in bit_widths:
        widths = bit_widths[op]
        valid = (
            isinstance(result, list) and len(result) == len(widths)
            and all(type(value) is int and 0 <= value < (1 << bits) for value, bits in zip(result, widths))
        )
        if valid and op == "o12_cooldown":
            valid = result[0] <= O12_CD_OFF_DAY and result[1] <= 250
        elif valid and op == "o2ing_localize":
            valid = result[0] <= 6 and result[1] <= 63 and result[2] <= 3
        elif valid and op == "o2ing_causal_window":
            valid = result[0] <= 3 and result[1] <= 3
        elif valid and op == "o2ing_claim_transition":
            in_st = (int(item.get("ctrl_packed", 0)) >> 24) & 0xFF
            valid = (result[0] <= 5 or (result[1] == 9 and result[0] == in_st and result[2] == 0)) and result[1] <= 9 and result[2] <= 1
        elif valid and op == "pcm16_scan":
            encoded = item.get("pcm_b64")
            frame = base64.b64decode(encoded, validate=True) if encoded else pcm_payload
            hop_raw = item.get("hop_samples")
            hop = max(1, int(hop_raw)) if hop_raw is not None else 1
            windows = (len(frame) // 2) // hop
            valid = result[0] <= windows and result[1] <= windows * hop
    elif op in {"reply_publishable", "quote_grounded"}:
        valid = type(result) is bool
    elif op == "presave_policy":
        valid = type(result) is int and 0 <= result <= POLICY_SCHEDULE_INVALID_OR_PAST
    elif op == "review_gate":
        valid = type(result) is int and 0 <= result <= REVIEW_UNAVAILABLE_OR_INVALID
    else:
        valid = False
    if not valid:
        raise RuntimeError("Blood WASM returned invalid result for " + op)
    return result


def _read_uleb128(data: bytes, offset: int) -> Tuple[int, int]:
    result, shift = 0, 0
    while True:
        if offset >= len(data):
            raise ValueError("Truncated LEB128 in WASM binary")
        byte = data[offset]
        offset += 1
        result |= (byte & 0x7F) << shift
        if (byte & 0x80) == 0:
            return result, offset
        shift += 7
        if shift > 35:
            raise ValueError("Malformed LEB128 in WASM binary")


def verify_blood_wasm_artifact(
    wasm_path: Optional[str | Path] = None, *, expected_sha256: str = EXPECTED_WASM_SHA256
) -> dict[str, Any]:
    """Fail-closed pure-Python verification of `.wasm` SHA-256, zero host imports, and exports."""
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("WSP 71 violation: expected_sha256 must be a 64-char lowercase hex SHA-256 digest")
    target = Path(wasm_path) if wasm_path is not None else DEFAULT_WASM_PATH
    if target.is_symlink() or not target.is_file():
        raise ValueError(f"Expected regular WASM file: {target}")
    raw = target.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    if actual_sha != expected_sha256:
        raise ValueError(f"Blood WASM SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}")
    if len(raw) < 8 or raw[:8] != b"\x00asm\x01\x00\x00\x00":
        raise ValueError("Invalid WebAssembly v1 binary header")
    pos, import_count, exports = 8, 0, []
    while pos < len(raw):
        sec_id = raw[pos]
        pos += 1
        sec_len, pos = _read_uleb128(raw, pos)
        sec_end = pos + sec_len
        if sec_end > len(raw):
            raise ValueError("Truncated WebAssembly section")
        if sec_id == 2:
            cnt, _ = _read_uleb128(raw, pos)
            import_count += cnt
        elif sec_id == 7:
            cnt, cur = _read_uleb128(raw, pos)
            for _ in range(cnt):
                name_len, cur = _read_uleb128(raw, cur)
                exports.append(raw[cur : cur + name_len].decode("utf-8"))
                cur += name_len + 1
                _, cur = _read_uleb128(raw, cur)
        pos = sec_end
    if import_count != 0:
        raise ValueError(f"WSP 71 violation: Blood WASM module declares {import_count} host imports (expected 0)")
    missing = sorted(REQUIRED_WASM_EXPORTS - set(exports))
    if missing:
        raise ValueError(f"Blood WASM module missing required exports: {missing}")
    return {
        "wasm_path": str(target.resolve()), "wasm_bytes": len(raw), "sha256": actual_sha,
        "host_imports_count": import_count, "wsp71_zero_imports_verified": True, "exports": exports,
    }


# ── Pure-Python Reference Oracles (100% Differential Parity With `blood/yt_dae_kernel`) ──


def py_evaluate_rectify_stall(
    *, live_defer: bool, is_safe_stall: bool, now_ms: int, last_rectified_ms: int,
    cooldown_until_ms: int, prev_strikes: int, relapse_window_ms: int = 900_000,
    max_strikes: int = 3, jitter_bp: int = 10_000,
) -> Tuple[int, int, int]:
    if live_defer:
        return (RECTIFY_DEFER_LIVE, prev_strikes, max(0, cooldown_until_ms - now_ms))
    if cooldown_until_ms > now_ms:
        return (RECTIFY_COOLDOWN_ACTIVE, prev_strikes, cooldown_until_ms - now_ms)
    if not is_safe_stall:
        return (RECTIFY_HOLD_012_OR_UNVERIFIED, prev_strikes, 0)
    eff_relapse = max(60_000, int(relapse_window_ms))
    eff_max = max(1, int(max_strikes))
    safe_bp = max(5000, min(15000, int(jitter_bp)))
    strikes = int(prev_strikes) + 1 if (last_rectified_ms > 0 and 0 <= (now_ms - last_rectified_ms) <= eff_relapse) else 1
    if strikes >= eff_max:
        return (RECTIFY_CIRCUIT_TRIPPED, strikes, (3_600_000 * safe_bp) // 10_000)
    return (RECTIFY_AUTO_RESTART, strikes, ((300_000 if strikes == 1 else 900_000) * safe_bp) // 10_000)


def py_evaluate_scrape_gate(
    *, in_012_human_break: bool, human_break_until_ms: int, now_ms: int,
    captcha_cooldown_until_ms: int, channel_ratelimit_until_ms: int, false_live_until_ms: int,
    last_channel_scrape_ms: int, min_channel_interval_ms: int = 180_000, jitter_bp: int = 10_000,
) -> Tuple[int, int]:
    if in_012_human_break:
        return (SCRAPE_BLOCK_HUMAN_BREAK, max(0, human_break_until_ms - now_ms))
    if captcha_cooldown_until_ms > now_ms:
        return (SCRAPE_BLOCK_CAPTCHA, captcha_cooldown_until_ms - now_ms)
    if channel_ratelimit_until_ms > now_ms:
        return (SCRAPE_BLOCK_RATELIMIT, channel_ratelimit_until_ms - now_ms)
    if false_live_until_ms > now_ms:
        return (SCRAPE_BLOCK_FALSE_LIVE, false_live_until_ms - now_ms)
    if min_channel_interval_ms > 0 and last_channel_scrape_ms > 0 and now_ms >= last_channel_scrape_ms:
        eff_floor = (int(min_channel_interval_ms) * max(8000, min(12000, int(jitter_bp)))) // 10_000
        elapsed = now_ms - last_channel_scrape_ms
        if elapsed < eff_floor:
            return (SCRAPE_BLOCK_CHANNEL_FLOOR, eff_floor - elapsed)
    return (SCRAPE_ALLOW, 0)


def py_evaluate_channel_spool(
    *, unlisted_known: bool, unlisted_count: int, total_pipe_deficit: int,
    scheduled_unindexed_count: int, scheduled_unoptimized_count: int, unlisted_preoptimized_count: int,
    non_ask_backlog: int, index_settled_empty: bool, comments_supported: bool,
    comments_stop_active: bool, comment_engagement_gate: bool, reactions_enabled: bool,
    consecutive_complete: int = 1,
) -> Tuple[int, int, int, int, int]:
    tasks: list[Tuple[int, int, int, int]] = []
    if ((not unlisted_known) or unlisted_count > 0) and total_pipe_deficit > 0:
        tasks.append((17, 5, 5, STAGE_SCHEDULE_REFILL))
    if scheduled_unindexed_count > 0:
        tasks.append((15, 5, 4, STAGE_SCHEDULED_INDEX_AUDIT))
    if comments_supported and (not comments_stop_active) and comment_engagement_gate:
        tasks.append((18, 5, 5, STAGE_COMMENT_ENGAGEMENT))
    elif comments_supported and comments_stop_active and reactions_enabled:
        tasks.append((14, 4, 4, STAGE_COMMENT_REACTIONS_ONLY))
    if scheduled_unoptimized_count > 0:
        tasks.append((14, 4, 4, STAGE_ASK_STUDIO_SEO))
    if max(0, unlisted_count - unlisted_preoptimized_count) > 0:
        tasks.append((13, 4, 3, STAGE_UNLISTED_PRE_OPTIMIZE))
    if non_ask_backlog > 0 or ((not index_settled_empty) and (not unlisted_known)):
        tasks.append((10, 3, 2, STAGE_CATALOG_ARCHIVE_INDEX))
    tasks.sort(key=lambda t: (-t[0], -t[1], -t[2]))
    complete = (
        not tasks and unlisted_known and unlisted_count == 0
        and scheduled_unindexed_count == 0 and scheduled_unoptimized_count == 0 and non_ask_backlog == 0
    )
    if not tasks:
        exp = min(max(1, int(consecutive_complete)) - 1, 3)
        return (STAGE_COMPLETE_TIMEOUT, 4, 4, 1 if complete else 0, min(43200, 21600 * (1 << exp)) if complete else 0)
    top_mps, _, _, top_stage = tasks[0]
    tier = 0 if top_mps >= 16 else (1 if top_mps >= 13 else (2 if top_mps >= 10 else (3 if top_mps >= 7 else 4)))
    return (top_stage, top_mps, tier, 0, 0)


def py_scan_pcm16_speech_windows(pcm_le: bytes, hop_samples: int = 1600, silence_rms_bp: int = 500) -> Tuple[int, int]:
    total_samples, hop = len(pcm_le) // 2, max(1, int(hop_samples))
    if total_samples < hop:
        return (0, 0)
    samples = struct.unpack(f"<{total_samples}h", pcm_le[: total_samples * 2])
    amp_thresh = (int(silence_rms_bp) * 32768) // 10_000
    sq_thresh = amp_thresh * amp_thresh
    clipped = active_windows = 0
    for idx in range(0, total_samples - hop + 1, hop):
        sum_sq = 0
        for s in samples[idx : idx + hop]:
            a = -s if s < 0 else s
            if a >= 32767:
                clipped += 1
            sum_sq += a * a
        if (sum_sq // hop) >= sq_thresh:
            active_windows += 1
    return (active_windows, clipped)


def pack_calendar_slots_le(slots: Sequence[Tuple[int, int]]) -> bytes:
    return b"".join(struct.pack("<HH", int(d) & 0xFFFF, int(m) & 0xFFFF) for d, m in slots)


def py_solve_calendar_slot(
    occupied: Sequence[Tuple[int, int]], candidates: Sequence[Tuple[int, int]], *,
    now_abs_min: int, daily_cap: int = 3, min_spacing_min: int = 180,
    spread_days: int = 5, pick_bp: int = 5000,
) -> Optional[Tuple[int, int, int]]:
    if not candidates:
        return None
    eff_cap, eff_spread, safe_bp = max(1, min(8, int(daily_cap))), max(2, min(14, int(spread_days))), max(0, min(10000, int(pick_bp)))
    pool: list[Tuple[int, int, int, int]] = []
    open_days: list[int] = []
    for idx, (c_day, c_min) in enumerate(candidates):
        if c_day not in open_days and len(open_days) >= eff_spread:
            continue
        if c_min < 0 or c_min >= 1440 or (c_min % 15) != 0:
            continue
        cand_abs = c_day * 1440 + c_min
        if cand_abs <= now_abs_min:
            continue
        day_occ, blocked = 0, False
        for o_day, o_min in occupied:
            if 0 <= o_min < 1440:
                if o_day == c_day:
                    day_occ += 1
                    if day_occ >= eff_cap:
                        blocked = True
                        break
                occ_abs = o_day * 1440 + o_min
                if occ_abs == cand_abs or (min_spacing_min > 0 and abs(cand_abs - occ_abs) < min_spacing_min):
                    blocked = True
                    break
        if blocked:
            continue
        if c_day not in open_days:
            open_days.append(c_day)
        pool.append((idx, c_day, c_min, max(1, eff_cap - day_occ)))
    if not pool:
        return None
    target_scaled = sum(w for _, _, _, w in pool) * safe_bp
    acc_scaled = 0
    for idx, c_day, c_min, w in pool:
        acc_scaled += w * 10000
        if target_scaled <= acc_scaled:
            return (idx, c_day, c_min)
    return (pool[-1][0], pool[-1][1], pool[-1][2])


def py_evaluate_presave_policy_gate(
    *, gate_flags: int, metadata_issues_mask: int, slot_abs_min: int, now_abs_min: int
) -> int:
    if (gate_flags & 1) != 0 or (gate_flags & 2) == 0:
        return POLICY_PUBLIC_GATE_CLOSED
    if (gate_flags & 4) != 0:
        return POLICY_EARNINGS_NOTICE_BLOCKED
    if metadata_issues_mask != 0:
        return POLICY_METADATA_INCOMPLETE
    if (gate_flags & 8) == 0:
        return POLICY_AUDIENCE_UNCONFIGURED
    target_mfk = (gate_flags & 16) != 0
    if ((gate_flags & 32) == 0) or (((gate_flags & 64) != 0) != target_mfk) or (((gate_flags & 128) != 0) != target_mfk):
        return POLICY_COPPA_AUDIENCE_MISMATCH
    if (gate_flags & 256) == 0 or slot_abs_min <= now_abs_min or (slot_abs_min % 15) != 0:
        return POLICY_SCHEDULE_INVALID_OR_PAST
    return POLICY_PASS


def py_is_reply_publishable(text: Any) -> bool:
    if not isinstance(text, str) or not text.strip() or len(text) > 1500:
        return False
    if any(ord(c) < 32 and c not in "\n\t" for c in text):
        return False
    low = text.lower()
    return not any(tok in low for tok in _PROMPT_LEAK_TOKENS)


def py_is_quote_grounded(evidence_quote: str, comment: str) -> bool:
    if not isinstance(evidence_quote, str) or not isinstance(comment, str) or len(evidence_quote) > 1000:
        return False
    quote = evidence_quote.strip()
    if not quote:
        return False
    if quote in comment:
        return True
    _pnorm = lambda s: " ".join(re.sub(r"([.!?,;:])\1+", r"\1", s.translate(_QMAP)).split())
    norm_quote = " ".join(quote.translate(_QMAP).split()).strip("\"'").strip()
    norm_quote_trimmed = norm_quote.rstrip(".…").strip("\"'").strip()
    norm_comment = " ".join(comment.translate(_QMAP).split())
    pnorm_quote, pnorm_comment = _pnorm(norm_quote_trimmed), _pnorm(norm_comment)
    if norm_quote_trimmed and norm_quote_trimmed in norm_comment:
        return True
    if len(norm_quote_trimmed) >= 8 and norm_quote_trimmed.lower() in norm_comment.lower():
        return True
    if len(pnorm_quote) >= 8 and pnorm_quote.lower() in pnorm_comment.lower():
        return True
    if "..." not in norm_quote and "…" not in norm_quote:
        return False
    parts = [p.strip(" \"'") for p in re.split(r"\.{3,}|…", norm_quote) if p.strip(" \"'")]
    if len(parts) < 2 or any(len(p) < 4 for p in parts):
        return False
    pos, c_low = 0, pnorm_comment.lower()
    for part in parts:
        p_low = _pnorm(part).lower()
        idx = c_low.find(p_low, pos)
        if idx < 0:
            return False
        pos = idx + len(p_low)
    return True


def py_evaluate_review_gate(*, check_flags: int, relevance_bp: int, coherence_bp: int) -> int:
    if (check_flags & 16) == 0 or relevance_bp > 10000 or coherence_bp > 10000:
        return REVIEW_UNAVAILABLE_OR_INVALID
    return REVIEW_PASSED if ((check_flags & 0x0F) == 0x0F and relevance_bp >= 8000 and coherence_bp >= 8000) else REVIEW_REJECTED


def pack_views_u32_le(views: Sequence[int]) -> bytes:
    return b"".join(struct.pack("<I", max(0, min(0xFFFF_FFFE, int(v)))) for v in views)


def py_compute_view_cohort_bounds(views: Sequence[int]) -> Tuple[Optional[int], Optional[int]]:
    if not views:
        return (None, None)
    vals = sorted(max(0, min(0xFFFF_FFFE, int(v))) for v in views)
    n, total = len(vals), sum(vals)
    min_v, max_v = vals[0], vals[-1]
    if total == 0:
        return (1, None)
    if max_v == min_v:
        return (min_v, max_v)
    med_x2 = 2 * vals[n // 2] if (n & 1) == 1 else (vals[n // 2 - 1] + vals[n // 2])
    mean_floor = total // n
    upper_cand = max(mean_floor, vals[min(n - 1, int(round(0.75 * (n - 1))))])
    cutoff = max(min_v + 1, min(mean_floor, (2 * total + n * med_x2) // (4 * n))) if med_x2 > 0 else max(1, mean_floor)
    return (int(cutoff), int(max(cutoff, upper_cand)))


def py_evaluate_rsi_lift_window(*, elapsed_seconds: int, baseline_views: int, current_views: int) -> Tuple[int, int]:
    if int(elapsed_seconds) < 86400:
        return (RSI_WINDOW_IMMATURE, 0)
    flags = RSI_WINDOW_24H | (RSI_WINDOW_7D if int(elapsed_seconds) >= 604800 else 0)
    base_v = max(0, min(0xFFFF_FFFF, int(baseline_views)))
    curr_v = max(0, min(0xFFFF_FFFF, int(current_views)))
    if curr_v > base_v:
        return (flags | RSI_POSITIVE_LIFT, curr_v - base_v)
    return (flags, 0)


def py_evaluate_012_cooldown(
    *, flags: int, now_sec: int, break_until_sec: int, sessions_since_long_break: int,
    units_in_session: int, tokyo_hour: int, trigger_roll_bp: int, tier_roll_bp: int, dur_roll_bp: int,
) -> Tuple[int, int, int]:
    f = max(0, int(flags)) & 0xFFFF_FFFF
    clamped = max(0, min(250, int(sessions_since_long_break)))
    if (f & 1) == 0 or (f & 2) != 0:
        return (O12_CD_WORK, clamped, 0)
    now_s, brk_s = max(0, int(now_sec)), max(0, int(break_until_sec))
    if brk_s > now_s:
        return (O12_CD_HOLD_EXISTING, clamped, min(0xFFFF_FFFF_FFFF, brk_s - now_s))
    if (f & 4) == 0:
        return (O12_CD_WORK, clamped, 0)
    trig_bp, tier_bp, dur_bp = max(0, min(9999, int(trigger_roll_bp))), max(0, min(9999, int(tier_roll_bp))), max(0, min(10000, int(dur_roll_bp)))
    is_night = 1 <= (max(0, int(tokyo_hour)) % 24) <= 5
    if clamped >= 6:
        return (O12_CD_CIRCADIAN_REST, 0, 14400 + (7200 * dur_bp) // 10000) if (is_night or tier_bp < 3500) else (O12_CD_LONG_AWAY, 0, 7200 + (7200 * dur_bp) // 10000)
    if (f & 8) != 0 and trig_bp < 500:
        return (O12_CD_OFF_DAY, 0, 64800 + (43200 * dur_bp) // 10000)
    chance_bp = min(8800, 3000 + min(max(0, int(units_in_session)), 4) * 500 + min(clamped, 5) * 300 + (2200 if is_night else 0))
    nxt = min(250, clamped + 1)
    if trig_bp < chance_bp:
        if tier_bp < (4000 if is_night else 1200):
            return (O12_CD_CIRCADIAN_REST, 0, 14400 + (7200 * dur_bp) // 10000)
        if tier_bp < (7000 if is_night else 3500):
            return (O12_CD_LONG_AWAY, 0, 7200 + (7200 * dur_bp) // 10000)
        if tier_bp < (8800 if is_night else 6500):
            return (O12_CD_MEDIUM_ERRAND, nxt, 2100 + (3300 * dur_bp) // 10000)
        return (O12_CD_SHORT_TEA, nxt, 900 + (1800 * dur_bp) // 10000)
    if (f & 16) != 0 and tier_bp < 2200:
        return (O12_CD_MICRO_PAUSE, nxt, 25 + (70 * dur_bp) // 10000)
    return (O12_CD_WORK, nxt, 0)


def py_evaluate_o2ing_localize(
    *, metric_flags: int, cpu_pct: int, mem_pct: int, loop_lag_ms: int, wifi_signal_pct: int,
    gw_loss_bp: int, gw_rtt_ms: int, ep1_loss_bp: int, ep2_loss_bp: int, min_corroborated_rtt_ms: int,
    max_jitter_ms: int, dns_ms: int, tcp_ms: int, https_tls_ms: int, onsets_ms: Sequence[int] = (0, 0, 0, 0, 0, 0),
) -> Tuple[int, int, int, int, int]:
    fl = max(0, int(metric_flags)) & 0xFFFF_FFFF
    on = [max(0, min(0xFFFF, int(x))) for x in (list(onsets_ms) + [0] * 6)[:6]]
    cpu_v, mem_v, lag_v = max(0, int(cpu_pct)) & 0xFFFF, max(0, int(mem_pct)) & 0xFFFF, max(0, int(loop_lag_ms)) & 0xFFFF_FFFF
    wsig, gwl, gwr = max(0, int(wifi_signal_pct)) & 0xFFFF, max(0, int(gw_loss_bp)) & 0xFFFF, max(0, int(gw_rtt_ms)) & 0xFFFF_FFFF
    e1, e2, wrtt, wjit = max(0, int(ep1_loss_bp)) & 0xFFFF, max(0, int(ep2_loss_bp)) & 0xFFFF, max(0, int(min_corroborated_rtt_ms)) & 0xFFFF, max(0, int(max_jitter_ms)) & 0xFFFF
    dns_v, tcp_v, tls_v = max(0, int(dns_ms)) & 0xFFFF, max(0, int(tcp_ms)) & 0xFFFF, max(0, int(https_tls_ms)) & 0xFFFF_FFFF
    ev = (64 if (fl & 2) else 0) | (4096 if (fl & 4) else 0) | (8192 if (fl & 8) else 0)
    cm_bad, loop_bad, derr, aud = (cpu_v >= 90 or mem_v >= 92), (lag_v >= 150), bool(fl & 16), bool(fl & 32)
    w_bad, gw_bad = (bool(fl & 64) or (bool(fl & 1) and wsig <= 45)), (gwl >= 500 or gwr >= 30)
    d_loss, w_lat = ((e1 > 0 and e2 > 0) or e1 >= 5000 or e2 >= 5000), (wrtt >= 120 or wjit >= 45)
    dns_b, tcp_b, tls_b = (dns_v >= 150), (tcp_v >= 180), (tls_v >= 500 or bool(fl & 128))
    for cond, bit in ((cm_bad, 1), (loop_bad, 2), (derr, 4), (aud, 8), (w_bad, 16), (gw_bad, 32), (d_loss, 128), (w_lat, 256), (dns_b, 512), (tcp_b, 1024), (tls_b, 2048)):
        if cond:
            ev |= bit
    fails = [cm_bad or loop_bad or derr, aud, w_bad or gw_bad, d_loss or w_lat, dns_b or tcp_b or tls_b]
    mask, fcnt, first, best = 0, 0, 0, 0xFFFF
    for idx, failed in enumerate(fails):
        if failed:
            mask |= (1 << idx)
            fcnt += 1
            if first == 0 or on[idx] < best:
                first, best = idx + 1, on[idx]
    if mask == 0 and (fl & 12) != 0:
        mask, first, best = 32, 6, on[5]
    hard = loop_bad or aud or bool(fl & 64) or bool(fl & 128) or gwl >= 2000 or (e1 >= 1000 and e2 >= 1000)
    sev = 0 if mask == 0 else (1 if mask == 32 else (3 if (fcnt >= 2 or hard) else 2))
    return (first, mask, sev, (0 if first == 0 else best), ev & 0x00FF_FFFF)


def _count_phrase_low(hay: str, needle: str, bounded: bool) -> int:
    hits, i, n, h = 0, 0, len(needle), len(hay)
    while i + n <= h:
        if hay[i : i + n] == needle and (
            not bounded
            or ((i == 0 or not hay[i - 1].isascii() or not hay[i - 1].isalnum())
                and (i + n >= h or not hay[i + n].isascii() or not hay[i + n].isalnum()))
        ):
            hits += 1
            i += n
        else:
            i += 1
    return hits


def py_evaluate_o2ing_artifact_scan(text: str | bytes) -> Tuple[int, int, int, int]:
    raw = text if isinstance(text, bytes) else str(text or "").encode("utf-8")
    if not raw:
        return (0, 0, 0, 0)
    dec = raw.decode("utf-8", errors="replace")
    low = "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in dec)
    o_sub = sum(_count_phrase_low(low, p, True) for p in ("o1o2", "o102", "01o2", "o201", "02o1", "o12", "o-1-o-2", "0-1-0-2", "oh one oh two", "oh-one-oh-two"))
    o_sub += _count_phrase_low(low, "o instead of zero", False) + _count_phrase_low(low, "o instead of 0", False)
    garble = dec.count("\ufffd") + sum(_count_phrase_low(low, p, False) for p in ("[inaudible]", "[unintelligible]", "[garbled]"))
    toks = [(m.start(), m.group(0)) for m in re.finditer(r"[a-z]{1,16}", low)]
    k = 0
    while k + 2 < len(toks):
        (s0, w0), (s1, w1), (s2, w2) = toks[k], toks[k + 1], toks[k + 2]
        if w0 == w1 == w2 and s1 <= s0 + len(w0) + 2 and s2 <= s1 + len(w1) + 2:
            garble += 1
            k += 3
        else:
            k += 1
    drops = _count_phrase_low(low, "goodbye", True) + _count_phrase_low(low, "reconnecting", True)
    drops += sum(_count_phrase_low(low, p, False) for p in ("bye for now", "talk to you later", "connection lost", "having trouble connecting", "sorry, i didn't catch"))
    flags = (1 if (_count_phrase_low(low, "we are o2ing", False) or _count_phrase_low(low, "start o2ing", False)) else 0)
    flags |= (2 if (_count_phrase_low(low, "end o2ing", False) or _count_phrase_low(low, "stop o2ing", False)) else 0)
    if _count_phrase_low(low, "choppy", True) or _count_phrase_low(low, "garbled", True) or any(_count_phrase_low(low, p, False) for p in ("cutting out", "packet loss", "packet latency")):
        flags |= 4
    if _count_phrase_low(low, "normal period", False) or _count_phrase_low(low, "audio clear", False):
        flags |= 8
    return (min(0xFFFF, o_sub), min(0xFFFF, garble), min(0xFFFF, drops), flags & 0xFFFF)


def py_evaluate_o2ing_causal_window(
    *, artifact_present: bool, telemetry_coverage_mask: int, fault_mask: int,
    delta_net_ms: int, delta_dev_ms: int, window_ms: int,
) -> Tuple[int, int, int]:
    if not artifact_present:
        return (0, 0, 0)
    w, fm, dn, dd = max(1, int(window_ms)), int(fault_mask), max(0, int(delta_net_ms)), max(0, int(delta_dev_ms))
    matched, best = (1 if ((fm & 1) and dn <= w) else 0) | (2 if ((fm & 2) and dd <= w) else 0), 0xFFFF_FFFF
    if matched & 1:
        best = dn
    if (matched & 2) and dd < best:
        best = dd
    if matched:
        return (2, matched, best if best != 0xFFFF_FFFF else 0)
    return (1 if (int(telemetry_coverage_mask) & 3) == 3 else 3, 0, 0)


def py_evaluate_o2ing_sidecar_flags(text: str | bytes, *, context_flags: int = 0) -> Tuple[int, int]:
    s = text.decode("utf-8", "replace") if isinstance(text, bytes) else str(text or "")
    non_ws = sum(1 for c in s if c not in " \t\r\n")
    if non_ws == 0:
        return (0, 0)
    low, fl = s.lower(), (16 if (int(context_flags) & 1) else 0)
    checks = [
        (1, _count_phrase_low(low, "o2ing_start", True) or _count_phrase_low(low, "we are o2ing", False)),
        (2, _count_phrase_low(low, "o2ing_end", True) or _count_phrase_low(low, "end o2ing", False)),
        (4, _count_phrase_low(low, "o2ing_trial_prompt", True) or _count_phrase_low(low, "output 0", False)),
        (8, _count_phrase_low(low, "o2ing_hold_silence", True) or _count_phrase_low(low, "hold silence", False) or (non_ws <= 6 and any(_count_phrase_low(low, w, True) for w in ("hold", "listen", "stop")))),
        (32, _count_phrase_low(low, "0", True)), (64, _count_phrase_low(low, "zero", True)),
        (128, _count_phrase_low(low, "1", True)), (256, _count_phrase_low(low, "one", True)),
        (512, "\u00d8" in s or "\u00f8" in s or any(_count_phrase_low(low, w, True) for w in ("o", "o1o2", "o102", "01o2", "o12", "o202"))),
        (1024, _count_phrase_low(low, "0102", True)),
        (2048, any(_count_phrase_low(low, w, True) for w in ("012", "0-1-0-2", "01-02", "0 1 0 2"))),
        (4096, any(_count_phrase_low(low, w, True) for w in ("0202", "o202", "2022"))),
        (8192, _count_phrase_low(low, "010", True)), (16384, _count_phrase_low(low, "o2ing", True)),
        (32768, _count_phrase_low(low, "o-twoing", True) or _count_phrase_low(low, "o2-ing", True) or _count_phrase_low(low, "oh twoing", False) or _count_phrase_low(low, "o two ing", False)),
        (65536, bool((int(context_flags) & 2) and non_ws > 1 and any(c in s for c in ".,!\"'"))),
        (131072, any(_count_phrase_low(low, w, False) for w in ("```", "===", "---"))),
        (262144, _count_phrase_low(low, "mmhmm", True) or any(_count_phrase_low(low, w, False) for w in ("mm-hmm", "listening...", "i'm listening", "sure, here"))),
        (524288, _count_phrase_low(low, "goodbye", True) or any(_count_phrase_low(low, w, False) for w in ("bye for now", "summary unavailable", "connection lost", "call ended"))),
        (1048576, bool(re.search(r"\b([a-z0-9]{2,20})[^a-z0-9]{1,2}\1\b", low))),
    ]
    for bit, cond in checks:
        if cond:
            fl |= bit
    return (non_ws & 0xFFFF_FFFF, fl & 0xFFFF_FFFF)


def py_evaluate_o2ing_claim_transition(*, current_state: int, action: int, author_id: int, reviewer_id: int, evidence_count: int, evidence_digest_tag: int, flags: int, review_decision: int, claim_ts_ms: int, review_ts_ms: int, now_ts_ms: int, max_review_ttl_ms: int = 86_400_000) -> Tuple[int, int, int, int]:
    cur, act, fl, dec = max(0, int(current_state)) & 0xFF, max(0, int(action)) & 0xFF, max(0, int(flags)) & 0xFF, max(0, int(review_decision)) & 0xFF
    auth, rev, ev_cnt, ev_tag = max(0, int(author_id)) & 0xFFFF_FFFF, max(0, int(reviewer_id)) & 0xFFFF_FFFF, max(0, int(evidence_count)) & 0xFFFF_FFFF, max(0, int(evidence_digest_tag)) & 0xFFFF_FFFF
    c_ts, r_ts, n_ts, ttl_raw = max(0, int(claim_ts_ms)) & 0xFFFF_FFFF_FFFF_FFFF, max(0, int(review_ts_ms)) & 0xFFFF_FFFF_FFFF_FFFF, max(0, int(now_ts_ms)) & 0xFFFF_FFFF_FFFF_FFFF, max(0, int(max_review_ttl_ms)) & 0xFFFF_FFFF_FFFF_FFFF
    if cur == 5: return (5, 8, 0, 0)
    if act == 4: return (5, 0, 0, 0)
    ev_err = 1 if (ev_cnt == 0 or ev_tag == 0) else (2 if (fl & 1) == 0 else (3 if (fl & 2) != 0 else 0))
    if act == 1: return (cur, 9, 0, 0) if cur not in (0, 4) else ((4, ev_err, 0, 0) if ev_err else (1, 0, 0, 0))
    if act == 2: return (cur, 9, 0, 0) if cur != 1 else ((4, ev_err, 0, 0) if ev_err else (2, 0, 0, 0))
    if act != 3 or cur not in (1, 2): return (cur, 9, 0, 0)
    if ev_err: return (4, ev_err, 0, 0)
    if rev == 0 or dec == 0: return (4, 4, 0, 0)
    if auth == 0 or rev == auth: return (4, 5, 0, 0)
    if dec != 1: return (4, 6, 0, 0)
    ttl = 86_400_000 if ttl_raw == 0 else ttl_raw
    if not (r_ts >= c_ts and n_ts >= r_ts and (n_ts - r_ts) <= ttl): return (4, 7, 0, 0)
    mix = ((ev_tag * 0x9E37_79B9_7F4A_7C15) & 0xFFFF_FFFF_FFFF_FFFF) ^ ((auth << 32) | rev) ^ r_ts ^ ((ev_cnt * 0x517C_C1B7_2722_0A95) & 0xFFFF_FFFF_FFFF_FFFF)
    folded = ((mix >> 32) ^ (mix & 0xFFFF_FFFF)) & 0xFFFF_FFFF
    return (3, 0, 1, 1 if folded == 0 else folded)


# ── Batch & Persistent `--stream` Live DAEmon WASM Execution Engine ───────────


def run_blood_wasm_batch(
    items: Sequence[Mapping[str, Any]], *, pcm_payload: bytes = b"",
    wasm_path: Optional[str | Path] = None, timeout_sec: int = 30,
) -> list[Any]:
    """Execute one or more kernel calls inside a one-shot zero-import Node WebAssembly sandbox."""
    verified = verify_blood_wasm_artifact(wasm_path)
    node_exe = shutil.which("node")
    if not node_exe:
        raise RuntimeError("Node.js runtime unavailable for Blood WASM execution")
    header = json.dumps(
        {"op": "batch", "wasm_path": verified["wasm_path"], "expected_sha256": verified["sha256"], "items": list(items)},
        separators=(",", ":"),
    ).encode("utf-8")
    proc = subprocess.run(
        [node_exe, str(RUNNER_MJS_PATH)],
        input=header + b"\n" + pcm_payload if pcm_payload else header,
        capture_output=True, timeout=timeout_sec, check=True, creationflags=_SUBPROCESS_FLAGS,
    )
    resp = json.loads(proc.stdout.decode("utf-8"))
    if (
        not isinstance(resp, dict) or resp.get("ok") is not True
        or resp.get("sha256") != verified["sha256"]
        or type(resp.get("wasm_bytes")) is not int or resp["wasm_bytes"] != verified["wasm_bytes"]
    ):
        raise RuntimeError("Blood WASM runner returned invalid artifact identity or payload")
    results = resp.get("results")
    if not isinstance(results, list) or len(results) != len(items):
        raise RuntimeError("Blood WASM runner returned invalid batch result count")
    return [_validated_kernel_result(item, result, pcm_payload) for item, result in zip(items, results)]


def _resolve_backend(backend: str) -> str:
    requested = (backend or "auto").strip().lower() or "auto"
    configured = os.getenv("YT_BLOOD_KERNEL_BACKEND", "auto").strip().lower() or "auto"
    if "python" in (requested, configured):
        return "python"
    mode = configured if requested == "auto" else requested
    if mode != "ctypes" and os.getenv("YT_BLOOD_WASM_LIVE", "1").strip().lower() in {"0", "false", "no", "off"}:
        return "python"
    return mode


class _BloodWasmLiveStreamEngine:
    """Persistent stdio JSONL WASM worker with bounded pipe exchange and cleanup."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._closing = threading.Event()
        self._proc: Optional[subprocess.Popen[bytes]] = None
        self._wasm_calls = 0
        self._python_fallback_calls = 0
        self._ops: Dict[str, int] = {}

    def _should_use_wasm(self, backend: str) -> bool:
        mode = _resolve_backend(backend)
        if mode not in {"auto", "wasm"}:
            return False
        if (backend or "").strip().lower() == "wasm":
            return True
        if os.getenv("PYTHON_DOTENV_DISABLED") == "1" or "PYTEST_CURRENT_TEST" in os.environ:
            return False
        return True if mode == "wasm" else (shutil.which("node") is not None)

    def _ensure_worker_locked(self) -> Optional[subprocess.Popen[bytes]]:
        if self._proc is not None:
            if self._proc.poll() is None:
                return self._proc
            self._close_locked(force=True)
        node_exe = shutil.which("node")
        if not node_exe:
            return None
        verified = verify_blood_wasm_artifact()
        proc = subprocess.Popen(
            [node_exe, str(RUNNER_MJS_PATH), "--stream", verified["wasm_path"], verified["sha256"]],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=_SUBPROCESS_FLAGS,
        )
        self._proc = proc
        assert proc.stdout is not None
        ready_line = _bounded_stream_io(
            lambda: proc.stdout.readline(_STREAM_MAX_REPLY_BYTES), timeout=_STREAM_TIMEOUT_SEC, cancel=self._closing
        )
        ready = json.loads(ready_line.decode("utf-8")) if ready_line and ready_line.endswith(b"\n") else {}
        if (
            not isinstance(ready, dict) or ready.get("ok") is not True or ready.get("event") != "ready"
            or ready.get("sha256") != verified["sha256"]
            or type(ready.get("wasm_bytes")) is not int or ready["wasm_bytes"] != verified["wasm_bytes"]
        ):
            raise RuntimeError("Blood WASM stream worker failed artifact readiness handshake")
        return proc

    def call_op(self, item: Mapping[str, Any], *, backend: str = "auto") -> Tuple[bool, Any]:
        op_name = str(item.get("op") or "unknown")
        required_wasm = _resolve_backend(backend) == "wasm"
        if not self._should_use_wasm(backend):
            with self._lock:
                self._python_fallback_calls += 1
                self._ops[op_name] = self._ops.get(op_name, 0) + 1
            return (False, None)
        with self._lock:
            try:
                if self._closing.is_set():
                    raise RuntimeError("Blood WASM stream cancelled")
                proc = self._ensure_worker_locked()
                if proc is None or proc.stdin is None or proc.stdout is None:
                    raise RuntimeError("Blood WASM worker unavailable")
                payload = json.dumps(dict(item), separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"

                def exchange():
                    proc.stdin.write(payload)
                    proc.stdin.flush()
                    return proc.stdout.readline(_STREAM_MAX_REPLY_BYTES)

                line = _bounded_stream_io(exchange, timeout=_STREAM_TIMEOUT_SEC, cancel=self._closing)
                if not line:
                    raise RuntimeError("EOF from Blood WASM stream worker")
                if not line.endswith(b"\n"):
                    raise RuntimeError("Incomplete or oversized Blood WASM reply")
                resp = json.loads(line.decode("utf-8"))
                if not isinstance(resp, dict) or resp.get("ok") is not True or "result" not in resp:
                    raise RuntimeError("Blood WASM stream worker returned invalid payload")
                result = _validated_kernel_result(item, resp["result"])
                self._wasm_calls += 1
                self._ops[op_name] = self._ops.get(op_name, 0) + 1
                return (True, result)
            except Exception:
                self._close_locked(force=True)
                if required_wasm:
                    raise
                self._python_fallback_calls += 1
                self._ops[op_name] = self._ops.get(op_name, 0) + 1
                return (False, None)

    def _close_locked(self, *, force: bool = False) -> None:
        proc = self._proc
        if proc is None:
            return
        try:
            if proc.poll() is None:
                if force:
                    proc.kill()
                elif proc.stdin is not None:
                    _bounded_stream_io(proc.stdin.close, timeout=_STREAM_CLOSE_TIMEOUT_SEC)
            proc.wait(timeout=_STREAM_CLOSE_TIMEOUT_SEC)
        except Exception:
            try:
                if proc.poll() is None:
                    proc.kill()
                proc.wait(timeout=_STREAM_CLOSE_TIMEOUT_SEC)
            except Exception:
                self._closing.set()
                raise RuntimeError("Blood WASM worker termination unverified")
        self._proc = None
        for pipe in (proc.stdin, proc.stdout):
            if pipe is not None:
                try:
                    _bounded_stream_io(pipe.close, timeout=_STREAM_CLOSE_TIMEOUT_SEC)
                except Exception:
                    pass

    def close(self) -> None:
        self._closing.set()
        if not self._lock.acquire(timeout=_STREAM_TIMEOUT_SEC + 4 * _STREAM_CLOSE_TIMEOUT_SEC):
            raise TimeoutError("Blood WASM stream close timed out; admission remains blocked")
        try:
            self._close_locked()
            self._closing.clear()
        finally:
            self._lock.release()

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "sha256": EXPECTED_WASM_SHA256, "wasm_bytes": EXPECTED_WASM_BYTES,
                "stream_worker_alive": self._proc is not None and self._proc.poll() is None,
                "wasm_calls": self._wasm_calls, "python_fallback_calls": self._python_fallback_calls,
                "ops": dict(self._ops),
            }


_LIVE_ENGINE = _BloodWasmLiveStreamEngine()
atexit.register(_LIVE_ENGINE.close)


def get_blood_kernel_telemetry() -> Dict[str, Any]:
    return _LIVE_ENGINE.snapshot()


def close_blood_live_engine() -> None:
    _LIVE_ENGINE.close()


# ── Live DAEmon Kernel Entrypoints ────────────────────────────────────────────


def evaluate_rectify_stall_live(*, live_defer: bool, is_safe_stall: bool, now_ms: int, last_rectified_ms: int, cooldown_until_ms: int, prev_strikes: int, relapse_window_ms: int = 900_000, max_strikes: int = 3, jitter_bp: int = 10_000, backend: str = "auto") -> Tuple[int, int, int]:
    req = {"op": "rectify", "flags": (1 if live_defer else 0) | (2 if is_safe_stall else 0), "now_ms": int(now_ms), "last_rectified_ms": int(last_rectified_ms), "cooldown_until_ms": int(cooldown_until_ms), "prev_strikes": int(prev_strikes), "relapse_window_ms": int(relapse_window_ms), "max_strikes": int(max_strikes), "jitter_bp": int(jitter_bp)}
    used_wasm, res = _LIVE_ENGINE.call_op(req, backend=backend)
    return (int(res[0]), int(res[1]), int(res[2])) if (used_wasm and isinstance(res, list) and len(res) == 3) else py_evaluate_rectify_stall(live_defer=live_defer, is_safe_stall=is_safe_stall, now_ms=now_ms, last_rectified_ms=last_rectified_ms, cooldown_until_ms=cooldown_until_ms, prev_strikes=prev_strikes, relapse_window_ms=relapse_window_ms, max_strikes=max_strikes, jitter_bp=jitter_bp)


def evaluate_scrape_gate_live(*, in_012_human_break: bool, human_break_until_ms: int, now_ms: int, captcha_cooldown_until_ms: int, channel_ratelimit_until_ms: int, false_live_until_ms: int, last_channel_scrape_ms: int, min_channel_interval_ms: int = 180_000, jitter_bp: int = 10_000, backend: str = "auto") -> Tuple[int, int]:
    req = {"op": "scrape_gate", "in_break": bool(in_012_human_break), "human_break_until_ms": int(human_break_until_ms), "now_ms": int(now_ms), "captcha_cooldown_until_ms": int(captcha_cooldown_until_ms), "channel_ratelimit_until_ms": int(channel_ratelimit_until_ms), "false_live_until_ms": int(false_live_until_ms), "last_channel_scrape_ms": int(last_channel_scrape_ms), "min_channel_interval_ms": int(min_channel_interval_ms), "jitter_bp": int(jitter_bp)}
    used_wasm, res = _LIVE_ENGINE.call_op(req, backend=backend)
    return (int(res[0]), int(res[1])) if (used_wasm and isinstance(res, list) and len(res) == 2) else py_evaluate_scrape_gate(in_012_human_break=in_012_human_break, human_break_until_ms=human_break_until_ms, now_ms=now_ms, captcha_cooldown_until_ms=captcha_cooldown_until_ms, channel_ratelimit_until_ms=channel_ratelimit_until_ms, false_live_until_ms=false_live_until_ms, last_channel_scrape_ms=last_channel_scrape_ms, min_channel_interval_ms=min_channel_interval_ms, jitter_bp=jitter_bp)


def evaluate_channel_spool_live(*, unlisted_known: bool, unlisted_count: int, total_pipe_deficit: int, scheduled_unindexed_count: int, scheduled_unoptimized_count: int, unlisted_preoptimized_count: int, non_ask_backlog: int, index_settled_empty: bool, comments_supported: bool, comments_stop_active: bool, comment_engagement_gate: bool, reactions_enabled: bool, consecutive_complete: int = 1, backend: str = "auto") -> Tuple[int, int, int, int, int]:
    b_flags = (1 if unlisted_known else 0) | (2 if index_settled_empty else 0) | (4 if comments_supported else 0) | (8 if comments_stop_active else 0) | (16 if comment_engagement_gate else 0) | (32 if reactions_enabled else 0)
    req = {"op": "spool", "bool_flags": b_flags, "unlisted_count": max(0, int(unlisted_count)), "total_pipe_deficit": max(0, int(total_pipe_deficit)), "scheduled_unindexed_count": max(0, int(scheduled_unindexed_count)), "scheduled_unoptimized_count": max(0, int(scheduled_unoptimized_count)), "unlisted_preoptimized_count": max(0, int(unlisted_preoptimized_count)), "non_ask_backlog": max(0, int(non_ask_backlog)), "consecutive_complete": max(1, int(consecutive_complete))}
    used_wasm, res = _LIVE_ENGINE.call_op(req, backend=backend)
    return (int(res[0]), int(res[1]), int(res[2]), int(res[3]), int(res[4])) if (used_wasm and isinstance(res, list) and len(res) == 5) else py_evaluate_channel_spool(unlisted_known=unlisted_known, unlisted_count=max(0, int(unlisted_count)), total_pipe_deficit=total_pipe_deficit, scheduled_unindexed_count=scheduled_unindexed_count, scheduled_unoptimized_count=scheduled_unoptimized_count, unlisted_preoptimized_count=unlisted_preoptimized_count, non_ask_backlog=non_ask_backlog, index_settled_empty=index_settled_empty, comments_supported=comments_supported, comments_stop_active=comments_stop_active, comment_engagement_gate=comment_engagement_gate, reactions_enabled=reactions_enabled, consecutive_complete=consecutive_complete)


def is_reply_publishable_live(text: Any, *, backend: str = "auto") -> bool:
    if not isinstance(text, str):
        return False
    used_wasm, res = _LIVE_ENGINE.call_op({"op": "reply_publishable", "text": text}, backend=backend)
    return res if (used_wasm and isinstance(res, bool)) else py_is_reply_publishable(text)


def is_quote_grounded_live(evidence_quote: str, comment: str, *, backend: str = "auto") -> bool:
    if not isinstance(evidence_quote, str) or not isinstance(comment, str):
        return False
    used_wasm, res = _LIVE_ENGINE.call_op({"op": "quote_grounded", "quote": evidence_quote, "comment": comment}, backend=backend)
    return res if (used_wasm and isinstance(res, bool)) else py_is_quote_grounded(evidence_quote, comment)


def evaluate_review_gate_live(*, check_flags: int, relevance_bp: int, coherence_bp: int, backend: str = "auto") -> int:
    used_wasm, res = _LIVE_ENGINE.call_op(
        {"op": "review_gate", "check_flags": int(check_flags), "relevance_bp": int(relevance_bp), "coherence_bp": int(coherence_bp)},
        backend=backend,
    )
    return res if (used_wasm and isinstance(res, int)) else py_evaluate_review_gate(
        check_flags=check_flags, relevance_bp=relevance_bp, coherence_bp=coherence_bp
    )


def compute_view_cohort_bounds_live(views: Sequence[int], *, backend: str = "auto") -> Tuple[Optional[int], Optional[int]]:
    clean = [max(0, min(0xFFFF_FFFE, int(v))) for v in views]
    if not clean:
        return (None, None)
    used_wasm, res = _LIVE_ENGINE.call_op(
        {"op": "view_cohort", "views_b64": base64.b64encode(pack_views_u32_le(clean)).decode("ascii")}, backend=backend
    )
    if used_wasm and isinstance(res, list) and len(res) == 2:
        return (None if res[0] is None else int(res[0]), None if res[1] is None else int(res[1]))
    return py_compute_view_cohort_bounds(clean)


def evaluate_rsi_lift_window_live(
    *, elapsed_seconds: int, baseline_views: int, current_views: int, backend: str = "auto"
) -> Tuple[int, int]:
    clamped_base = max(0, min(0xFFFF_FFFF, int(baseline_views)))
    clamped_curr = max(0, min(0xFFFF_FFFF, int(current_views)))
    used_wasm, res = _LIVE_ENGINE.call_op(
        {"op": "rsi_lift_window", "elapsed_seconds": max(0, int(elapsed_seconds)), "baseline_views": clamped_base, "current_views": clamped_curr},
        backend=backend,
    )
    if used_wasm and isinstance(res, list) and len(res) == 2:
        return (int(res[0]), int(res[1]))
    return py_evaluate_rsi_lift_window(elapsed_seconds=elapsed_seconds, baseline_views=clamped_base, current_views=clamped_curr)


def evaluate_012_cooldown_live(*, flags: int, now_sec: int, break_until_sec: int, sessions_since_long_break: int, units_in_session: int, tokyo_hour: int, trigger_roll_bp: int, tier_roll_bp: int, dur_roll_bp: int, backend: str = "auto") -> Tuple[int, int, int]:
    used_wasm, res = _LIVE_ENGINE.call_op({"op": "o12_cooldown", "flags": max(0, int(flags)) & 0xFFFF_FFFF, "now_sec": max(0, int(now_sec)), "break_until_sec": max(0, int(break_until_sec)), "sessions_since_long_break": max(0, min(250, int(sessions_since_long_break))), "units_in_session": max(0, int(units_in_session)), "tokyo_hour": max(0, int(tokyo_hour)) % 24, "trigger_roll_bp": max(0, min(9999, int(trigger_roll_bp))), "tier_roll_bp": max(0, min(9999, int(tier_roll_bp))), "dur_roll_bp": max(0, min(10000, int(dur_roll_bp)))}, backend=backend)
    return (int(res[0]), int(res[1]), int(res[2])) if (used_wasm and isinstance(res, list) and len(res) == 3) else py_evaluate_012_cooldown(flags=flags, now_sec=now_sec, break_until_sec=break_until_sec, sessions_since_long_break=sessions_since_long_break, units_in_session=units_in_session, tokyo_hour=tokyo_hour, trigger_roll_bp=trigger_roll_bp, tier_roll_bp=tier_roll_bp, dur_roll_bp=dur_roll_bp)


def evaluate_o2ing_localize_live(*, metric_flags: int, cpu_pct: int, mem_pct: int, loop_lag_ms: int, wifi_signal_pct: int, gw_loss_bp: int, gw_rtt_ms: int, ep1_loss_bp: int, ep2_loss_bp: int, min_corroborated_rtt_ms: int, max_jitter_ms: int, dns_ms: int, tcp_ms: int, https_tls_ms: int, onsets_ms: Sequence[int] = (0, 0, 0, 0, 0, 0), backend: str = "auto") -> Tuple[int, int, int, int, int]:
    on = [max(0, min(0xFFFF, int(x))) for x in (list(onsets_ms) + [0] * 6)[:6]]
    host_p, loc_p = ((max(0, int(cpu_pct)) & 0xFFFF) << 48) | ((max(0, int(mem_pct)) & 0xFFFF) << 32) | (max(0, int(loop_lag_ms)) & 0xFFFF_FFFF), ((max(0, int(wifi_signal_pct)) & 0xFFFF) << 48) | ((max(0, int(gw_loss_bp)) & 0xFFFF) << 32) | (max(0, int(gw_rtt_ms)) & 0xFFFF_FFFF)
    wan_p, tr_p = ((max(0, int(ep1_loss_bp)) & 0xFFFF) << 48) | ((max(0, int(ep2_loss_bp)) & 0xFFFF) << 32) | ((max(0, int(min_corroborated_rtt_ms)) & 0xFFFF) << 16) | (max(0, int(max_jitter_ms)) & 0xFFFF), ((max(0, int(dns_ms)) & 0xFFFF) << 48) | ((max(0, int(tcp_ms)) & 0xFFFF) << 32) | (max(0, int(https_tls_ms)) & 0xFFFF_FFFF)
    used_wasm, res = _LIVE_ENGINE.call_op({"op": "o2ing_localize", "metric_flags": max(0, int(metric_flags)) & 0xFFFF_FFFF, "host_packed": str(host_p), "local_packed": str(loc_p), "wan_packed": str(wan_p), "transport_packed": str(tr_p), "onset_packed_a": str((on[0] << 48) | (on[1] << 32) | (on[2] << 16) | on[3]), "onset_packed_b": (on[4] << 16) | on[5]}, backend=backend)
    return (int(res[0]), int(res[1]), int(res[2]), int(res[3]), int(res[4])) if (used_wasm and isinstance(res, list) and len(res) == 5) else py_evaluate_o2ing_localize(metric_flags=metric_flags, cpu_pct=cpu_pct, mem_pct=mem_pct, loop_lag_ms=loop_lag_ms, wifi_signal_pct=wifi_signal_pct, gw_loss_bp=gw_loss_bp, gw_rtt_ms=gw_rtt_ms, ep1_loss_bp=ep1_loss_bp, ep2_loss_bp=ep2_loss_bp, min_corroborated_rtt_ms=min_corroborated_rtt_ms, max_jitter_ms=max_jitter_ms, dns_ms=dns_ms, tcp_ms=tcp_ms, https_tls_ms=https_tls_ms, onsets_ms=on)


def evaluate_o2ing_artifact_scan_live(text: str | bytes, *, backend: str = "auto") -> Tuple[int, int, int, int]:
    raw = text if isinstance(text, bytes) else str(text or "").encode("utf-8")
    if not raw:
        return (0, 0, 0, 0)
    used_wasm, res = _LIVE_ENGINE.call_op(
        {"op": "o2ing_artifact_scan", "text_b64": base64.b64encode(raw).decode("ascii")}, backend=backend
    )
    if used_wasm and isinstance(res, list) and len(res) == 4:
        return (int(res[0]), int(res[1]), int(res[2]), int(res[3]))
    return py_evaluate_o2ing_artifact_scan(raw)


def evaluate_o2ing_causal_window_live(
    *, artifact_present: bool, telemetry_coverage_mask: int, fault_mask: int,
    delta_net_ms: int, delta_dev_ms: int, window_ms: int, backend: str = "auto",
) -> Tuple[int, int, int]:
    used_wasm, res = _LIVE_ENGINE.call_op(
        {"op": "o2ing_causal_window", "artifact_present": bool(artifact_present), "telemetry_coverage_mask": int(telemetry_coverage_mask), "fault_mask": int(fault_mask), "delta_net_ms": min(0xFFFF_FFFF, max(0, int(delta_net_ms))), "delta_dev_ms": min(0xFFFF_FFFF, max(0, int(delta_dev_ms))), "window_ms": max(1, int(window_ms))},
        backend=backend,
    )
    return (int(res[0]), int(res[1]), int(res[2])) if (used_wasm and isinstance(res, list) and len(res) == 3) else py_evaluate_o2ing_causal_window(artifact_present=artifact_present, telemetry_coverage_mask=telemetry_coverage_mask, fault_mask=fault_mask, delta_net_ms=delta_net_ms, delta_dev_ms=delta_dev_ms, window_ms=window_ms)


def evaluate_o2ing_sidecar_flags_live(text: str | bytes, *, context_flags: int = 0, backend: str = "auto") -> Tuple[int, int]:
    raw = text if isinstance(text, bytes) else str(text or "").encode("utf-8")
    if not raw:
        return (0, 0)
    used_wasm, res = _LIVE_ENGINE.call_op(
        {"op": "o2ing_sidecar_flags", "text_b64": base64.b64encode(raw).decode("ascii"), "context_flags": int(context_flags)},
        backend=backend,
    )
    return (int(res[0]), int(res[1])) if (used_wasm and isinstance(res, list) and len(res) == 2) else py_evaluate_o2ing_sidecar_flags(raw, context_flags=context_flags)


def evaluate_o2ing_claim_transition_live(*, current_state: int, action: int, author_id: int, reviewer_id: int, evidence_count: int, evidence_digest_tag: int, flags: int, review_decision: int, claim_ts_ms: int, review_ts_ms: int, now_ts_ms: int, max_review_ttl_ms: int = 86_400_000, backend: str = "auto") -> Tuple[int, int, int, int]:
    ctrl_p = ((max(0, int(current_state)) & 0xFF) << 24) | ((max(0, int(action)) & 0xFF) << 16) | ((max(0, int(flags)) & 0xFF) << 8) | (max(0, int(review_decision)) & 0xFF)
    act_p, ev_p = ((max(0, int(author_id)) & 0xFFFF_FFFF) << 32) | (max(0, int(reviewer_id)) & 0xFFFF_FFFF), ((max(0, int(evidence_count)) & 0xFFFF_FFFF) << 32) | (max(0, int(evidence_digest_tag)) & 0xFFFF_FFFF)
    req = {"op": "o2ing_claim_transition", "ctrl_packed": ctrl_p, "actors_packed": str(act_p), "ev_packed": str(ev_p), "claim_ts_ms": str(max(0, int(claim_ts_ms)) & 0xFFFF_FFFF_FFFF_FFFF), "review_ts_ms": str(max(0, int(review_ts_ms)) & 0xFFFF_FFFF_FFFF_FFFF), "now_ts_ms": str(max(0, int(now_ts_ms)) & 0xFFFF_FFFF_FFFF_FFFF), "max_review_ttl_ms": str(max(0, int(max_review_ttl_ms)) & 0xFFFF_FFFF_FFFF_FFFF)}
    used_wasm, res = _LIVE_ENGINE.call_op(req, backend=backend)
    return (int(res[0]), int(res[1]), int(res[2]), int(res[3])) if (used_wasm and isinstance(res, list) and len(res) == 4) else py_evaluate_o2ing_claim_transition(current_state=current_state, action=action, author_id=author_id, reviewer_id=reviewer_id, evidence_count=evidence_count, evidence_digest_tag=evidence_digest_tag, flags=flags, review_decision=review_decision, claim_ts_ms=claim_ts_ms, review_ts_ms=review_ts_ms, now_ts_ms=now_ts_ms, max_review_ttl_ms=max_review_ttl_ms)


def scan_pcm16_speech_windows(
    pcm_le: bytes, *, hop_samples: int = 1600, silence_rms_bp: int = 500,
    backend: str = "auto", wasm_path: Optional[str | Path] = None,
) -> Tuple[int, int]:
    """Scan 16kHz PCM16 audio for speech windows and clipping via Blood (`wasm`/`ctypes`) or Python fallback."""
    mode = _resolve_backend(backend)
    cdylib_path = os.getenv("YT_BLOOD_KERNEL_CDYLIB", "").strip()
    if mode == "ctypes" or (mode == "auto" and cdylib_path and Path(cdylib_path).is_file()):
        lib = ctypes.CDLL(cdylib_path)
        lib.yt_dae_pcm16_scan.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
        lib.yt_dae_pcm16_scan.restype = ctypes.c_uint64
        packed = int(lib.yt_dae_pcm16_scan(ctypes.c_char_p(pcm_le), len(pcm_le), int(hop_samples), int(silence_rms_bp)))
        return (packed >> 32, packed & 0xFFFF_FFFF)
    eligible = mode == "wasm" or (mode == "auto" and len(pcm_le) >= 65536)
    if eligible and _LIVE_ENGINE._should_use_wasm(backend):
        if wasm_path is not None:
            res = run_blood_wasm_batch(
                [{"op": "pcm16_scan", "hop_samples": int(hop_samples), "silence_rms_bp": int(silence_rms_bp)}],
                pcm_payload=pcm_le, wasm_path=wasm_path,
            )[0]
            return (int(res[0]), int(res[1]))
        used_wasm, res = _LIVE_ENGINE.call_op(
            {"op": "pcm16_scan", "pcm_b64": base64.b64encode(pcm_le).decode("ascii"), "hop_samples": int(hop_samples), "silence_rms_bp": int(silence_rms_bp)},
            backend=backend,
        )
        if used_wasm and isinstance(res, list) and len(res) == 2:
            return (int(res[0]), int(res[1]))
    return py_scan_pcm16_speech_windows(pcm_le, hop_samples=hop_samples, silence_rms_bp=silence_rms_bp)
