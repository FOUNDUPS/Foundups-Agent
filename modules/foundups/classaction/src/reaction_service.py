"""Durable SQLite WAL service for ClassAction 60-second unlisted video reactions.

Provides:
  - Opaque, single-use, TTL-bound AutoPost capture intents with allowlisted return_to
  - Idempotent unlisted reaction attachment (<= 60_000 ms, single-segment, explicit reshare consent)
  - Moderator approval, author withdrawal, and provider-drift delisting
  - Scoped discovery enforcing audience & guest-consent BEFORE SQLite pagination
"""

from __future__ import annotations

import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from modules.foundups.classaction.src.public_editions import PUBLIC_EDITIONS_BY_ID, VALID_CASE_IDS

MAX_REACTION_DURATION_MS = 60_000
DEFAULT_INTENT_TTL_SECONDS = 900

ALLOWED_RETURN_HOSTS = frozenset({
    "play.foundups.com",
    "classaction.foundups.com",
    "foundups.com",
    "localhost",
    "127.0.0.1",
})
ALLOWED_RETURN_PATH_PREFIXES = ("/member/", "/classaction/", "/f/classaction")


def is_allowed_return_url(url: str) -> bool:
    """Validate bounded allowlisted return URL for AutoPost reaction handoff."""
    if not isinstance(url, str) or not url or len(url) > 1024:
        return False
    trimmed = url.strip()
    if trimmed.startswith("/") and not trimmed.startswith("//"):
        parsed = urlparse(trimmed)
        return (
            not parsed.scheme
            and not parsed.netloc
            and any(parsed.path == p or parsed.path.startswith(p) for p in ALLOWED_RETURN_PATH_PREFIXES)
        )
    parsed = urlparse(trimmed)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "http" and host not in ("localhost", "127.0.0.1"):
        return False
    if parsed.scheme not in ("https", "http"):
        return False
    if parsed.username or parsed.password:
        return False
    host_ok = (
        host in ALLOWED_RETURN_HOSTS
        or (host.startswith("foundupscom--") and (host.endswith(".web.app") or host.endswith(".firebaseapp.com")))
    )
    if not host_ok:
        return False
    return any(parsed.path == p or parsed.path.startswith(p) for p in ALLOWED_RETURN_PATH_PREFIXES)


class ReactionValidationError(ValueError):
    """Raised when reaction or intent arguments violate contract constraints."""


class ReactionConflictError(ValueError):
    """Raised on conflicting idempotency reuse or intent ownership/consumption."""


