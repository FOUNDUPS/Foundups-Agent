"""Data-only offline request-profile qualification. No inference/transport API.

An offline match is never live runtime admission, provider compatibility,
billing evidence or new spending authority. Every observed token is synthetic.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import math
from pathlib import Path

from . import experiment as lab

VERSION="layer-command-offline-request-profile-1"
FIXTURE_VERSION="layer-command-hermes-offline-fixture-1"
STRUCTURED_VERSION="layer-command-offline-request-profile-2"
STRUCTURED_FIXTURE_VERSION="layer-command-hermes-offline-fixture-2"
ROOT=Path(__file__).resolve().parents[4]
ROUTES={"qwen/qwen3-coder":("Venice",.35,1.5),"anthropic/claude-sonnet-4.6":("Anthropic",3.,15.)}


def default_profile(model,content_variant="plain_text"):
    if type(model) is not str or model not in ROUTES:
        raise ValueError("unsupported offline model profile")
    if type(content_variant) is not str or content_variant not in {"plain_text","structured_text"}:
        raise ValueError("unsupported content variant")
    provider,prompt,completion=ROUTES[model]
    result=dict(version=VERSION,model=model,base_url="https://openrouter.ai/api/v1",
        provider=dict(only=[provider],order=[provider],allow_fallbacks=False,require_parameters=True,
                      data_collection="deny",max_price=dict(prompt=prompt,completion=completion)),
        context_length=65536,max_tokens=1800,stream=False,tools=[],response_format={"type":"json_object"},
        max_requests=3,input_token_bound=16384,wire_byte_bound=15360,sdk_max_retries=0,
        api_max_retries=1,auto_recovery_cycles=0,max_iterations=1,
        reasoning_policy="disabled_or_absent" if model.startswith("anthropic/") else "absent")
    if content_variant=="structured_text":
        result.update(version=STRUCTURED_VERSION,content_variant="structured_text")
    return result


def validate_profile(profile):
    if type(profile) is not dict or type(profile.get("model")) is not str:
        raise ValueError("strict offline profile required")
    expected=default_profile(profile["model"],profile.get("content_variant","plain_text"))
    if set(profile)!=set(expected):
        raise ValueError("unknown/missing offline profile fields")
    if type(profile["context_length"]) is not int or not 64000<=profile["context_length"]<=1000000:
        raise ValueError("offline context must be at least 64000")
    expected["context_length"]=profile["context_length"]
    profile=copy.deepcopy(profile)
    try:
        for key in ("prompt","completion"):
            value=profile["provider"]["max_price"][key]
            if type(value) not in (int,float) or not math.isfinite(value):
                raise ValueError("invalid per-million price cap")
            profile["provider"]["max_price"][key]=float(value)
    except (KeyError,TypeError) as exc:
        raise ValueError("invalid provider profile") from exc
    if json.dumps(profile,sort_keys=True,allow_nan=False)!=json.dumps(expected,sort_keys=True,allow_nan=False):
        raise ValueError("offline request profile differs from exact route/cap policy")
    return copy.deepcopy(profile)


def native_pins():
    """Read declarative pins from the frozen owner without importing its runtime."""
    path=Path(__file__).with_name("native_runtime.py")
    values={}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in {"IMAGE","HERMES_COMMIT","SOURCE_HASHES"}:
                    values[target.id]=ast.literal_eval(node.value)
    return dict(image=values["IMAGE"],hermes_commit=values["HERMES_COMMIT"],hermes_version="0.22.5",
                source_hashes=values["SOURCE_HASHES"],owner_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def _check(condition,reason):
    if not condition:
        raise ValueError(reason)


def valid_text_content(content,variant):
    """Strict data-only text blocks; cache metadata grants no tools or trust."""
    if variant=="plain_text":
        return type(content) is str
    if variant!="structured_text":
        return False
    def text(value):
        try:
            return type(value) is str and bool(value.strip()) and len(value.encode("utf-8"))<=12000
        except UnicodeError:
            return False
    if type(content) is str:
        return text(content)
    if type(content) is not list or not 1<=len(content)<=8:
        return False
    for block in content:
        if (type(block) is not dict or set(block) not in ({"type","text"},{"type","text","cache_control"})
                or block.get("type")!="text" or not text(block.get("text"))):
            return False
        if "cache_control" in block and (type(block["cache_control"]) is not dict
                or set(block["cache_control"])!={"type"} or block["cache_control"]["type"]!="ephemeral"):
            return False
    return True


def validate_fixture(profile,fixture):
    profile=validate_profile(profile)
    observed_usage=dict(prompt_tokens=0,completion_tokens=0,total_tokens=0)
    result=dict(qualified=False,status="NOT_QUALIFIED",reason=None,observed_requests=0,
                observed_usage=observed_usage,native_counters=None)
    try:
        _check(type(fixture) is dict,"fixture_object_required")
        _check(len(json.dumps(fixture,allow_nan=False).encode())<=262144,"fixture_size_bound")
        keys={"version","network_mode","transport","credential_mode","hermes_commit","hermes_version","image",
              "source_hashes","configuration","requests","native_counters","profile_id","model","provider",
              "synthetic","cost_kind","reasoning_evidence"}
        variant=profile.get("content_variant","plain_text")
        if variant=="structured_text":
            keys.add("content_variant")
        _check(set(fixture)==keys,"fixture_fields")
        expected_version=STRUCTURED_FIXTURE_VERSION if variant=="structured_text" else FIXTURE_VERSION
        _check(fixture["version"]==expected_version and fixture.get("content_variant","plain_text")==variant
               and fixture["network_mode"]=="none"
               and fixture["transport"]=="httpx.MockTransport" and fixture["credential_mode"]=="placeholder","offline_isolation_required")
        _check(type(fixture["profile_id"]) is str and 1<=len(fixture["profile_id"])<=48
               and fixture["model"]==profile["model"] and fixture["provider"]==profile["provider"]["only"][0]
               and fixture["synthetic"] is True and fixture["cost_kind"]=="MOCK_NOT_PROVIDER_BILLED","synthetic_provenance_required")
        pins=native_pins()
        _check(all(fixture[k]==pins[k] for k in ("image","hermes_commit","hermes_version","source_hashes")),"native_source_pins")
        expected={k:profile[k] for k in ("context_length","sdk_max_retries","api_max_retries","auto_recovery_cycles","max_iterations")}
        _check(json.dumps(fixture["configuration"],sort_keys=True)==json.dumps(expected,sort_keys=True),"retry_or_context_configuration")
        requests=fixture["requests"]
        _check(type(requests) is list and 1<=len(requests)<=profile["max_requests"],"request_count_bound")
        result["observed_requests"]=len(requests)
        allowed={"model","messages","max_tokens","stream","provider","response_format","session_id","temperature","tools","tool_choice","reasoning"}
        for ordinal,request in enumerate(requests,1):
            _check(type(request) is dict and set(request)=={"method","url","body","wire_body_utf8","status_code","response_model","usage","ordinal"}
                   and type(request["ordinal"]) is int and request["ordinal"]==ordinal,"request_evidence_fields")
            _check(request["method"]=="POST" and request["url"]==profile["base_url"]+"/chat/completions","request_route")
            body=request["body"]
            _check(type(body) is dict and not set(body)-allowed,"unsupported_request_fields")
            raw=request["wire_body_utf8"]
            _check(type(raw) is str and len(raw.encode("utf-8"))<=profile["wire_byte_bound"],"actual_wire_byte_bound")
            decoded=json.loads(raw,object_pairs_hook=lab._unique_object,parse_constant=lab._reject_constant)
            _check(json.dumps(decoded,sort_keys=True,allow_nan=False)==json.dumps(body,sort_keys=True,allow_nan=False),"actual_wire_body_mismatch")
            _check(body.get("model")==profile["model"] and type(body.get("max_tokens")) is int and body["max_tokens"]==1800
                   and body.get("stream") is False and body.get("provider")==profile["provider"]
                   and body.get("response_format")=={"type":"json_object"},"request_contract")
            _check(body["provider"]["allow_fallbacks"] is False and body["provider"]["require_parameters"] is True,"provider_boolean_types")
            _check(body.get("tools",[])==[] and body.get("tool_choice") in (None,"none"),"tools_denied")
            if "reasoning" in body:
                _check(profile["reasoning_policy"]=="disabled_or_absent" and type(body["reasoning"]) is dict
                       and set(body["reasoning"])=={"enabled"} and body["reasoning"]["enabled"] is False,"reasoning_denied")
            if "temperature" in body:
                _check(type(body["temperature"]) in (int,float) and math.isfinite(body["temperature"])
                       and 0<=body["temperature"]<=2,"temperature_bound")
            if "session_id" in body:
                _check(type(body["session_id"]) is str and 1<=len(body["session_id"])<=160,"session_id_bound")
            messages=body.get("messages")
            _check(type(messages) is list and 1<=len(messages)<=256,"messages_required")
            _check(all(type(m) is dict and set(m)=={"role","content"} and m["role"] in {"system","user","assistant"}
                       and valid_text_content(m["content"],variant) for m in messages),"text_messages_only")
            _check(len(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode())<=profile["wire_byte_bound"],"request_byte_bound")
            _check(type(request["status_code"]) is int and request["status_code"]==200
                   and request["response_model"]==profile["model"],"synthetic_response_contract")
            usage=request["usage"]
            _check(type(usage) is dict and set(usage)==set(observed_usage),"synthetic_usage_fields")
            _check(all(type(v) is int and v>=0 for v in usage.values())
                   and usage["prompt_tokens"]<=profile["input_token_bound"] and usage["completion_tokens"]<=1800
                   and usage["total_tokens"]==usage["prompt_tokens"]+usage["completion_tokens"],"synthetic_usage_bound")
            for key in observed_usage: observed_usage[key]+=usage[key]
        result["body_shape_pass"]=True
        counters=fixture["native_counters"]
        _check(type(counters) is dict and set(counters)=={"api_calls",*observed_usage},"native_counter_fields")
        result["native_counters"]=copy.deepcopy(counters)
        _check(all(value is not None for value in counters.values()),"NATIVE_COUNTERS_INCOMPLETE")
        _check(all(type(v) is int and v>=0 for v in counters.values()) and counters["api_calls"]<=len(requests)
               and counters["total_tokens"]==counters["prompt_tokens"]+counters["completion_tokens"]
               and all(counters[k]<=observed_usage[k] for k in observed_usage),"native_counter_bound")
        result["native_counters"]=copy.deepcopy(counters)
        result["body_shape_pass"]=True
        reasoning=fixture["reasoning_evidence"]
        _check(type(reasoning) is dict and set(reasoning)=={"classification","supports_reasoning","mandatory",
            "wire_reasoning_present","wire_verbosity_present","nonreasoning_qualified","status"},"reasoning_evidence_fields")
        _check(reasoning["classification"]=="OFFLINE_FIXTURE_NATIVE_CLASSIFICATION"
               and reasoning["wire_reasoning_present"] is any("reasoning" in r["body"] for r in requests)
               and reasoning["wire_verbosity_present"] is any("verbosity" in r["body"] for r in requests),"reasoning_wire_evidence")
        nonreasoning=reasoning["supports_reasoning"] is False and reasoning["mandatory"] is False
        _check(not nonreasoning if profile["model"].startswith("anthropic/") else nonreasoning,"native_classification_mismatch")
        _check(reasoning["nonreasoning_qualified"] is nonreasoning,"reasoning_classification_claim")
        result["reasoning_evidence"]=copy.deepcopy(reasoning)
        if not nonreasoning:
            result.update(status="NOT_QUALIFIED_NONREASONING",reason="REQUIRES_REASONING_ACCOUNTING")
        else:
            result.update(qualified=True,status="OFFLINE_FIXTURE_PASS",reason="offline_request_profile_matched")
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError) as exc:
        result["reason"]=str(exc) if type(exc) is ValueError else "malformed_offline_evidence"
    return result


def qualify(output,profile,fixture):
    """Persist offline evidence only. This API never constructs a transport."""
    profile=validate_profile(profile)
    output=Path(output).resolve()
    if output==ROOT or ROOT in output.parents:
        raise ValueError("offline qualification output must be outside the repository")
    if output.exists():
        raise FileExistsError("offline qualification output must be new")
    result=validate_fixture(profile,fixture)
    paths=(Path(__file__),Path(lab.__file__),Path(__file__).with_name("native_runtime.py"))
    if profile.get("content_variant")=="structured_text":
        paths=(*paths,Path(__file__).with_name("offline_hermes_fixture.py"))
    sources={p.name:p.read_bytes() for p in paths}
    receipt=dict(version=profile["version"],mode="OFFLINE_FIXTURE",model=profile["model"],result=result,
                 profile_digest=lab.digest(profile),fixture_digest=lab.digest(fixture),native_pins=native_pins(),
                 source_hashes={k:hashlib.sha256(v).hexdigest() for k,v in sources.items()},
                 live_admission="NOT_ADMITTED",provider_calls=0,native_invocations=0,actual_spend_usd="0",
                 usage_kind="SYNTHETIC_OFFLINE_FIXTURE",production_promotion=False,qualification_scope="OFFLINE_REQUEST_SHAPE_ONLY")
    _check(all(p.read_bytes()==sources[p.name] for p in paths),"qualifier_source_drift")
    output.mkdir(parents=True,exist_ok=False)
    snapshot=output/"source-snapshot";snapshot.mkdir()
    for name,raw in sources.items(): (snapshot/name).write_bytes(raw)
    def write(name,value):
        (output/name).write_bytes(json.dumps(value,sort_keys=True,allow_nan=False).encode("utf-8"))
    write("profile.json",profile)
    receipt["wre_observation"]=lab._record_wre(output,dict(kind="offline_request_profile_fixture",model=profile["model"],
        status=result["status"],live_admission="NOT_ADMITTED",provider_calls=0,native_invocations=0,
        actual_spend_usd="0",production_promotion=False))
    write("receipt.json",receipt)
    return receipt
