"""Resident-PC quote/ask adapter over the existing LM Studio native owner.

No cloud fallback, model loading, server launch or paid-budget mutation.
Trace IDs identify local calls, never provider billing generations.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
import time

from . import experiment as lab
from . import commander_lab
from .local_policy_schema import policy_schema
from modules.infrastructure.shared_utilities.local_llm_backends import LMStudioBackend
from modules.infrastructure.shared_utilities.lm_studio_native_transport import normalize_lm_studio_base_url
from modules.infrastructure.shared_utilities.lm_studio_model_lifecycle import (
    LMStudioAuthenticationError,
    execute_lm_studio_model_transaction,
    LMStudioLeaseMode,
)

MODEL = "qwen3.5-4b"
BASE_URL = "http://localhost:1234"
_REAL_LM_STUDIO_BACKEND = LMStudioBackend


def _create_chat_completion_with_metadata(
    backend,
    *,
    messages,
    max_tokens: int,
    temperature: float,
    reasoning_effort: str,
    enable_thinking: bool,
    response_format,
):
    """Execute LM Studio chat completion while returning measured local usage metadata."""
    if not isinstance(backend, _REAL_LM_STUDIO_BACKEND):
        return backend.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            include_metadata=True,
            reasoning_effort=reasoning_effort,
            enable_thinking=enable_thinking,
            response_format=response_format,
        )
    if not backend._initialized or backend._client is None:
        return {"choices": [{"message": {"content": ""}}]}
    try:
        backend._require_exact_instance_unchanged()
        controls = {"response_format": response_format} if response_format is not None else {}
        if reasoning_effort != "none":
            raise ValueError("invalid_local_reasoning_effort")
        controls["reasoning_effort"] = "none"
        if type(enable_thinking) is not bool:
            raise ValueError("invalid_enable_thinking")
        controls["extra_body"] = {"chat_template_kwargs": {"enable_thinking": enable_thinking}}
        if backend.pre_dispatch_check is not None:
            backend.pre_dispatch_check()
        response = backend._client.chat.completions.create(
            model=backend.inference_model_id,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            **controls,
        )
        backend._require_exact_instance_unchanged()
        content = response.choices[0].message.content if response.choices else ""
        usage = getattr(response, "usage", None)
        return {
            "choices": [{"message": {"content": content}}],
            "model_instance_id": backend.expected_instance_id,
            "response_id": getattr(response, "id", None),
            "finish_reason": response.choices[0].finish_reason if response.choices else None,
            "usage": {
                key: getattr(usage, key, None)
                for key in ("prompt_tokens", "completion_tokens", "total_tokens")
            },
        }
    except LMStudioAuthenticationError:
        raise
    except Exception:
        return {"choices": [{"message": {"content": ""}}]}


class LocalRuntime:
    def __init__(self, *, campaign_root, model=MODEL, max_calls=8, timeout_seconds=60,
                 profile="scout_microcycle", managed_load=False):
        path = Path(campaign_root).resolve()
        repo = Path(__file__).resolve().parents[4]
        if repo == path or repo in path.parents or type(max_calls) is not int or not 1 <= max_calls <= 16:
            raise ValueError("bounded outside-repository local trace required")
        if model != MODEL or type(timeout_seconds) is not int or not 10 <= timeout_seconds <= 120:
            raise ValueError("unqualified local profile")
        if profile not in {"scout_microcycle", "policy_campaign"} or type(managed_load) is not bool:
            raise ValueError("unqualified local task profile")
        if managed_load and profile != "policy_campaign":
            raise ValueError("managed lifecycle is qualified for policy campaigns")
        if managed_load: timeout_seconds=min(timeout_seconds,30)
        self.profile, self.managed_load = profile, managed_load
        self.model, self.max_calls, self.timeout_seconds = model, max_calls, timeout_seconds
        self.campaign_root = path
        self.contract = dict(version="layer-command-local-runtime-2", model=model,
            profile=profile, managed_load=managed_load,
            base_url=normalize_lm_studio_base_url(BASE_URL), max_calls=max_calls,
            max_prompt_bytes=10000, max_input_tokens=12288, max_output_tokens=1024,
            response_mode="JSON_SCHEMA",
            timeout_seconds=timeout_seconds, cloud_calls=0, paid_spending_authority=False,
            source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            backend_source_sha256=hashlib.sha256((repo/"modules/infrastructure/shared_utilities/local_llm_backends.py").read_bytes()).hexdigest(),
            transport_source_sha256=hashlib.sha256((repo/"modules/infrastructure/shared_utilities/lm_studio_native_transport.py").read_bytes()).hexdigest())
        extra_sources = [Path(__file__).with_name("local_policy_schema.py")]
        if managed_load:
            extra_sources += [repo/"modules/infrastructure/shared_utilities"/name for name in
                              ("lm_studio_model_lifecycle.py", "lm_studio_lifecycle_intent.py")]
        self.contract["extra_source_hashes"] = {str(source.relative_to(repo)):hashlib.sha256(source.read_bytes()).hexdigest()
                                               for source in extra_sources}
        self.budget_contract_digest = "sha256:"+lab.digest(self.contract)  # interface identity, not a paid ledger
        path.mkdir(parents=True, exist_ok=True)
        contract_path = path/"local-contract.json"
        if contract_path.exists() and json.loads(contract_path.read_text()) != self.contract:
            raise ValueError("local execution contract changed")
        if not contract_path.exists(): commander_lab._write(contract_path,self.contract)
        for name, source in (("local_runtime.py",Path(__file__)),
                ("local_llm_backends.py",repo/"modules/infrastructure/shared_utilities/local_llm_backends.py"),
                ("lm_studio_native_transport.py",repo/"modules/infrastructure/shared_utilities/lm_studio_native_transport.py")):
            target=path/"source-snapshot"/name;target.parent.mkdir(exist_ok=True)
            if target.exists() and target.read_bytes()!=source.read_bytes(): raise ValueError("local source snapshot changed")
            if not target.exists():target.write_bytes(source.read_bytes())
        for source in extra_sources:
            target=path/"source-snapshot"/source.name
            if target.exists() and target.read_bytes()!=source.read_bytes(): raise ValueError("local dependency changed")
            if not target.exists():target.write_bytes(source.read_bytes())
        self._backend = None if managed_load else LMStudioBackend(model_id=model, base_url=BASE_URL,
            expected_instance_id=model, request_timeout=timeout_seconds,
            api_token=os.environ.get("LM_API_TOKEN") or None, max_retries=0)
        if self._backend is not None and not self._backend.initialize():
            raise ValueError("exact local model is not resident; no cloud fallback")

    def _generate(self, prompt, schema):
        def invoke(lease=None):
            backend = self._backend
            if backend is None:
                backend = LMStudioBackend(model_id=self.model, base_url=BASE_URL,
                    expected_instance_id=lease.instance_id, request_timeout=self.timeout_seconds,
                    api_token=os.environ.get("LM_API_TOKEN") or None, max_retries=0)
                if not backend.initialize(): raise ValueError("leased local model unavailable")
            return _create_chat_completion_with_metadata(
                backend,
                messages=[dict(role="system",content="Local PC worker for a fictional normalized game. Return only requested JSON. No tools or authority claims."),dict(role="user",content=prompt)],
                max_tokens=1024,temperature=0.2,reasoning_effort="none",enable_thinking=False,
                response_format=dict(type="json_schema",json_schema=dict(name="layer_command",strict=True,schema=schema)))
        if not self.managed_load:
            return invoke(), None
        transaction = execute_lm_studio_model_transaction(model_key=self.model, operation=invoke,
            mode=LMStudioLeaseMode.MANAGED_LOAD, base_url=BASE_URL,
            api_token=os.environ.get("LM_API_TOKEN") or None,
            load_config={"context_length":16384}, timeout=10)
        return transaction.value, transaction.lifecycle_receipt.to_dict()

    def _count(self):
        return len(list(self.campaign_root.glob("call-*/request.json")))

    def quote(self,prompt,role):
        if role not in {"proposer","reviewer"} or type(prompt) is not str or not 1 <= len(prompt.encode()) <= 10000:
            raise ValueError("invalid local task")
        remaining = self.max_calls-self._count()
        source_current=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==self.contract["source_sha256"]
        repo=Path(__file__).resolve().parents[4]
        source_current=source_current and all(hashlib.sha256((repo/name).read_bytes()).hexdigest()==digest
            for name,digest in self.contract["extra_source_hashes"].items())
        return dict(ok=source_current and remaining>0 and not (self.campaign_root/"pending.json").exists(),
            reservation_usd="0", remaining_usd="0", remaining_calls=max(0,remaining),
            max_input_tokens=12288,max_output_tokens=1024,timeout_seconds=180 if self.managed_load else self.timeout_seconds+5,
            budget_contract_digest=self.budget_contract_digest)

    def ask(self,prompt,role):
        if not self.quote(prompt,role)["ok"]: raise ValueError("local execution closed")
        if self.profile == "policy_campaign":
            schema = policy_schema(role)
        elif role == "reviewer":
            match=re.search(r"ALLOWED scout_action VALUES: (\[[^]]+\])",prompt)
            if match is None: raise ValueError("local strategy choices missing")
            schema=dict(type="object",properties=dict(scout_action=dict(type="string",enum=json.loads(match[1])),
                hypothesis=dict(type="string",minLength=1,maxLength=600,pattern="^[ -~]+$")),
                required=["scout_action","hypothesis"],additionalProperties=False)
        else:
            policy=json.loads(prompt.split("\nPRIOR POLICY: ",1)[1].splitlines()[0])
            policy["scout_action"]=prompt.split("\nREQUIRED SCOUT ACTION: ",1)[1].splitlines()[0]
            schema=dict(type="object",properties=dict(policy=dict(const=policy),
                reflection=dict(type="string",minLength=1,maxLength=900,pattern="^[ -~]+$")),
                required=["policy","reflection"],additionalProperties=False)
        lock=self.campaign_root/"call.lock"
        with lock.open("x") as stream:stream.write("local")
        pending=self.campaign_root/"pending.json"
        try:
            if not self.quote(prompt,role)["ok"]: raise ValueError("local execution closed")
            ordinal=self._count()+1; folder=self.campaign_root/f"call-{ordinal:03d}";folder.mkdir()
            request=dict(prompt=prompt,role=role,model=self.model,contract_digest=self.budget_contract_digest,response_schema=schema)
            commander_lab._write(folder/"request.json",request)
            commander_lab._write(pending,dict(ordinal=ordinal,request_sha256=hashlib.sha256((folder/"request.json").read_bytes()).hexdigest()))
            started=time.monotonic()
            raw,lifecycle=self._generate(prompt,schema)
            usage=raw.get("usage",{})
            packet=dict(model_instance_id=raw.get("model_instance_id"),
                output=[dict(type="message",content=raw.get("choices",[{}])[0].get("message",{}).get("content", ""))],
                stats=dict(input_tokens=usage.get("prompt_tokens"),total_output_tokens=usage.get("completion_tokens")),
                structured_response=raw)
            if lifecycle is not None: packet["lifecycle_receipt"] = lifecycle
            commander_lab._write(folder/"response.json",packet)
            text="".join(item.get("content","") for item in packet.get("output",[]) if item.get("type")=="message").strip()
            stats=packet.get("stats",{}); inp=stats.get("input_tokens");out=stats.get("total_output_tokens")
            expected_instance=self.model if lifecycle is None else lifecycle["instance_id"]
            if (packet.get("model_instance_id") != expected_instance or not text or len(text.encode())>12000
                    or type(inp) is not int or not 0<=inp<=12288 or type(out) is not int or not 0<=out<=1024):
                raise ValueError("local response/accounting unverified")
            evidence=dict(provider_runtime="local_lm_studio",model=self.model,provider="LMStudio",
                model_instance_id=packet["model_instance_id"],local_model_executed=True,
                native_runtime_executed=True,made_network_call=True,network_scope="LOOPBACK_ONLY",
                cloud_inference=False,cloud_calls=0,accounting_complete=True,cost_accounting_complete=True,
                provider_accounting_complete=True,usage_verified=True,cost_usd="0",
                cost_kind="LOCAL_NO_PROVIDER_BILL",usage_kind="LOCAL_NATIVE_REPORTED",
                usage=dict(prompt_tokens=inp,completion_tokens=out,total_tokens=inp+out),
                generation_ids=[],local_trace_id=f"local-call-{ordinal:03d}",
                budget_contract_digest=self.budget_contract_digest,trace_root=str(self.campaign_root),
                local_call_ordinal=ordinal,elapsed_seconds=round(time.monotonic()-started,3))
            if lifecycle is not None: evidence["lifecycle_receipt"] = lifecycle
            result=dict(ok=True,reason="local_generation_complete",content=text,evidence=evidence)
            commander_lab._write(folder/"result.json",result)
            pending.unlink()
            return result
        finally:
            lock.unlink(missing_ok=True)