class ClassActionReactionService:
    """Thread-safe SQLite WAL reaction ledger and capture-intent store."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._init_schema()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS reaction_capture_intents (
                intent_token TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                case_id TEXT,
                doc_id TEXT NOT NULL,
                edition_revision TEXT NOT NULL,
                section_anchor TEXT,
                scroll_offset INTEGER NOT NULL DEFAULT 0,
                return_to TEXT NOT NULL,
                created_at_epoch REAL NOT NULL,
                expires_at_epoch REAL NOT NULL,
                consumed_reaction_id TEXT
            );

            CREATE TABLE IF NOT EXISTS classaction_reactions (
                reaction_id TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                intent_token TEXT NOT NULL REFERENCES reaction_capture_intents(intent_token),
                video_id TEXT NOT NULL,
                title TEXT NOT NULL,
                case_id TEXT,
                doc_id TEXT NOT NULL,
                edition_revision TEXT NOT NULL,
                section_anchor TEXT,
                duration_ms INTEGER NOT NULL,
                segment_count INTEGER NOT NULL DEFAULT 1,
                privacy_status TEXT NOT NULL,
                public_playlist INTEGER NOT NULL DEFAULT 0,
                embeddable INTEGER NOT NULL DEFAULT 1,
                link_reshare_consent INTEGER NOT NULL DEFAULT 0,
                audience TEXT NOT NULL DEFAULT 'PUBLIC_APPROVED',
                status TEXT NOT NULL DEFAULT 'pending_review',
                delist_reason TEXT,
                created_at_epoch REAL NOT NULL,
                updated_at_epoch REAL NOT NULL,
                UNIQUE (actor_id, idempotency_key)
            );
            """
        )
        self._conn.commit()

    def create_capture_intent(
        self,
        *,
        actor_id: str,
        doc_id: str,
        case_id: Optional[str] = None,
        edition_revision: Optional[str] = None,
        section_anchor: Optional[str] = None,
        scroll_offset: int = 0,
        return_to: str,
        ttl_seconds: int = DEFAULT_INTENT_TTL_SECONDS,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or not actor_id.strip():
            raise ReactionValidationError("actor_id required")
        edition = PUBLIC_EDITIONS_BY_ID.get(doc_id)
        if edition is None:
            raise ReactionValidationError(f"Unknown doc_id: {doc_id!r}")
        if case_id is not None:
            if case_id not in VALID_CASE_IDS or case_id not in edition["applicable_case_ids"]:
                raise ReactionValidationError(f"case_id {case_id!r} not applicable to {doc_id!r}")
        if section_anchor is not None:
            anchors = [s["section_anchor"] for s in edition["sections"]]
            if section_anchor not in anchors:
                raise ReactionValidationError(f"Unknown section_anchor {section_anchor!r} for {doc_id!r}")
        if not is_allowed_return_url(return_to):
            raise ReactionValidationError("return_to outside allowlist")
        if ttl_seconds <= 0 or ttl_seconds > 3600:
            raise ReactionValidationError("ttl_seconds out of range")

        ts = float(now if now is not None else time.time())
        token = "ca_ri_" + secrets.token_urlsafe(24)
        eff_rev = edition_revision or edition["edition_revision"]
        clean_scroll = max(0, int(scroll_offset))
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO reaction_capture_intents (
                    intent_token, actor_id, case_id, doc_id, edition_revision,
                    section_anchor, scroll_offset, return_to, created_at_epoch, expires_at_epoch
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    token,
                    actor_id.strip(),
                    case_id,
                    doc_id,
                    eff_rev,
                    section_anchor,
                    clean_scroll,
                    return_to.strip(),
                    ts,
                    ts + ttl_seconds,
                ),
            )
            self._conn.commit()
        return {
            "intent_token": token,
            "actor_id": actor_id.strip(),
            "case_id": case_id,
            "doc_id": doc_id,
            "edition_revision": eff_rev,
            "section_anchor": section_anchor,
            "scroll_offset": clean_scroll,
            "return_to": return_to.strip(),
            "expires_at_epoch": ts + ttl_seconds,
        }

    def attach_reaction(
        self,
        *,
        actor_id: str,
        idempotency_key: str,
        intent_token: str,
        video_id: str,
        duration_ms: int,
        segment_count: int = 1,
        privacy_status: str = "unlisted",
        public_playlist: bool = False,
        embeddable: bool = True,
        link_reshare_consent: bool = False,
        title: str = "",
        audience: str = "PUBLIC_APPROVED",
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or not idempotency_key or not intent_token or not video_id:
            raise ReactionValidationError("actor_id, idempotency_key, intent_token, and video_id are required")
        if link_reshare_consent is not True:
            raise ReactionValidationError("Explicit YouTube unlisted link-reshare consent is required")
        if duration_ms <= 0 or duration_ms > MAX_REACTION_DURATION_MS:
            raise ReactionValidationError("Reaction duration must be 1..60000 ms")
        if segment_count != 1:
            raise ReactionValidationError("ClassAction reactions must be single-segment")
        if privacy_status != "unlisted":
            raise ReactionValidationError("Reaction privacy_status must be unlisted")
        if public_playlist is not False:
            raise ReactionValidationError("Reaction must not join a public playlist")
        if embeddable is not True:
            raise ReactionValidationError("Reaction must be embeddable")
        if audience not in ("PUBLIC_APPROVED", "MEMBER_ONLY", "COUNSEL_ONLY"):
            raise ReactionValidationError(f"Invalid audience: {audience!r}")

        ts = float(now if now is not None else time.time())
        with self._lock:
            existing = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE actor_id = ? AND idempotency_key = ?",
                (actor_id, idempotency_key),
            ).fetchone()
            if existing is not None:
                if existing["intent_token"] != intent_token or existing["video_id"] != video_id:
                    raise ReactionConflictError("idempotency_key reused with different payload")
                out = self._row_to_dict(existing)
                out["idempotent_replay"] = True
                return out

            intent = self._conn.execute(
                "SELECT * FROM reaction_capture_intents WHERE intent_token = ?",
                (intent_token,),
            ).fetchone()
            if intent is None:
                raise ReactionValidationError("Unknown capture intent")
            if intent["actor_id"] != actor_id:
                raise ReactionConflictError("Capture intent belongs to a different actor")
            if ts > float(intent["expires_at_epoch"]):
                raise ReactionValidationError("Capture intent expired")
            if intent["consumed_reaction_id"] is not None:
                raise ReactionConflictError("Capture intent already consumed")

            reaction_id = "ca_rx_" + secrets.token_hex(10)
            eff_title = (title or "").strip() or f"60s Unlisted Reaction on {intent['doc_id']}"
            self._conn.execute(
                """
                INSERT INTO classaction_reactions (
                    reaction_id, actor_id, idempotency_key, intent_token, video_id, title,
                    case_id, doc_id, edition_revision, section_anchor, duration_ms, segment_count,
                    privacy_status, public_playlist, embeddable, link_reshare_consent,
                    audience, status, created_at_epoch, updated_at_epoch
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_review', ?, ?)
                """,
                (
                    reaction_id,
                    actor_id,
                    idempotency_key,
                    intent_token,
                    video_id,
                    eff_title,
                    intent["case_id"],
                    intent["doc_id"],
                    intent["edition_revision"],
                    intent["section_anchor"],
                    int(duration_ms),
                    1,
                    "unlisted",
                    0,
                    1,
                    1,
                    audience,
                    ts,
                    ts,
                ),
            )
            self._conn.execute(
                "UPDATE reaction_capture_intents SET consumed_reaction_id = ? WHERE intent_token = ?",
                (reaction_id, intent_token),
            )
            self._conn.commit()
            created = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            out = self._row_to_dict(created)
            out["idempotent_replay"] = False
            return out

    def moderate_reaction(
        self,
        *,
        reaction_id: str,
        decision: str,
        reason: str = "",
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        status_map = {"approve": "approved", "reject": "rejected", "delist": "delisted"}
        new_status = status_map.get(decision)
        if new_status is None:
            raise ReactionValidationError(f"Unsupported moderation decision: {decision!r}")
        ts = float(now if now is not None else time.time())
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Reaction not found: {reaction_id!r}")
            self._conn.execute(
                "UPDATE classaction_reactions SET status = ?, delist_reason = ?, updated_at_epoch = ? WHERE reaction_id = ?",
                (new_status, reason or None, ts, reaction_id),
            )
            self._conn.commit()
            updated = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            return self._row_to_dict(updated)

    def withdraw_reaction(self, *, actor_id: str, reaction_id: str, now: Optional[float] = None) -> Dict[str, Any]:
        ts = float(now if now is not None else time.time())
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Reaction not found: {reaction_id!r}")
            if row["actor_id"] != actor_id:
                raise ReactionConflictError("Only the reaction author may withdraw")
            self._conn.execute(
                "UPDATE classaction_reactions SET status = 'withdrawn', delist_reason = 'author_withdrawn', updated_at_epoch = ? WHERE reaction_id = ?",
                (ts, reaction_id),
            )
            self._conn.commit()
            updated = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            return self._row_to_dict(updated)

    def sync_provider_status(
        self,
        *,
        reaction_id: str,
        provider_privacy_status: str = "unlisted",
        exists: bool = True,
        embeddable: bool = True,
        in_public_playlist: bool = False,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        ts = float(now if now is not None else time.time())
        drift_reason: Optional[str] = None
        if not exists:
            drift_reason = "provider_removed"
        elif provider_privacy_status != "unlisted":
            drift_reason = "privacy_drift"
        elif in_public_playlist:
            drift_reason = "public_playlist_drift"
        elif not embeddable:
            drift_reason = "embed_disabled"

        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Reaction not found: {reaction_id!r}")
            if drift_reason is not None:
                self._conn.execute(
                    """
                    UPDATE classaction_reactions
                    SET status = 'delisted',
                        delist_reason = ?,
                        privacy_status = ?,
                        public_playlist = ?,
                        embeddable = ?,
                        updated_at_epoch = ?
                    WHERE reaction_id = ?
                    """,
                    (
                        drift_reason,
                        provider_privacy_status,
                        1 if in_public_playlist else 0,
                        1 if embeddable else 0,
                        ts,
                        reaction_id,
                    ),
                )
                self._conn.commit()
            updated = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            return self._row_to_dict(updated)

    def query_discoverable_reactions(
        self,
        *,
        case_id: Optional[str] = None,
        doc_id: Optional[str] = None,
        edition_revision: Optional[str] = None,
        viewer_role: str = "guest",
        guest_consent: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        if viewer_role not in ("guest", "member", "counsel"):
            raise ReactionValidationError(f"Invalid viewer_role: {viewer_role!r}")
        if case_id is not None and case_id not in VALID_CASE_IDS:
            raise ReactionValidationError(f"Unknown case_id: {case_id!r}")
        if doc_id is not None and doc_id not in PUBLIC_EDITIONS_BY_ID:
            raise ReactionValidationError(f"Unknown doc_id: {doc_id!r}")
        if case_id is None and doc_id is None:
            raise ReactionValidationError("Scoped query requires case_id or doc_id")

        if viewer_role == "guest":
            if not guest_consent:
                return {"items": [], "total_eligible": 0, "consent_required": True, "empty": True}
            allowed_audiences = ("PUBLIC_APPROVED",)
        elif viewer_role == "member":
            allowed_audiences = ("PUBLIC_APPROVED", "MEMBER_ONLY")
        else:
            allowed_audiences = ("PUBLIC_APPROVED", "MEMBER_ONLY", "COUNSEL_ONLY")

        clauses = [
            "status = 'approved'",
            "privacy_status = 'unlisted'",
            "public_playlist = 0",
            "embeddable = 1",
            "link_reshare_consent = 1",
            f"audience IN ({','.join('?' for _ in allowed_audiences)})",
        ]
        params: List[Any] = list(allowed_audiences)
        if case_id is not None:
            clauses.append("case_id = ?")
            params.append(case_id)
        if doc_id is not None:
            clauses.append("doc_id = ?")
            params.append(doc_id)
        if edition_revision is not None:
            clauses.append("edition_revision = ?")
            params.append(edition_revision)

        where_sql = " AND ".join(clauses)
        safe_limit = max(1, min(int(limit), 100))
        safe_offset = max(0, int(offset))

        with self._lock:
            total = int(
                self._conn.execute(
                    f"SELECT COUNT(*) FROM classaction_reactions WHERE {where_sql}",
                    tuple(params),
                ).fetchone()[0]
            )
            rows = self._conn.execute(
                f"SELECT * FROM classaction_reactions WHERE {where_sql} ORDER BY created_at_epoch DESC LIMIT ? OFFSET ?",
                tuple(params + [safe_limit, safe_offset]),
            ).fetchall()
        items = [self._row_to_dict(r) for r in rows]
        return {
            "items": items,
            "total_eligible": total,
            "consent_required": False,
            "empty": len(items) == 0,
        }

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "reaction_id": row["reaction_id"],
            "actor_id": row["actor_id"],
            "idempotency_key": row["idempotency_key"],
            "intent_token": row["intent_token"],
            "video_id": row["video_id"],
            "title": row["title"],
            "case_id": row["case_id"],
            "doc_id": row["doc_id"],
            "edition_revision": row["edition_revision"],
            "section_anchor": row["section_anchor"],
            "duration_ms": row["duration_ms"],
            "segment_count": row["segment_count"],
            "privacy_status": row["privacy_status"],
            "public_playlist": bool(row["public_playlist"]),
            "embeddable": bool(row["embeddable"]),
            "link_reshare_consent": bool(row["link_reshare_consent"]),
            "audience": row["audience"],
            "status": row["status"],
            "delist_reason": row["delist_reason"],
            "created_at_epoch": row["created_at_epoch"],
            "updated_at_epoch": row["updated_at_epoch"],
        }


__all__ = [
    "ClassActionReactionService",
    "MAX_REACTION_DURATION_MS",
    "ReactionConflictError",
    "ReactionValidationError",
    "is_allowed_return_url",
]
