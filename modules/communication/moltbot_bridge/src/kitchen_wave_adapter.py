"""FoundUps-Agent host adapter bridging portable engine/wave Kitchen workflow
into AgentDB Moshpit breadcrumbs, fenced claims, and work-ledger projections.

Enforces FoundUps storage boundaries (denying gotjunk_* sinks) while importing
the zero-tenant state machine and contracts directly from engine/wave/.
"""

from __future__ import annotations

import inspect
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union


def _load_portable_wave_modules(
    fractal_mall_root: Optional[Union[str, Path]] = None,
) -> Tuple[Any, Any]:
    """Import engine.wave.contracts and engine.wave.kitchen without duplication."""
    if fractal_mall_root is not None:
        root_path = Path(fractal_mall_root).resolve()
        if not (root_path / "engine" / "wave" / "kitchen.py").is_file():
            raise ImportError(f"Portable engine/wave/kitchen.py not found under {root_path}")
        if str(root_path) not in sys.path:
            sys.path.insert(0, str(root_path))

    try:
        from engine.wave import contracts as wave_contracts  # type: ignore
        from engine.wave import kitchen as wave_kitchen  # type: ignore

        return wave_contracts, wave_kitchen
    except ImportError:
        repo_root = Path(__file__).resolve().parents[4]
        candidates: List[Path] = []
        for env_key in ("FRACTAL_MALL_WAVE_ROOT", "FRACTAL_MALL_ROOT"):
            env_val = os.environ.get(env_key, "").strip()
            if env_val:
                candidates.append(Path(env_val))
        candidates.extend([
            repo_root / "vendor" / "fractal-mall",
            repo_root.parent / "fractal-mall-wave-worktree",
            repo_root.parent / "fractal-mall",
            Path("O:/fractal-mall-wave-worktree"),
        ])
        for candidate in candidates:
            resolved = candidate.resolve()
            if (
                (resolved / "engine" / "wave" / "contracts.py").is_file()
                and (resolved / "engine" / "wave" / "kitchen.py").is_file()
            ):
                if str(resolved) not in sys.path:
                    sys.path.insert(0, str(resolved))
                from engine.wave import contracts as wave_contracts  # type: ignore
                from engine.wave import kitchen as wave_kitchen  # type: ignore

                return wave_contracts, wave_kitchen
        raise ImportError(
            "Unable to locate portable engine/wave/{contracts,kitchen}.py; "
            "set FRACTAL_MALL_WAVE_ROOT or pass fractal_mall_root."
        )


_contracts, _kitchen = _load_portable_wave_modules()

KITCHEN_STATES = _contracts.KITCHEN_STATES
KITCHEN_TRANSITIONS = _contracts.KITCHEN_TRANSITIONS
KitchenAuthorityPort = _contracts.KitchenAuthorityPort
WaveAuthDenied = _contracts.WaveAuthDenied
WaveBoundaryViolation = _contracts.WaveBoundaryViolation
WaveError = _contracts.WaveError
WaveIdempotencyConflict = _contracts.WaveIdempotencyConflict
WaveInvalidOperation = _contracts.WaveInvalidOperation
WaveVersionConflict = _contracts.WaveVersionConflict
WaveletName = _contracts.WaveletName
validate_storage_boundary = _contracts.validate_storage_boundary

KitchenWaveWorkflow = _kitchen.KitchenWaveWorkflow

DEFAULT_DENIED_STORAGE_PREFIXES: Tuple[str, ...] = ("gotjunk_",)
DEFAULT_FENCED_COMMANDS: Tuple[str, ...] = ("claim_ticket",)

_COMMAND_TO_MOSHPIT_KIND: Mapping[str, str] = {
    "create_direction": "decision",
    "create_ticket": "action",
    "claim_ticket": "action",
    "submit_build": "artifact",
    "record_audit": "decision",
    "complete_ticket": "action",
}

_KITCHEN_TO_LEDGER_STATUS: Mapping[str, str] = {
    "DIRECTED": "PROPOSED",
    "READY": "PROPOSED",
    "CLAIMED": "ASSIGNED",
    "BUILDING": "IN_PROGRESS",
    "REVIEW": "IN_PROGRESS",
    "VERIFIED": "STAGED_FOR_W10",
    "INTEGRATED": "MERGED",
}

_COMMIT_SHA_RE = re.compile(r"^[a-f0-9]{7,40}$")


class LedgerFenceRejected(WaveAuthDenied):
    """Raised when an external authoritative ledger fence rejects a transition."""


def validate_kitchen_storage_sink(
    sink_name: str,
    *,
    denied_prefixes: Sequence[str] = DEFAULT_DENIED_STORAGE_PREFIXES,
) -> str:
    """Fail-closed storage boundary guard blocking GotJunk and untrusted sinks."""
    validate_storage_boundary(sink_name, denied_prefixes=denied_prefixes)
    return sink_name.strip()


