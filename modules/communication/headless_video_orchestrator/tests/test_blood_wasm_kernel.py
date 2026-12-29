# -*- coding: utf-8 -*-
"""Offline contract, WSP 71 zero-import isolation, and differential parity tests for `yt_dae_kernel.wasm`."""

from __future__ import annotations

import base64
import os
import random
import shutil
import struct
from unittest.mock import patch
import pytest

from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
    DEFAULT_WASM_PATH,
    EXPECTED_WASM_BYTES,
    EXPECTED_WASM_SHA256,
    RECTIFY_AUTO_RESTART,
    RECTIFY_CIRCUIT_TRIPPED,
    RECTIFY_COOLDOWN_ACTIVE,
    SCRAPE_ALLOW,
    py_evaluate_channel_spool,
    py_evaluate_rectify_stall,
    py_evaluate_scrape_gate,
    py_scan_pcm16_speech_windows,
    run_blood_wasm_batch,
    scan_pcm16_speech_windows,
    verify_blood_wasm_artifact,
)


def test_blood_wasm_artifact_sha256_and_wsp71_zero_imports(tmp_path):
    receipt = verify_blood_wasm_artifact()
    assert receipt["sha256"] == EXPECTED_WASM_SHA256
    assert receipt["wasm_bytes"] == EXPECTED_WASM_BYTES
    assert receipt["host_imports_count"] == 0
    assert receipt["wsp71_zero_imports_verified"] is True

    # 1-byte tamper must fail closed before execution
    tampered = tmp_path / "tampered.wasm"
    raw = bytearray(DEFAULT_WASM_PATH.read_bytes())
    raw[-1] ^= 0x01
    tampered.write_bytes(bytes(raw))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_blood_wasm_artifact(tampered)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for live WASM execution")
def test_blood_wasm_differential_parity_across_all_four_kernels():
    rng = random.Random(40425)
    batch_items = []
    expected_outputs = []

    # 60 randomized rectify circuit-breaker trials
    for _ in range(60):
        live_defer = rng.choice([False, False, True])
        is_safe = rng.choice([False, True, True])
        now_ms = rng.randint(100_000, 5_000_000)
        last_ms = rng.choice([0, max(1, now_ms - rng.randint(0, 1_200_000))])
        cd_ms = rng.choice([0, 0, now_ms + rng.randint(1, 400_000)])
        strikes = rng.randint(0, 4)
        relapse = rng.choice([300_000, 900_000])
        max_s = rng.choice([2, 3, 4])
        j_bp = rng.randint(8000, 12000)
        batch_items.append({
            "op": "rectify",
            "flags": (1 if live_defer else 0) | (2 if is_safe else 0),
            "now_ms": now_ms,
            "last_rectified_ms": last_ms,
            "cooldown_until_ms": cd_ms,
            "prev_strikes": strikes,
            "relapse_window_ms": relapse,
            "max_strikes": max_s,
            "jitter_bp": j_bp,
        })
        expected_outputs.append(list(py_evaluate_rectify_stall(
            live_defer=live_defer, is_safe_stall=is_safe, now_ms=now_ms,
            last_rectified_ms=last_ms, cooldown_until_ms=cd_ms, prev_strikes=strikes,
            relapse_window_ms=relapse, max_strikes=max_s, jitter_bp=j_bp,
        )))

    # 60 randomized anti-bot scrape gate trials
    for _ in range(60):
        in_brk = rng.choice([False, False, True])
        now_ms = rng.randint(200_000, 5_000_000)
        brk_ms = now_ms + rng.randint(0, 400_000) if in_brk else 0
        cap_ms = rng.choice([0, 0, now_ms + rng.randint(1, 600_000)])
        rl_ms = rng.choice([0, 0, now_ms + rng.randint(1, 300_000)])
        fl_ms = rng.choice([0, 0, now_ms + rng.randint(1, 900_000)])
        last_sc = rng.choice([0, max(1, now_ms - rng.randint(0, 250_000))])
        j_bp = rng.randint(8000, 12000)
        batch_items.append({
            "op": "scrape_gate",
            "in_break": in_brk,
            "human_break_until_ms": brk_ms,
            "now_ms": now_ms,
            "captcha_cooldown_until_ms": cap_ms,
            "channel_ratelimit_until_ms": rl_ms,
            "false_live_until_ms": fl_ms,
            "last_channel_scrape_ms": last_sc,
            "min_channel_interval_ms": 180_000,
            "jitter_bp": j_bp,
        })
        expected_outputs.append(list(py_evaluate_scrape_gate(
            in_012_human_break=in_brk, human_break_until_ms=brk_ms, now_ms=now_ms,
            captcha_cooldown_until_ms=cap_ms, channel_ratelimit_until_ms=rl_ms,
            false_live_until_ms=fl_ms, last_channel_scrape_ms=last_sc,
            min_channel_interval_ms=180_000, jitter_bp=j_bp,
        )))

    # 60 randomized WSP 15 channel spool trials
    for _ in range(60):
        uk = rng.choice([False, True])
        uc = rng.choice([0, rng.randint(1, 20)])
        pd = rng.choice([0, rng.randint(1, 20)])
        su = rng.choice([0, rng.randint(1, 6)])
        so = rng.choice([0, rng.randint(1, 6)])
        up = rng.randint(0, uc + 1)
        na = rng.choice([0, rng.randint(1, 30)])
        se = rng.choice([False, True])
        cs = rng.choice([False, True])
        cst = rng.choice([False, True])
        cg = rng.choice([False, True])
        re_on = rng.choice([False, True])
        st = rng.randint(1, 5)
        b_flags = (
            (1 if uk else 0) | (2 if se else 0) | (4 if cs else 0)
            | (8 if cst else 0) | (16 if cg else 0) | (32 if re_on else 0)
        )
        batch_items.append({
            "op": "spool",
            "bool_flags": b_flags,
            "unlisted_count": uc,
            "total_pipe_deficit": pd,
            "scheduled_unindexed_count": su,
            "scheduled_unoptimized_count": so,
            "unlisted_preoptimized_count": up,
            "non_ask_backlog": na,
            "consecutive_complete": st,
        })
        expected_outputs.append(list(py_evaluate_channel_spool(
            unlisted_known=uk, unlisted_count=uc, total_pipe_deficit=pd,
            scheduled_unindexed_count=su, scheduled_unoptimized_count=so,
            unlisted_preoptimized_count=up, non_ask_backlog=na,
            index_settled_empty=se, comments_supported=cs,
            comments_stop_active=cst, comment_engagement_gate=cg,
            reactions_enabled=re_on, consecutive_complete=st,
        )))

    # PCM16 speech vs dead-space + clipping trial
    pcm_samples = ([9000, -9000] * 799 + [32767, -32768]) + ([30, -30] * 800)
    pcm_bytes = struct.pack(f"<{len(pcm_samples)}h", *pcm_samples)
    batch_items.append({
        "op": "pcm16_scan",
        "pcm_b64": base64.b64encode(pcm_bytes).decode("ascii"),
        "hop_samples": 400,
        "silence_rms_bp": 500,
    })
    expected_outputs.append(list(py_scan_pcm16_speech_windows(pcm_bytes, 400, 500)))

    wasm_results = run_blood_wasm_batch(batch_items)
    assert wasm_results == expected_outputs
    assert scan_pcm16_speech_windows(pcm_bytes, hop_samples=400, silence_rms_bp=500, backend="wasm") == (4, 2)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for live WASM execution")
