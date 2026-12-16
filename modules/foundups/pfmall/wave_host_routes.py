"""HTTP/SSE route handlers for the Cloud Run WAVE host adapter."""

from __future__ import annotations

import asyncio
import base64
import json
from typing import Any, Dict, Mapping, Optional, Tuple
from urllib.parse import urlsplit
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.requests import ClientDisconnect


def _unique_json_pairs(pairs: list) -> dict:
    result = {}
    for key, val in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = val
    return result


def _headers(runtime: Any, origin: Optional[str], extra: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    out = dict(runtime.edge_guard.security_headers(origin=origin))
    out["Cache-Control"] = "private, no-store"
    out["Vary"] = "Authorization, Origin"
    if extra:
        out.update(extra)
    return out


def _err(runtime: Any, origin: Optional[str], status: int, detail: str, code: str) -> JSONResponse:
    return JSONResponse({"detail": detail, "code": code}, status_code=status, headers=_headers(runtime, origin))


def _collect_headers(request: Request) -> Dict[str, Any]:
    """Preserve duplicate HTTP header values as lists for fail-closed edge/auth validation."""
    collected: Dict[str, Any] = {}
    for raw_key, raw_val in request.headers.items():
        key = raw_key.strip().lower()
        if key not in collected:
            collected[key] = raw_val
        elif isinstance(collected[key], list):
            collected[key].append(raw_val)
        else:
            collected[key] = [collected[key], raw_val]
    return collected


def _single_header(headers: Mapping[str, Any], name: str, auth_denied_cls: type[Exception]) -> Optional[str]:
    val = headers.get(name.lower())
    if val is None:
        return None
    if isinstance(val, list):
        raise auth_denied_cls(f"Duplicate {name!r} headers are forbidden.")
    return str(val)


def _wavelet_from_mapping(wc: Any, data: Mapping[str, Any]) -> Any:
    uri = data.get("wavelet_uri")
    if isinstance(uri, str) and uri:
        return wc.WaveletName.from_uri(uri)
    return wc.WaveletName(
        tenant_id=data.get("tenant_id"),
        context_resource_id=data.get("context_resource_id"),
        audience_policy=data.get("audience_policy"),
        thread_id=data.get("thread_id") or "main",
    )


def _audit_http(runtime: Any, event_type: str, ctx: Any, wavelet_uri: Optional[str], detail: Mapping[str, Any]) -> None:
    runtime.store.append_audit_log(
        event_type=event_type,
        principal_id=ctx.principal_id,
        tenant_id=ctx.tenant_id,
        wavelet_uri=wavelet_uri,
        policy_revision=runtime.access.policy_revision,
        detail=runtime.edge_guard.redact_audit_event(dict(detail)),
    )


async def _read_json_body(request: Request, runtime: Any, weg: Any, wc: Any) -> Tuple[bytes, Dict[str, Any]]:
    max_bytes = runtime.edge_guard.policy.max_body_bytes
    raw_cl = request.headers.get("content-length")
    if raw_cl is not None:
        if not raw_cl.strip().isdigit():
            raise wc.WaveInvalidOperation("Invalid Content-Length header.")
        if int(raw_cl.strip()) > max_bytes:
            raise weg.WavePayloadTooLargeError("Declared payload exceeds limit.")
    chunks, total = [], 0
    try:
        async for chunk in request.stream():
            total += len(chunk)
            if total > max_bytes:
                raise weg.WavePayloadTooLargeError("Streamed payload exceeds limit.")
            chunks.append(chunk)
    except ClientDisconnect as exc:
        raise wc.WaveInvalidOperation("Client disconnected.") from exc
    raw = b"".join(chunks)
    parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_json_pairs)
    if type(parsed) is not dict:
        raise wc.WaveInvalidOperation("JSON body must be an object.")
    return raw, parsed


