"""Confined OFFLINE public-CLI fixture, adapted from the existing retry probe.

Run centrally in the pinned Docker image with --network none, read-only runtime
and /input, empty temporary home, and /out as the only writable host mount.
This is a generic loopback provider, NOT OpenRouter transport qualification.
"""
from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import subprocess
import threading
import time

VERSION="layer-command-openclaw-offline-fixture-2"
IMAGE="sha256:c42aca9d0efd20283ccd61e798d6ec557acf1c0238e017c5b39184a030d891c2"
NODE_SHA256="904a6d3484241d466989f9df9ba3aab822b1496191bdb28230eb491a55c32a52"
PINS={
 "package.json":"0027ed3db83ae083c60cff564e63a0e6a867327485a6d257129b75882e10b7fd",
 "openclaw.mjs":"98caf565334400768d4a8ee54f7f9302c4b2c79881552c79785ed7d66da6a996",
 "dist/agent-exec-CLY3mc7y.mjs":"264fb4085d23d7a0af16af1ce46c51b16c1a1eba8a81ba20dd03e805c64815f6",
 "dist/agent-exec-input-2n9NpXkx.mjs":"e96fecec2dd4450608ed5b5a2e791e66bd0ecad9896c357dc7653bb89269e38a",
 "dist/provider-transport-fetch-D21BLkwV.mjs":"da76af666d9b47b9e57c01c2ad5f6b153f4e7f43b306b93a5116701cfe56e6f3",
 "dist/provider-request-config-zrhxha-3.mjs":"31836a4c7c839c3b5518f8f54be501e9fba03382552625de20a76d80111b8026",
 "dist/stream-Lc5Q9_pR.mjs":"ba4b017ff435b31fb73d0910811eac6e802c9f0014ca87950449c0abab89c84e",
 "docs/cli/agent.md":"50bb3adc2aefb990d9923730fc94c26927b744f5e4c424db9655d12e482b37b9",
 "docs/concepts/retry.md":"9fff3c7e9b6d6768b51dc12b46d1602f2dae93b08307b901e56e38b2c3ca106e"}
MODEL="qwen/qwen3-coder"
PROVIDER="offlinegame"
MAX_REQUESTS=3
CONTEXT_TOKENS=32768
MAX_WIRE_BYTES=30720
MAX_DIAGNOSTIC_BYTES=65536
MAX_RESPONSE_BYTES=1800
MAX_PROCESS_OUTPUT=262144


def _pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError("duplicate_json_key")
        result[key]=value
    return result


def _json(raw):
    def reject(_): raise ValueError("nonfinite_json")
    try:
        value=json.loads(raw,object_pairs_hook=_pairs,parse_constant=reject)
        stack=[(value,0)]
        while stack:
            current,depth=stack.pop()
            if depth>64: raise ValueError("json_nesting_bound")
            if type(current)is dict: stack.extend((item,depth+1) for item in current.values())
            elif type(current)is list: stack.extend((item,depth+1) for item in current)
        json.dumps(value,allow_nan=False)
    except RecursionError as exc:
        raise ValueError("json_nesting_bound") from exc
    return value


def config(port):
    if type(port) is not int or not 1<=port<=65535: raise ValueError("invalid_mock_port")
    return dict(models=dict(mode="replace",providers={PROVIDER:dict(baseUrl=f"http://127.0.0.1:{port}/v1",
        api="openai-completions",apiKey="offline-fixture-placeholder",models=[dict(id=MODEL,name="OFFLINE synthetic game-policy fixture",
        reasoning=False,input=["text"],cost=dict(input=0,output=0,cacheRead=0,cacheWrite=0),contextWindow=CONTEXT_TOKENS,maxTokens=1800)])}),
        agents=dict(defaults=dict(model=dict(primary=PROVIDER+"/"+MODEL,fallbacks=[]),skipBootstrap=True,timeoutSeconds=40,maxConcurrent=1)),
        tools=dict(deny=["*"],elevated=dict(enabled=False),toolSearch=False,codeMode=dict(enabled=False)),
        plugins=dict(enabled=False),browser=dict(enabled=False),skills=dict(allowBundled=[]),gateway=dict(mode="local"),
        logging=dict(level="error",file="/tmp/offline-openclaw.log"))