def _bounded_text(value: Any, limit: int, fallback: str = "n/a") -> str:
    raw = str(value if value is not None else "").strip()
    cleaned = "".join(ch if (ord(ch) >= 32 or ch in "\n\t") else " " for ch in raw).strip()
    if not cleaned:
        cleaned = fallback
    if len(cleaned) > limit:
        return cleaned[: max(1, limit - 3)] + "..."
    return cleaned


def _to_slice_id(ticket_id: str) -> str:
    normalized = re.sub(r"[^A-Z0-9_]+", "_", ticket_id.upper()).strip("_")
    return normalized or "KITCHEN_SLICE"


def _priority_for_score(wsp15_score: Mapping[str, Any]) -> str:
    total = int(wsp15_score.get("total", 4))
    if total >= 17:
        return "P0"
    if total >= 13:
        return "P1"
    if total >= 9:
        return "P2"
    if total >= 6:
        return "P3"
    return "P4"


def _invoke_ledger_fence(
    ledger_fence: Callable[..., Any],
    context: Mapping[str, Any],
) -> None:
    try:
        sig = inspect.signature(ledger_fence)
        positional = [
            p
            for p in sig.parameters.values()
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ]
        has_varargs = any(
            p.kind == inspect.Parameter.VAR_POSITIONAL for p in sig.parameters.values()
        )
        if positional or has_varargs:
            result = ledger_fence(dict(context))
        else:
            result = ledger_fence()
    except WaveError:
        raise
    except Exception as exc:
        raise LedgerFenceRejected(f"Authoritative ledger fence failed: {exc}") from exc

    if result is False:
        raise LedgerFenceRejected("Authoritative ledger fence rejected transition.")
    if isinstance(result, Mapping) and result.get("accepted") is False:
        reason = result.get("reason") or result.get("rejection_reasons") or "rejected"
        raise LedgerFenceRejected(f"Authoritative ledger fence rejected transition: {reason}")
    if hasattr(result, "accepted") and getattr(result, "accepted") is False:
        reasons = getattr(result, "rejection_reasons", ()) or ()
        raise LedgerFenceRejected(f"Authoritative ledger fence rejected transition: {reasons}")


