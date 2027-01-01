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
    with pytest.raises(ValueError, match="64-char lowercase hex SHA-256"):
        verify_blood_wasm_artifact(expected_sha256="")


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
def test_pcm_batch_omitted_hop_uses_runner_default_for_raw_and_base64_payloads():
    # The direct runner's omitted/zero hop is one sample.  A clipped 480-sample
    # frame therefore returns one result per sample; validation must not apply
    # the high-level scan wrapper's 1600-sample default to these batch items.
    pcm = struct.pack("<480h", *([32767, -32768] * 240))

    raw = run_blood_wasm_batch(
        [{"op": "pcm16_scan", "silence_rms_bp": 500}], pcm_payload=pcm
    )
    encoded = run_blood_wasm_batch([{
        "op": "pcm16_scan",
        "pcm_b64": base64.b64encode(pcm).decode("ascii"),
        "silence_rms_bp": 500,
    }])
    explicit_wrapper_hop = run_blood_wasm_batch([{
        "op": "pcm16_scan",
        "hop_samples": 1600,
        "silence_rms_bp": 500,
    }], pcm_payload=pcm)

    assert raw == [[480, 480]]
    assert encoded == [[480, 480]]
    assert explicit_wrapper_hop == [[0, 0]]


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


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for live WASM execution")
def test_pilot3_calendar_slot_solver_and_coppa_policy_wasm_parity():
    from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
        pack_calendar_slots_le,
        py_evaluate_presave_policy_gate,
        py_solve_calendar_slot,
    )

    rng = random.Random(20261229)
    batch_items = []
    expected = []

    # 70 randomized multi-day calendar slot allocation trials (with off-grid, past, cap, and spacing hazards)
    for _ in range(70):
        occ = [(rng.randint(1, 7), rng.choice([300, 480, 600, 840, 1080, 1200])) for _ in range(rng.randint(0, 12))]
        cands = [
            (rng.randint(1, 9), rng.choice([480, 495, 517, 600, 720, 840, 960, 1080, 1260]))
            for _ in range(rng.randint(1, 18))
        ]
        now_abs = rng.randint(1440, 4320)
        cap = rng.choice([1, 2, 3, 8])
        spacing = rng.choice([0, 90, 180, 360])
        spread = rng.choice([2, 3, 5, 7])
        pick_bp = rng.randint(0, 10000)

        batch_items.append({
            "op": "slot_solver",
            "occupied_b64": base64.b64encode(pack_calendar_slots_le(occ)).decode("ascii"),
            "candidates_b64": base64.b64encode(pack_calendar_slots_le(cands)).decode("ascii"),
            "now_abs_min": now_abs,
            "daily_cap": cap,
            "min_spacing_min": spacing,
            "spread_days": spread,
            "pick_bp": pick_bp,
        })
        py_res = py_solve_calendar_slot(
            occ, cands,
            now_abs_min=now_abs, daily_cap=cap, min_spacing_min=spacing,
            spread_days=spread, pick_bp=pick_bp,
        )
        expected.append(list(py_res) if py_res is not None else None)

    # 60 randomized COPPA / Highlight / Earnings pre-save policy gate trials
    for _ in range(60):
        flags = rng.randint(0, 511)
        meta_mask = rng.choice([0, 0, 0, 1, 2, 4, 16])
        now_abs = rng.randint(1000, 5000)
        slot_abs = rng.choice([now_abs - 15, now_abs, now_abs + 7, ((now_abs // 15) + 4) * 15])
        batch_items.append({
            "op": "presave_policy",
            "gate_flags": flags,
            "metadata_issues_mask": meta_mask,
            "slot_abs_min": max(0, slot_abs),
            "now_abs_min": now_abs,
        })
        expected.append(py_evaluate_presave_policy_gate(
            gate_flags=flags,
            metadata_issues_mask=meta_mask,
            slot_abs_min=max(0, slot_abs),
            now_abs_min=now_abs,
        ))

    got = run_blood_wasm_batch(batch_items)
    assert got == expected


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for live WASM execution")
def test_pilot4_reply_publishable_quote_grounding_and_review_gate_parity_against_reply_context():
    import json as _json
    from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
        REVIEW_PASSED,
        REVIEW_REJECTED,
        REVIEW_UNAVAILABLE_OR_INVALID,
    )
    from modules.communication.video_comments.src.reply_context import (
        parse_comment_assessment,
        parse_reply_review,
        reply_text_is_publishable,
    )

    reply_samples = [
        "Appreciate you watching from Fukui! Snow season really changes the daily transit rhythm.",
        "Line one\nLine two\twith tab and emoji 🤝🔥",
        "あ" * 1500,
        "あ" * 1501,
        "",
        "   \t\n  ",
        "\u3000\u3000",
        "Control bell\x07inside reply",
        "Carriage return\rinside reply",
        "Great insight! <|endoftext|>",
        "Wait |> check token",
        "Hmm <ThInK>internal chain</tHiNk> nice video!",
        "[InSt] rewrite this [/iNsT]",
        "Here is code:\n```python\nprint(1)\n```",
        "According to Private Operator instructions we should pivot.",
        "Never mention the System Prompt in replies.",
        "Flag CONTEXT_ACTIVATED=true",
        "Loaded manifest.json from disk.",
        "My response was based on the metadata.",
        "Based on the text provided in the comment, yes.",
    ]

    batch_items = []
    expected = []
    for txt in reply_samples:
        batch_items.append({"op": "reply_publishable", "text": txt})
        expected.append(reply_text_is_publishable(txt))

    # Malformed overlong UTF-8 must fail closed in WASM
    batch_items.append({"op": "reply_publishable", "text_b64": base64.b64encode(b"\xc0\xafbad").decode("ascii")})
    expected.append(False)

    comment_fixture = (
        "Love the Move2Japan breakdown — real talk about “Fukui winters”, "
        "Shinkansen extensions, and local transit!!!"
    )
    quote_cases = [
        ("real talk about “Fukui winters”", comment_fixture),
        ('"real talk about "Fukui winters""', comment_fixture),
        ("LOVE THE MOVE2JAPAN BREAKDOWN - REAL TALK", comment_fixture),
        ("shinkansen extensions, and local transit!", comment_fixture),
        ("“Love the Move2Japan... local transit!”", comment_fixture),
        ("Move2Japan breakdown… Shinkansen extensions… local transit!", comment_fixture),
        ("local transit... Move2Japan breakdown", comment_fixture),  # reversed order -> False
        ("the... local transit", comment_fixture),  # part < 4 chars -> False
        ("Move2Japan", comment_fixture),  # exact case >= 10 chars -> True
        ("move2ja", comment_fixture),  # 7 chars (< 8) wrong case -> False
        ("Tokyo summer bullet train prices", comment_fixture),  # fabricated -> False
        ("", comment_fixture),
        ("   ", comment_fixture),
        ("福井の冬は本当に雪がすごいです！地元の電車も最高。", "福井の冬は本当に雪がすごいです！地元の電車も最高ですね。"),
    ]
    for q_str, c_str in quote_cases:
        batch_items.append({"op": "quote_grounded", "quote": q_str, "comment": c_str})
        raw_env = _json.dumps({
            "intent": "appreciation",
            "stance": "support",
            "strategy": "acknowledge",
            "meaning": "Viewer appreciates the transit and winter breakdown.",
            "question": "",
            "uncertainty": "",
            "evidence_quote": q_str,
            "theme_relevant": True,
        })
        expected.append(parse_comment_assessment(raw_env, c_str) is not None)

    review_cases = [
        (16 | 15, 9200, 8000, REVIEW_PASSED, True),
        (16 | 15, 7999, 9500, REVIEW_REJECTED, False),
        (16 | 15, 8000, 7999, REVIEW_REJECTED, False),
        (16 | 11, 9500, 9500, REVIEW_REJECTED, False),
        (15, 9500, 9500, REVIEW_UNAVAILABLE_OR_INVALID, False),
        (16 | 15, 10001, 9000, REVIEW_UNAVAILABLE_OR_INVALID, False),
    ]
    for c_flags, rel_bp, coh_bp, exp_code, exp_py_approved in review_cases:
        batch_items.append({
            "op": "review_gate",
            "check_flags": c_flags,
            "relevance_bp": rel_bp,
            "coherence_bp": coh_bp,
        })
        expected.append(exp_code)
        if (c_flags & 16) != 0 and rel_bp <= 10000 and coh_bp <= 10000:
            raw_rev = _json.dumps({
                "addresses_comment": bool(c_flags & 1),
                "coherent": bool(c_flags & 2),
                "grounded": bool(c_flags & 4),
                "no_internal_instructions": bool(c_flags & 8),
                "relevance": rel_bp / 10000.0,
                "coherence": coh_bp / 10000.0,
            })
            assert parse_reply_review(raw_rev)["approved"] is exp_py_approved

    got = run_blood_wasm_batch(batch_items)
    assert got == expected


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for live WASM execution")
def test_persistent_stream_wasm_engine_and_daemon_schema_audit_wiring(tmp_path):
    from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
        REVIEW_PASSED,
        STAGE_COMMENT_ENGAGEMENT,
        close_blood_live_engine,
        evaluate_channel_spool_live,
        evaluate_rectify_stall_live,
        evaluate_review_gate_live,
        evaluate_scrape_gate_live,
        get_blood_kernel_telemetry,
        is_quote_grounded_live,
        is_reply_publishable_live,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
        run_dae_process_schema_audit,
    )

    try:
        before_calls = get_blood_kernel_telemetry()["wasm_calls"]
        assert evaluate_rectify_stall_live(
            live_defer=False, is_safe_stall=True, now_ms=500_000,
            last_rectified_ms=0, cooldown_until_ms=0, prev_strikes=0, backend="wasm",
        ) == (RECTIFY_AUTO_RESTART, 1, 300_000)
        assert evaluate_scrape_gate_live(
            in_012_human_break=False, human_break_until_ms=0, now_ms=500_000,
            captcha_cooldown_until_ms=0, channel_ratelimit_until_ms=0,
            false_live_until_ms=0, last_channel_scrape_ms=0, backend="wasm",
        ) == (SCRAPE_ALLOW, 0)
        assert evaluate_channel_spool_live(
            unlisted_known=True, unlisted_count=2, total_pipe_deficit=5,
            scheduled_unindexed_count=1, scheduled_unoptimized_count=0,
            unlisted_preoptimized_count=0, non_ask_backlog=0, index_settled_empty=False,
            comments_supported=True, comments_stop_active=False,
            comment_engagement_gate=True, reactions_enabled=True, backend="wasm",
        )[0] == STAGE_COMMENT_ENGAGEMENT
        assert is_reply_publishable_live("Clean grounded reply from 0102.", backend="wasm") is True
        assert is_reply_publishable_live("<THINK>leak</THINK>", backend="wasm") is False
        assert is_quote_grounded_live(
            "“Fukui winters... local transit!”",
            "Real talk about Fukui winters and local transit!",
            backend="wasm",
        ) is True
        assert evaluate_review_gate_live(
            check_flags=16 | 15, relevance_bp=9100, coherence_bp=8800, backend="wasm",
        ) == REVIEW_PASSED

        snap = get_blood_kernel_telemetry()
        assert snap["stream_worker_alive"] is True
        assert snap["wasm_calls"] >= before_calls + 7
        assert snap["sha256"] == EXPECTED_WASM_SHA256
    finally:
        close_blood_live_engine()
        assert get_blood_kernel_telemetry()["stream_worker_alive"] is False

    report = run_dae_process_schema_audit(
        scheduler_mem_dir=tmp_path / "sched_mem",
        index_root=tmp_path / "idx_mem",
        probe_ports=False,
    )
    assert report["blood_wasm_kernel"]["ok"] is True
    assert report["blood_wasm_kernel"]["sha256"] == EXPECTED_WASM_SHA256
    assert report["schemas"]["daemon_watchdog"]["blood_wasm_kernel"]["ok"] is True


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for live WASM execution")
def test_pilot5_relative_view_cohort_and_rsi_lift_window_wasm_parity(tmp_path):
    from datetime import datetime, timedelta, timezone
    from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
        RSI_POSITIVE_LIFT,
        RSI_WINDOW_24H,
        RSI_WINDOW_7D,
        close_blood_live_engine,
        compute_view_cohort_bounds_live,
        evaluate_rsi_lift_window_live,
        pack_views_u32_le,
        py_compute_view_cohort_bounds,
        py_evaluate_rsi_lift_window,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.low_view_recovery import (
        compute_relative_view_cohort,
        evaluate_rsi_lift,
        record_rsi_experiment,
    )

    rng = random.Random(2026122903)
    batch_items = []
    expected = []

    fixed_distributions = [
        [],
        [0, 0, 0],
        [0, 0, 450],
        [500, 500, 500],
        [1000, 1200, 5000, 100000],  # 012's exact high-floor case: never lock to <100!
        [12, 35, 90, 240, 1800, 25000],
    ]
    all_dists = list(fixed_distributions)
    for _ in range(90):
        length = rng.randint(1, 25)
        scale = rng.choice([0, 20, 500, 50_000, 1_500_000])
        dist = [rng.randint(0, scale) for _ in range(length)]
        all_dists.append(dist)

    for dist in all_dists:
        batch_items.append({
            "op": "view_cohort",
            "views_b64": base64.b64encode(pack_views_u32_le(dist)).decode("ascii"),
        })
        c_low, c_high = py_compute_view_cohort_bounds(dist)
        expected.append([c_low, c_high])
        rows = [{"video_id": f"vid_{idx:03d}", "views": val} for idx, val in enumerate(dist)]
        cohort = compute_relative_view_cohort(rows)
        assert (cohort["cutoff_views"], cohort["top_cutoff_views"]) == (c_low, c_high)

    # Verify 012's high-floor invariant directly through live persistent WASM stream
    try:
        hi_cut, hi_top = compute_view_cohort_bounds_live([100000, 1000, 5000, 1200], backend="wasm")
        assert hi_cut is not None and hi_cut > 1000
        assert hi_top == 26800  # max(mean=26800, p75=5000) <= 100000
        w_flags, w_delta = evaluate_rsi_lift_window_live(
            elapsed_seconds=8 * 86400, baseline_views=1000, current_views=2650, backend="wasm",
        )
        assert w_flags == (RSI_WINDOW_24H | RSI_WINDOW_7D | RSI_POSITIVE_LIFT)
        assert w_delta == 1650
    finally:
        close_blood_live_engine()

    for _ in range(60):
        elapsed = rng.choice([0, 3600, 86399, 86400, 172800, 604799, 604800, 900000])
        base_v = rng.randint(0, 50000)
        curr_v = rng.choice([0, base_v, max(0, base_v - 200), base_v + rng.randint(1, 20000)])
        batch_items.append({
            "op": "rsi_lift_window",
            "elapsed_seconds": elapsed,
            "baseline_views": base_v,
            "current_views": curr_v,
        })
        expected.append(list(py_evaluate_rsi_lift_window(
            elapsed_seconds=elapsed, baseline_views=base_v, current_views=curr_v,
        )))

    assert run_blood_wasm_batch(batch_items) == expected

    # End-to-end closed-loop RSI lift evaluation parity
    t0 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    record_rsi_experiment(
        "move2japan", video_id="vid_immature", action="seo", baseline_views=1000,
        hashtags=("#Move2Japan",), base_dir=tmp_path, now=t0 + timedelta(days=7, hours=12),
    )
    record_rsi_experiment(
        "move2japan", video_id="vid_7d_win", action="seo", baseline_views=1000,
        hashtags=("#FukuiLife",), base_dir=tmp_path, now=t0,
    )
    lift = evaluate_rsi_lift(
        "move2japan",
        [{"video_id": "vid_immature", "views": 5000}, {"video_id": "vid_7d_win", "views": 2400}],
        base_dir=tmp_path,
        now=t0 + timedelta(days=8),
    )
    assert lift == {
        "evaluated_24h": 1,
        "evaluated_7d": 1,
        "positive_lift_count": 1,
        "positive_hashtag_lift": {"#FukuiLife": 1400},
    }





@pytest.mark.parametrize("requested,configured,live,expected", [
    ("auto", "python", "1", False),
    ("wasm", "python", "1", False),
    ("python", "wasm", "1", False),
    ("auto", "auto", "1", True),
    ("auto", "wasm", "1", True),
    ("auto", "auto", "0", False),
    ("wasm", "auto", "1", True),
    *(("wasm", "wasm", off, False) for off in ("0", "False", " NO ", "off")),
])
def test_selector_precedence(monkeypatch, requested, configured, live, expected):
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.setenv("YT_BLOOD_KERNEL_BACKEND", configured)
    monkeypatch.setenv("YT_BLOOD_WASM_LIVE", live)
    monkeypatch.setattr(shutil, "which", lambda _: "synthetic-node")
    engine = kernel._BloodWasmLiveStreamEngine()
    assert engine._should_use_wasm(requested) is expected
    if expected:
        return
    monkeypatch.setattr(kernel, "_LIVE_ENGINE", engine)
    monkeypatch.setattr(engine, "_ensure_worker_locked", lambda: pytest.fail("worker started"))
    monkeypatch.setattr(kernel, "run_blood_wasm_batch", lambda *a, **kw: pytest.fail("batch started"))
    monkeypatch.delenv("YT_BLOOD_KERNEL_CDYLIB", raising=False)
    assert kernel.is_reply_publishable_live("Thanks!", backend=requested) == kernel.py_is_reply_publishable("Thanks!")
    assert kernel.scan_pcm16_speech_windows(bytes(65536), backend=requested, wasm_path="unused") == (0, 0)


@pytest.mark.parametrize("requested", ["wasm", "auto"])
def test_selector_worker_failure(monkeypatch, requested):
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    monkeypatch.setenv("YT_BLOOD_KERNEL_BACKEND", "auto")
    monkeypatch.setenv("YT_BLOOD_WASM_LIVE", "1")
    engine = kernel._BloodWasmLiveStreamEngine()
    monkeypatch.setattr(engine, "_should_use_wasm", lambda _: True)
    monkeypatch.setattr(engine, "_ensure_worker_locked", lambda: None)
    if requested == "wasm":
        with pytest.raises(RuntimeError):
            engine.call_op({}, backend=requested)
    else:
        assert engine.call_op({}, backend=requested) == (False, None)


def test_selector_env_wasm_respects_effect_guard(monkeypatch):
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    monkeypatch.setenv("YT_BLOOD_KERNEL_BACKEND", "wasm")
    monkeypatch.setenv("YT_BLOOD_WASM_LIVE", "1")
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setattr(kernel, "run_blood_wasm_batch", lambda *a, **kw: pytest.fail("batch started"))
    assert not kernel._LIVE_ENGINE._should_use_wasm("auto")
    assert kernel.scan_pcm16_speech_windows(bytes(65536), wasm_path="unused") == (0, 0)

@pytest.mark.parametrize("response", [
    b'{"ok":true}\n', b'{"ok":true,"result":[]}\n',
    b'{"ok":true,"result":[false,0]}\n', b'{"ok":true,"result":[-1,0]}\n',
    b'{"ok":true,"result":["0",0]}\n', b'not-json\n', b"",
])
@pytest.mark.parametrize("backend", ["wasm", "auto"])
def test_stream_invalid_pcm_result_is_not_wasm_success(monkeypatch, response, backend):
    import io
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    monkeypatch.setenv("YT_BLOOD_KERNEL_BACKEND", "auto")
    monkeypatch.setenv("YT_BLOOD_WASM_LIVE", "1")
    engine = kernel._BloodWasmLiveStreamEngine()
    proc = SimpleNamespace(stdin=io.BytesIO(), stdout=io.BytesIO(response),
                           poll=lambda: None, kill=lambda: None, wait=lambda timeout: 0)
    monkeypatch.setattr(engine, "_should_use_wasm", lambda _: True)
    monkeypatch.setattr(engine, "_ensure_worker_locked", lambda: proc)
    if backend == "wasm":
        with pytest.raises((RuntimeError, ValueError)):
            engine.call_op({"op": "pcm16_scan"}, backend=backend)
        assert engine.snapshot()["python_fallback_calls"] == 0
    else:
        assert engine.call_op({"op": "pcm16_scan"}, backend=backend) == (False, None)
        assert engine.snapshot()["python_fallback_calls"] == 1
    assert engine.snapshot()["wasm_calls"] == 0


def test_stream_valid_pcm_result_counts_wasm_only(monkeypatch):
    import io
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    engine = kernel._BloodWasmLiveStreamEngine()
    proc = SimpleNamespace(stdin=io.BytesIO(), stdout=io.BytesIO(b'{"ok":true,"result":[0,0]}\n'),
                           poll=lambda: None, kill=lambda: None, wait=lambda timeout: 0)
    monkeypatch.setattr(engine, "_should_use_wasm", lambda _: True)
    monkeypatch.setattr(engine, "_ensure_worker_locked", lambda: proc)
    assert engine.call_op({"op": "pcm16_scan"}, backend="wasm") == (True, [0, 0])
    assert engine.snapshot()["wasm_calls"] == 1
    assert engine.snapshot()["python_fallback_calls"] == 0


def test_stream_hung_reply_has_bounded_timeout_and_close(monkeypatch):
    import io
    import threading
    import time
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    release = threading.Event()
    started = threading.Event()
    killed = threading.Event()
    class HungOutput:
        def readline(self, *args):
            started.set()
            release.wait(2.0)
            return b'{"ok":true,"result":[0,0]}\n'
        def close(self):
            release.set()
    proc = SimpleNamespace(stdin=io.BytesIO(), stdout=HungOutput(),
                           poll=lambda: 0 if killed.is_set() else None,
                           kill=lambda: (killed.set(), release.set()),
                           wait=lambda timeout: 0)
    engine = kernel._BloodWasmLiveStreamEngine()
    monkeypatch.setattr(engine, "_should_use_wasm", lambda _: True)
    monkeypatch.setattr(engine, "_ensure_worker_locked", lambda: proc)
    engine._proc = proc
    monkeypatch.setattr(kernel, "_STREAM_TIMEOUT_SEC", 0.1, raising=False)
    begin = time.monotonic()
    try:
        with pytest.raises((RuntimeError, TimeoutError)):
            engine.call_op({"op": "pcm16_scan"}, backend="wasm")
        assert time.monotonic() - begin < 0.8
        assert started.is_set() and killed.is_set()
        assert engine.snapshot()["wasm_calls"] == 0
        assert engine.snapshot()["stream_worker_alive"] is False
    finally:
        release.set()
        engine.close()

def test_stream_close_cancels_inflight_worker(monkeypatch):
    import io
    import threading
    import time
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    started = threading.Event()
    killed = threading.Event()
    errors = []
    class HungOutput:
        def readline(self, *args):
            started.set()
            killed.wait(3.0)
            return b""
        def close(self):
            killed.set()
    proc = SimpleNamespace(stdin=io.BytesIO(), stdout=HungOutput(),
                           poll=lambda: 0 if killed.is_set() else None,
                           kill=killed.set, wait=lambda timeout: 0)
    engine = kernel._BloodWasmLiveStreamEngine()
    engine._proc = proc
    monkeypatch.setattr(engine, "_should_use_wasm", lambda _: True)
    monkeypatch.setenv("YT_BLOOD_KERNEL_BACKEND", "auto")
    monkeypatch.setenv("YT_BLOOD_WASM_LIVE", "1")
    def invoke():
        try:
            engine.call_op({"op": "pcm16_scan"}, backend="wasm")
        except Exception as exc:
            errors.append(exc)
    caller = threading.Thread(target=invoke, daemon=True)
    caller.start()
    assert started.wait(1)
    begin = time.monotonic()
    try:
        engine.close()
        caller.join(0.5)
        assert time.monotonic() - begin < 1.0
        assert not caller.is_alive() and killed.is_set()
        assert len(errors) == 1 and "cancel" in str(errors[0]).lower()
        assert engine.snapshot()["wasm_calls"] == 0
        assert not engine.snapshot()["stream_worker_alive"]
    finally:
        killed.set()
        caller.join(1)


@pytest.mark.parametrize("response,op,valid", [
    (b'{"ok":true,"results":[[0,0]]}', "pcm16_scan", True),
    (b'{"ok":true,"results":[null]}', "slot_solver", True),
    (b'{"ok":true,"results":[[]]}', "pcm16_scan", False),
    (b'{"ok":true,"results":[]}', "pcm16_scan", False),
    (b'{"ok":true,"results":[[0,0],[0,0]]}', "pcm16_scan", False),
    (b'{"ok":true}', "pcm16_scan", False),
])
def test_batch_result_count_and_shape_fail_closed(monkeypatch, response, op, valid):
    import json
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    monkeypatch.setattr(kernel, "verify_blood_wasm_artifact",
                        lambda _: {"wasm_path": "synthetic", "sha256": "synthetic", "wasm_bytes": 42})
    monkeypatch.setattr(shutil, "which", lambda _: "synthetic-node")
    response = json.dumps({**json.loads(response), "sha256": "synthetic", "wasm_bytes": 42}).encode()
    monkeypatch.setattr(kernel.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=response))
    if valid:
        assert len(kernel.run_blood_wasm_batch([{"op": op}])) == 1
    else:
        with pytest.raises(RuntimeError):
            kernel.run_blood_wasm_batch([{"op": op}])

@pytest.mark.parametrize("result", [[4, 481], [0, 2**32], [2**32, 0]])
def test_pcm_counts_are_bounded_by_payload_in_stream_and_batch(monkeypatch, result):
    import io
    import json
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    engine = kernel._BloodWasmLiveStreamEngine()
    pcm = bytes(960)
    item = {"op": "pcm16_scan", "pcm_b64": base64.b64encode(pcm).decode(), "hop_samples": 160}
    proc = SimpleNamespace(stdin=io.BytesIO(), stdout=io.BytesIO(json.dumps({"ok": True, "result": result}).encode() + b"\n"),
                           poll=lambda: 0, kill=lambda: None, wait=lambda timeout: 0)
    engine._proc = proc
    monkeypatch.setattr(engine, "_should_use_wasm", lambda _: True)
    monkeypatch.setattr(engine, "_ensure_worker_locked", lambda: proc)
    with pytest.raises(RuntimeError):
        engine.call_op(item, backend="wasm")
    assert engine.snapshot()["wasm_calls"] == 0
    monkeypatch.setattr(kernel, "verify_blood_wasm_artifact",
                        lambda _: {"wasm_path": "synthetic", "sha256": "synthetic", "wasm_bytes": 42})
    monkeypatch.setattr(shutil, "which", lambda _: "synthetic-node")
    monkeypatch.setattr(kernel.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=json.dumps({"ok": True, "results": [result], "sha256": "synthetic", "wasm_bytes": 42}).encode()))
    with pytest.raises(RuntimeError):
        kernel.run_blood_wasm_batch([{"op":"pcm16_scan","hop_samples":160}], pcm_payload=pcm)