class Admission:
    """Every HTTP attempt consumes a slot, even malformed/retry/continuation calls."""
    def __init__(self,response):
        if type(response) is not str or len(response.encode("utf-8"))>MAX_RESPONSE_BYTES:
            raise ValueError("synthetic_response_bound")
        expected=_json(response)
        if type(expected) is not dict or set(expected)!={"policy","reflection"}:
            raise ValueError("host_must_supply_game_proposal_fixture")
        self.response=response
        self.seen=0;self.admitted=0;self.rejections=[];self.rows=[]
        self.lock=threading.Lock()

    def reserve(self):
        with self.lock:
            self.seen+=1
            ordinal=self.seen
            if ordinal>MAX_REQUESTS:
                self.rejections.append(dict(ordinal=ordinal,reason="hard_request_cap"))
                raise ValueError("hard_request_cap")
            return ordinal

    def reject(self,ordinal,reason,raw=b"",declared_bytes=None):
        details=dict(ordinal=ordinal,reason=reason,declared_wire_bytes=declared_bytes,read_wire_bytes=len(raw))
        if raw and len(raw)<=MAX_DIAGNOSTIC_BYTES:
            try:
                body=_json(raw.decode("utf-8"))
                messages=body.get("messages",[]) if type(body)is dict else []
                details["message_lengths"]=[dict(role=m.get("role"),content_bytes=len(json.dumps(m.get("content"),ensure_ascii=False).encode()))
                    for m in messages[:256] if type(m)is dict] if type(messages)is list else []
            except (ValueError,TypeError,UnicodeError): pass
        with self.lock: self.rejections.append(details)

    def accept(self,method,path,raw):
        return self.accept_reserved(self.reserve(),method,path,raw,len(raw) if type(raw)is bytes else None)

    def accept_reserved(self,ordinal,method,path,raw,declared_bytes):
        with self.lock:
            try:
                if method!="POST" or path!="/v1/chat/completions": raise ValueError("unexpected_mock_route")
                if (type(raw) is not bytes or type(declared_bytes)is not int or not 1<=declared_bytes<=MAX_WIRE_BYTES
                        or len(raw)!=declared_bytes): raise ValueError("wire_body_bound")
                body=_json(raw.decode("utf-8"))
                if type(body) is not dict or body.get("model")!=MODEL: raise ValueError("unexpected_mock_model")
                tokens=body.get("max_tokens",body.get("max_completion_tokens"))
                if type(tokens) is not int or not 1<=tokens<=1800: raise ValueError("output_token_cap")
                if body.get("tools") or body.get("functions") or body.get("tool_choice") not in (None,"none"):
                    raise ValueError("tools_denied")
                if type(body.get("stream")) is not bool: raise ValueError("explicit_stream_mode_required")
                messages=body.get("messages")
                if type(messages) is not list or not messages: raise ValueError("text_messages_required")
                for message in messages:
                    if (type(message) is not dict or message.get("role") not in {"system","user","assistant"}
                            or message.get("tool_calls") or message.get("function_call")):
                        raise ValueError("tool_messages_denied")
                    content=message.get("content")
                    if type(content) is list:
                        if not all(type(p) is dict and set(p)=={"type","text"} and p["type"]=="text" and type(p["text"]) is str for p in content):
                            raise ValueError("nontext_content_denied")
                    elif type(content) is not str: raise ValueError("nontext_content_denied")
                self.admitted+=1
                self.rows.append(dict(ordinal=ordinal,model=MODEL,wire_bytes=len(raw),max_output_tokens=tokens,
                    stream=body["stream"],message_count=len(messages),body_sha256=hashlib.sha256(raw).hexdigest()))
                return body
            except (ValueError,TypeError,KeyError,UnicodeError) as exc:
                reason=str(exc) if type(exc)is ValueError else "invalid_mock_request"
        # Record bounded diagnostics outside the admission lock (reject takes it).
        self.reject(ordinal,reason,raw if type(raw)is bytes else b"",declared_bytes)
        raise ValueError(reason)