class KitchenWaveAdapter:
    """Host adapter wiring KitchenWaveWorkflow into AgentDB, Moshpit, and WorkLedger."""

    def __init__(
        self,
        *,
        workflow: Optional[KitchenWaveWorkflow] = None,
        db_path: Optional[Union[str, Path]] = None,
        agent_db: Optional[Any] = None,
        foundup_id: str = "kitchen",
        principal_id: Optional[str] = None,
        sink_collection: str = "kitchen_wave_breadcrumbs",
        denied_prefixes: Sequence[str] = DEFAULT_DENIED_STORAGE_PREFIXES,
        ledger_fence: Optional[Callable[..., Any]] = None,
        fenced_commands: Sequence[str] = DEFAULT_FENCED_COMMANDS,
        fractal_mall_root: Optional[Union[str, Path]] = None,
    ) -> None:
        if fractal_mall_root is not None:
            _load_portable_wave_modules(fractal_mall_root)

        self._denied_prefixes = tuple(denied_prefixes)
        self.sink_collection = validate_kitchen_storage_sink(
            sink_collection,
            denied_prefixes=self._denied_prefixes,
        )

        if workflow is not None:
            self.workflow = workflow
        elif db_path is not None:
            self.workflow = KitchenWaveWorkflow(db_path)
        else:
            raise ValueError("KitchenWaveAdapter requires either workflow or db_path.")

        if agent_db is None:
            from modules.infrastructure.database.src.agent_db import AgentDB

            self.agent_db = AgentDB()
        else:
            self.agent_db = agent_db

        self.foundup_id = _bounded_text(foundup_id, 128, fallback="kitchen")
        self.principal_id = (
            _bounded_text(principal_id, 128) if principal_id is not None else None
        )
        self._ledger_fence = ledger_fence
        self._fenced_commands = frozenset(fenced_commands)

    def validate_sink(self, sink_name: str) -> str:
        return validate_kitchen_storage_sink(
            sink_name,
            denied_prefixes=self._denied_prefixes,
        )

    def submit_command(
        self,
        *,
        command: str,
        ticket_id: str,
        actor_principal_id: str,
        actor_agent_id: str,
        actor_session_id: str,
        expected_revision: int,
        idempotency_key: str,
        payload: Mapping[str, Any],
        sink_collection: Optional[str] = None,
        ledger_fence: Optional[Callable[..., Any]] = None,
    ) -> Dict[str, Any]:
        target_sink = sink_collection if sink_collection is not None else self.sink_collection
        self.validate_sink(target_sink)

        active_fence = ledger_fence if ledger_fence is not None else self._ledger_fence
        if active_fence is not None and command in self._fenced_commands:
            # Verify ticket exists and revision/state preconditions hold before consulting fence.
            state_before = self.workflow.get_ticket_state(ticket_id)
            if state_before["revision"] != expected_revision or state_before["status"] != "READY":
                raise WaveVersionConflict(
                    f"Pre-fence CAS conflict for {ticket_id!r}: "
                    f"status={state_before['status']}, revision={state_before['revision']}."
                )
            _invoke_ledger_fence(
                active_fence,
                {
                    "command": command,
                    "ticket_id": ticket_id,
                    "actor_principal_id": actor_principal_id,
                    "actor_agent_id": actor_agent_id,
                    "actor_session_id": actor_session_id,
                    "expected_revision": expected_revision,
                    "idempotency_key": idempotency_key,
                    "payload": dict(payload),
                    "sink_collection": target_sink,
                },
            )

        receipt = self.workflow.submit_command(
            command=command,
            ticket_id=ticket_id,
            actor_principal_id=actor_principal_id,
            actor_agent_id=actor_agent_id,
            actor_session_id=actor_session_id,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            payload=payload,
        )

        self._record_moshpit_breadcrumb(
            command=command,
            ticket_id=ticket_id,
            actor_principal_id=actor_principal_id,
            actor_agent_id=actor_agent_id,
            actor_session_id=actor_session_id,
            receipt=receipt,
            sink_collection=target_sink,
        )
        return receipt

    def evaluate_chat_message_for_authority(self, blip_text: str) -> Dict[str, Any]:
        return self.workflow.evaluate_chat_message_for_authority(blip_text)

    def get_ticket_state(self, ticket_id: str) -> Dict[str, Any]:
        return self.workflow.get_ticket_state(ticket_id)

    def to_gadget_state(self, ticket_id: str) -> Dict[str, Any]:
        return self.workflow.to_gadget_state(ticket_id)

    def _build_moshpit_event(
        self,
        *,
        command: str,
        ticket_id: str,
        actor_principal_id: str,
        actor_agent_id: str,
        actor_session_id: str,
        receipt: Mapping[str, Any],
    ) -> Dict[str, Any]:
        scope_principal = self.principal_id or actor_principal_id
        status = str(receipt.get("status", "UNKNOWN"))
        revision = int(receipt.get("revision", 0))
        idem_key = str(receipt.get("idempotency_key", ""))
        event_id = _bounded_text(
            f"kitchen:{ticket_id}:{command}:rev{revision}:{idem_key}",
            200,
        )
        event_time = str(receipt.get("recorded_at") or datetime.now(timezone.utc).isoformat())
        kind = _COMMAND_TO_MOSHPIT_KIND.get(command, "action")

        private_details: List[str] = [
            f"ticket={ticket_id}",
            f"command={command}",
            f"status={status}",
            f"revision={revision}",
            f"session={actor_session_id}",
        ]
        team_details: List[str] = [
            f"Ticket: {ticket_id}",
            f"Transition: {command} -> {status} (rev {revision})",
        ]
        stakeholder_details: List[str] = [
            f"Ticket {ticket_id} is {status} (rev {revision}).",
        ]

        if receipt.get("wavelet_uri"):
            private_details.append(f"wavelet={receipt['wavelet_uri']}")
            team_details.append(f"Wavelet: {receipt['wavelet_uri']}")
        if receipt.get("claim_id"):
            private_details.append(f"claim_id={receipt['claim_id']}")
            team_details.append(f"Claim: {receipt['claim_id']}")
        if receipt.get("evidence_commit_sha"):
            sha = str(receipt["evidence_commit_sha"])
            private_details.append(f"evidence_commit={sha}")
            team_details.append(f"Build commit: {sha[:12]}")
            stakeholder_details.append(f"Verified build artifact: {sha[:12]}")
        if receipt.get("verdict"):
            verdict = str(receipt["verdict"])
            private_details.append(f"verdict={verdict}")
            team_details.append(f"Audit verdict: {verdict}")
            stakeholder_details.append(f"Independent review: {verdict}")

        views = {
            "principal_private": {
                "actor": _bounded_text(f"{actor_principal_id}/{actor_agent_id}", 120),
                "summary": _bounded_text(
                    f"[{ticket_id}] {command} -> {status} (rev {revision})",
                    240,
                ),
                "details": [_bounded_text(d, 2000) for d in private_details[:12]],
            },
            "team_pc": {
                "actor": _bounded_text(actor_agent_id, 120),
                "summary": _bounded_text(
                    f"{ticket_id}: {command} completed ({status})",
                    240,
                ),
                "details": [_bounded_text(d, 2000) for d in team_details[:12]],
            },
            "stakeholder": {
                "actor": _bounded_text(
                    "012" if command == "create_direction" and actor_principal_id == "012" else "0102",
                    120,
                ),
                "summary": _bounded_text(
                    f"Kitchen update for {ticket_id}: {status}",
                    240,
                ),
                "details": [_bounded_text(d, 2000) for d in stakeholder_details[:12]],
            },
        }

        return {
            "principal_id": scope_principal,
            "foundup_id": self.foundup_id,
            "event_id": event_id,
            "event_time": event_time,
            "kind": kind,
            "truth": "OBSERVED",
            "parent_event_id": None,
            "views": views,
        }

    def _record_moshpit_breadcrumb(
        self,
        *,
        command: str,
        ticket_id: str,
        actor_principal_id: str,
        actor_agent_id: str,
        actor_session_id: str,
        receipt: Mapping[str, Any],
        sink_collection: str,
    ) -> int:
        self.validate_sink(sink_collection)
        moshpit_event = self._build_moshpit_event(
            command=command,
            ticket_id=ticket_id,
            actor_principal_id=actor_principal_id,
            actor_agent_id=actor_agent_id,
            actor_session_id=actor_session_id,
            receipt=receipt,
        )
        return self.agent_db.add_breadcrumb(
            session_id=actor_session_id,
            action=f"kitchen.{command}",
            agent_id=actor_agent_id,
            contract_id=receipt.get("claim_id") or receipt.get("wavelet_uri"),
            task_id=ticket_id,
            data={
                "moshpit": moshpit_event,
                "sink_collection": sink_collection,
                "kitchen_status": receipt.get("status"),
                "kitchen_revision": receipt.get("revision"),
            },
            runtime_surface="kitchen_wave",
            sender_normalized=actor_principal_id,
        )

    def project_work_ledger_slice(
        self,
        ticket_id: str,
        *,
        lane: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Read-only projection of one Kitchen ticket into work_ledger SliceEntry shape."""
        state = self.workflow.get_ticket_state(ticket_id)
        raw_status = str(state["status"])
        ledger_status = _KITCHEN_TO_LEDGER_STATUS.get(raw_status, "PROPOSED")
        wsp15_score = dict(state.get("wsp15_score") or {"total": 4})
        if "total" not in wsp15_score:
            wsp15_score["total"] = 4

        evidence_sha = state.get("evidence_commit_sha")
        head_commit = (
            evidence_sha
            if isinstance(evidence_sha, str) and _COMMIT_SHA_RE.match(evidence_sha)
            else None
        )
        integration_sha = state.get("integration_commit_sha")
        merge_commit = (
            integration_sha
            if isinstance(integration_sha, str) and _COMMIT_SHA_RE.match(integration_sha)
            else None
        )

        slice_entry: Dict[str, Any] = {
            "slice_id": _to_slice_id(state["ticket_id"]),
            "title": str(state.get("title") or state["ticket_id"]),
            "lane": lane,
            "priority": _priority_for_score(wsp15_score),
            "wsp15_score": wsp15_score,
            "owner_worker": state.get("builder_agent_id"),
            "status": ledger_status,
            "source": "agentdb_breadcrumb",
            "head_commit": head_commit,
            "merge_commit": merge_commit,
            "related_foundup_id": self.foundup_id,
            "related_wsp": ["WSP 15", "WSP 97"],
            "wsp_97_labels": ["KITCHEN_WAVE_PROJECTION", "NON_AUTHORITATIVE_VIEW"],
            "created_at": str(state["created_at"]),
            "updated_at": str(state["updated_at"]),
        }
        return slice_entry

    def project_work_ledger(
        self,
        ticket_ids: Optional[Sequence[str]] = None,
        *,
        ledger_authority: str = "0102 architect lane",
    ) -> Dict[str, Any]:
        """Read-only projection conforming to docs/0102_session_briefings/work_ledger.schema.json."""
        ids = list(ticket_ids) if ticket_ids is not None else self.workflow.list_ticket_ids()
        return {
            "schema_version": "1.0.0",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "ledger_authority": ledger_authority,
            "slices": [self.project_work_ledger_slice(tid) for tid in ids],
        }


__all__ = [
    "DEFAULT_DENIED_STORAGE_PREFIXES",
    "DEFAULT_FENCED_COMMANDS",
    "KITCHEN_STATES",
    "KITCHEN_TRANSITIONS",
    "KitchenAuthorityPort",
    "KitchenWaveAdapter",
    "KitchenWaveWorkflow",
    "LedgerFenceRejected",
    "WaveAuthDenied",
    "WaveBoundaryViolation",
    "WaveError",
    "WaveIdempotencyConflict",
    "WaveInvalidOperation",
    "WaveVersionConflict",
    "WaveletName",
    "validate_kitchen_storage_sink",
]
