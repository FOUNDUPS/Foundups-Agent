"""Existing campaign plus managed local model lifecycle; tests never infer."""
import json
from types import SimpleNamespace

import pytest

from modules.foundups.layer_command.src import campaign, local_runtime as local, experiment
from modules.foundups.layer_command.src import run_local_campaign as cli


class Backend:
    def __init__(self, **kwargs):
        assert kwargs["expected_instance_id"] == "leased-instance"
    def initialize(self): return True
    def create_chat_completion(self, **kwargs):
        schema=kwargs["response_format"]["json_schema"]["schema"]
        value=(dict(policy=experiment.INITIAL,reflection="Probe a measured policy.") if "policy" in schema["properties"]
               else dict(accept=False,reason="No measured improvement."))
        return dict(model_instance_id="leased-instance",finish_reason="stop",choices=[dict(message=dict(content=json.dumps(value)))],
                    usage=dict(prompt_tokens=100,completion_tokens=30,total_tokens=130))


def managed(**kwargs):
    assert kwargs["model_key"]=="qwen3.5-4b" and kwargs["load_config"]=={"context_length":16384}
    value=kwargs["operation"](SimpleNamespace(instance_id="leased-instance"))
    return SimpleNamespace(value=value,lifecycle_receipt=SimpleNamespace(to_dict=lambda:dict(instance_id="leased-instance",residency_origin="explicit_load")))


def test_local_campaign_runs_multiple_feedback_batches_and_resumes_without_inference(tmp_path,monkeypatch):
    monkeypatch.setattr(local,"LMStudioBackend",Backend)
    monkeypatch.setattr(local,"execute_lm_studio_model_transaction",managed)
    output=tmp_path/"campaign"
    campaign.create_campaign(output,caps=dict(max_batches=2,max_calls=4,train_seeds=1,validation_seeds=1,test_seeds=1),
                             local_only=True,additional_retired=[12345])
    runtime=local.LocalRuntime(campaign_root=tmp_path/"runtime",profile="policy_campaign",managed_load=True,max_calls=4)
    result=campaign.run_campaign(output,runtime)
    assert result["status"]=="complete",result
    assert result["calls_used"]==4 and result["usd_used"]=="0" and result["batches_completed"]==2
    state=campaign.load_campaign(output)
    assert 12345 in state["used_seeds"] and state["contract"]["local_only"] is True
    assert not any(row["accepted"] for row in state["batches"])
    assert runtime._count()==4
    history=campaign.export_history(output)
    successor=tmp_path/"successor"
    child=campaign.create_campaign(successor,history=history,runtime_root=runtime.campaign_root,local_only=True,
        caps=dict(max_batches=1,max_calls=2,train_seeds=1,validation_seeds=1,test_seeds=1))
    assert child["incumbent"]==state["incumbent"] and set(state["used_seeds"])<=set(child["used_seeds"])
    assert child["calls_used"]==0 and child["runtime_contract_digest"] is None
    assert child["contract"]["parent_history"]["scope"]=="LOCAL_ZERO_PROVIDER_COST"
    with pytest.raises(ValueError):
        campaign.create_campaign(tmp_path/"invalid-native",history=history,runtime_root=runtime.campaign_root)
    saved=runtime.campaign_root/"call-001/result.json"
    value=json.loads(saved.read_text());value["evidence"]["cost_usd"]="1"
    saved.write_text(json.dumps(value),encoding="utf-8")
    with pytest.raises(ValueError):
        campaign.create_campaign(tmp_path/"tampered-child",history=history,runtime_root=runtime.campaign_root,local_only=True)
    monkeypatch.setattr(local,"execute_lm_studio_model_transaction",lambda **k:pytest.fail("completed resume cannot acquire model"))
    assert cli.main(["--output",str(output),"--resume"])==0
    assert runtime._count()==4


def test_local_scope_refuses_other_runtime_before_entry(tmp_path):
    output=tmp_path/"campaign"
    campaign.create_campaign(output,local_only=True,caps=dict(max_batches=1,max_calls=1,train_seeds=1))
    runtime=SimpleNamespace(quote=lambda *a:pytest.fail("unqualified runtime must not quote"),
                            ask=lambda *a:pytest.fail("unqualified runtime must not infer"))
    result=campaign.run_campaign(output,runtime)
    assert result["status"]=="halted" and result["stop_reason"]=="local_policy_runtime_required"


def test_managed_capacity_failure_preserves_unknown_slot_without_retry(tmp_path,monkeypatch):
    def busy(**kwargs): raise RuntimeError("lm_studio_managed_capacity_occupied")
    monkeypatch.setattr(local,"execute_lm_studio_model_transaction",busy)
    runtime=local.LocalRuntime(campaign_root=tmp_path/"runtime",profile="policy_campaign",managed_load=True)
    with pytest.raises(RuntimeError):runtime.ask("valid public policy task","proposer")
    assert (runtime.campaign_root/"pending.json").exists()
    assert runtime.quote("next task","proposer")["ok"] is False


def test_shared_node_wait_does_not_create_campaign_or_enter_model(tmp_path,monkeypatch):
    monkeypatch.setattr(cli,"model_ready",lambda:False)
    monkeypatch.setattr(cli.campaign,"create_campaign",lambda *a,**k:pytest.fail("wait cannot allocate campaign"))
    monkeypatch.setattr(cli,"LocalRuntime",lambda **k:pytest.fail("wait cannot enter model"))
    output=tmp_path/"waiting"
    assert cli.main(["--output",str(output)])==0 and not output.exists()