def _handler(admission):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            try: admission.accept("GET",self.path,b"")
            except ValueError: pass
            self.send_error(403)
        def do_POST(self):
            self.connection.settimeout(3)
            ordinal=None
            try:
                ordinal=admission.reserve()  # Count before parsing even malformed headers.
                try:
                    length=int(self.headers.get("Content-Length","0"))
                except ValueError:
                    admission.reject(ordinal,"invalid_content_length")
                    raise ValueError("invalid_content_length") from None
                raw=self.rfile.read(min(length,MAX_DIAGNOSTIC_BYTES)) if length>0 else b""
                body=admission.accept_reserved(ordinal,"POST",self.path,raw,length)
            except (ValueError,TimeoutError):
                self.close_connection=True
                self.send_response(429);self.send_header("Content-Type","application/json")
                self.send_header("x-should-retry","false");self.end_headers()
                self.wfile.write(b'{"error":{"message":"offline hard admission refusal","type":"invalid_request_error"}}')
                return
            usage=dict(prompt_tokens=len(raw),completion_tokens=len(admission.response.encode("utf-8")),
                       total_tokens=len(raw)+len(admission.response.encode("utf-8")))
            common=dict(id="offline-openclaw-fixture",created=1,model=MODEL)
            if body["stream"]:
                self.send_response(200);self.send_header("Content-Type","text/event-stream");self.end_headers()
                for delta,finish in ((dict(role="assistant",content=admission.response),None),({},"stop")):
                    chunk=dict(common,object="chat.completion.chunk",choices=[dict(index=0,delta=delta,finish_reason=finish)])
                    self.wfile.write(("data: "+json.dumps(chunk)+"\n\n").encode())
                self.wfile.write(("data: "+json.dumps(dict(common,object="chat.completion.chunk",choices=[],usage=usage))+"\n\ndata: [DONE]\n\n").encode())
            else:
                self.send_response(200);self.send_header("Content-Type","application/json");self.end_headers()
                self.wfile.write(json.dumps(dict(common,object="chat.completion",choices=[dict(index=0,message=dict(role="assistant",content=admission.response),finish_reason="stop")],usage=usage)).encode())
    return Handler


def _run_cli(command,environment):
    process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=environment,start_new_session=True)
    overflow=threading.Event();output=[bytearray(),bytearray()]
    def collect(stream,target):
        while not overflow.is_set():
            chunk=stream.read(min(65536,MAX_PROCESS_OUTPUT+1-len(target)))
            if not chunk: break
            target.extend(chunk)
            if len(target)>MAX_PROCESS_OUTPUT: overflow.set()
        stream.close()
    threads=[threading.Thread(target=collect,args=(stream,target),daemon=True) for stream,target in zip((process.stdout,process.stderr),output)]
    for thread in threads: thread.start()
    deadline=time.monotonic()+45
    while process.poll() is None and time.monotonic()<deadline and not overflow.is_set(): time.sleep(.02)
    timed_out=process.poll() is None
    if timed_out:
        os.killpg(process.pid,signal.SIGTERM)
        try: process.wait(timeout=2)
        except subprocess.TimeoutExpired: os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=2)
    for thread in threads: thread.join(timeout=2)
    return process.returncode,bytes(output[0]),bytes(output[1]),timed_out,overflow.is_set()


