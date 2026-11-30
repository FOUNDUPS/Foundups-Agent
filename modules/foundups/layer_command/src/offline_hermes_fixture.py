"""Container-only PUBLIC Hermes conversation with canned SDK responses.

Run a fresh Docker --network none process per profile. No credential is read,
no ledger is opened and no existing runtime guard is changed. This is transport
wiring evidence, never native inference, provider accounting or live admission.
"""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import time

VERSION = "layer-command-hermes-offline-fixture-1"
STRUCTURED_VERSION = "layer-command-hermes-offline-fixture-2"
BASE = "https://openrouter.ai/api/v1"
IMAGE = "sha256:c42aca9d0efd20283ccd61e798d6ec557acf1c0238e017c5b39184a030d891c2"
COMMIT = "bf0203a794a07aac3ff764972ab9087baa4e4f4e"
SOURCE_HASHES = {
    "run_agent.py":"33c7195fc6efa9122f1a6700d416fd283f9634712189af3fd72feb01bcea054f",
    "agent/agent_init.py":"1e29225039534583ef0f3e7ae0d7a02b091e03792f8170c880ba83fff9c977cd",
    "agent/conversation_loop.py":"36dd6f02b169a544a95598dee74cb775914420dc700cc88cc946effd103b72bc",
    "agent/turn_finalizer.py":"4c1e83c6a23bcb7fc10f942306459b54b130975fdce3d76d8fd7f2432698632e",
    "agent/chat_completion_helpers.py":"d5ac7612af5819891293c4ec182f71a1a9e59f6aa32e98f15266a85fca64e4a8",
    "agent/agent_runtime_helpers.py":"7725dfa3b5c12e2ec289e86a2f83eb99dc75052687aa9cb4d2e71bc3f770b5d4",
    "agent/turn_recovery.py":"7e0210cbf902b53081f849e1c33ac7e5882c15a46f10d0ada65ab7d1db92d85f",
    "agent/turn_api_request.py":"fae43abf285e6f2b82d1820b7bd62ee10214676a48d6af552b8d62530e59dd15",
    "agent/transports/chat_completions.py":"6793be69882fad0eae48f02b2fcc959c0e9718af625202b1095565a2ba1c74de",
    "agent/agent_init_fallback.py":"1cd07326d7c899ae62fe1d1c09f5b71a565a3051974a2ba96feaa54bdff31e5c",
    "agent/turn_recovery_autorecover.py":"5b1c1e0a2e46bf7200db4ddb07bf2d3e9c85fc1aef2403dcb99c799ca465cfbb",
    "agent/turn_response_intake.py":"e0cf381f7c9fc9a5bad5e6c955643a86c575707194924f1d680e16170c1e821f",
    "agent/client_lifecycle.py":"4e8a80556184c415256934c50e6191b840910867fe68d36efc263440ea7b7dd2",
    "agent/route_binding.py":"1aa4c7db89f55496d202fc498b51a00830351b649f5a5fa008f3b71e0dda4442",
    "agent/primary_runtime_snapshot.py":"617b0048a6e8e1724911df69f963ab6a1abb4f75f7229f9086eeeec03dce21cc",
    "agent/model_metadata.py":"497f2342915b0c7f23e56c2ec7e191a122d6255a6d12e660e570a4013895ab3d",
    "hermes_cli/models_reasoning_caps.py":"61ec96e3b7269494de5088b1babe3a831d26c27edf7253122c76b0c423d23834",
    "agent/reasoning_params.py":"35a7a3b422600e0fca9169eaf50e27e7171ccddf516ff3c4133b165e14dec4dd",
    "plugins/model-providers/openrouter/__init__.py":"cd2ab32a31659782bee9064eace125f7521215045713e375c1305215adab17dc",
    "pyproject.toml":"68325d6717bd4ebc3a7b015c5150bea4d5600c612259b9b7393e964caa828761",
}
PROFILES = {
    "qwen-control":("qwen/qwen3-coder","Venice",False,0.35,1.5),
    "sonnet-candidate":("anthropic/claude-sonnet-4.6","Anthropic",True,3,15),
}