def register_wave_routes(app: FastAPI, runtime: Any, *, wave_modules: Mapping[str, Any], clerk_auth_error: type[Exception]) -> None:
    """Register CORS, room, delta, history, draft, attachment, SSE, grant, and Kitchen routes."""
    wc, wah, weg = wave_modules["contracts"], wave_modules["auth_host"], wave_modules["edge_guard"]

    def _safe_origin(request: Request) -> Optional[str]:
        origins = request.headers.getlist("origin")
        if len(origins) != 1:
            return None
        origin = origins[0]
        return origin if origin in runtime.edge_guard._allowed_origins else None

    def _map_exc(request: Request, exc: Exception) -> JSONResponse:
        origin = _safe_origin(request)
        if isinstance(exc, clerk_auth_error):
            return _err(runtime, origin, 401, "not_authorized", "NOT_AUTHORIZED")
        if isinstance(exc, wc.WaveError):
            return _err(runtime, origin, exc.http_status, str(exc), exc.code)
        if isinstance(exc, (ValueError, UnicodeDecodeError, json.JSONDecodeError)):
            return _err(runtime, origin, 400, "invalid_request", "INVALID_REQUEST")
        return _err(runtime, origin, 500, "internal_error", "INTERNAL_ERROR")

    def _guard_auth(
        request: Request, *, raw_body: Optional[bytes] = None, parsed_body: Optional[Mapping[str, Any]] = None,
        wavelet_name: Optional[Any] = None, wave_action: Optional[Any] = None,
        history_limit: Optional[int] = None, ot_catchup: Optional[int] = None, consume_quota: bool = True,
    ) -> Tuple[Any, str, Optional[str]]:
        hdrs, qp = _collect_headers(request), dict(request.query_params)
        wah.reject_forged_identity_inputs(hdrs, query_params=qp, body=raw_body if raw_body is not None else parsed_body)
        edge = runtime.edge_guard.validate_request(
            request.method, scheme=request.url.scheme, headers=hdrs, body_bytes=raw_body,
            json_payload=parsed_body if parsed_body is not None else weg._UNSET, parse_json=False,
            history_limit=history_limit, ot_catchup=ot_catchup,
        )
        principal_id, _role, clerk_sid = runtime.auth_policy.authenticate(hdrs)
        ctx = wah.bind_hosted_identity(
            principal_id, delegated_authority=runtime.delegated_authority,
            agent_token=_single_header(hdrs, "x-wave-agent-token", wc.WaveAuthDenied),
            headers=hdrs, query_params=qp, body=parsed_body, name=wavelet_name,
            action=wave_action, current_policy_revision=runtime.access.policy_revision,
        )
        if consume_quota:
            runtime.edge_guard.check_quota(ctx.principal_id, wavelet_name.tenant_id if wavelet_name else "mall")
        return ctx, clerk_sid, edge["origin"]

    @app.options("/api/wave/{rest:path}")
    def wave_preflight(request: Request, rest: str) -> Response:
        _ = rest
        try:
            edge = runtime.edge_guard.validate_request("OPTIONS", scheme=request.url.scheme, headers=_collect_headers(request))
            extra = {
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "Authorization, Content-Type, X-Wave-Agent-Token, X-CSRF-Token",
            }
            return Response(status_code=204, headers=_headers(runtime, edge["origin"], extra))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.get("/api/wave/rooms")
    def get_wave_rooms(request: Request) -> JSONResponse:
        try:
            qp = dict(request.query_params)
            if qp.get("wavelet_uri") or qp.get("context_resource_id"):
                name = _wavelet_from_mapping(wc, qp)
                ctx, _sid, origin = _guard_auth(request, wavelet_name=name, wave_action=wc.WaveAction.READ_ROOM)
                res = runtime.service.open_room(ctx.principal_id, name, resource_owner_tenant=qp.get("resource_owner_tenant"))
                return JSONResponse({"status": "ready", **res}, headers=_headers(runtime, origin))

            tenant_id = qp.get("tenant_id")
            if not tenant_id:
                raise wc.WaveInvalidOperation("Provide wavelet_uri or tenant_id.")
            ctx, _sid, origin = _guard_auth(request, consume_quota=False)
            runtime.edge_guard.check_quota(ctx.principal_id, tenant_id)
            visible = []
            for row in runtime.store.list_wavelets_for_tenant(tenant_id):
                wname = wc.WaveletName.from_uri(row["wavelet_uri"])
                try:
                    runtime.access.authorize_wave_action(principal_id=ctx.principal_id, name=wname, action=wc.WaveAction.READ_ROOM)
                    if ctx.actor_kind == "agent_0102" and (wname.uri not in ctx.allowed_wavelets or wc.WaveAction.READ_ROOM.value not in ctx.allowed_actions):
                        continue
                    visible.append(row)
                except wc.WaveAuthDenied:
                    continue
            return JSONResponse({"status": "ready", "tenant_id": tenant_id, "rooms": visible}, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.post("/api/wave/deltas")
    async def post_wave_delta(request: Request) -> JSONResponse:
        try:
            raw, body = await _read_json_body(request, runtime, weg, wc)
            name = _wavelet_from_mapping(wc, body)
            ops = body.get("ops")
            if not isinstance(ops, list) or not ops:
                raise wc.WaveInvalidOperation("ops must be a non-empty list.")
            ctx, _sid, origin = _guard_auth(
                request, raw_body=raw, parsed_body=body, wavelet_name=name,
                wave_action=runtime.service._preliminary_op_action(ops[0]),
            )
            if "actor_id" in body and body["actor_id"] != ctx.principal_id:
                raise wc.WaveAuthDenied("Client-supplied actor_id mismatch.")
            if ctx.actor_kind == "agent_0102":
                for op in ops:
                    raw_kind = str(op.get("kind") or op.get("type") or op.get("op") or "").strip().lower()
                    req_act = wc.WaveAction.EDIT_BLIP if raw_kind in ("edit_blip", "edit_blip_title", "update_blip", "text_op", "edit") else runtime.service._preliminary_op_action(op)
                    if req_act.value not in ctx.allowed_actions:
                        raise wc.WaveAuthDenied("Delegated agent token lacks required action.")
            anchor_raw = body.get("source_anchor")
            delta = wc.WaveletDelta(
                wavelet_name=name, base_version=body.get("base_version"),
                actor_id=ctx.principal_id, actor_kind=ctx.actor_kind,
                client_op_id=body.get("client_op_id"), ops=tuple(ops),
                source_anchor=wc.SourceAnchor(**anchor_raw) if isinstance(anchor_raw, Mapping) else None,
            )
            receipt = runtime.service.submit_delta(ctx.principal_id, delta, resource_owner_tenant=body.get("resource_owner_tenant"))
            _audit_http(runtime, "WAVE_DELTA_HTTP", ctx, name.uri, {"client_op_id": delta.client_op_id, "server_version": receipt["server_version"]})
            return JSONResponse({"status": "committed", "receipt": receipt}, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.get("/api/wave/history")
    def get_wave_history(request: Request) -> JSONResponse:
        try:
            qp = dict(request.query_params)
            name = _wavelet_from_mapping(wc, qp)
            limit = int(qp["limit"]) if "limit" in qp else None
            since_v = int(qp["since_version"]) if "since_version" in qp else None
            target_v = int(qp["target_version"]) if "target_version" in qp else None
            is_playback = target_v is not None or qp.get("mode") == "playback"
            ctx, _sid, origin = _guard_auth(
                request, wavelet_name=name,
                wave_action=wc.WaveAction.READ_HISTORY if is_playback else wc.WaveAction.READ_DELTAS,
                history_limit=limit, ot_catchup=since_v,
            )
            owner_tenant = qp.get("resource_owner_tenant")
            if is_playback:
                if target_v is None:
                    raise wc.WaveInvalidOperation("target_version is required for playback.")
                return JSONResponse(runtime.service.playback(ctx.principal_id, name, target_v, resource_owner_tenant=owner_tenant), headers=_headers(runtime, origin))
            res = runtime.service.catch_up(ctx.principal_id, name, since_v or 0, resource_owner_tenant=owner_tenant)
            if limit is not None:
                res["deltas"] = res["deltas"][:limit]
            return JSONResponse(res, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.get("/api/wave/draft")
    def get_wave_draft(request: Request) -> JSONResponse:
        try:
            qp = dict(request.query_params)
            name = _wavelet_from_mapping(wc, qp)
            ctx, _sid, origin = _guard_auth(request, wavelet_name=name, wave_action=wc.WaveAction.READ_DRAFT)
            body_text = runtime.service.read_draft(ctx.principal_id, name, qp.get("anchor_key", ""), resource_owner_tenant=qp.get("resource_owner_tenant"))
            return JSONResponse({"wavelet_uri": name.uri, "anchor_key": qp.get("anchor_key", ""), "body": body_text}, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.post("/api/wave/draft")
    async def post_wave_draft(request: Request) -> JSONResponse:
        try:
            raw, body = await _read_json_body(request, runtime, weg, wc)
            name = _wavelet_from_mapping(wc, body)
            ctx, _sid, origin = _guard_auth(request, raw_body=raw, parsed_body=body, wavelet_name=name, wave_action=wc.WaveAction.WRITE_DRAFT)
            saved = runtime.service.save_draft(ctx.principal_id, name, body.get("anchor_key", ""), body.get("body", ""), resource_owner_tenant=body.get("resource_owner_tenant"))
            return JSONResponse(saved, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.post("/api/wave/attachments")
    async def post_wave_attachment(request: Request) -> JSONResponse:
        try:
            raw, body = await _read_json_body(request, runtime, weg, wc)
            name = _wavelet_from_mapping(wc, body)
            ctx, _sid, origin = _guard_auth(request, raw_body=raw, parsed_body=body, wavelet_name=name, wave_action=wc.WaveAction.ADD_ATTACHMENT)
            if runtime.attachment_scanner is None:
                return _err(runtime, origin, 503, "Attachment scanning is unavailable.", "ATTACHMENT_SCANNER_UNAVAILABLE")
            raw_b64 = body.get("content_b64")
            if not isinstance(raw_b64, str) or not raw_b64:
                raise wc.WaveInvalidOperation("content_b64 must be a non-empty base64 string.")
            payload_bytes = base64.b64decode(raw_b64.encode("ascii"), validate=True)
            rec = runtime.attachments.stage_upload(
                payload_bytes, filename=body.get("filename", ""), claimed_mime=body.get("claimed_mime", ""),
                wavelet_name=name, principal_id=ctx.principal_id, scanner=runtime.attachment_scanner,
                auth=runtime.access, resource_owner_tenant=body.get("resource_owner_tenant"),
            )
            signed = None
            if body.get("issue_signed_url", True) and (ctx.actor_kind != "agent_0102" or wc.WaveAction.READ_ATTACHMENT.value in ctx.allowed_actions):
                signed = runtime.attachments.issue_signed_download(
                    rec.attachment_id, principal_id=ctx.principal_id, auth=runtime.access, asset_base_url=runtime.asset_base_url
                )
                signed["api_path"] = f"/api/wave/attachments/{rec.attachment_id}?token={signed['token']}"
            _audit_http(runtime, "WAVE_ATTACHMENT_STAGED", ctx, name.uri, {"attachment_id": rec.attachment_id, "sha256": rec.sha256_digest})
            return JSONResponse({"attachment": rec.to_dict(), "signed_download": signed}, status_code=201, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.get("/api/wave/attachments/{attachment_id}")
    def get_wave_attachment(request: Request, attachment_id: str) -> Response:
        try:
            hdrs = _collect_headers(request)
            wah.reject_forged_identity_inputs(hdrs, query_params=dict(request.query_params))
            token = request.query_params.get("token")
            if token is not None:
                edge = runtime.edge_guard.validate_request("GET", scheme=request.url.scheme, headers=hdrs)
                asset_netloc = urlsplit(runtime.asset_base_url).netloc.lower()
                if not asset_netloc or urlsplit(str(request.url)).netloc.lower() != asset_netloc:
                    raise wc.WaveBoundaryViolation("Signed downloads require distinct asset origin.")
                result = runtime.attachments.verify_signed_download(token, auth=runtime.access)
                if result["attachment_id"] != attachment_id:
                    raise wc.WaveAuthDenied("Access denied or resource unavailable.")
                origin = edge["origin"]
            else:
                rec = runtime.attachments.get_record(attachment_id)
                wname = wc.WaveletName.from_uri(rec.wavelet_uri) if rec is not None else None
                ctx, _sid, origin = _guard_auth(request, wavelet_name=wname, wave_action=wc.WaveAction.READ_ATTACHMENT)
                result = runtime.attachments.authorize_proxy_download(attachment_id, principal_id=ctx.principal_id, auth=runtime.access)
            return Response(
                content=result["body"],
                media_type=result["detected_mime"],
                headers={**_headers(runtime, origin), **result["headers"], "Vary": "Authorization, Origin"},
            )
        except Exception as exc:
            return _map_exc(request, exc)

    @app.get("/api/wave/stream")
    async def stream_wave_events(request: Request) -> Response:
        stream_id, sub_id, acquired = f"sse_{uuid.uuid4().hex}", None, False
        try:
            qp = dict(request.query_params)
            name = _wavelet_from_mapping(wc, qp)
            max_events = int(qp["max_events"]) if "max_events" in qp else None
            since_v = int(qp["since_version"]) if "since_version" in qp else None
            ctx, _sid, origin = _guard_auth(request, wavelet_name=name, wave_action=wc.WaveAction.SUBSCRIBE, ot_catchup=since_v)
            if since_v is not None:
                runtime.access.authorize_wave_action(
                    principal_id=ctx.principal_id, name=name, action=wc.WaveAction.READ_DELTAS,
                    resource_owner_tenant=qp.get("resource_owner_tenant"),
                )
                if ctx.actor_kind == "agent_0102" and wc.WaveAction.READ_DELTAS.value not in ctx.allowed_actions:
                    raise wc.WaveAuthDenied("Delegated agent token lacks READ_DELTAS for stream catch-up.")
            runtime.edge_guard.acquire_stream(ctx.principal_id, stream_id)
            acquired = True
            loop, queue = asyncio.get_running_loop(), asyncio.Queue(maxsize=128)
            sub_id = runtime.service.subscribe(
                ctx.principal_id, name, lambda ev: loop.call_soon_threadsafe(queue.put_nowait, ev),
                resource_owner_tenant=qp.get("resource_owner_tenant"),
            )
            _audit_http(runtime, "WAVE_STREAM_OPENED", ctx, name.uri, {"stream_id": stream_id, "headers": _collect_headers(request)})

            async def _gen():
                sent = 0
                try:
                    yield f"event: connected\ndata: {json.dumps({'event': 'connected', 'wavelet_uri': name.uri, 'stream_id': stream_id})}\n\n"
                    sent += 1
                    if since_v is not None and (max_events is None or sent < max_events):
                        catch = runtime.service.catch_up(ctx.principal_id, name, since_v, resource_owner_tenant=qp.get("resource_owner_tenant"))
                        for delta_item in catch["deltas"]:
                            yield f"event: delta\ndata: {json.dumps(delta_item)}\n\n"
                            sent += 1
                            if max_events is not None and sent >= max_events:
                                return
                    while max_events is None or sent < max_events:
                        if await request.is_disconnected():
                            break
                        try:
                            ev = await asyncio.wait_for(queue.get(), timeout=0.5)
                        except asyncio.TimeoutError:
                            continue
                        ev_name = str(ev.get("event", "delta"))
                        yield f"event: {ev_name}\ndata: {json.dumps(ev)}\n\n"
                        sent += 1
                        if ev_name == "revoked":
                            break
                finally:
                    if sub_id is not None:
                        runtime.service.unsubscribe(sub_id)
                    if acquired:
                        runtime.edge_guard.release_stream(stream_id)

            return StreamingResponse(_gen(), media_type="text/event-stream", headers=_headers(runtime, origin, {"X-Accel-Buffering": "no"}))
        except Exception as exc:
            if sub_id is not None:
                runtime.service.unsubscribe(sub_id)
            if acquired:
                runtime.edge_guard.release_stream(stream_id)
            return _map_exc(request, exc)

    @app.post("/api/wave/grants")
    async def post_wave_grant(request: Request) -> JSONResponse:
        try:
            raw, body = await _read_json_body(request, runtime, weg, wc)
            name = _wavelet_from_mapping(wc, body)
            target_principal = body.get("target_principal_id")
            if not isinstance(target_principal, str) or not target_principal:
                raise wc.WaveInvalidOperation("target_principal_id is required.")
            existing = runtime.access.has_wavelet_grants(name.uri)
            ctx, _sid, origin = _guard_auth(
                request, raw_body=raw, parsed_body=body,
                wavelet_name=name if existing else None,
                wave_action=wc.WaveAction.MANAGE_MEMBERSHIP if existing else None,
                consume_quota=existing,
            )
            if not existing:
                runtime.edge_guard.check_quota(ctx.principal_id, name.tenant_id)
                if runtime.auth_policy.role_for(ctx.principal_id) != "owner" or ctx.actor_kind != "human":
                    raise wc.WaveAuthDenied("Only verified owner may bootstrap wavelet grants.")
            rec = runtime.service.grant_access(
                target_principal, name=name, role=body.get("grant_role"),
                ttl_seconds=body.get("ttl_seconds", wc.MAX_GRANT_SECONDS),
                can_reply_inline=bool(body.get("can_reply_inline", False)),
                resource_owner_tenant=body.get("resource_owner_tenant"),
                delegated_by=ctx.principal_id if target_principal != ctx.principal_id else None,
                granter_id=ctx.principal_id if existing else None,
            )
            _audit_http(runtime, "WAVE_GRANT_HTTP", ctx, name.uri, {"target_principal_id": target_principal, "role": rec["role"]})
            return JSONResponse({"status": "granted", "grant": rec}, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.post("/api/wave/grants/revoke")
    async def post_wave_revoke(request: Request) -> JSONResponse:
        try:
            raw, body = await _read_json_body(request, runtime, weg, wc)
            name = _wavelet_from_mapping(wc, body)
            target_principal = body.get("target_principal_id")
            if not isinstance(target_principal, str) or not target_principal:
                raise wc.WaveInvalidOperation("target_principal_id is required.")
            ctx, _sid, origin = _guard_auth(request, raw_body=raw, parsed_body=body, wavelet_name=name, wave_action=wc.WaveAction.MANAGE_MEMBERSHIP)
            revoked = runtime.service.revoke_access(target_principal, name=name, granter_id=ctx.principal_id)
            if body.get("revoke_delegated_principal", True):
                runtime.delegated_authority.revoke_token(principal_id=target_principal)
            _audit_http(runtime, "WAVE_REVOKE_HTTP", ctx, name.uri, {"target_principal_id": target_principal})
            return JSONResponse(revoked, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.post("/api/wave/kitchen/commands")
    async def post_kitchen_command(request: Request) -> JSONResponse:
        try:
            raw, body = await _read_json_body(request, runtime, weg, wc)
            payload = body.get("payload") or {}
            if not isinstance(payload, Mapping):
                raise wc.WaveInvalidOperation("payload must be an object.")
            w_uri = payload.get("wavelet_uri")
            if not w_uri and isinstance(body.get("ticket_id"), str) and body.get("ticket_id"):
                try:
                    w_uri = runtime.kitchen.get_ticket_state(body["ticket_id"]).get("wavelet_uri")
                except wc.WaveError:
                    w_uri = None
            wname = wc.WaveletName.from_uri(w_uri) if isinstance(w_uri, str) and w_uri else None
            ctx, clerk_sid, origin = _guard_auth(request, raw_body=raw, parsed_body=body, wavelet_name=wname)
            if ctx.actor_kind == "agent_0102":
                write_actions = (wc.WaveAction.POST_BLIP.value, wc.WaveAction.EDIT_BLIP.value, wc.WaveAction.MANAGE_MEMBERSHIP.value)
                if not any(act in ctx.allowed_actions for act in write_actions):
                    raise wc.WaveAuthDenied("Delegated agent token lacks write action for Kitchen command.")
            receipt = runtime.kitchen.submit_command(
                command=body.get("command", ""), ticket_id=body.get("ticket_id", ""),
                actor_principal_id=ctx.principal_id, actor_agent_id=ctx.agent_id or ctx.principal_id,
                actor_session_id=ctx.session_id or clerk_sid, expected_revision=body.get("expected_revision", -1),
                idempotency_key=body.get("idempotency_key", ""), payload=payload,
                sink_collection=body.get("sink_collection"),
            )
            _audit_http(runtime, "WAVE_KITCHEN_CMD", ctx, w_uri if isinstance(w_uri, str) else None, {"command": body.get("command"), "ticket_id": body.get("ticket_id"), "status": receipt.get("status")})
            return JSONResponse({"status": receipt["status"], "receipt": receipt}, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)

    @app.get("/api/wave/kitchen/tickets/{ticket_id}")
    def get_kitchen_ticket(request: Request, ticket_id: str) -> JSONResponse:
        try:
            ctx, _sid, origin = _guard_auth(request, consume_quota=False)
            runtime.edge_guard.check_quota(ctx.principal_id, "kitchen")
            state = runtime.kitchen.get_ticket_state(ticket_id)
            if ctx.actor_kind == "agent_0102" and state.get("wavelet_uri") and state["wavelet_uri"] not in ctx.allowed_wavelets:
                raise wc.WaveAuthDenied("Access denied or resource unavailable.")
            gadget = runtime.kitchen.to_gadget_state(ticket_id)
            ledger_slice = runtime.kitchen.project_work_ledger_slice(ticket_id) if state.get("status") != "DIRECTED" else None
            return JSONResponse({"ticket": state, "gadget": gadget, "work_ledger_slice": ledger_slice}, headers=_headers(runtime, origin))
        except Exception as exc:
            return _map_exc(request, exc)