def test_dec28_task12762_bot_storm_replay_via_blood_wasm():
    # Replay 35 consecutive 60s Chrome (UnDaoDu) machine stalls through verified WASM kernel
    now_ms = 1_000_000
    last_ms = 0
    cd_until = 0
    strikes = 0
    restarts = 0
    tripped = 0
    cooldown_blocks = 0
    for _ in range(35):
        action, new_s, cd_delta = run_blood_wasm_batch([{
            "op": "rectify",
            "flags": 2,
            "now_ms": now_ms,
            "last_rectified_ms": last_ms,
            "cooldown_until_ms": cd_until,
            "prev_strikes": strikes,
            "relapse_window_ms": 900_000,
            "max_strikes": 3,
            "jitter_bp": 10_000,
        }])[0]
        if action == RECTIFY_AUTO_RESTART:
            restarts += 1
            strikes = new_s
            last_ms = now_ms
            cd_until = now_ms + cd_delta
        elif action == RECTIFY_CIRCUIT_TRIPPED:
            tripped += 1
            strikes = new_s
            last_ms = now_ms
            cd_until = now_ms + cd_delta
        elif action == RECTIFY_COOLDOWN_ACTIVE:
            cooldown_blocks += 1
        now_ms += 60_000

    assert restarts == 2
    assert tripped == 1
    assert cooldown_blocks == 32

    # Replay 69 false-live checks every 25s
    now_ms = 1_000_000
    fl_until = 0
    last_sc = 0
    allowed = 0
    for _ in range(69):
        dec, _ = run_blood_wasm_batch([{
            "op": "scrape_gate",
            "in_break": False,
            "human_break_until_ms": 0,
            "now_ms": now_ms,
            "captcha_cooldown_until_ms": 0,
            "channel_ratelimit_until_ms": 0,
            "false_live_until_ms": fl_until,
            "last_channel_scrape_ms": last_sc,
            "min_channel_interval_ms": 180_000,
            "jitter_bp": 10_000,
        }])[0]
        if dec == SCRAPE_ALLOW:
            allowed += 1
            last_sc = now_ms
            fl_until = now_ms + 900_000
        now_ms += 25_000
    assert allowed == 2


def test_offline_effectguard_mode_never_spawns_subprocess():
    pcm = struct.pack("<8h", 0, 0, 0, 0, 32767, -32768, 9000, -9000)
    with patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1"}, clear=False):
        with patch("subprocess.run", side_effect=AssertionError("subprocess forbidden under EffectGuard")):
            assert scan_pcm16_speech_windows(pcm, hop_samples=4, silence_rms_bp=500, backend="auto") == (1, 2)
