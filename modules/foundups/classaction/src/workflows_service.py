"""Private ClassAction intake and review, persisted in SQLite under a configured Mall host."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlsplit

from modules.foundups.agent_market.src.exceptions import NotFoundError
from modules.foundups.agent_market.src.interfaces import FoundupRegistryService
from .attorney_vetting import VettingPacket, evaluate_vetting_packet
from .proposal_quarantine import (
    MAX_PROPOSAL_BYTES, MAX_SUBMISSIONS_PER_SUBMITTER, QuarantinedProposal, require_promotion_reviews,
)
from .public_editions import PUBLIC_EDITIONS_BY_ID, VALID_CASE_IDS


class WorkflowValidationError(ValueError):
    """Invalid or incomplete private submission."""


class WorkflowStateError(ValueError):
    """The requested change conflicts with the stored revision or review state."""


class WorkflowOwnerUnavailable(RuntimeError):
    """The authoritative service or its evidence is unavailable."""


@dataclass(frozen=True)
class ClassActionWorkflowOwners:
    """Trusted server bindings. Browser requests cannot supply review or registry records."""
    proposal_reviews: Optional[Callable[[str, str], Optional[QuarantinedProposal]]] = None
    child_registry: Optional[FoundupRegistryService] = None
    vetting_packet: Optional[Callable[[str, str], Optional[VettingPacket]]] = None


def _public_citation(value):
    if type(value) is not str or len(value) > 2048:
        raise WorkflowValidationError("public_https_citation_required")
    try:
        parts = urlsplit(value)
        safe = parts.scheme == "https" and parts.hostname and not parts.username and not parts.password
    except ValueError:
        safe = False
    if not safe or any(c.isspace() for c in value):
        raise WorkflowValidationError("public_https_citation_required")
    return value


def _proposal_content(title, case_subject, summary, source_urls):
    if any(type(x) is not str or not x.strip() for x in (title, case_subject, summary)):
        raise WorkflowValidationError("proposal_title_subject_and_summary_required")
    if type(source_urls) is not list:
        raise WorkflowValidationError("source_urls_must_be_a_list")
    sources = sorted({_public_citation(url) for url in source_urls})
    content = dict(title=title.strip(), case_subject=case_subject.strip(), summary=summary.strip(), source_urls=sources)
    encoded = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_PROPOSAL_BYTES:
        raise WorkflowValidationError("proposal_size_out_of_bounds")
    return content, hashlib.sha256(encoded).hexdigest()


class ClassActionWorkflowsService:
    def __init__(self, db_path: Path, *, owners=None, electorates=None) -> None:
        self.owners = owners if owners is not None else ClassActionWorkflowOwners()
        if type(self.owners) is not ClassActionWorkflowOwners:
            raise ValueError("invalid_classaction_workflow_owners")
        self.electorates = {case: frozenset(handles) for case, handles in (electorates or {}).items()}
        self._lock = threading.RLock()
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._init_schema()
            self._migrate()

    def close(self):
        with self._lock:
            self._conn.close()

    @contextmanager
    def _write(self):
        with self._lock, self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            yield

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

    def _migrate(self):
        columns = {
            "documentation_contributions": {"edition_revision": "TEXT", "source_revision": "TEXT",
                                           "review_consent": "INTEGER NOT NULL DEFAULT 0", "request_key": "TEXT"},
            "proposal_quarantine": {"source_urls_json": "TEXT NOT NULL DEFAULT '[]'", "submission_sha": "TEXT",
                                    "registry_confirmed": "INTEGER NOT NULL DEFAULT 0"},
            "attorney_profiles": {"revalidate_epoch": "REAL", "candidate_id": "TEXT",
                                  "endorsement_consent": "INTEGER NOT NULL DEFAULT 0"},
        }
        with self._write():
            for table, additions in columns.items():
                existing = {row[1] for row in self._conn.execute(f"PRAGMA table_info({table})")}
                for name, sql_type in additions.items():
                    if name not in existing:
                        self._conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}")
            self._conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS ca_doc_request ON documentation_contributions(actor_id, request_key)")
            self._conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS ca_candidate ON attorney_profiles(candidate_id)")
            self._conn.execute("""CREATE TABLE IF NOT EXISTS endorsement_events (
                event_id INTEGER PRIMARY KEY, actor_id TEXT NOT NULL, case_id TEXT NOT NULL, candidate_id TEXT,
                status TEXT NOT NULL, created_epoch REAL NOT NULL)""")
            self._conn.execute("""UPDATE proposal_quarantine SET quarantine_status='LEGACY_PROMOTION_UNVERIFIED'
                                  WHERE quarantine_status='PROMOTED' AND registry_confirmed=0""")
            legacy_requests = self._conn.execute("""SELECT proposal_id,title,case_subject,summary,content_sha256
                                                    FROM proposal_quarantine WHERE submission_sha IS NULL""").fetchall()
            for row in legacy_requests:
                try:
                    _, submitted = _proposal_content(row["title"], row["case_subject"], row["summary"], [])
                except WorkflowValidationError:
                    submitted = row["content_sha256"]
                self._conn.execute("UPDATE proposal_quarantine SET submission_sha=? WHERE proposal_id=?",
                                   (submitted, row["proposal_id"]))
            self._conn.execute("""UPDATE attorney_profiles SET vetting_status='review_required'
                                  WHERE vetting_status='vetted' AND revalidate_epoch IS NULL""")

    def submit_documentation_contribution(self, *, actor_id, case_id, doc_id, citation_url, edition_revision,
                                          source_revision, review_consent, idempotency_key, note="", now=None):
        edition = PUBLIC_EDITIONS_BY_ID.get(doc_id)
        if not actor_id or edition is None or case_id not in edition["applicable_case_ids"]:
            raise WorkflowValidationError("invalid_case_or_document")
        if edition_revision != edition["edition_revision"]:
            raise WorkflowStateError("documentation_edition_changed")
        citation_url = _public_citation(citation_url)
        if (review_consent is not True or type(source_revision) is not str or not source_revision.strip()
                or len(source_revision) > 200 or type(idempotency_key) is not str or not 1 <= len(idempotency_key) <= 200
                or type(note) is not str or len(note) > 500):
            raise WorkflowValidationError("source_revision_review_consent_and_request_key_required")
        values = dict(actor_id=actor_id, case_id=case_id, doc_id=doc_id, citation_url=citation_url, note=note.strip(),
                      source_revision=source_revision.strip(), edition_revision=edition_revision)
        with self._write():
            old = self._conn.execute("SELECT * FROM documentation_contributions WHERE actor_id=? AND request_key=?",
                                     (actor_id, idempotency_key)).fetchone()
            if old and any(old[key] != val for key, val in values.items()):
                raise WorkflowStateError("documentation_request_key_conflict")
            cid = old["contribution_id"] if old else "ca_docq_" + secrets.token_hex(12)
            if not old:
                self._conn.execute("""INSERT INTO documentation_contributions
                    (contribution_id, actor_id, case_id, doc_id, citation_url, note, source_revision,
                     edition_revision, review_consent, request_key, created_at_epoch)
                    VALUES (:cid,:actor_id,:case_id,:doc_id,:citation_url,:note,:source_revision,
                            :edition_revision,1,:key,:ts)""",
                    dict(values, cid=cid, key=idempotency_key, ts=time.time() if now is None else now))
            return {"contribution_id": cid, "case_id": case_id, "doc_id": doc_id, "edition_revision": edition_revision,
                    "source_revision": values["source_revision"], "quarantine_status": old["quarantine_status"]
                    if old else "QUARANTINED_PENDING_REVIEW", "idempotent_replay": bool(old)}

    def list_contributions(self, *, case_id=None):
        with self._lock:
            rows = self._conn.execute("""SELECT * FROM documentation_contributions WHERE (? IS NULL OR case_id=?)
                                         ORDER BY created_at_epoch DESC""", (case_id, case_id))
            return [dict(row) for row in rows]

    def assign_compute(self, *, actor_id, case_id, credits_amount, idempotency_key):
        if not actor_id or case_id not in VALID_CASE_IDS or type(credits_amount) is not int or credits_amount < 1 or not idempotency_key:
            raise WorkflowValidationError("valid_case_amount_and_request_key_required")
        # ComputeAccessService exposes separate debit/session calls, without atomic workload admission and settlement.
        raise WorkflowOwnerUnavailable("governed_compute_settlement_unavailable")

    def run_reddog_analysis(self, *, actor_id, case_id, doc_id=None):
        if not actor_id or case_id not in VALID_CASE_IDS:
            raise WorkflowValidationError("invalid_case")
        if doc_id and case_id not in PUBLIC_EDITIONS_BY_ID.get(doc_id, {}).get("applicable_case_ids", []):
            raise WorkflowValidationError("document_not_applicable")
        raise WorkflowOwnerUnavailable("reddog_analysis_provider_unavailable")

    @staticmethod
    def _proposal_receipt(row, replay=False):
        return {key: row[key] for key in ("proposal_id", "content_sha256", "quarantine_status", "promoted_foundup_id")} | {
            "idempotent_replay": replay}

    def submit_case_proposal(self, *, actor_id, idempotency_key, title, case_subject, summary, source_urls=None, now=None):
        if not actor_id or type(idempotency_key) is not str or not 1 <= len(idempotency_key) <= 200:
            raise WorkflowValidationError("actor_and_request_key_required")
        content, digest = _proposal_content(title, case_subject, summary, [] if source_urls is None else source_urls)
        ts = time.time() if now is None else now
        with self._write():
            row = self._conn.execute("SELECT * FROM proposal_quarantine WHERE actor_id=? AND idempotency_key=?",
                                     (actor_id, idempotency_key)).fetchone()
            if row:
                if (row["submission_sha"] or row["content_sha256"]) != digest:
                    raise WorkflowStateError("proposal_request_key_conflict")
                return self._proposal_receipt(row, replay=True)
            count = self._conn.execute("SELECT COUNT(*) FROM proposal_quarantine WHERE actor_id=?", (actor_id,)).fetchone()[0]
            if count >= MAX_SUBMISSIONS_PER_SUBMITTER:
                raise WorkflowStateError("submitter_rate_limit_exceeded")
            pid = "ca_prop_" + secrets.token_hex(12)
            self._conn.execute("""INSERT INTO proposal_quarantine
                (proposal_id, actor_id, idempotency_key, title, case_subject, summary, content_sha256, submission_sha,
                 source_urls_json, created_at_epoch, updated_at_epoch)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""", (pid, actor_id, idempotency_key, content["title"], content["case_subject"],
                    content["summary"], digest, digest, json.dumps(content["source_urls"]), ts, ts))
            return self._proposal_receipt(self._proposal(pid))

    def _proposal(self, pid):
        row = self._conn.execute("SELECT * FROM proposal_quarantine WHERE proposal_id=?", (pid,)).fetchone()
        if not row:
            raise KeyError("proposal_unknown")
        return row

    def revise_proposal(self, *, actor_id, proposal_id, expected_content_sha256, title, case_subject, summary, source_urls):
        content, digest = _proposal_content(title, case_subject, summary, source_urls)
        with self._write():
            row = self._proposal(proposal_id)
            if row["actor_id"] != actor_id:
                raise KeyError("proposal_unknown")
            if row["quarantine_status"] != "CA_V1_QUARANTINED":
                raise WorkflowStateError("proposal_revision_conflict")
            if row["content_sha256"] == digest:
                return self._proposal_receipt(row, replay=True)
            if row["content_sha256"] != expected_content_sha256:
                raise WorkflowStateError("proposal_revision_conflict")
            self._conn.execute("""UPDATE proposal_quarantine SET title=?, case_subject=?, summary=?, source_urls_json=?,
                content_sha256=?, updated_at_epoch=? WHERE proposal_id=?""", (content["title"], content["case_subject"],
                    content["summary"], json.dumps(content["source_urls"]), digest, time.time(), proposal_id))
            return self._proposal_receipt(self._proposal(proposal_id))

    def approve_and_promote_proposal(self, *, proposal_id, expected_content_sha256, child_foundup_id, now=None):
        if type(child_foundup_id) is not str or not re.fullmatch(r"classaction_[a-z0-9_]{1,80}", child_foundup_id):
            raise WorkflowValidationError("invalid_classaction_child_id")
        with self._write():
            row = self._proposal(proposal_id)
            if row["content_sha256"] != expected_content_sha256:
                raise WorkflowStateError("proposal_revision_conflict")
            if row["promoted_foundup_id"] and row["promoted_foundup_id"] != child_foundup_id:
                raise WorkflowStateError("proposal_child_conflict")
            if self.owners.proposal_reviews is None:
                raise WorkflowOwnerUnavailable("proposal_review_owner_unavailable")
            try:
                record = self.owners.proposal_reviews(proposal_id, expected_content_sha256)
            except (OSError, RuntimeError):
                raise WorkflowOwnerUnavailable("proposal_review_owner_unavailable") from None
            if (type(record) is not QuarantinedProposal or record.proposal_id != proposal_id
                    or record.submitter_id != row["actor_id"] or record.content_sha256 != expected_content_sha256):
                raise WorkflowStateError("current_proposal_review_required")
            try:
                require_promotion_reviews(record)
            except ValueError as exc:
                raise WorkflowStateError(str(exc)) from None
            if self.owners.child_registry is None:
                raise WorkflowOwnerUnavailable("governed_child_registry_unavailable")
            # Genesis owns child creation. Only confirm an existing governed registration for this exact review.
            try:
                child = self.owners.child_registry.get_foundup(child_foundup_id)
            except NotFoundError:
                raise WorkflowStateError("governed_child_registration_pending") from None
            except (OSError, RuntimeError):
                raise WorkflowOwnerUnavailable("governed_child_registry_unavailable") from None
            metadata = getattr(child, "immutable_metadata", None) or {}
            provenance = {"parent_foundup_id": "classaction", "proposal_id": proposal_id, "content_sha256": expected_content_sha256}
            if getattr(child, "foundup_id", None) != child_foundup_id or any(metadata.get(k) != v for k, v in provenance.items()):
                raise WorkflowStateError("governed_child_registration_mismatch")
            replay = bool(row["registry_confirmed"])
            if not replay:
                self._conn.execute("""UPDATE proposal_quarantine SET quarantine_status='PROMOTED', registry_confirmed=1,
                    promoted_foundup_id=?, updated_at_epoch=? WHERE proposal_id=?""",
                    (child_foundup_id, time.time() if now is None else now, proposal_id))
            return self._proposal_receipt(self._proposal(proposal_id), replay)

    @staticmethod
    def _attorney_receipt(row):
        active = row["vetting_status"] == "vetted" and (row["revalidate_epoch"] or 0) > time.time()
        return {"case_id": row["case_id"], "interest_registered": True,
                "vetting_status": "review_required" if row["vetting_status"] == "vetted" and not active else row["vetting_status"],
                "candidate_id": row["candidate_id"] if active and row["endorsement_consent"] else None}

    def register_attorney_interest(self, *, actor_id, case_id, bar_state, firm_domain, endorsement_consent=False, now=None):
        if (not actor_id or case_id not in VALID_CASE_IDS or not bar_state.strip() or not firm_domain.strip()
                or type(endorsement_consent) is not bool):
            raise WorkflowValidationError("valid_interest_and_consent_required")
        state, domain = bar_state.strip().upper(), firm_domain.strip().lower()
        with self._write():
            self._conn.execute("""INSERT INTO attorney_profiles
                (actor_id, case_id, bar_state, firm_domain, endorsement_consent, candidate_id, updated_at_epoch)
                VALUES (?,?,?,?,?,?,?) ON CONFLICT(actor_id,case_id) DO UPDATE SET
                  vetting_status=CASE WHEN bar_state!=excluded.bar_state OR firm_domain!=excluded.firm_domain
                                      THEN 'review_required' ELSE vetting_status END,
                  bar_state=excluded.bar_state, firm_domain=excluded.firm_domain, endorsement_consent=excluded.endorsement_consent,
                  candidate_id=COALESCE(attorney_profiles.candidate_id,excluded.candidate_id), updated_at_epoch=excluded.updated_at_epoch""",
                (actor_id, case_id, state, domain, endorsement_consent, "ca_candidate_" + secrets.token_hex(12),
                 time.time() if now is None else now))
            return self._attorney_receipt(self._attorney(actor_id, case_id))

    def _attorney(self, actor, case):
        row = self._conn.execute("SELECT * FROM attorney_profiles WHERE actor_id=? AND case_id=?", (actor, case)).fetchone()
        if not row:
            raise KeyError("attorney_interest_unknown")
        return row

    def _review_attorney(self, row, ts):
        if self.owners.vetting_packet is None:
            return "review_required", None
        try:
            packet = self.owners.vetting_packet(row["actor_id"], row["case_id"])
            if (type(packet) is not VettingPacket or packet.attorney_id != row["actor_id"] or packet.case_scope != row["case_id"]
                    or packet.identity_record.clerk_requester_handle != row["actor_id"]
                    or packet.firm_record.domain.strip().lower() != row["firm_domain"]
                    or packet.bar_record.jurisdiction.strip().upper() != row["bar_state"]):
                return "review_required", None
            decision = evaluate_vetting_packet(packet)
            if decision.status == "DENIED":
                return "revoked", None
            if not decision.admitted:
                return "review_required", None
            if (packet.identity_record.verified_method != "idp_plus_bar_attestation"
                    or packet.conflict_record.status != "NO_MATCH_FOUND"
                    or not all((packet.bar_record.source, packet.bar_record.bar_number, packet.bar_record.coverage_limits,
                                packet.firm_record.source, packet.conflict_record.docket_scope, packet.conflict_record.coverage_limits))):
                return "review_required", None
            for evidence in (packet.bar_record, packet.firm_record, packet.identity_record, packet.conflict_record):
                stamp = datetime.fromisoformat(evidence.observed_at.replace("Z", "+00:00")).date()
                if stamp > datetime.fromtimestamp(ts, tz=timezone.utc).date():
                    return "review_required", None
            expiry = datetime.fromisoformat(packet.revalidate_after_utc.replace("Z", "+00:00"))
            if expiry.utcoffset() is None or expiry.timestamp() <= ts:
                return "review_required", None
            return "vetted", expiry.timestamp()
        except (AttributeError, TypeError, ValueError, OverflowError, RuntimeError, OSError):
            return "review_required", None

    def set_attorney_vetting_status(self, *, actor_id, case_id, vetting_status, revoked_reason="", now=None):
        if vetting_status not in ("unvetted", "vetted", "revoked"):
            raise WorkflowValidationError("invalid_review_request")
        ts = time.time() if now is None else now
        with self._write():
            row = self._attorney(actor_id, case_id)
            status, expiry = self._review_attorney(row, ts) if vetting_status == "vetted" else (vetting_status, None)
            self._conn.execute("""UPDATE attorney_profiles SET vetting_status=?, revalidate_epoch=?,
                revoked_reason=?, updated_at_epoch=? WHERE actor_id=? AND case_id=?""",
                (status, expiry, revoked_reason if status == "revoked" else None, ts, actor_id, case_id))
            return self._attorney_receipt(self._attorney(actor_id, case_id))

    def check_counsel_workspace_access(self, *, actor_id, case_id):
        if self.owners.vetting_packet is None:
            return False
        with self._lock:
            row = self._conn.execute("""SELECT 1 FROM attorney_profiles WHERE actor_id=? AND case_id=?
                 AND vetting_status='vetted' AND revalidate_epoch>?""", (actor_id, case_id, time.time())).fetchone()
        return bool(row)

    def _eligible_candidates(self, case_id):
        if self.owners.vetting_packet is None:
            return {}
        rows = self._conn.execute("""SELECT candidate_id, firm_domain FROM attorney_profiles WHERE case_id=?
            AND endorsement_consent=1 AND vetting_status='vetted' AND revalidate_epoch>? AND candidate_id IS NOT NULL
            ORDER BY firm_domain, candidate_id""", (case_id, time.time()))
        return {row["candidate_id"]: row["firm_domain"] for row in rows}

    def ballot(self, *, actor_id, case_id):
        if case_id not in VALID_CASE_IDS:
            raise WorkflowValidationError("invalid_case")
        if case_id not in self.electorates:
            raise WorkflowOwnerUnavailable("case_electorate_unavailable")
        if actor_id not in self.electorates[case_id]:
            raise PermissionError("case_electorate_required")
        with self._lock:
            return {"case_id": case_id, "non_binding": True, "candidates": self._eligible_candidates(case_id),
                    "tally": self.get_endorsement_tally(case_id=case_id)}

    def cast_coalition_endorsement(self, *, actor_id, case_id, candidate_id="", withdraw=False, now=None):
        if not actor_id or case_id not in VALID_CASE_IDS or type(withdraw) is not bool:
            raise WorkflowValidationError("valid_actor_case_and_withdrawal_required")
        ts = time.time() if now is None else now
        status, target = ("withdrawn", "") if withdraw else ("active", candidate_id)
        with self._write():
            old = self._conn.execute("SELECT * FROM coalition_endorsements WHERE actor_id=? AND case_id=?", (actor_id, case_id)).fetchone()
            if not (withdraw and old):
                options = self.ballot(actor_id=actor_id, case_id=case_id)["candidates"]
                if not withdraw and (type(target) is not str or target not in options):
                    raise WorkflowValidationError("vetted_consenting_case_candidate_required")
            if not old or old["status"] != status or old["candidate_label"] != target:
                self._conn.execute("""INSERT INTO coalition_endorsements (actor_id,case_id,candidate_label,status,updated_at_epoch)
                    VALUES (?,?,?,?,?) ON CONFLICT(actor_id,case_id) DO UPDATE SET candidate_label=excluded.candidate_label,
                    status=excluded.status, updated_at_epoch=excluded.updated_at_epoch""", (actor_id, case_id, target, status, ts))
                self._conn.execute("INSERT INTO endorsement_events(actor_id,case_id,candidate_id,status,created_epoch) VALUES (?,?,?,?,?)",
                                   (actor_id, case_id, target, status, ts))
            return {"case_id": case_id, "non_binding": True, "status": status, "candidate_id": target or None,
                    "tally": self.get_endorsement_tally(case_id=case_id)}

    def get_endorsement_tally(self, *, case_id):
        with self._lock:
            electorate = self.electorates.get(case_id, frozenset())
            candidates = self._eligible_candidates(case_id)
            votes = self._conn.execute("SELECT actor_id,candidate_label FROM coalition_endorsements WHERE case_id=? AND status='active'", (case_id,))
            counts = {}
            for row in votes:
                candidate = row["candidate_label"]
                if row["actor_id"] in electorate and candidate in candidates:
                    counts[candidate] = counts.get(candidate, 0) + 1
            return {"case_id": case_id, "non_binding": True, "total_votes": sum(counts.values()), "counts": counts}