def valid_text_content(content,variant):
    """Match only plain text or the explicit bounded native text-block format."""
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


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",choices=PROFILES,required=True)
    parser.add_argument("--content-variant",choices=("plain_text","structured_text"),default="plain_text")
    args=parser.parse_args(argv)
    model,provider,reasoning,prompt_price,completion_price=PROFILES[args.profile]
    rows=[]
    packet=dict(version=VERSION,profile_id=args.profile,model=model,provider=provider,
        network_mode="none",transport="httpx.MockTransport",credential_mode="placeholder",
        hermes_commit=COMMIT,hermes_version="0.22.5",image=IMAGE,source_hashes=SOURCE_HASHES,
        configuration=dict(context_length=65536,sdk_max_retries=0,api_max_retries=1,
            auto_recovery_cycles=0,max_iterations=1),requests=rows,native_counters={},
        synthetic=True,cost_kind="MOCK_NOT_PROVIDER_BILLED",
        reasoning_evidence=dict(classification="OFFLINE_FIXTURE_NATIVE_CLASSIFICATION",
            supports_reasoning=reasoning,mandatory=reasoning,wire_reasoning_present=False,
            wire_verbosity_present=False,nonreasoning_qualified=not reasoning,
            status="REQUIRES_REASONING_ACCOUNTING" if reasoning else "NONREASONING_WIRE_FIXTURE_ONLY"))
    if args.content_variant=="structured_text":
        packet.update(version=STRUCTURED_VERSION,content_variant="structured_text")
    result_code=2
    try:
        for name,expected in SOURCE_HASHES.items():
            if hashlib.sha256((Path("/candidate")/name).read_bytes()).hexdigest()!=expected:
                raise ValueError("native source pin mismatch")
        response=Path("/input/response.json").read_text(encoding="utf-8")
        if len(response.encode("utf-8"))>12000 or set(json.loads(response))!={"policy","reflection"}:
            raise ValueError("bounded canned commander response required")
        prompt=Path("/input/prompt.txt").read_text(encoding="utf-8")
        if not prompt.strip() or not prompt.isascii() or len(prompt.encode("ascii"))>12000:
            raise ValueError("bounded staged ASCII prompt required")
        home=Path("/tmp/home");home.mkdir(parents=True,exist_ok=True)
        config=dict(model=dict(default=model,provider="openrouter",context_length=65536,streaming=False),
            agent=dict(api_max_retries=1,auto_recovery_cycles=0,environment_probe=False,
                task_completion_guidance=False,parallel_tool_call_guidance=False,
                bot_mode_protocol=False,intent_ack_continuation=False,tool_use_enforcement=False,execution_guidance=False),
            compression=dict(enabled=False,micro_compact=False),display=dict(streaming=False),
            fallback_providers=[],custom_providers=[],mcp_servers={},plugins=dict(enabled=[]),
            skills=dict(enabled=False),auxiliary={},platform_toolsets=dict(cli=[]))
        (home/"config.yaml").write_text(json.dumps(config),encoding="utf-8")
        cache=home/"cache";cache.mkdir()
        (cache/"reasoning_caps.json").write_text(json.dumps({BASE+"/models":{
            "ts":time.time(),"caps":{model:{"supports_reasoning":reasoning,
            "mandatory":reasoning,"supported_efforts":["low","medium","high"] if reasoning else None}}}}),encoding="utf-8")
        prefs=dict(only=[provider],order=[provider],allow_fallbacks=False,require_parameters=True,
            data_collection="deny",max_price=dict(prompt=prompt_price,completion=completion_price))
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            import httpx
            from run_agent import AIAgent
            agent=AIAgent(base_url=BASE,api_key="offline-qualification-placeholder",provider="openrouter",
                api_mode="chat_completions",model=model,max_iterations=1,enabled_toolsets=[],disabled_toolsets=[],
                save_trajectories=False,verbose_logging=False,quiet_mode=True,max_tokens=1800,
                skip_context_files=True,load_soul_identity=False,skip_memory=True,skip_background_review=True,
                fallback_model=None,run_budget_seconds=30,checkpoints_enabled=False,cwd="/tmp",
                providers_allowed=[provider],providers_order=[provider],provider_require_parameters=True,
                provider_data_collection="deny",reasoning_config=None,
                request_overrides=dict(max_tokens=1800,stream=False,tool_choice="none",
                    response_format=dict(type="json_object"),temperature=.2,extra_body=dict(provider=prefs)))
            if (agent.tools or agent.max_iterations!=1 or agent.client.max_retries!=0
                or agent.compression_enabled or agent._api_max_retries!=1
                or agent._auto_recovery_cycles!=0 or agent._fallback_chain or not agent._disable_streaming):
                raise ValueError("native fixture confinement failed")
            def mock(wire):
                body=json.loads(wire.content)
                row=dict(ordinal=len(rows)+1,method=wire.method,url=str(wire.url),body=body,
                    wire_body_utf8=wire.content.decode("utf-8"),
                    status_code=200,response_model=model,
                    usage=dict(prompt_tokens=100,completion_tokens=10,total_tokens=110))
                rows.append(row)
                evidence=packet["reasoning_evidence"]
                evidence["wire_reasoning_present"]=any(k in body for k in ("reasoning","reasoning_effort","thinking"))
                evidence["wire_verbosity_present"]="verbosity" in body
                messages=body.get("messages")
                if (len(rows)>3 or wire.method!="POST" or str(wire.url)!=BASE+"/chat/completions"
                    or body.get("model")!=model or body.get("provider")!=prefs
                    or body.get("max_tokens")!=1800 or body.get("stream") is not False
                    or body.get("tools") or body.get("tool_choice")!="none"
                    or body.get("response_format")!={"type":"json_object"}
                    or evidence["wire_reasoning_present"] or evidence["wire_verbosity_present"]
                    or not isinstance(messages,list) or not messages
                    or len(wire.content)>15360
                    or len(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode())>15360
                    or any(type(m) is not dict or set(m)!={"role","content"}
                        or m.get("role") not in {"system","user","assistant"}
                        or not valid_text_content(m.get("content"),args.content_variant) for m in messages)):
                    row["status_code"]=0
                    raise ValueError("unsupported native fixture request")
                return httpx.Response(200,json=dict(id="mock-"+args.profile+"-"+str(len(rows)),
                    object="chat.completion",created=0,model=model,provider=provider,
                    choices=[dict(index=0,finish_reason="stop",message=dict(role="assistant",content=response))],
                    usage=row["usage"]),request=wire)
            http=httpx.Client(transport=httpx.MockTransport(mock),timeout=10,follow_redirects=False,trust_env=False)
            agent._client_kwargs["http_client"]=http
            agent._primary_runtime["client_kwargs"]["http_client"]=http
            result=agent.run_conversation(prompt,
                conversation_history=[],system_message="Data-only offline transport fixture. Return JSON; no tools or commands.")
            packet["native_counters"]={key:result.get(key) for key in ("api_calls","prompt_tokens","completion_tokens","total_tokens")}
            if result.get("failed") or result.get("interrupted") or result.get("final_response")!=response or not rows:
                raise ValueError("public native conversation did not complete fixture")
            http.close()
            result_code=0
    except Exception:
        # Failed bodies/counters remain evidence; no raw diagnostics or headers.
        pass
    Path("/out").mkdir(exist_ok=True)
    (Path("/out")/(args.profile+".json")).write_text(json.dumps(packet,sort_keys=True,ensure_ascii=True,allow_nan=False),encoding="utf-8")
    return result_code


if __name__=="__main__":
    raise SystemExit(main())
