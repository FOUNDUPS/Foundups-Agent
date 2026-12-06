"""Offline guard and durable budget tests; no provider or native model calls."""

from decimal import Decimal
import json
from pathlib import Path
import time
from types import SimpleNamespace

import pytest

from modules.foundups.layer_command.src import native_runtime as native


def complete_packet():
    return {
        "ok": True, "content": '{"choice":"wait"}', "model": native.MODEL,
        "configuration_verified": True,
        "native_session_usage": {"prompt_tokens": 80, "completion_tokens": 10, "total_tokens": 90},
        "requests": [{"status": "complete", "provider": "Venice",
            "requested_model": native.MODEL, "served_model": native.MODEL,
            "generation_id": "gen-fixture-1", "usage": {
                "prompt_tokens": 80, "completion_tokens": 10, "total_tokens": 90},
            "cost_usd": "0.000043"}],
    }


def request(body=None):
    value = {"model": native.MODEL, "messages": [{"role": "user", "content": "test"}],
             "stream": False, "max_tokens": 1800, "provider": native.PROVIDER}
    value.update(body or {})
    return SimpleNamespace(method="POST", url=native.BASE_URL + "/chat/completions",
                           content=json.dumps(value).encode(), extensions={})


def test_quote_is_complete_three_request_envelope_and_no_debit(tmp_path):
    runtime = native.NativeRuntime(campaign_root=tmp_path)
    quote = runtime.quote("test", "proposer")
    assert quote["reservation_usd"] == "0.02530320"
    assert quote["max_input_tokens"] == 49152
    assert quote["max_output_tokens"] == 5400
    assert quote["remaining_calls"] == 24
    assert quote["remaining_usd"] == "1.00"
    assert json.loads(runtime.ledger_path.read_text())["calls_used"] == 0


def test_before_launch_durable_full_debit_and_never_refunded(tmp_path, monkeypatch):
    runtime = native.NativeRuntime(campaign_root=tmp_path)
    def launch(job, request_id):
        ledger = json.loads(runtime.ledger_path.read_text())
        assert ledger["pending"]["request_id"] == request_id
        assert ledger["calls_used"] == 1
        assert Decimal(ledger["cumulative_usd"]) == native.RESERVATION
        return complete_packet()
    monkeypatch.setattr(runtime, "_launch", launch)
    result = runtime.ask("test", "proposer")
    assert result["ok"]
    assert result["evidence"]["accounting_kind"] == "conservative_upper_bound_debit"
    assert result["evidence"]["cost_usd"] == str(native.RESERVATION)
    assert result["evidence"]["usage"]["total_tokens"] == 90
    assert result["evidence"]["measured_provider_cost_usd"] == "0.000043"
    reopened = native.NativeRuntime(campaign_root=tmp_path)
    assert reopened.quote("test", "reviewer")["remaining_calls"] == 23
    assert reopened.quote("test", "reviewer")["remaining_usd"] == "0.97469680"


def test_unknown_effects_stop_and_keep_full_debit(tmp_path, monkeypatch):
    runtime = native.NativeRuntime(campaign_root=tmp_path)
    monkeypatch.setattr(runtime, "_launch", lambda *a: (_ for _ in ()).throw(OSError()))
    result = runtime.ask("test", "proposer")
    assert not result["ok"] and result["evidence"]["halted"]
    assert result["evidence"]["made_network_call"] is None
    assert Decimal(result["evidence"]["cumulative_usd"]) == native.RESERVATION
    assert not native.NativeRuntime(campaign_root=tmp_path).quote("test", "reviewer")["ok"]


def test_reopen_cannot_reset_contract_or_limits(tmp_path):
    runtime = native.NativeRuntime(campaign_root=tmp_path)
    for name, value in [("max_usd", Decimal("100")), ("max_calls", 100),
                        ("model", "other/model"), ("timeout_seconds", 900)]:
        with pytest.raises(AttributeError):
            setattr(runtime, name, value)
    with pytest.raises(ValueError, match="contract_mismatch"):
        native.NativeRuntime(campaign_root=tmp_path, max_calls=23)