def main():
    package=Path("/opt/openclaw");node=Path("/opt/node/bin/node")
    if set(os.listdir("/sys/class/net"))!={"lo"}: raise ValueError("docker_network_none_required")
    if hashlib.sha256(node.read_bytes()).hexdigest()!=NODE_SHA256: raise ValueError("node_binary_pin")
    if any(hashlib.sha256((package/name).read_bytes()).hexdigest()!=digest for name,digest in PINS.items()): raise ValueError("openclaw_source_pin")
    if _json((package/"package.json").read_text())["version"]!="2026.10.9": raise ValueError("openclaw_version_pin")
    prompt=Path("/input/prompt.txt").read_bytes()
    if not 1<=len(prompt)<=12000: raise ValueError("public_prompt_bound")
    prompt.decode("utf-8")
    response=Path("/input/response.json").read_text(encoding="utf-8")
    admission=Admission(response)
    server=ThreadingHTTPServer(("127.0.0.1",0),_handler(admission));server.daemon_threads=True
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    for name in ("/tmp/home","/tmp/state","/tmp/work/.openclaw"): Path(name).mkdir(parents=True,exist_ok=True)
    cfg=config(server.server_port)
    Path("/tmp/config.json").write_text(json.dumps(cfg))
    Path("/tmp/work/.openclaw/settings.json").write_text('{"retry":{"provider":{"maxRetries":0}}}')
    environment=dict(PATH="/opt/node/bin:/usr/bin:/bin",HOME="/tmp/home",OPENCLAW_STATE_DIR="/tmp/state",
        OPENCLAW_CONFIG_PATH="/tmp/config.json",NO_COLOR="1")
    command=[str(node),str(package/"openclaw.mjs"),"agent","exec","--config","/tmp/config.json",
        "--message-file","/input/prompt.txt","--cwd","/tmp/work","--model",PROVIDER+"/"+MODEL,
        "--thinking","off","--timeout","40","--json"]
    try:
        code,stdout,stderr,timed_out,overflow=_run_cli(command,environment)
    finally:
        server.shutdown();server.server_close();thread.join(timeout=2)
    result=dict(schema=VERSION,mode="OFFLINE_FIXTURE",runtime="OpenClaw",runtime_version="2026.10.9",node_version="24.22.2",
        image=IMAGE,source_pins=PINS,node_binary_sha256=NODE_SHA256,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        command=command,network_mode="none",provider_route="GENERIC_LOOPBACK_NOT_OPENROUTER_QUALIFIED",
        hard_limits=dict(context_tokens=CONTEXT_TOKENS,mock_requests=MAX_REQUESTS,wire_bytes=MAX_WIRE_BYTES,response_bytes=MAX_RESPONSE_BYTES,child_wall_seconds=45),
        http_attempts=admission.seen,admitted_requests=admission.admitted,request_rows=admission.rows,rejections=admission.rejections,
        process_returncode=code,timed_out=timed_out,output_overflow=overflow,provider_calls=0,model_inference_calls=0,
        paid_native_invocations=0,offline_cli_invocations=1,actual_spend_usd="0",live_admission="NOT_ADMITTED",
        prompt_sha256=hashlib.sha256(prompt).hexdigest(),response_fixture_sha256=hashlib.sha256(response.encode()).hexdigest(),
        response_roundtrip_match=False,production_promotion=False)
    try:
        envelope=_json(stdout.decode("utf-8"))
        final=_json(envelope["final"])
        result["response_roundtrip_match"]=code==0 and envelope.get("ok") is True and envelope.get("status")=="ok" and final==_json(response)
        result["policy_output"]=final if result["response_roundtrip_match"] else None
        result["native_usage"]=envelope.get("usage")
    except (ValueError,KeyError,TypeError,UnicodeError): pass
    out=Path("/out");out.mkdir(parents=True,exist_ok=True)
    (out/"cli.stdout.json").write_bytes(stdout);(out/"cli.stderr.txt").write_bytes(stderr)
    (out/"result.json").write_bytes(json.dumps(result,sort_keys=True,allow_nan=False).encode())
    return 0 if result["response_roundtrip_match"] and not admission.rejections and not timed_out and not overflow else 2


if __name__=="__main__":
    raise SystemExit(main())
