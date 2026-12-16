"""First Operational Test & Read-Only Dual-Run Reconciliation Harness (wave.v1).

Executes an end-to-end hosted WAVE pilot against the in-process Cloud Run ASGI
factory (012 Clerk JWT + delegated 0102-builder / 0102-auditor tokens) and
reconciles WAVE ticket, receipt, Moshpit, and WorkLedger state read-only against
a Drive/Gmail Kitchen snapshot fixture without mutating live Drive/Gmail.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import struct
import time
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
import zlib

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import jwt

from modules.communication.moltbot_bridge.src.moshpit_projection import (
    AuthorizedActivitySnapshot,
    MoshpitRequest,
    project_moshpit,
)
from modules.foundups.pfmall.wave_host import create_wave_app
from modules.infrastructure.database.src.db_manager import DatabaseManager

DEFAULT_ISSUER = "https://clerk.pilot.example.com"
DEFAULT_ORIGIN = "https://foundups.example.com"
DEFAULT_ASSET_ORIGIN = "https://assets.pilot.example.com"


@dataclass(frozen=True, slots=True)
class DriveGmailTicketRecord:
    """Read-only snapshot record mirrored from 00 — 0102 Moshpit / 0102 Ticket."""

    ticket_id: str
    expected_status: str
    expected_builder_agent_id: str
    expected_auditor_agent_id: str
    expected_audit_verdict: str
    expected_ledger_status: str
    min_moshpit_events: int
    source_surface: str = "drive_0102_ticket"


@dataclass(frozen=True, slots=True)
class DriveGmailKitchenSnapshot:
    """Immutable read-only Drive/Gmail Kitchen baseline fixture."""

    snapshot_id: str
    moshpit_folder: str = "00 \u2014 0102 Moshpit"
    ticket_folder: str = "0102 Ticket"
    tickets: Tuple[DriveGmailTicketRecord, ...] = ()
    read_only: bool = True

    def __post_init__(self) -> None:
        if not self.read_only:
            raise ValueError("DriveGmailKitchenSnapshot must remain strictly read_only=True.")


class _ReadOnlyAgentDbMoshpitSource:
    """Trusted read-only adapter feeding AgentDB breadcrumbs into project_moshpit."""

    def __init__(self, rows: Sequence[Mapping[str, Any]], *, snapshot_id: str, now: datetime) -> None:
        self._rows = list(rows)
        self._snapshot_id = snapshot_id
        self._now = now

    def read_authorized_activity(self, request: MoshpitRequest, capability: object) -> AuthorizedActivitySnapshot:
        if capability != "authorized-dual-run-reader":
            raise PermissionError("unauthorized")
        return AuthorizedActivitySnapshot(
            principal_id=request.principal_id,
            foundup_id=request.foundup_id,
            disclosure_class=request.disclosure_class,
            snapshot_id=self._snapshot_id,
            expires_at=self._now + timedelta(minutes=5),
            breadcrumbs=self._rows,
        )


def _minimal_png_bytes(width: int = 2, height: int = 2) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress((b"\x00" + (b"\xff\x00\x00" * width)) * height)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def _clerk_principal(issuer: str, sub: str) -> str:
    return "clerk_" + hashlib.sha256((issuer + "\0" + sub).encode("utf-8")).hexdigest()


def _sign_clerk_jwt(
    private_key: Any,
    *,
    issuer: str = DEFAULT_ISSUER,
    origin: str = DEFAULT_ORIGIN,
    sub: str = "user_012Pilot",
    sid: str = "sess_012Pilot",
) -> str:
    now = int(time.time())
    return jwt.encode(
        {"iss": issuer, "azp": origin, "sub": sub, "sid": sid, "v": 2, "iat": now, "nbf": now - 1, "exp": now + 90},
        private_key,
        algorithm="RS256",
    )


def reconcile_kitchen_dual_run(
    *,
    client: TestClient,
    runtime: Any,
    headers_012: Mapping[str, str],
    snapshot: DriveGmailKitchenSnapshot,
    principal_012: str,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Compare live WAVE tickets, Moshpit, and WorkLedger against Drive/Gmail snapshot."""
    if not snapshot.read_only:
        raise ValueError("Dual-run reconciliation must never mutate Drive/Gmail authority.")

    mismatches: List[str] = []
    ticket_summaries: List[Dict[str, Any]] = []
    clock = now_utc or datetime.now(timezone.utc)

    rows = runtime.kitchen.agent_db.get_breadcrumbs(limit=200)
    source = _ReadOnlyAgentDbMoshpitSource(rows, snapshot_id=snapshot.snapshot_id, now=clock)
    stakeholder_view = project_moshpit(
        MoshpitRequest(principal_012, "kitchen", "stakeholder", snapshot.snapshot_id),
        source=source, capability="authorized-dual-run-reader", now=clock,
    )
    private_view = project_moshpit(
        MoshpitRequest(principal_012, "kitchen", "principal_private", snapshot.snapshot_id),
        source=source, capability="authorized-dual-run-reader", now=clock,
    )
    stakeholder_entries = [e for d in stakeholder_view["days"] for e in d["entries"]]
    private_entries = [e for d in private_view["days"] for e in d["entries"]]
    ledger = runtime.kitchen.project_work_ledger([t.ticket_id for t in snapshot.tickets], ledger_authority="0102 architect lane")
    slices_by_id = {s["slice_id"]: s for s in ledger["slices"]}

    for expected in snapshot.tickets:
        resp = client.get(f"/api/wave/kitchen/tickets/{expected.ticket_id}", headers=dict(headers_012))
        if resp.status_code != 200:
            mismatches.append(f"{expected.ticket_id}: HTTP {resp.status_code}")
            continue
        body = resp.json()
        ticket, ledger_slice = body["ticket"], body.get("work_ledger_slice") or {}
        for field_name, exp_val in (
            ("status", expected.expected_status),
            ("builder_agent_id", expected.expected_builder_agent_id),
            ("auditor_agent_id", expected.expected_auditor_agent_id),
            ("audit_verdict", expected.expected_audit_verdict),
        ):
            if ticket.get(field_name) != exp_val:
                mismatches.append(f"{expected.ticket_id}: {field_name} {ticket.get(field_name)} != {exp_val}")
        if ledger_slice.get("status") != expected.expected_ledger_status:
            mismatches.append(f"{expected.ticket_id}: ledger {ledger_slice.get('status')} != {expected.expected_ledger_status}")
        if slices_by_id.get(ledger_slice.get("slice_id", "")) != ledger_slice:
            mismatches.append(f"{expected.ticket_id}: work_ledger slice mismatch")
        matching_moshpit = [e for e in stakeholder_entries if expected.ticket_id in e.get("summary", "")]
        if len(matching_moshpit) < expected.min_moshpit_events:
            mismatches.append(f"{expected.ticket_id}: moshpit events {len(matching_moshpit)} < {expected.min_moshpit_events}")
        ticket_summaries.append({
            "ticket_id": expected.ticket_id,
            "wave_status": ticket.get("status"),
            "revision": ticket.get("revision"),
            "builder_agent_id": ticket.get("builder_agent_id"),
            "auditor_agent_id": ticket.get("auditor_agent_id"),
            "audit_verdict": ticket.get("audit_verdict"),
            "work_ledger_status": ledger_slice.get("status"),
            "moshpit_events": len(matching_moshpit),
            "source_surface": expected.source_surface,
        })

    if any("sess-" in json.dumps(e) for e in stakeholder_entries):
        mismatches.append("stakeholder_moshpit_leaked_session_id")
    if len(private_entries) < len(stakeholder_entries):
        mismatches.append("private_moshpit_fewer_entries_than_stakeholder")

    return {
        "reconciled": len(mismatches) == 0,
        "authority_mode": "READ_ONLY_SHADOW",
        "drive_gmail_mutations": 0,
        "snapshot_id": snapshot.snapshot_id,
        "moshpit_folder": snapshot.moshpit_folder,
        "ticket_folder": snapshot.ticket_folder,
        "mismatches": mismatches,
        "tickets": ticket_summaries,
        "moshpit_stakeholder_count": len(stakeholder_entries),
        "moshpit_private_count": len(private_entries),
        "work_ledger": ledger,
    }


