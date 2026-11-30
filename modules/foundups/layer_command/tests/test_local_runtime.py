"""Local adapter fixtures never contact a provider or load a model."""
import json
import re

import pytest

from modules.foundups.layer_command.src import local_runtime as local
from modules.foundups.layer_command.src import recursive_microcycle as micro
from modules.foundups.layer_command.src import commander_session as session
from modules.foundups.layer_command.tests.test_feedback_plan import inputs, read


class Backend:
    def __init__(self,**kwargs):
        assert kwargs["base_url"]=="http://localhost:1234" and kwargs["max_retries"]==0
    def initialize(self): return True
    def create_native_chat(self,**kwargs):
        text=kwargs["input_text"]
        if "ROLE: strategy." in text:
            action=json.loads(re.search(r"ALLOWED scout_action VALUES: (\[[^]]+\])",text)[1])[0]
            value=dict(scout_action=action,hypothesis="Measure one local behavior.")
        else:
            policy=json.loads(text.split("\nPRIOR POLICY: ",1)[1].splitlines()[0])
            policy["scout_action"]=text.split("\nREQUIRED SCOUT ACTION: ",1)[1].splitlines()[0]
            value=dict(policy=policy,reflection="Only the chosen field changes; measure it locally.")
        return dict(model_instance_id="qwen3.5-4b",output=[dict(type="message",content=json.dumps(value))],
            stats=dict(input_tokens=120,total_output_tokens=40,reasoning_output_tokens=0))
    def create_chat_completion(self,**kwargs):
        value=self.create_native_chat(input_text=kwargs["messages"][-1]["content"])
        return dict(model_instance_id="qwen3.5-4b",choices=[dict(message=dict(content=value["output"][0]["content"]))],
            usage=dict(prompt_tokens=120,completion_tokens=40,total_tokens=160),finish_reason="stop")


def test_local_quote_ask_and_zero_cloud_accounting(tmp_path,monkeypatch):
    monkeypatch.setattr(local,"LMStudioBackend",Backend)
    runtime=local.LocalRuntime(campaign_root=tmp_path/"local")
    prompt='ROLE: strategy. ALLOWED scout_action VALUES: ["baseline"]'
    quote=runtime.quote(prompt,"reviewer");result=runtime.ask(prompt,"reviewer")
    assert result["evidence"]["cloud_calls"]==0 and result["evidence"]["usage"]["total_tokens"]==160
    assert result["evidence"]["generation_ids"]==[]
    assert session._account(result["evidence"],quote,"LOCAL_NATIVE",runtime)==(0,160)
    assert not (runtime.campaign_root/"pending.json").exists()


def test_missing_local_counters_preserves_unknown_and_refuses_retry(tmp_path,monkeypatch):
    monkeypatch.setattr(local,"LMStudioBackend",Backend)
    monkeypatch.setattr(Backend,"create_chat_completion",lambda *a,**k:{"choices":[{"message":{"content":""}}]})
    runtime=local.LocalRuntime(campaign_root=tmp_path/"local")
    with pytest.raises(ValueError):runtime.ask('ROLE: strategy. ALLOWED scout_action VALUES: ["baseline"]',"reviewer")
    assert (runtime.campaign_root/"pending.json").exists()
    assert runtime.quote("x","reviewer")["ok"] is False


def test_two_local_role_cycles_use_same_game_and_wre_owners(tmp_path,monkeypatch):
    parent,prior,_=inputs(tmp_path)
    monkeypatch.setattr(local,"LMStudioBackend",Backend)
    runtime=local.LocalRuntime(campaign_root=tmp_path/"local")
    output=tmp_path/"loop"
    result=micro.run(output,runtime,parent,prior,[[98101],[98102]],mode="LOCAL_NATIVE",cycles=2)
    assert result["status"]=="complete",result
    assert len(result["results"])==2 and runtime._count()==4
    assert len(read(output/"cycle-002/strategy-context.json")["memory_event_ids"])==1
    inner=read(output/"cycle-002/session/report.json")
    assert inner["model_calls"]==1 and inner["provider_generations_observed"]==0
    assert inner["proposals"][0]["origin"]=="LOCAL_MODEL_RESPONSE"
    assert micro.run(output,runtime,parent,prior,[[98101],[98102]],mode="LOCAL_NATIVE",cycles=2,resume=True)==result
    assert runtime._count()==4


def test_cli_refuses_paid_budget_in_local_only_mode(monkeypatch,tmp_path):
    import sys
    monkeypatch.setattr(sys,"argv",["loop","--output",str(tmp_path/"out"),"--budget-root","old-budget"])
    monkeypatch.setattr(micro,"NativeRuntime",lambda **k:pytest.fail("cloud owner cannot be constructed"))
    with pytest.raises(SystemExit) as exc:micro.main()
    assert exc.value.code==2