def test_request_guard_rejects_fourth_before_egress():
    observer = native.NativeRequestObserver()
    for _ in range(3):
        observer.before(request())
    with pytest.raises(ValueError, match="count_rejected"):
        observer.before(request())
    assert len(observer.rows) == 3


@pytest.mark.parametrize("change", [
    {"tools": [{"type": "function"}]}, {"stream": True}, {"max_tokens": 3600},
    {"provider": {"only": ["Other"]}}, {"model": "other/model"},
    {"reasoning": {"enabled": False}}, {"reasoning_effort": "none"},
    {"messages": [{"role": "user", "content": "x" * 17000}]},
])
def test_request_contract_fails_before_egress(change):
    observer = native.NativeRequestObserver()
    with pytest.raises(ValueError):
        observer.before(request(change))
    assert not observer.rows


def test_observer_captures_all_three_responses_and_rejects_wrong_model():
    observer = native.NativeRequestObserver()
    for index in range(3):
        req = request()
        observer.before(req)
        response = SimpleNamespace(request=req, status_code=200, read=lambda: None,
            json=lambda: {"id": "gen-" + str(index), "provider": "Venice", "model": native.MODEL,
                          "usage": {"prompt_tokens": 3, "completion_tokens": 2,
                                    "total_tokens": 5, "cost": "0.00000405"}})
        observer.after(response)
    assert len(observer.rows) == 3 and all(r["status"] == "complete" for r in observer.rows)
    other = native.NativeRequestObserver()
    req = request()
    other.before(req)
    response.request = req
    response.json = lambda: {"id": "gen-other", "provider": "Venice", "model": "other/model",
                            "usage": {"prompt_tokens": 3, "completion_tokens": 2,
                                      "total_tokens": 5, "cost": "0.00000405"}}
    other.after(response)
    assert other.rows[0]["status"] != "complete"


def test_launcher_is_shell_free_provider_key_name_only():
    assert "'--env','OPENROUTER_API_KEY'" in native._WSL_LAUNCHER
    assert "docker.sock,target=" not in native._WSL_LAUNCHER
    assert "target=/candidate,readonly" in native._WSL_LAUNCHER
    assert "'--read-only'" in native._WSL_LAUNCHER


def test_provider_error_classification_does_not_copy_raw_message():
    observer = native.NativeRequestObserver()
    req = request()
    observer.before(req)
    response = SimpleNamespace(request=req, status_code=404, read=lambda: None,
        json=lambda: {"error": {"message": "No endpoints found that support parameters. private diagnostic"}})
    observer.after(response)
    assert observer.rows[0]["safe_error_category"] == "no_endpoint_supports_parameters"
    assert "private diagnostic" not in json.dumps(observer.rows)


def test_real_native_result_contract_is_accepted_by_campaign(tmp_path, monkeypatch):
    from modules.foundups.layer_command.src import campaign
    runtime = native.NativeRuntime(campaign_root=tmp_path / "native")
    monkeypatch.setattr(runtime, "_launch", lambda *args: complete_packet())
    path = tmp_path / "campaign"
    state = campaign.create_campaign(path, config={"horizon": 1})
    content = campaign._ask(path, state, runtime, "test", "proposer", time.monotonic())
    assert content == '{"choice":"wait"}'
    assert state["pending_call"] is None
    assert state["tokens_used"] == 90
    assert Decimal(state["usd_used"]) == native.RESERVATION
    evidence = state["provider_evidence"][0]
    assert all(evidence[key] is True for key in (
        "accounting_complete", "cost_accounting_complete", "provider_accounting_complete"))
    assert evidence["accounting_kind"] == "conservative_upper_bound_debit"
    assert evidence["measured_provider_cost_usd"] == "0.000043"