def test_stream_readiness_requires_exact_artifact_identity(monkeypatch):
    import io
    import json
    import threading
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    engine = kernel._BloodWasmLiveStreamEngine()
    killed = threading.Event()
    response = {"ok": True, "event": "ready", "sha256": "other", "wasm_bytes": 1}
    output = io.BytesIO(json.dumps(response).encode() + b"\n" + b'{"ok":true,"result":[0,0]}\n')
    proc = SimpleNamespace(stdin=io.BytesIO(), stdout=output, poll=lambda: 0 if killed.is_set() else None,
                           kill=killed.set, wait=lambda timeout: 0)
    monkeypatch.setattr(shutil, "which", lambda _: "synthetic-node")
    monkeypatch.setattr(kernel, "verify_blood_wasm_artifact",
                        lambda: {"wasm_path":"synthetic", "sha256":"expected", "wasm_bytes":42})
    monkeypatch.setattr(kernel.subprocess, "Popen", lambda *a, **kw: proc)
    with pytest.raises(RuntimeError):
        engine.call_op({"op":"pcm16_scan"}, backend="wasm")
    assert killed.is_set()
    assert engine.snapshot()["wasm_calls"] == 0


def test_forced_stream_cancel_does_not_reclassify_after_live_flag_change(monkeypatch):
    import io
    import threading
    from types import SimpleNamespace
    from modules.communication.headless_video_orchestrator.src import blood_wasm_kernel as kernel

    engine = kernel._BloodWasmLiveStreamEngine()
    started = threading.Event()
    killed = threading.Event()
    errors, results = [], []
    class HungOutput:
        def readline(self, *args):
            started.set()
            killed.wait(3)
            return b""
        def close(self):
            killed.set()
    proc = SimpleNamespace(stdin=io.BytesIO(), stdout=HungOutput(),
                           poll=lambda: 0 if killed.is_set() else None,
                           kill=killed.set, wait=lambda timeout: 0)
    engine._proc = proc
    monkeypatch.setattr(engine, "_ensure_worker_locked", lambda: proc)
    monkeypatch.setenv("YT_BLOOD_KERNEL_BACKEND", "auto")
    monkeypatch.setenv("YT_BLOOD_WASM_LIVE", "1")
    def invoke():
        try:
            results.append(engine.call_op({"op":"pcm16_scan"}, backend="wasm"))
        except Exception as exc:
            errors.append(exc)
    caller = threading.Thread(target=invoke, daemon=True)
    caller.start()
    assert started.wait(1)
    try:
        monkeypatch.setenv("YT_BLOOD_WASM_LIVE", "0")
        engine.close()
        caller.join(1)
        assert not caller.is_alive()
        assert len(errors) == 1 and not results
        assert engine.snapshot()["python_fallback_calls"] == 0
    finally:
        killed.set()
        caller.join(1)