def _cmd(client: TestClient, headers: Mapping[str, str], command: str, ticket_id: str, rev: int, idem: str, payload: Mapping[str, Any]):
    return client.post(
        "/api/wave/kitchen/commands",
        headers=headers,
        json={"command": command, "ticket_id": ticket_id, "expected_revision": rev, "idempotency_key": idem, "payload": dict(payload)},
    )


def run_first_operational_pilot(
    tmp_dir: Path,
    *,
    attachment_scanner: Any,
    ticket_id: str = "WAVE-PILOT-001",
    storage_backend: str = "sqlite",
) -> Dict[str, Any]:
    """Exercise the in-process pilot with an explicitly supplied test scanner.

    No scanner fallback is installed in the host. Tests own their synthetic
    scanner; passing this harness does not qualify malware scanning or hosting.
    """
    if not callable(getattr(attachment_scanner, "scan", None)):
        raise ValueError("pilot_attachment_scanner_required")
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("ascii")

    principal_012 = _clerk_principal(DEFAULT_ISSUER, "user_012Pilot")
    builder_p, auditor_p, helper_p = "agent_0102_builder", "agent_0102_auditor", "agent_0102_helper"
    wavelet_uri = f"wave://kitchen/{ticket_id}/steward/main"

    policy_path = tmp_dir / "wave_host_policy.json"
    policy_path.write_text(json.dumps({
        "issuer": DEFAULT_ISSUER,
        "authorized_parties": [DEFAULT_ORIGIN],
        "public_key_pem": pub_pem,
        "principal_roles": {principal_012: "owner"},
        "storage_backend": storage_backend,
        "sqlite_path": str(tmp_dir / "wave_host.sqlite"),
        "kitchen_sqlite_path": str(tmp_dir / "kitchen_wave.sqlite"),
        "agent_db_path": str(tmp_dir / "agent_db.sqlite"),
        "asset_base_url": DEFAULT_ASSET_ORIGIN,
    }), encoding="utf-8")

    old_env = {k: os.environ.get(k) for k in ("WAVE_HOST_POLICY_FILE", "WAVE_AGENT_TOKEN_SECRET", "FOUNDUPS_DB_PATH")}
    try:
        os.environ["WAVE_HOST_POLICY_FILE"] = str(policy_path)
        os.environ["WAVE_AGENT_TOKEN_SECRET"] = "pilot-delegated-secret-material-32bytes"
        app = create_wave_app(attachment_scanner=attachment_scanner)
        runtime = app.state.wave_host
        headers_012 = {"Authorization": f"Bearer {_sign_clerk_jwt(private_key)}", "Origin": DEFAULT_ORIGIN, "Content-Type": "application/json"}
        all_actions = ("READ_ROOM", "READ_DELTAS", "READ_HISTORY", "POST_BLIP", "EDIT_BLIP", "ADD_ATTACHMENT", "READ_ATTACHMENT", "SUBSCRIBE")

        def _agent_hdrs(agent_id: str, session_id: str, pid: str, actions: Tuple[str, ...]) -> Dict[str, str]:
            tok = runtime.delegated_authority.issue_token(
                agent_id=agent_id, session_id=session_id, principal_id=pid,
                delegated_by=principal_012, tenant_id="kitchen",
                allowed_wavelets=[wavelet_uri], allowed_actions=actions,
                policy_revision=runtime.access.policy_revision,
            )
            return {**headers_012, "X-Wave-Agent-Token": tok}

        with TestClient(app, base_url="https://wave.pilot.example.com") as client:
            assert _cmd(client, headers_012, "create_direction", ticket_id, 0, f"dir-{ticket_id}", {"wavelet_uri": wavelet_uri, "direction_text": "Execute hosted WAVE pilot"}).status_code == 200
            assert _cmd(client, headers_012, "create_ticket", ticket_id, 0, f"create-{ticket_id}", {
                "title": "Hosted WAVE Operational Pilot",
                "wsp15_score": {"complexity": 4, "importance": 5, "deferability": 4, "impact": 5, "total": 18},
                "owned_files": ["modules/foundups/pfmall/wave_host.py"],
            }).status_code == 200
            for pid, role in ((principal_012, "owner"), (builder_p, "curator"), (auditor_p, "curator"), (helper_p, "stakeholder")):
                assert client.post("/api/wave/grants", headers=headers_012, json={"wavelet_uri": wavelet_uri, "target_principal_id": pid, "grant_role": role}).status_code == 200

            h_builder = _agent_hdrs("0102-builder", "sess-builder-pilot", builder_p, all_actions)
            h_auditor = _agent_hdrs("0102-auditor", "sess-auditor-pilot", auditor_p, all_actions)
            h_helper = _agent_hdrs("0102-helper", "sess-helper-pilot", helper_p, ("READ_ROOM", "READ_ATTACHMENT"))

            assert _cmd(client, h_builder, "claim_ticket", ticket_id, 1, "claim-pilot-1", {"claim_id": "claim-pilot-1", "lease_expires_at": "2026-12-16T12:00:00Z"}).status_code == 200
            assert client.post("/api/wave/deltas", headers=headers_012, json={"wavelet_uri": wavelet_uri, "base_version": 0, "client_op_id": "op-012-root", "ops": [{"kind": "create_blip", "blip_id": "b_root", "body": "Pilot scope"}]}).status_code == 200
            assert client.post("/api/wave/deltas", headers=h_builder, json={"wavelet_uri": wavelet_uri, "base_version": 1, "client_op_id": "op-builder-ot", "ops": [{"kind": "edit_blip", "blip_id": "b_root", "text_op": [["retain", 11], ["insert", " [builder]"]]}]}).status_code == 200
            assert client.post("/api/wave/deltas", headers=h_auditor, json={"wavelet_uri": wavelet_uri, "base_version": 1, "client_op_id": "op-auditor-ot", "ops": [
                {"kind": "edit_blip", "blip_id": "b_root", "text_op": [["retain", 11], ["insert", " [auditor]"]]},
                {"kind": "reply_inline", "blip_id": "b_root", "thread_id": "t_inline", "start_offset": 0, "end_offset": 5, "reply_blip_id": "b_inline_1", "body": "Verify OT anchor"},
            ]}).status_code == 200

            catchup = client.get("/api/wave/history", headers=h_builder, params={"wavelet_uri": wavelet_uri, "since_version": 1}).json()
            playback = client.get("/api/wave/history", headers=headers_012, params={"wavelet_uri": wavelet_uri, "mode": "playback", "target_version": 2}).json()

            quarantined = client.post("/api/wave/attachments", headers=h_builder, json={"wavelet_uri": wavelet_uri, "filename": "evil.png", "claimed_mime": "image/png", "content_b64": base64.b64encode(b"<script>alert(1)</script>").decode("ascii")})
            att_ok = client.post("/api/wave/attachments", headers=h_builder, json={"wavelet_uri": wavelet_uri, "filename": "proof.png", "claimed_mime": "image/png", "content_b64": base64.b64encode(_minimal_png_bytes()).decode("ascii")})
            assert quarantined.status_code == 400 and att_ok.status_code == 201
            att_id = att_ok.json()["attachment"]["attachment_id"]
            dl_ok = client.get(f"/api/wave/attachments/{att_id}", headers=h_auditor)
            assert dl_ok.status_code == 200

            assert client.post("/api/wave/grants/revoke", headers=headers_012, json={"wavelet_uri": wavelet_uri, "target_principal_id": helper_p}).status_code == 200
            revoked_room = client.get("/api/wave/rooms", headers=h_helper, params={"wavelet_uri": wavelet_uri})
            revoked_att = client.get(f"/api/wave/attachments/{att_id}", headers=h_helper)
            assert revoked_room.status_code == 403 and revoked_att.status_code == 403

            h_builder = _agent_hdrs("0102-builder", "sess-builder-pilot", builder_p, all_actions)
            h_auditor = _agent_hdrs("0102-auditor", "sess-auditor-pilot", auditor_p, all_actions)

            assert _cmd(client, h_builder, "submit_build", ticket_id, 2, "build-pilot-1", {"evidence_commit_sha": "abcdef123456", "test_summary": "initial pilot build"}).status_code == 200
            self_audit = _cmd(client, h_builder, "record_audit", ticket_id, 3, "audit-self", {"verdict": "PASS"})
            assert self_audit.status_code == 403
            assert _cmd(client, h_auditor, "record_audit", ticket_id, 3, "audit-rc", {"verdict": "REQUEST_CHANGES", "notes": "Confirm BUILDING loop"}).status_code == 200
            assert _cmd(client, h_builder, "submit_build", ticket_id, 4, "build-pilot-2", {"evidence_commit_sha": "123456abcdef", "test_summary": "reverified pilot build"}).status_code == 200
            assert _cmd(client, h_auditor, "record_audit", ticket_id, 5, "audit-pass", {"verdict": "PASS", "notes": "Independent verification passed"}).status_code == 200
            assert _cmd(client, headers_012, "complete_ticket", ticket_id, 6, "complete-pilot-1", {"integration_commit_sha": "fedcba987654"}).status_code == 200

            room_final = client.get("/api/wave/rooms", headers=headers_012, params={"wavelet_uri": wavelet_uri}).json()
            snapshot = DriveGmailKitchenSnapshot(
                snapshot_id="drive-gmail-snap-20261215",
                tickets=(DriveGmailTicketRecord(
                    ticket_id=ticket_id, expected_status="INTEGRATED",
                    expected_builder_agent_id="0102-builder", expected_auditor_agent_id="0102-auditor",
                    expected_audit_verdict="PASS", expected_ledger_status="MERGED", min_moshpit_events=8,
                ),),
            )
            reconciliation = reconcile_kitchen_dual_run(
                client=client, runtime=runtime, headers_012=headers_012, snapshot=snapshot, principal_012=principal_012
            )
            return {
                "ticket_id": ticket_id,
                "wavelet_uri": wavelet_uri,
                "ot_body": room_final["snapshot"]["blips"]["b_root"]["body"],
                "inline_reply_body": room_final["snapshot"]["blips"]["b_inline_1"]["body"],
                "catchup_versions": [d["server_version"] for d in catchup["deltas"]],
                "playback_version": playback["snapshot"]["version"],
                "quarantined_status": quarantined.status_code,
                "attachment_download_headers": dict(dl_ok.headers),
                "revocation_statuses": (revoked_room.status_code, revoked_att.status_code),
                "self_audit_status": self_audit.status_code,
                "reconciliation": reconciliation,
            }
    finally:
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        DatabaseManager.reset_for_tests()


__all__ = [
    "DriveGmailKitchenSnapshot",
    "DriveGmailTicketRecord",
    "reconcile_kitchen_dual_run",
    "run_first_operational_pilot",
]
