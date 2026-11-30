"""Offline checks of bounded consumption; no provider or native runtime calls."""

from __future__ import annotations

import json
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from modules.communication.moltbot_bridge.src.reddog_fusion_progress_receipt import (
    FusionProgressRecorder,
)
from modules.foundups.layer_command.src import runtime_adapter as adapter

MODEL = "qwen/qwen3-coder"


def packet(*, accounted=True, model=MODEL, ok=True, retry_count=0):
    recorder = FusionProgressRecorder("run-layer-command-test")
    if ok:
        recorder.emit("single_start", role="single", model=model)
        call = recorder.begin_call(role="single", model=model, requested_max_tokens=1024)
        recorder.finish_call(
            call, status="COMPLETED", generation_id="gen-layer-command-test",
            retry_count=retry_count,
            usage={"prompt_tokens": 10, "completion_tokens": 2,
                   "total_tokens": 12, "cost": 0.00001} if accounted else None,
            router_metadata={"attempt": 1, "response_model": model},
        )
        recorder.emit("single_done", role="single", model=model)
    return {
        "ok": ok, "model": model,
        "reason": "ok" if ok else "model_runtime_topology_not_ready",
        "content": '{"policy":"hold"}',
        "fusion_progress_receipt": recorder.receipt(),
    }


def completed(value):
    return SimpleNamespace(returncode=0, stdout=json.dumps(value), stderr="withheld diagnostic")


def test_three_calls_are_a_hard_session_limit_and_only_owner_is_invoked():
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", return_value=completed(packet())) as run:
        for role in ("proposer", "proposer", "reviewer"):
            result = runtime.ask("Return a fictional game policy.", role)
            assert result["ok"] is True
            assert result["evidence"]["native_runtime_executed"] is False
            assert result["evidence"]["cost_accounting_complete"] is True
        assert runtime.ask("One more.", "proposer")["reason"] == "runtime_closed"
        assert run.call_count == 3
        args, options = run.call_args
        assert args[0] == [adapter.sys.executable, "-B", str(adapter.ADVISORY_OWNER)]
        assert options["shell"] is False
        assert options["timeout"] == 60
        assert "env" not in options  # inherited; no credential read/copy by this adapter
        request = json.loads(options["input"])
        assert request["mode"] == "openrouter_single"
        assert request["max_tokens"] == 1024
        assert request["timeout"] == 60
        assert request["history"] == []
        assert "system" in request and "system_prompt" not in request
        assert "data-only reviewer" in request["system"]
        assert "panel_models" not in request


@pytest.mark.parametrize("accounted,retries", [(False, 0), (True, 1)])
def test_missing_usage_or_retry_accounting_closes_before_another_call(accounted, retries):
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", return_value=completed(packet(accounted=accounted, retry_count=retries))) as run:
        result = runtime.ask("Return JSON.", "proposer")
        assert result["reason"] == "ok_accounting_incomplete_stop"
        assert result["evidence"]["halted"] is True
        assert runtime.ask("Review.", "reviewer")["ok"] is False
        assert run.call_count == 1


def test_unconfigured_owner_is_preserved_as_no_network_refusal():
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", return_value=completed(packet(ok=False))) as run:
        result = runtime.ask("Return JSON.", "proposer")
        assert result["reason"] == "model_runtime_topology_not_ready"
        assert result["evidence"]["made_network_call"] is False
        assert result["content"] == ""
        runtime.ask("Retry should not run.", "reviewer")
        assert run.call_count == 1


def test_empty_accounting_does_not_make_an_unclassified_failure_zero_network():
    value = packet(ok=False)
    value["reason"] = "unclassified_failure"
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", return_value=completed(value)):
        result = runtime.ask("Return JSON.", "proposer")
    assert result["evidence"]["made_network_call"] is None
    assert result["evidence"]["halted"] is True


@pytest.mark.parametrize("raw", ["not JSON", '{"ok":true,"ok":false}', '{"ok":NaN}'])
def test_malformed_output_halts_without_fallback(raw):
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=raw)) as run:
        result = runtime.ask("Return JSON.", "proposer")
        assert result["ok"] is False
        assert result["evidence"]["made_network_call"] is None
        runtime.ask("No fallback.", "reviewer")
        assert run.call_count == 1


def test_tampered_receipt_rejected_and_transport_effects_left_unknown():
    value = packet()
    value["fusion_progress_receipt"]["openrouter_calls"][0]["usage"]["cost_microcredits"] += 1
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", return_value=completed(value)):
        result = runtime.ask("Return JSON.", "proposer")
    assert result["reason"] == "bridge_receipt_invalid"
    assert result["evidence"]["made_network_call"] is None


def test_timeout_is_not_reported_as_zero_spend_or_retried():
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", side_effect=subprocess.TimeoutExpired("owner", 60)) as run:
        result = runtime.ask("Return JSON.", "proposer")
        assert result["reason"] == "bridge_timeout_effects_unknown"
        assert result["evidence"]["made_network_call"] is None
        assert result["evidence"]["cost_accounting_complete"] is False
        runtime.ask("Retry should not run.", "reviewer")
        assert run.call_count == 1


def test_response_model_substitution_is_rejected():
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run", return_value=completed(packet(model="other/model"))):
        result = runtime.ask("Return JSON.", "proposer")
    assert result["ok"] is False
    assert result["content"] == ""


@pytest.mark.parametrize("limit", [0, 4, True, 1.5])
def test_invalid_call_budget_rejected(limit):
    with pytest.raises(ValueError, match="invalid_call_limit"):
        adapter.AdvisoryRuntime(MODEL, max_calls=limit)


def test_known_model_floor_cannot_exceed_output_budget():
    with pytest.raises(ValueError, match="model_output_floor"):
        adapter.AdvisoryRuntime("moonshotai/kimi-k3")


def test_invalid_prompt_and_role_cannot_consume_calls():
    runtime = adapter.AdvisoryRuntime(MODEL)
    with patch.object(adapter.subprocess, "run") as run:
        with pytest.raises(ValueError):
            runtime.ask("x" * (adapter.MAX_PROMPT_CHARS + 1), "proposer")
        with pytest.raises(ValueError):
            runtime.ask("Return JSON.", "executor")
        assert runtime.calls_used == 0
        run.assert_not_called()


def test_public_budget_and_model_properties_cannot_be_reassigned():
    runtime = adapter.AdvisoryRuntime(MODEL)
    for name, value in (("model", "moonshotai/kimi-k3"), ("max_calls", 100), ("calls_used", 0)):
        with pytest.raises(AttributeError):
            setattr(runtime, name, value)