@pytest.mark.parametrize("op,good,bad", [
    ("view_cohort", [[None, None], [1, None], [2, 3]],
     [None, [None, 1], [True, 1], [3, 2], [2, None], [1, 0xFFFFFFFF]]),
    ("rsi_lift_window", [[0, 0], [3, 0], [5, 2], [7, 1]],
     [None, [1], [True, 0], [2, 0], [1, 1], [5, 0], [7, -1], [7, 1 << 32]]),
    ("o12_cooldown", [[0, 0, 0], [2, 3, 60], [5, 0, 10800], [6, 0, 18000], [7, 0, 64800]],
     [None, [0, 0], [True, 0, 0], [8, 0, 100], [3, 251, 900], [3, 1, -1]]),
])
def test_pilot5_result_contract(op, good, bad):
    from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
        _validated_kernel_result,
    )

    for value in good:
        assert _validated_kernel_result({"op": op}, value) == value
    for value in bad:
        with pytest.raises(RuntimeError, match=op):
            _validated_kernel_result({"op": op}, value)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for live WASM execution")
def test_pilot6_012_cooldown_and_u32_max_rsi_wasm_differential_parity():
    from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
        evaluate_012_cooldown_live,
        evaluate_rsi_lift_window_live,
        py_evaluate_012_cooldown,
        py_evaluate_rsi_lift_window,
    )

    # Full u32::MAX (0xFFFF_FFFF) parity for Pilot #5 RSI lift window
    assert evaluate_rsi_lift_window_live(
        elapsed_seconds=90_000,
        baseline_views=0,
        current_views=0xFFFF_FFFF,
        backend="wasm",
    ) == py_evaluate_rsi_lift_window(
        elapsed_seconds=90_000,
        baseline_views=0,
        current_views=0xFFFF_FFFF,
    ) == (5, 0xFFFF_FFFF)

    rng = random.Random(20261231)
    batch_items = []
    expected = []
    for _ in range(80):
        flags = (
            (1 if rng.choice([True, True, False]) else 0)
            | (2 if rng.choice([False, False, False, True]) else 0)
            | (4 if rng.choice([False, True, True]) else 0)
            | (8 if rng.choice([False, False, True]) else 0)
            | (16 if rng.choice([False, True]) else 0)
        )
        now_sec = rng.randint(100_000, 9_000_000)
        brk_sec = rng.choice([0, 0, now_sec + rng.randint(1, 7_200)])
        streak = rng.randint(0, 9)
        units = rng.randint(0, 8)
        jst_hr = rng.randint(0, 23)
        trig_bp = rng.randint(0, 9999)
        tier_bp = rng.randint(0, 9999)
        dur_bp = rng.randint(0, 10000)
        batch_items.append({
            "op": "o12_cooldown",
            "flags": flags,
            "now_sec": now_sec,
            "break_until_sec": brk_sec,
            "sessions_since_long_break": streak,
            "units_in_session": units,
            "tokyo_hour": jst_hr,
            "trigger_roll_bp": trig_bp,
            "tier_roll_bp": tier_bp,
            "dur_roll_bp": dur_bp,
        })
        expected.append(list(py_evaluate_012_cooldown(
            flags=flags,
            now_sec=now_sec,
            break_until_sec=brk_sec,
            sessions_since_long_break=streak,
            units_in_session=units,
            tokyo_hour=jst_hr,
            trigger_roll_bp=trig_bp,
            tier_roll_bp=tier_bp,
            dur_roll_bp=dur_bp,
        )))

    assert run_blood_wasm_batch(batch_items) == expected
    live_sample = evaluate_012_cooldown_live(
        flags=1 | 4,
        now_sec=500_000,
        break_until_sec=0,
        sessions_since_long_break=6,
        units_in_session=2,
        tokyo_hour=3,
        trigger_roll_bp=9000,
        tier_roll_bp=8000,
        dur_roll_bp=5000,
        backend="wasm",
    )
    assert live_sample == (6, 0, 18000)

    # Boundary parity: negative flags clamp to 0 and wait_sec saturates to u48::MAX (0xFFFF_FFFF_FFFF)
    from modules.infrastructure.shared_utilities.delay_utils import _py_fallback_012_cooldown

    for neg_flags, now_s, brk_s in [(-3, 100, 0), (1, 0, (1 << 49) + 77)]:
        kw = dict(
            flags=neg_flags,
            now_sec=now_s,
            break_until_sec=brk_s,
            sessions_since_long_break=2,
            units_in_session=1,
            tokyo_hour=12,
            trigger_roll_bp=100,
            tier_roll_bp=100,
            dur_roll_bp=5000,
        )
        w_live = evaluate_012_cooldown_live(**kw, backend="wasm")
        w_batch = tuple(run_blood_wasm_batch([{"op": "o12_cooldown", **kw}])[0])
        py_ref = py_evaluate_012_cooldown(**kw)
        py_fb = _py_fallback_012_cooldown(**kw)
        assert w_live == w_batch == py_ref == py_fb
