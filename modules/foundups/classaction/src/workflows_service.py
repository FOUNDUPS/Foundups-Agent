"""Durable SQLite WAL backend workflows & FAM compute integration for ClassAction.

Covers:
  - Member Add documentation contributions (isolated quarantine; never overwrites open editions)
  - FAM ComputeAccessService (InMemoryAgentMarket) atomic reserve/debit/release ledger
  - Red Dog Analysis (with recoverable outage) + CA-v1 durable proposal quarantine + idempotent promotion
  - Attorney Portal: interest registration vs revocable case-scoped vetting + deduplicated non-binding ballot
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from modules.foundups.agent_market.src.in_memory import InMemoryAgentMarket
from modules.foundups.agent_market.src.models import Foundup
from modules.foundups.classaction.src.public_editions import PUBLIC_EDITIONS_BY_ID, VALID_CASE_IDS


class WorkflowValidationError(ValueError):
    """Raised when input parameters violate ClassAction workflow rules."""


class WorkflowStateError(ValueError):
    """Raised when workflow state transitions or credits disallow an operation."""


class RedDogProviderUnavailable(RuntimeError):
    """Raised on transient Red Dog analysis provider outage (retryable)."""


class ClassActionWorkflowsService:
    """Thread-safe SQLite WAL backend owning documentation, FAM compute, proposals & counsel state."""

    def __init__(self, db_path: Path, *, fam_market: Optional[InMemoryAgentMarket] = None) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.fam_market = fam_market or InMemoryAgentMarket(compute_access_enforced=True)
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._init_schema()
            self._ensure_classaction_fam_foundup()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _ensure_classaction_fam_foundup(self) -> None:
        if "classaction" not in self.fam_market.foundups:
            if "012" not in self.fam_market.compute_plans:
                self.fam_market.activate_compute_plan("012", tier="sovereign", monthly_credit_allocation=100)
            self.fam_market.create_foundup(
                Foundup(
                    foundup_id="classaction",
                    name="ClassAction",
                    owner_id="012",
                    token_symbol="CLSA",
                    immutable_metadata={"foundup_id": "classaction", "module_path": "modules/foundups/classaction"},
                )
            )

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documentation_contributions (
                contribution_id TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                case_id TEXT NOT NULL,
                doc_id TEXT NOT NULL,
                citation_url TEXT NOT NULL,
                note TEXT NOT NULL,
                quarantine_status TEXT NOT NULL DEFAULT 'QUARANTINED_PENDING_REVIEW',
                created_at_epoch REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS compute_assignments (
                assignment_id TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                case_id TEXT NOT NULL,
                credits_amount INTEGER NOT NULL,
                state TEXT NOT NULL,
                fam_debit_entry_id TEXT,
                fam_rebate_entry_id TEXT,
                fam_session_id TEXT,
                created_at_epoch REAL NOT NULL,
                UNIQUE (actor_id, idempotency_key)
            );

            CREATE TABLE IF NOT EXISTS reddog_analyses (
                analysis_id TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                case_id TEXT NOT NULL,
                doc_id TEXT,
                recommended_docs_json TEXT NOT NULL,
                summary TEXT NOT NULL,
                created_at_epoch REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS proposal_quarantine (
                proposal_id TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                title TEXT NOT NULL,
                case_subject TEXT NOT NULL,
                summary TEXT NOT NULL,
                content_sha256 TEXT NOT NULL,
                quarantine_status TEXT NOT NULL DEFAULT 'CA_V1_QUARANTINED',
                promoted_foundup_id TEXT,
                created_at_epoch REAL NOT NULL,
                updated_at_epoch REAL NOT NULL,
                UNIQUE (actor_id, idempotency_key)
            );

            CREATE TABLE IF NOT EXISTS attorney_profiles (
                actor_id TEXT NOT NULL,
                case_id TEXT NOT NULL,
                bar_state TEXT NOT NULL,
                firm_domain TEXT NOT NULL,
                interest_registered INTEGER NOT NULL DEFAULT 1,
                vetting_status TEXT NOT NULL DEFAULT 'unvetted',
                revoked_reason TEXT,
                updated_at_epoch REAL NOT NULL,
                PRIMARY KEY (actor_id, case_id)
            );

            CREATE TABLE IF NOT EXISTS coalition_endorsements (
                actor_id TEXT NOT NULL,
                case_id TEXT NOT NULL,
                candidate_label TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                updated_at_epoch REAL NOT NULL,
                PRIMARY KEY (actor_id, case_id)
            );
            """
        )
        self._conn.commit()

    # ------------------------------------------------------------------
    # Member Add Documentation (Quarantined)
    # ------------------------------------------------------------------
    def submit_documentation_contribution(
        self,
        *,
        actor_id: str,
        case_id: str,
        doc_id: str,
        citation_url: str,
        note: str = "",
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or case_id not in VALID_CASE_IDS:
            raise WorkflowValidationError(f"Invalid actor or case_id={case_id!r}")
        ed = PUBLIC_EDITIONS_BY_ID.get(doc_id)
        if ed is None or case_id not in ed["applicable_case_ids"]:
            raise WorkflowValidationError(f"doc_id {doc_id!r} not valid for {case_id!r}")
        parsed = urlparse(citation_url or "")
        if parsed.scheme != "https" or not parsed.netloc:
            raise WorkflowValidationError("Public citation_url must use https://")

        cid = "ca_docq_" + secrets.token_hex(8)
        ts = float(now if now is not None else time.time())
        clean_note = (note or "").strip()[:500]
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO documentation_contributions (
                    contribution_id, actor_id, case_id, doc_id, citation_url, note, quarantine_status, created_at_epoch
                ) VALUES (?, ?, ?, ?, ?, ?, 'QUARANTINED_PENDING_REVIEW', ?)
                """,
                (cid, actor_id, case_id, doc_id, citation_url.strip(), clean_note, ts),
            )
            self._conn.commit()
        return {
            "contribution_id": cid,
            "actor_id": actor_id,
            "case_id": case_id,
            "doc_id": doc_id,
            "citation_url": citation_url.strip(),
            "quarantine_status": "QUARANTINED_PENDING_REVIEW",
        }

    def list_contributions(self, *, case_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if case_id:
                rows = self._conn.execute(
                    "SELECT * FROM documentation_contributions WHERE case_id = ? ORDER BY created_at_epoch DESC",
                    (case_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM documentation_contributions ORDER BY created_at_epoch DESC"
                ).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # FAM Compute Access: atomic reserve -> debit or release
    # ------------------------------------------------------------------
    def assign_compute(
        self,
        *,
        actor_id: str,
        case_id: str,
        credits_amount: int,
        idempotency_key: str,
        simulate_failure: bool = False,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or not idempotency_key or case_id not in VALID_CASE_IDS:
            raise WorkflowValidationError("Invalid actor_id, case_id, or idempotency_key")
        if credits_amount <= 0 or credits_amount > 1000:
            raise WorkflowValidationError("credits_amount must be between 1 and 1000")

        ts = float(now if now is not None else time.time())
        with self._lock:
            existing = self._conn.execute(
                "SELECT * FROM compute_assignments WHERE actor_id = ? AND idempotency_key = ?",
                (actor_id, idempotency_key),
            ).fetchone()
            if existing is not None:
                res = dict(existing)
                res["idempotent_replay"] = True
                res["wallet"] = self.fam_market.get_wallet(actor_id)
                return res

            access_decision = self.fam_market.ensure_access(
                actor_id=actor_id,
                capability="foundup.launch",
                foundup_id="classaction",
            )
            if not bool(access_decision.get("allowed")):
                raise WorkflowStateError(str(access_decision.get("reason") or "compute_access_denied"))

            wallet = self.fam_market.get_wallet(actor_id)
            if int(wallet["credit_balance"]) < credits_amount:
                raise WorkflowStateError(
                    f"Insufficient FAM compute credits (available={wallet['credit_balance']}, requested={credits_amount})"
                )

            assignment_id = "ca_comp_" + secrets.token_hex(8)
            debit_entry = self.fam_market.debit_credits(
                actor_id, credits_amount, f"classaction:{case_id}:research_compute", foundup_id="classaction"
            )
            if simulate_failure:
                rebate_entry = self.fam_market.rebate_credits(
                    actor_id, credits_amount, f"release_on_failure:{assignment_id}"
                )
                self._conn.execute(
                    """
                    INSERT INTO compute_assignments (
                        assignment_id, actor_id, idempotency_key, case_id, credits_amount,
                        state, fam_debit_entry_id, fam_rebate_entry_id, created_at_epoch
                    ) VALUES (?, ?, ?, ?, ?, 'released', ?, ?, ?)
                    """,
                    (
                        assignment_id,
                        actor_id,
                        idempotency_key,
                        case_id,
                        credits_amount,
                        debit_entry["entry_id"],
                        rebate_entry["entry_id"],
                        ts,
                    ),
                )
                self._conn.commit()
                return {
                    "assignment_id": assignment_id,
                    "state": "released",
                    "credits_amount": credits_amount,
                    "fam_debit_entry_id": debit_entry["entry_id"],
                    "fam_rebate_entry_id": rebate_entry["entry_id"],
                    "wallet": self.fam_market.get_wallet(actor_id),
                    "idempotent_replay": False,
                }

            session_id = self.fam_market.record_compute_session(
                actor_id,
                "classaction",
                {"case_id": case_id, "credits_amount": credits_amount, "assignment_id": assignment_id},
            )
            self._conn.execute(
                """
                INSERT INTO compute_assignments (
                    assignment_id, actor_id, idempotency_key, case_id, credits_amount,
                    state, fam_debit_entry_id, fam_session_id, created_at_epoch
                ) VALUES (?, ?, ?, ?, ?, 'committed', ?, ?, ?)
                """,
                (
                    assignment_id,
                    actor_id,
                    idempotency_key,
                    case_id,
                    credits_amount,
                    debit_entry["entry_id"],
                    session_id,
                    ts,
                ),
            )
            self._conn.commit()
            return {
                "assignment_id": assignment_id,
                "state": "committed",
                "credits_amount": credits_amount,
                "fam_debit_entry_id": debit_entry["entry_id"],
                "fam_session_id": session_id,
                "wallet": self.fam_market.get_wallet(actor_id),
                "idempotent_replay": False,
            }

    # ------------------------------------------------------------------
    # Red Dog Analysis & CA-v1 Proposal Quarantine + Idempotent Promotion
    # ------------------------------------------------------------------
    def run_reddog_analysis(
        self,
        *,
        actor_id: str,
        case_id: str,
        doc_id: Optional[str] = None,
        simulate_outage: bool = False,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if case_id not in VALID_CASE_IDS:
            raise WorkflowValidationError(f"Unknown case_id: {case_id!r}")
        if simulate_outage:
            raise RedDogProviderUnavailable("Red Dog analysis provider temporarily unavailable; retry safely.")
        recommended = [
            did for did, ed in PUBLIC_EDITIONS_BY_ID.items() if case_id in ed["applicable_case_ids"]
        ]
        analysis_id = "ca_rda_" + secrets.token_hex(8)
        summary = f"Red Dog bounded check on {case_id}: {len(recommended)} applicable public editions verified."
        ts = float(now if now is not None else time.time())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO reddog_analyses (
                    analysis_id, actor_id, case_id, doc_id, recommended_docs_json, summary, created_at_epoch
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (analysis_id, actor_id, case_id, doc_id, json.dumps(recommended), summary, ts),
            )
            self._conn.commit()
        return {
            "analysis_id": analysis_id,
            "case_id": case_id,
            "doc_id": doc_id,
            "recommended_docs": recommended,
            "summary": summary,
        }

    def submit_case_proposal(
        self,
        *,
        actor_id: str,
        idempotency_key: str,
        title: str,
        case_subject: str,
        summary: str,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or not idempotency_key or not title.strip() or not case_subject.strip():
            raise WorkflowValidationError("actor_id, idempotency_key, title, and case_subject required")
        canonical = json.dumps(
            {"title": title.strip(), "case_subject": case_subject.strip(), "summary": summary.strip()},
            sort_keys=True,
        ).encode("utf-8")
        content_sha256 = hashlib.sha256(canonical).hexdigest()
        ts = float(now if now is not None else time.time())

        with self._lock:
            existing = self._conn.execute(
                "SELECT * FROM proposal_quarantine WHERE actor_id = ? AND idempotency_key = ?",
                (actor_id, idempotency_key),
            ).fetchone()
            if existing is not None:
                out = dict(existing)
                out["idempotent_replay"] = True
                return out
            proposal_id = "ca_prop_" + secrets.token_hex(8)
            self._conn.execute(
                """
                INSERT INTO proposal_quarantine (
                    proposal_id, actor_id, idempotency_key, title, case_subject, summary,
                    content_sha256, quarantine_status, created_at_epoch, updated_at_epoch
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'CA_V1_QUARANTINED', ?, ?)
                """,
                (proposal_id, actor_id, idempotency_key, title.strip(), case_subject.strip(), summary.strip(), content_sha256, ts, ts),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM proposal_quarantine WHERE proposal_id = ?",
                (proposal_id,),
            ).fetchone()
            out = dict(row)
            out["idempotent_replay"] = False
            return out

    def approve_and_promote_proposal(
        self,
        *,
        proposal_id: str,
        expected_content_sha256: str,
        child_foundup_id: str,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not child_foundup_id or not child_foundup_id.startswith("classaction_"):
            raise WorkflowValidationError("Promoted child FoundUp ID must start with classaction_")
        ts = float(now if now is not None else time.time())
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM proposal_quarantine WHERE proposal_id = ?",
                (proposal_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Proposal not found: {proposal_id!r}")
            if row["content_sha256"] != expected_content_sha256:
                raise WorkflowStateError("Content SHA-256 mismatch; re-review required before promotion")
            if row["quarantine_status"] == "PROMOTED":
                out = dict(row)
                out["idempotent_replay"] = True
                return out
            self._conn.execute(
                """
                UPDATE proposal_quarantine
                SET quarantine_status = 'PROMOTED', promoted_foundup_id = ?, updated_at_epoch = ?
                WHERE proposal_id = ?
                """,
                (child_foundup_id, ts, proposal_id),
            )
            self._conn.commit()
            updated = self._conn.execute(
                "SELECT * FROM proposal_quarantine WHERE proposal_id = ?",
                (proposal_id,),
            ).fetchone()
            out = dict(updated)
            out["idempotent_replay"] = False
            return out

    # ------------------------------------------------------------------
    # Attorney Portal: Interest vs Revocable Case-Scoped Vetting + Ballot
    # ------------------------------------------------------------------
    def register_attorney_interest(
        self,
        *,
        actor_id: str,
        case_id: str,
        bar_state: str,
        firm_domain: str,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or case_id not in VALID_CASE_IDS or not bar_state.strip() or not firm_domain.strip():
            raise WorkflowValidationError("Valid actor_id, case_id, bar_state, and firm_domain required")
        ts = float(now if now is not None else time.time())
        with self._lock:
            existing = self._conn.execute(
                "SELECT * FROM attorney_profiles WHERE actor_id = ? AND case_id = ?",
                (actor_id, case_id),
            ).fetchone()
            if existing is None:
                self._conn.execute(
                    """
                    INSERT INTO attorney_profiles (
                        actor_id, case_id, bar_state, firm_domain, interest_registered, vetting_status, updated_at_epoch
                    ) VALUES (?, ?, ?, ?, 1, 'unvetted', ?)
                    """,
                    (actor_id, case_id, bar_state.strip(), firm_domain.strip().lower(), ts),
                )
            else:
                self._conn.execute(
                    "UPDATE attorney_profiles SET bar_state = ?, firm_domain = ?, interest_registered = 1, updated_at_epoch = ? WHERE actor_id = ? AND case_id = ?",
                    (bar_state.strip(), firm_domain.strip().lower(), ts, actor_id, case_id),
                )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM attorney_profiles WHERE actor_id = ? AND case_id = ?",
                (actor_id, case_id),
            ).fetchone()
            return self._attorney_dict(row)

    def set_attorney_vetting_status(
        self,
        *,
        actor_id: str,
        case_id: str,
        vetting_status: str,
        revoked_reason: str = "",
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if vetting_status not in ("unvetted", "vetted", "revoked"):
            raise WorkflowValidationError(f"Invalid vetting_status: {vetting_status!r}")
        ts = float(now if now is not None else time.time())
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM attorney_profiles WHERE actor_id = ? AND case_id = ?",
                (actor_id, case_id),
            ).fetchone()
            if row is None:
                raise KeyError(f"No attorney profile for ({actor_id}, {case_id})")
            self._conn.execute(
                "UPDATE attorney_profiles SET vetting_status = ?, revoked_reason = ?, updated_at_epoch = ? WHERE actor_id = ? AND case_id = ?",
                (vetting_status, revoked_reason or None, ts, actor_id, case_id),
            )
            self._conn.commit()
            updated = self._conn.execute(
                "SELECT * FROM attorney_profiles WHERE actor_id = ? AND case_id = ?",
                (actor_id, case_id),
            ).fetchone()
            return self._attorney_dict(updated)

    def check_counsel_workspace_access(self, *, actor_id: str, case_id: str) -> bool:
        with self._lock:
            row = self._conn.execute(
                "SELECT vetting_status FROM attorney_profiles WHERE actor_id = ? AND case_id = ?",
                (actor_id, case_id),
            ).fetchone()
        return bool(row is not None and row["vetting_status"] == "vetted")

    def cast_coalition_endorsement(
        self,
        *,
        actor_id: str,
        case_id: str,
        candidate_label: str = "",
        withdraw: bool = False,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or case_id not in VALID_CASE_IDS:
            raise WorkflowValidationError("Valid actor_id and case_id required")
        if not withdraw and not candidate_label.strip():
            raise WorkflowValidationError("candidate_label required when recording endorsement")
        ts = float(now if now is not None else time.time())
        with self._lock:
            if withdraw:
                self._conn.execute(
                    """
                    INSERT INTO coalition_endorsements (actor_id, case_id, candidate_label, status, updated_at_epoch)
                    VALUES (?, ?, '', 'withdrawn', ?)
                    ON CONFLICT(actor_id, case_id) DO UPDATE SET status = 'withdrawn', updated_at_epoch = excluded.updated_at_epoch
                    """,
                    (actor_id, case_id, ts),
                )
            else:
                self._conn.execute(
                    """
                    INSERT INTO coalition_endorsements (actor_id, case_id, candidate_label, status, updated_at_epoch)
                    VALUES (?, ?, ?, 'active', ?)
                    ON CONFLICT(actor_id, case_id) DO UPDATE SET candidate_label = excluded.candidate_label, status = 'active', updated_at_epoch = excluded.updated_at_epoch
                    """,
                    (actor_id, case_id, candidate_label.strip(), ts),
                )
            self._conn.commit()
            tally = self.get_endorsement_tally(case_id=case_id)
        return {
            "actor_id": actor_id,
            "case_id": case_id,
            "non_binding": True,
            "status": "withdrawn" if withdraw else "active",
            "candidate_label": "" if withdraw else candidate_label.strip(),
            "tally": tally,
        }

    def get_endorsement_tally(self, *, case_id: str) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT candidate_label, COUNT(*) AS votes FROM coalition_endorsements WHERE case_id = ? AND status = 'active' GROUP BY candidate_label ORDER BY votes DESC",
                (case_id,),
            ).fetchall()
        counts = {r["candidate_label"]: int(r["votes"]) for r in rows}
        return {
            "case_id": case_id,
            "non_binding": True,
            "total_votes": sum(counts.values()),
            "counts": counts,
        }

    @staticmethod
    def _attorney_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "actor_id": row["actor_id"],
            "case_id": row["case_id"],
            "bar_state": row["bar_state"],
            "firm_domain": row["firm_domain"],
            "interest_registered": bool(row["interest_registered"]),
            "vetting_status": row["vetting_status"],
            "counsel_workspace_allowed": row["vetting_status"] == "vetted",
            "revoked_reason": row["revoked_reason"],
            "updated_at_epoch": row["updated_at_epoch"],
        }


__all__ = [
    "ClassActionWorkflowsService",
    "RedDogProviderUnavailable",
    "WorkflowStateError",
    "WorkflowValidationError",
]
