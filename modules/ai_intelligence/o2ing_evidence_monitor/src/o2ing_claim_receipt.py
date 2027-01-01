# -*- coding: utf-8 -*-
"""Narrow `O2ing` Claim -> Evidence -> Independent Review -> Verified Receipt Ledger.

Pairs Python orchestration, SQLite/JSONL store inspection, and OpenSSL SHA-256 hashing
with the `Blood v0.0.26` Pilot #9 formal transition kernel (`yt_dae_o2ing_claim_transition_packed`).
Guarantees fail-closed epistemic promotion: an `O2ing` claim cannot mint a
`o2ing_verified_receipt.v1` without bound hash-chained evidence AND an independent,
non-expired `APPROVE` review (`reviewer != author`).

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 71: Cryptographic SHA-256 stays in audited host Python `hashlib` (OpenSSL);
            Blood executes pure zero-import transition verification.
  - WSP 97: Blocks ungrounded causal claims and self-certification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import re
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
    evaluate_o2ing_claim_transition_live,
)

from .o2ing_sidecar_storage import O2ingSidecarStore

VERIFIED_RECEIPT_SCHEMA = "o2ing_verified_receipt.v1"

O2ING_CLAIM_DRAFT = 0
O2ING_CLAIM_EVIDENCE_BOUND = 1
O2ING_CLAIM_UNDER_REVIEW = 2
O2ING_CLAIM_VERIFIED_RECEIPT = 3
O2ING_CLAIM_REJECTED = 4
O2ING_CLAIM_REVOKED = 5

O2ING_ACT_BIND_EVIDENCE = 1
O2ING_ACT_SUBMIT_REVIEW = 2
O2ING_ACT_RECORD_REVIEW = 3
O2ING_ACT_REVOKE = 4

O2ING_REVIEW_NONE = 0
O2ING_REVIEW_APPROVE = 1
O2ING_REVIEW_REJECT = 2

CLAIM_STATE_NAMES: Dict[int, str] = {
    0: "DRAFT",
    1: "EVIDENCE_BOUND",
    2: "UNDER_REVIEW",
    3: "VERIFIED_RECEIPT",
    4: "REJECTED",
    5: "REVOKED",
}

CLAIM_REASON_NAMES: Dict[int, str] = {
    0: "OK",
    1: "MISSING_EVIDENCE",
    2: "BROKEN_HASH_CHAIN",
    3: "UNGROUNDED_CAUSAL_CLAIM",
    4: "MISSING_REVIEW",
    5: "SELF_REVIEW_FORBIDDEN",
    6: "REVIEW_REJECTED",
    7: "STALE_OR_EXPIRED_REVIEW",
    8: "TERMINAL_REVOKED",
    9: "ILLEGAL_TRANSITION",
}

_CAUSAL_OVERCLAIM_RE = re.compile(
    r"\b(?:caused\s+by|caused\s+the|proves?\s+that|due\s+to\s+hidden|because\s+of\s+packet)\b",
    re.IGNORECASE,
)


def actor_id_u32(actor_label: str) -> int:
    """Deterministically map a non-empty actor identifier to `1..0xFFFFFFFF` (`0` if empty)."""
    norm = str(actor_label or "").strip().lower()
    if not norm:
        return 0
    raw = int.from_bytes(hashlib.sha256(norm.encode("utf-8")).digest()[:4], "big")
    return raw if raw != 0 else 1


def evidence_digest_tag_u32(event_hashes: Sequence[str]) -> Tuple[str, int]:
    """Compute OpenSSL SHA-256 over bound `event_sha256` entries plus a non-zero `u32` kernel tag."""
    cleaned = [str(h).strip().lower() for h in event_hashes if str(h).strip()]
    if not cleaned:
        return ("", 0)
    joined = "|".join(cleaned).encode("utf-8")
    digest_hex = hashlib.sha256(joined).hexdigest()
    tag = int(digest_hex[:8], 16)
    return (digest_hex, tag if tag != 0 else 1)


def contains_ungrounded_causal_claim(statement: str, *, correlated_evidence: bool = False) -> bool:
    """Flag causal assertions when recorded timestamp correlation threshold was not met."""
    if correlated_evidence:
        return False
    return bool(_CAUSAL_OVERCLAIM_RE.search(str(statement or "")))


@dataclass
class O2ingClaimRecord:
    """Mutable orchestration envelope around an immutable Blood-verified claim lifecycle."""

    claim_id: str
    session_id: str
    author: str
    statement: str
    claim_ts_ms: int
    correlated_evidence: bool = False
    state_code: int = O2ING_CLAIM_DRAFT
    last_reason_code: int = 0
    bound_event_ids: List[str] = field(default_factory=list)
    evidence_bundle_sha256: str = ""
    evidence_digest_tag: int = 0
    reviewer: str = ""
    review_decision: int = O2ING_REVIEW_NONE
    review_ts_ms: int = 0
    review_notes: str = ""
    verified_receipt: Optional[Dict[str, Any]] = None

    @property
    def state_name(self) -> str:
        return CLAIM_STATE_NAMES.get(self.state_code, f"UNKNOWN_{self.state_code}")

    @property
    def reason_name(self) -> str:
        return CLAIM_REASON_NAMES.get(self.last_reason_code, f"UNKNOWN_{self.last_reason_code}")


class O2ingClaimLedger:
    """Evidence-bound claim, independent review, and verified receipt manager for an `O2ing` store."""

    def __init__(self, store: O2ingSidecarStore, *, backend: str = "auto") -> None:
        self.store = store
        self.backend = backend
        self._claims: Dict[str, O2ingClaimRecord] = {}

    def get_claim(self, claim_id: str) -> O2ingClaimRecord:
        if claim_id not in self._claims:
            raise KeyError(f"Unknown claim_id: {claim_id!r}")
        return self._claims[claim_id]

    def create_claim(
        self,
        *,
        claim_id: str,
        author: str,
        statement: str,
        correlated_evidence: bool = False,
        claim_ts_ms: Optional[int] = None,
    ) -> O2ingClaimRecord:
        cid = str(claim_id or "").strip()
        if not cid:
            raise ValueError("claim_id must be non-empty")
        if cid in self._claims:
            raise ValueError(f"Duplicate claim_id: {cid!r}")
        ts = int(time.time() * 1000) if claim_ts_ms is None else int(claim_ts_ms)
        rec = O2ingClaimRecord(
            claim_id=cid,
            session_id=self.store.session_id,
            author=str(author or "").strip(),
            statement=str(statement or "").strip(),
            claim_ts_ms=ts,
            correlated_evidence=bool(correlated_evidence),
        )
        self._claims[cid] = rec
        return rec

    def _inspect_bound_evidence(self, event_ids: Sequence[str]) -> Tuple[int, str, int, bool, str]:
        """Resolve `event_ids` against `O2ingSidecarStore` and check unbroken SHA-256 hash chain."""
        integrity = self.store.verify_integrity()
        chain_ok = bool(integrity.get("ok"))
        head_sha = str(integrity.get("head_sha256") or "")
        wanted = [str(eid).strip() for eid in event_ids if str(eid).strip()]
        if not wanted:
            return (0, "", 0, chain_ok, head_sha)
        by_id = {str(ev["event_id"]): str(ev["event_sha256"]) for ev in self.store.list_events()}
        if any(eid not in by_id for eid in wanted):
            return (0, "", 0, chain_ok, head_sha)
        hashes = [by_id[eid] for eid in wanted]
        bundle_sha, tag = evidence_digest_tag_u32(hashes)
        return (len(hashes), bundle_sha, tag, chain_ok, head_sha)

    def bind_evidence(
        self,
        claim_id: str,
        *,
        event_ids: Sequence[str],
        now_ts_ms: Optional[int] = None,
    ) -> Dict[str, Any]:
        rec = self.get_claim(claim_id)
        now_ms = int(time.time() * 1000) if now_ts_ms is None else int(now_ts_ms)
        ev_count, bundle_sha, ev_tag, chain_ok, _ = self._inspect_bound_evidence(event_ids)
        ungrounded = contains_ungrounded_causal_claim(
            rec.statement, correlated_evidence=rec.correlated_evidence
        )
        flags = (1 if chain_ok else 0) | (2 if ungrounded else 0)
        next_st, reason, issued, tag = evaluate_o2ing_claim_transition_live(
            current_state=rec.state_code,
            action=O2ING_ACT_BIND_EVIDENCE,
            author_id=actor_id_u32(rec.author),
            reviewer_id=0,
            evidence_count=ev_count,
            evidence_digest_tag=ev_tag,
            flags=flags,
            review_decision=O2ING_REVIEW_NONE,
            claim_ts_ms=rec.claim_ts_ms,
            review_ts_ms=0,
            now_ts_ms=now_ms,
            max_review_ttl_ms=86_400_000,
            backend=self.backend,
        )
        rec.state_code = next_st
        rec.last_reason_code = reason
        if next_st == O2ING_CLAIM_EVIDENCE_BOUND:
            rec.bound_event_ids = [str(eid).strip() for eid in event_ids if str(eid).strip()]
            rec.evidence_bundle_sha256 = bundle_sha
            rec.evidence_digest_tag = ev_tag
        else:
            rec.verified_receipt = None
        return {
            "claim_id": rec.claim_id,
            "state": rec.state_name,
            "reason": rec.reason_name,
            "receipt_issued": bool(issued),
            "commitment_tag": tag,
        }

    def submit_for_review(self, claim_id: str, *, now_ts_ms: Optional[int] = None) -> Dict[str, Any]:
        rec = self.get_claim(claim_id)
        now_ms = int(time.time() * 1000) if now_ts_ms is None else int(now_ts_ms)
        ev_count, _, ev_tag, chain_ok, _ = self._inspect_bound_evidence(rec.bound_event_ids)
        ungrounded = contains_ungrounded_causal_claim(
            rec.statement, correlated_evidence=rec.correlated_evidence
        )
        flags = (1 if chain_ok else 0) | (2 if ungrounded else 0)
        next_st, reason, issued, tag = evaluate_o2ing_claim_transition_live(
            current_state=rec.state_code,
            action=O2ING_ACT_SUBMIT_REVIEW,
            author_id=actor_id_u32(rec.author),
            reviewer_id=0,
            evidence_count=ev_count,
            evidence_digest_tag=ev_tag,
            flags=flags,
            review_decision=O2ING_REVIEW_NONE,
            claim_ts_ms=rec.claim_ts_ms,
            review_ts_ms=0,
            now_ts_ms=now_ms,
            max_review_ttl_ms=86_400_000,
            backend=self.backend,
        )
        rec.state_code = next_st
        rec.last_reason_code = reason
        return {
            "claim_id": rec.claim_id,
            "state": rec.state_name,
            "reason": rec.reason_name,
            "receipt_issued": bool(issued),
            "commitment_tag": tag,
        }

    def record_review(
        self,
        claim_id: str,
        *,
        reviewer: str,
        decision: str,
        review_notes: str = "",
        review_ts_ms: Optional[int] = None,
        now_ts_ms: Optional[int] = None,
        max_review_ttl_ms: int = 86_400_000,
    ) -> Dict[str, Any]:
        rec = self.get_claim(claim_id)
        rev_ms = int(time.time() * 1000) if review_ts_ms is None else int(review_ts_ms)
        now_ms = rev_ms if now_ts_ms is None else int(now_ts_ms)
        dec_norm = str(decision or "").strip().upper()
        dec_code = (
            O2ING_REVIEW_APPROVE
            if dec_norm == "APPROVE"
            else (O2ING_REVIEW_REJECT if dec_norm == "REJECT" else O2ING_REVIEW_NONE)
        )
        ev_count, bundle_sha, ev_tag, chain_ok, store_head_sha = self._inspect_bound_evidence(
            rec.bound_event_ids
        )
        ungrounded = contains_ungrounded_causal_claim(
            rec.statement, correlated_evidence=rec.correlated_evidence
        )
        flags = (1 if chain_ok else 0) | (2 if ungrounded else 0)
        next_st, reason, issued, commitment_tag = evaluate_o2ing_claim_transition_live(
            current_state=rec.state_code,
            action=O2ING_ACT_RECORD_REVIEW,
            author_id=actor_id_u32(rec.author),
            reviewer_id=actor_id_u32(reviewer),
            evidence_count=ev_count,
            evidence_digest_tag=ev_tag,
            flags=flags,
            review_decision=dec_code,
            claim_ts_ms=rec.claim_ts_ms,
            review_ts_ms=rev_ms,
            now_ts_ms=now_ms,
            max_review_ttl_ms=max_review_ttl_ms,
            backend=self.backend,
        )
        rec.state_code = next_st
        rec.last_reason_code = reason
        rec.reviewer = str(reviewer or "").strip()
        rec.review_decision = dec_code
        rec.review_ts_ms = rev_ms
        rec.review_notes = str(review_notes or "").strip()

        if next_st == O2ING_CLAIM_VERIFIED_RECEIPT and issued == 1 and commitment_tag != 0:
            body = {
                "schema": VERIFIED_RECEIPT_SCHEMA,
                "session_id": rec.session_id,
                "claim_id": rec.claim_id,
                "author": rec.author,
                "reviewer": rec.reviewer,
                "statement": rec.statement,
                "bound_event_ids": list(rec.bound_event_ids),
                "evidence_count": ev_count,
                "evidence_bundle_sha256": bundle_sha,
                "store_head_sha256": store_head_sha,
                "claim_ts_ms": rec.claim_ts_ms,
                "review_ts_ms": rev_ms,
                "verified_at_utc_ms": now_ms,
                "blood_commitment_tag": commitment_tag,
                "review_notes": rec.review_notes,
            }
            canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            body["receipt_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            rec.verified_receipt = body
        else:
            rec.verified_receipt = None

        return {
            "claim_id": rec.claim_id,
            "state": rec.state_name,
            "reason": rec.reason_name,
            "receipt_issued": bool(rec.verified_receipt is not None),
            "commitment_tag": commitment_tag,
            "receipt": rec.verified_receipt,
        }

    def revoke_claim(
        self,
        claim_id: str,
        *,
        reason_note: str = "",
        now_ts_ms: Optional[int] = None,
    ) -> Dict[str, Any]:
        rec = self.get_claim(claim_id)
        now_ms = int(time.time() * 1000) if now_ts_ms is None else int(now_ts_ms)
        next_st, reason, _, _ = evaluate_o2ing_claim_transition_live(
            current_state=rec.state_code,
            action=O2ING_ACT_REVOKE,
            author_id=actor_id_u32(rec.author),
            reviewer_id=actor_id_u32(rec.reviewer),
            evidence_count=len(rec.bound_event_ids),
            evidence_digest_tag=rec.evidence_digest_tag,
            flags=1,
            review_decision=rec.review_decision,
            claim_ts_ms=rec.claim_ts_ms,
            review_ts_ms=rec.review_ts_ms,
            now_ts_ms=now_ms,
            max_review_ttl_ms=86_400_000,
            backend=self.backend,
        )
        rec.state_code = next_st
        rec.last_reason_code = reason
        rec.review_notes = str(reason_note or rec.review_notes).strip()
        rec.verified_receipt = None
        return {
            "claim_id": rec.claim_id,
            "state": rec.state_name,
            "reason": rec.reason_name,
            "receipt_issued": False,
        }
