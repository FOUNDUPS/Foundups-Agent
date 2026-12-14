"""PostgresWaveStore-backed KitchenAuthorityPort adapter for Cloud Run WAVE host."""

from __future__ import annotations

import threading
from typing import Any, Dict, Mapping, Sequence


class PostgresKitchenWorkflow:
    """KitchenAuthorityPort adapter backed by PostgresWaveStore tables."""

    def __init__(
        self,
        store: Any,
        *,
        wave_modules: Mapping[str, Any],
        authorized_direction_principals: Sequence[str] = ("012",),
    ) -> None:
        self._store = store
        self._wc = wave_modules["contracts"]
        self._pg = wave_modules["postgres_store"]
        self._k = wave_modules["kitchen"]
        self._authorized_direction_principals = frozenset(authorized_direction_principals)
        self._lock = threading.RLock()
        self._directions: Dict[str, Dict[str, Any]] = {}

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
    ) -> Dict[str, Any]:
        if command not in self._k.KITCHEN_COMMANDS:
            raise self._wc.WaveInvalidOperation(f"Unsupported Kitchen command: {command!r}.")
        self._wc.assert_no_prototype_keys(payload)
        clean_payload = dict(payload)
        handlers = {
            "create_direction": self._create_direction,
            "create_ticket": self._create_ticket,
            "claim_ticket": self._claim_ticket,
            "submit_build": self._submit_build,
            "record_audit": self._record_audit,
            "complete_ticket": self._complete_ticket,
        }
        return handlers[command](
            ticket_id, actor_principal_id, actor_agent_id,
            actor_session_id, expected_revision, idempotency_key, clean_payload,
        )

    def _claim_ticket(
        self, ticket_id: str, principal_id: str, agent_id: str, session_id: str,
        expected_revision: int, idempotency_key: str, payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        for field_name, actor_val in (
            ("builder_principal_id", principal_id),
            ("builder_agent_id", agent_id),
            ("builder_session_id", session_id),
        ):
            if field_name in payload and payload[field_name] != actor_val:
                raise self._wc.WaveAuthDenied("Claim builder identity mismatch.")
        return self._store.transition_kitchen_ticket(
            ticket_id=ticket_id,
            to_status="CLAIMED",
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            actor_principal_id=principal_id,
            actor_agent_id=agent_id,
            actor_session_id=session_id,
            payload=payload,
        )

    def _create_direction(
        self, ticket_id: str, principal_id: str, agent_id: str, session_id: str,
        expected_revision: int, idempotency_key: str, payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        if principal_id not in self._authorized_direction_principals:
            raise self._wc.WaveAuthDenied("Principal is not authorized to record direction.")
        if expected_revision != 0:
            raise self._wc.WaveVersionConflict("create_direction requires expected_revision=0.")
        wavelet_raw = payload.get("wavelet_uri")
        if not wavelet_raw:
            raise self._wc.WaveInvalidOperation("create_direction requires wavelet_uri.")
        wavelet = self._wc.WaveletName.from_uri(wavelet_raw)
        direction_text = self._wc.normalize_nfc_text(
            payload.get("direction_text") or payload.get("title") or f"Direction for {ticket_id}",
            max_len=self._wc.MAX_OP_CHARS,
            allow_newlines=True,
        )
        now_iso = self._pg._utc_now_iso()
        with self._lock:
            if ticket_id in self._directions or self._store.get_kitchen_ticket(ticket_id) is not None:
                raise self._wc.WaveVersionConflict(f"Direction or ticket already exists: {ticket_id!r}.")
            entry = {
                "ticket_id": ticket_id,
                "status": "DIRECTED",
                "revision": 0,
                "wavelet_uri": wavelet.uri,
                "direction_text": direction_text,
                "direction_principal_id": principal_id,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
            self._directions[ticket_id] = entry
        self._store.append_audit_log(
            event_type="KITCHEN_DIRECTION_CREATED",
            principal_id=principal_id,
            tenant_id=wavelet.tenant_id,
            wavelet_uri=wavelet.uri,
            detail={"ticket_id": ticket_id, "idempotency_key": idempotency_key},
        )
        return {
            "command": "create_direction",
            "ticket_id": ticket_id,
            "from_status": None,
            "status": "DIRECTED",
            "revision": 0,
            "wavelet_uri": wavelet.uri,
            "direction_text": direction_text,
            "actor_principal_id": principal_id,
            "actor_agent_id": agent_id,
            "actor_session_id": session_id,
            "idempotency_key": idempotency_key,
            "recorded_at": now_iso,
        }

    def _create_ticket(
        self, ticket_id: str, principal_id: str, agent_id: str, session_id: str,
        expected_revision: int, idempotency_key: str, payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        if expected_revision != 0 or self._store.get_kitchen_ticket(ticket_id) is not None:
            raise self._wc.WaveVersionConflict(f"Ticket {ticket_id!r} version conflict.")
        with self._lock:
            direction = self._directions.get(ticket_id)
        wavelet_uri = direction["wavelet_uri"] if direction else payload.get("wavelet_uri")
        if payload.get("wavelet_uri") and direction and payload["wavelet_uri"] != direction["wavelet_uri"]:
            raise self._wc.WaveInvalidOperation("Ticket wavelet_uri conflicts with direction.")
        title = str(payload.get("title") or (direction["direction_text"][:120] if direction else ticket_id))
        row = self._store.ensure_kitchen_ticket(
            ticket_id=ticket_id,
            title=title,
            wavelet_uri=wavelet_uri,
            wsp15_score=payload.get("wsp15_score"),
            owned_files=payload.get("owned_files", ()),
            direction_principal_id=direction["direction_principal_id"] if direction else principal_id,
            metadata={"created_by_principal": principal_id},
            initial_status="READY",
        )
        return {
            "command": "create_ticket",
            "ticket_id": ticket_id,
            "from_status": None,
            "status": row["status"],
            "revision": row["revision"],
            "wavelet_uri": row["wavelet_uri"],
            "title": row["title"],
            "actor_principal_id": principal_id,
            "actor_agent_id": agent_id,
            "actor_session_id": session_id,
            "idempotency_key": idempotency_key,
            "recorded_at": row["created_at"],
        }

    def _submit_build(
        self, ticket_id: str, principal_id: str, agent_id: str, session_id: str,
        expected_revision: int, idempotency_key: str, payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        state = self.get_ticket_state(ticket_id)
        if state["revision"] != expected_revision:
            raise self._wc.WaveVersionConflict("Revision mismatch on submit_build.")
        if state["status"] not in ("CLAIMED", "BUILDING"):
            raise self._wc.WaveInvalidOperation("submit_build requires CLAIMED or BUILDING.")
        if (
            agent_id != state["builder_agent_id"]
            or session_id != state["builder_session_id"]
            or principal_id != state["builder_principal_id"]
        ):
            raise self._wc.WaveAuthDenied("Only active claim owner may submit_build.")
        commit_sha = self._k._validate_hex_sha(
            payload.get("evidence_commit_sha") or payload.get("commit_sha"),
            "evidence_commit_sha",
        )
        test_summary = self._k._validate_summary(payload.get("test_summary"), "test_summary")
        rev = expected_revision
        if state["status"] == "CLAIMED":
            step1 = self._store.transition_kitchen_ticket(
                ticket_id=ticket_id,
                to_status="BUILDING",
                expected_revision=rev,
                idempotency_key=f"{idempotency_key}__step1",
                actor_principal_id=principal_id,
                actor_agent_id=agent_id,
                actor_session_id=session_id,
                payload={},
            )
            rev = int(step1["revision"])
        receipt = self._store.transition_kitchen_ticket(
            ticket_id=ticket_id,
            to_status="REVIEW",
            expected_revision=rev,
            idempotency_key=idempotency_key,
            actor_principal_id=principal_id,
            actor_agent_id=agent_id,
            actor_session_id=session_id,
            payload={"evidence_commit_sha": commit_sha, "test_summary": test_summary},
        )
        receipt["command"] = "submit_build"
        receipt["evidence_commit_sha"] = commit_sha
        receipt["test_summary"] = test_summary
        return receipt

    def _record_audit(
        self, ticket_id: str, principal_id: str, agent_id: str, session_id: str,
        expected_revision: int, idempotency_key: str, payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        state = self.get_ticket_state(ticket_id)
        if state["revision"] != expected_revision:
            raise self._wc.WaveVersionConflict("Revision mismatch on record_audit.")
        if state["status"] != "REVIEW":
            raise self._wc.WaveInvalidOperation("record_audit requires REVIEW.")
        if agent_id == state["builder_agent_id"] or agent_id in state["builders"]:
            raise self._wc.WaveAuthDenied("Self-audit forbidden: auditor_agent_id matches builder.")
        if session_id == state["builder_session_id"] or session_id in state["builder_sessions"]:
            raise self._wc.WaveAuthDenied("Self-audit forbidden: auditor_session_id matches builder.")
        verdict = payload.get("verdict")
        if verdict not in ("PASS", "REQUEST_CHANGES"):
            raise self._wc.WaveInvalidOperation("record_audit requires PASS or REQUEST_CHANGES.")
        to_status = "VERIFIED" if verdict == "PASS" else "BUILDING"
        receipt = self._store.transition_kitchen_ticket(
            ticket_id=ticket_id,
            to_status=to_status,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            actor_principal_id=principal_id,
            actor_agent_id=agent_id,
            actor_session_id=session_id,
            payload={"verdict": verdict, "notes": str(payload.get("notes", ""))},
        )
        receipt["command"] = "record_audit"
        receipt["verdict"] = verdict
        return receipt

    def _complete_ticket(
        self, ticket_id: str, principal_id: str, agent_id: str, session_id: str,
        expected_revision: int, idempotency_key: str, payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        state = self.get_ticket_state(ticket_id)
        if state["status"] != "VERIFIED" or state.get("audit_verdict") != "PASS":
            raise self._wc.WaveAuthDenied("Verified independent audit PASS required.")
        if state.get("auditor_agent_id") == state.get("builder_agent_id"):
            raise self._wc.WaveAuthDenied("Self-audit completion blocked.")
        if payload.get("integration_commit_sha") is not None:
            self._k._validate_hex_sha(payload["integration_commit_sha"], "integration_commit_sha")
        receipt = self._store.transition_kitchen_ticket(
            ticket_id=ticket_id,
            to_status="INTEGRATED",
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            actor_principal_id=principal_id,
            actor_agent_id=agent_id,
            actor_session_id=session_id,
            payload=payload,
        )
        receipt["command"] = "complete_ticket"
        return receipt

    def get_ticket_state(self, ticket_id: str) -> Dict[str, Any]:
        row = self._store.get_kitchen_ticket(ticket_id)
        if row is not None:
            return row
        with self._lock:
            if ticket_id in self._directions:
                return dict(self._directions[ticket_id])
        raise self._wc.WaveInvalidOperation(f"Unknown Kitchen ticket: {ticket_id!r}.")

    def list_ticket_ids(self) -> list[str]:
        rows = self._store.export_state_payload().get("kitchen_tickets", ())
        return [str(r["ticket_id"]) for r in rows]

    @staticmethod
    def evaluate_chat_message_for_authority(blip_text: str) -> Dict[str, Any]:
        _ = blip_text
        return {"execution_authorized": False}

    def to_gadget_state(self, ticket_id: str) -> Dict[str, Any]:
        state = self.get_ticket_state(ticket_id)
        status = state["status"]
        allowed = (
            list(self._wc.KITCHEN_TRANSITIONS.get(status, ()))
            if status in self._wc.KITCHEN_STATES
            else []
        )
        return {
            "schema_version": "kitchen.gadget.v1",
            "gadget_kind": "kitchen_ticket",
            "read_only": True,
            "ticket_id": state["ticket_id"],
            "status": status,
            "revision": state["revision"],
            "wavelet_uri": state.get("wavelet_uri"),
            "title": state.get("title", state["ticket_id"]),
            "wsp15_score": state.get("wsp15_score", {}),
            "owned_files": list(state.get("owned_files", ())),
            "claim_id": state.get("claim_id"),
            "builder_agent_id": state.get("builder_agent_id"),
            "evidence_commit_sha": state.get("evidence_commit_sha"),
            "auditor_agent_id": state.get("auditor_agent_id"),
            "audit_verdict": state.get("audit_verdict"),
            "allowed_transitions": allowed,
            "updated_at": state.get("updated_at"),
        }
