"""Durable SQLite WAL service for ClassAction 60-second unlisted video reactions.

Provides:
  - Opaque, single-use, TTL-bound AutoPost capture intents with allowlisted return_to
  - Idempotent unlisted reaction attachment (<= 60_000 ms, single-segment, explicit reshare consent)
  - Moderator approval, author withdrawal, and provider-drift delisting
  - Scoped discovery enforcing audience & guest-consent BEFORE SQLite pagination
"""

from __future__ import annotations

import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl, unquote, urlsplit

from modules.foundups.classaction.src.public_editions import PUBLIC_EDITIONS_BY_ID, VALID_CASE_IDS
from modules.foundups.classaction.src.reaction_provider import VideoObservation

MAX_REACTION_DURATION_MS = 60_000
DEFAULT_INTENT_TTL_SECONDS = 900
PROVIDER_OBSERVATION_MAX_AGE = 24 * 60 * 60

ALLOWED_RETURN_HOSTS = frozenset({
    "play.foundups.com",
    "classaction.foundups.com",
    "foundups.com",
    "localhost",
    "127.0.0.1",
})
_PREVIEW_HOST = re.compile(r"foundupscom--classaction-[a-z0-9-]+\.(?:web\.app|firebaseapp\.com)")
_SENSITIVE_RETURN_PARAMETERS = frozenset({"token", "access_token", "id_token", "session", "bearer", "secret",
                                          "authorization", "reaction_intent", "intent_token", "email"})


def is_allowed_return_url(url: str) -> bool:
    """Validate bounded allowlisted return URL for AutoPost reaction handoff."""
    if type(url) is not str or not url or len(url) > 1024 or url != url.strip():
        return False
    if "\\" in url or any(ord(c) < 32 or ord(c) == 127 for c in url):
        return False
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower()
        port = parsed.port
    except ValueError:
        return False
    if parsed.scheme or parsed.netloc:
        local = host in ("localhost", "127.0.0.1")
        if (not host or parsed.username is not None or parsed.password is not None
                or not (host in ALLOWED_RETURN_HOSTS or _PREVIEW_HOST.fullmatch(host))
                or not (parsed.scheme == "https" or (local and parsed.scheme == "http"))
                or (port not in (443, None) and not local)):
            return False
    elif not url.startswith("/") or url.startswith("//"):
        return False
    if (parsed.path != unquote(parsed.path) or any(part in (".", "..") for part in parsed.path.split("/"))
            or any(key.lower() in _SENSITIVE_RETURN_PARAMETERS for key, _ in parse_qsl(parsed.query))):
        return False
    return (parsed.path in ("/member/", "/member", "/member/index.html", "/f/classaction", "/f/classaction/app")
            or parsed.path.startswith("/classaction/"))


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
        # Existing uploads predate explicit guest consent and provider observation.
        with self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            columns = {row[1] for row in self._conn.execute("PRAGMA table_info(classaction_reactions)")}
            if "guest_viewing_consent" not in columns:
                self._conn.execute("ALTER TABLE classaction_reactions ADD COLUMN guest_viewing_consent INTEGER NOT NULL DEFAULT 0")
            if "provider_verified_at" not in columns:
                self._conn.execute("ALTER TABLE classaction_reactions ADD COLUMN provider_verified_at REAL")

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
        if edition_revision is not None and edition_revision != edition["edition_revision"]:
            raise ReactionValidationError("edition_revision is no longer current")
        eff_rev = edition["edition_revision"]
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
        audience: str = "MEMBER_ONLY",
        guest_viewing_consent: bool = False,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not actor_id or not idempotency_key or not intent_token or not video_id:
            raise ReactionValidationError("actor_id, idempotency_key, intent_token, and video_id are required")
        if not isinstance(intent_token, str):
            raise ReactionValidationError("Invalid capture intent")
        if link_reshare_consent is not True:
            raise ReactionValidationError("Explicit YouTube unlisted link-reshare consent is required")
        if type(duration_ms) is not int or duration_ms <= 0 or duration_ms > MAX_REACTION_DURATION_MS:
            raise ReactionValidationError("Reaction duration must be 1..60000 ms")
        if type(segment_count) is not int or segment_count != 1:
            raise ReactionValidationError("ClassAction reactions must be single-segment")
        if privacy_status != "unlisted":
            raise ReactionValidationError("Reaction privacy_status must be unlisted")
        if public_playlist is not False:
            raise ReactionValidationError("Reaction must not join a public playlist")
        if embeddable is not True:
            raise ReactionValidationError("Reaction must be embeddable")
        if audience not in ("PUBLIC_APPROVED", "MEMBER_ONLY"):
            raise ReactionValidationError("Invalid audience for unlisted video")
        if type(guest_viewing_consent) is not bool or guest_viewing_consent != (audience == "PUBLIC_APPROVED"):
            raise ReactionValidationError("Guest viewing requires explicit audience consent")
        if not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise ReactionValidationError("Invalid YouTube video ID")
        if type(idempotency_key) is not str or not 1 <= len(idempotency_key) <= 200 or type(title) is not str or len(title) > 200:
            raise ReactionValidationError("Invalid attachment metadata")

        ts = float(now if now is not None else time.time())
        with self._lock, self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            intent = self._conn.execute(
                "SELECT * FROM reaction_capture_intents WHERE intent_token = ?",
                (intent_token,),
            ).fetchone()
            if intent is None:
                raise ReactionValidationError("Unknown capture intent")
            if intent["actor_id"] != actor_id:
                raise ReactionConflictError("Capture intent belongs to a different actor")
            eff_title = title.strip() or f"60s Unlisted Reaction on {intent['doc_id']}"
            existing = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE actor_id = ? AND idempotency_key = ?",
                (actor_id, idempotency_key),
            ).fetchone()
            if existing is not None:
                if (existing["intent_token"] != intent_token or existing["video_id"] != video_id
                        or existing["duration_ms"] != duration_ms or existing["title"] != eff_title
                        or existing["audience"] != audience or bool(existing["guest_viewing_consent"]) != guest_viewing_consent):
                    raise ReactionConflictError("idempotency_key reused with different payload")
                out = self._row_to_dict(existing)
                out["idempotent_replay"] = True
                return out

            if ts > float(intent["expires_at_epoch"]):
                raise ReactionValidationError("Capture intent expired")
            if intent["consumed_reaction_id"] is not None:
                raise ReactionConflictError("Capture intent already consumed")

            reaction_id = "ca_rx_" + secrets.token_hex(10)
            self._conn.execute(
                """
                INSERT INTO classaction_reactions (
                    reaction_id, actor_id, idempotency_key, intent_token, video_id, title,
                    case_id, doc_id, edition_revision, section_anchor, duration_ms, segment_count,
                    privacy_status, public_playlist, embeddable, link_reshare_consent,
                    audience, guest_viewing_consent, status, created_at_epoch, updated_at_epoch
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_review', ?, ?)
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
                    int(guest_viewing_consent),
                    ts,
                    ts,
                ),
            )
            self._conn.execute(
                "UPDATE reaction_capture_intents SET consumed_reaction_id = ? WHERE intent_token = ?",
                (reaction_id, intent_token),
            )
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
        with self._lock, self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            row = self._conn.execute(
                "SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                (reaction_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Reaction not found: {reaction_id!r}")
            if row["status"] == "withdrawn":
                raise ReactionConflictError("withdrawn_reaction")
            if decision == "approve" and (
                row["provider_verified_at"] is None
                or row["provider_verified_at"] < ts - PROVIDER_OBSERVATION_MAX_AGE
                or (row["audience"] == "PUBLIC_APPROVED" and not row["guest_viewing_consent"])
                or row["audience"] not in ("PUBLIC_APPROVED", "MEMBER_ONLY")
            ):
                raise ReactionConflictError("publication_evidence_required")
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

    def provider_target(self, reaction_id: str) -> str:
        with self._lock:
            row = self._conn.execute("SELECT video_id FROM classaction_reactions WHERE reaction_id = ?",
                                     (reaction_id,)).fetchone()
        if row is None:
            raise KeyError("Reaction not found")
        return row["video_id"]

    def record_provider_observation(self, reaction_id: str, observation: VideoObservation,
                                    in_public_playlist: bool) -> Dict[str, Any]:
        """Only a server provider read and an operator's playlist review can qualify a clip."""
        with self._lock, self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            row = self._conn.execute("SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                                     (reaction_id,)).fetchone()
            if row is None:
                raise KeyError("Reaction not found")
            if row["status"] == "withdrawn":
                raise ReactionConflictError("withdrawn_reaction")
            eligible = (observation.exists and observation.privacy == "unlisted" and observation.embeddable
                        and observation.processed and 0 < observation.duration_ms <= MAX_REACTION_DURATION_MS
                        and abs(row["duration_ms"] - observation.duration_ms) < 1000 and in_public_playlist is False)
            ts = time.time()
            self._conn.execute(
                """UPDATE classaction_reactions SET provider_verified_at = ?, privacy_status = ?, embeddable = ?,
                   public_playlist = ?, status = ?, delist_reason = ?, updated_at_epoch = ? WHERE reaction_id = ?""",
                (ts if eligible else None, observation.privacy, int(observation.embeddable), int(in_public_playlist),
                 row["status"] if eligible else "delisted", row["delist_reason"] if eligible else "provider_ineligible",
                 ts, reaction_id),
            )
            updated = self._conn.execute("SELECT * FROM classaction_reactions WHERE reaction_id = ?",
                                         (reaction_id,)).fetchone()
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
                    SET status = CASE WHEN status = 'withdrawn' THEN status ELSE 'delisted' END,
                        provider_verified_at = NULL,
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
        foundup_id: Optional[str] = None,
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
        if foundup_id not in (None, "classaction"):
            raise ReactionValidationError("Unknown reaction FoundUp")
        if case_id is None and doc_id is None and foundup_id is None:
            raise ReactionValidationError("Scoped query requires foundup_id, case_id or doc_id")

        if viewer_role == "guest":
            if not guest_consent:
                return {"items": [], "total_eligible": 0, "consent_required": True, "empty": True}
            allowed_audiences = ("PUBLIC_APPROVED",)
        elif viewer_role == "member":
            allowed_audiences = ("PUBLIC_APPROVED", "MEMBER_ONLY")
        else:
            allowed_audiences = ("PUBLIC_APPROVED", "MEMBER_ONLY")

        clauses = [
            "status = 'approved'",
            "privacy_status = 'unlisted'",
            "public_playlist = 0",
            "embeddable = 1",
            "link_reshare_consent = 1",
            "(audience != 'PUBLIC_APPROVED' OR guest_viewing_consent = 1)",
            "provider_verified_at >= ?",
            f"audience IN ({','.join('?' for _ in allowed_audiences)})",
        ]
        params: List[Any] = [time.time() - PROVIDER_OBSERVATION_MAX_AGE, *allowed_audiences]
        if foundup_id == "classaction" and case_id is None and doc_id is None:
            allowed_pairs = [(case, doc) for doc, edition in PUBLIC_EDITIONS_BY_ID.items()
                             for case in edition["applicable_case_ids"] if case in VALID_CASE_IDS]
            clauses.append("(case_id, doc_id) IN (" + ",".join("(?,?)" for _ in allowed_pairs) + ")")
            params.extend(item for pair in allowed_pairs for item in pair)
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

        with self._lock, self._conn:
            self._conn.execute("BEGIN")
            total = int(
                self._conn.execute(
                    f"SELECT COUNT(*) FROM classaction_reactions WHERE {where_sql}",
                    tuple(params),
                ).fetchone()[0]
            )
            rows = self._conn.execute(
                f"SELECT * FROM classaction_reactions WHERE {where_sql} ORDER BY created_at_epoch DESC, reaction_id LIMIT ? OFFSET ?",
                tuple(params + [safe_limit, safe_offset]),
            ).fetchall()
        media_fields = ("reaction_id", "video_id", "title", "case_id", "doc_id", "edition_revision", "section_anchor",
                        "duration_ms", "audience", "status", "privacy_status", "public_playlist", "embeddable",
                        "link_reshare_consent", "guest_viewing_consent")
        items = [{key: item[key] for key in media_fields} for item in map(self._row_to_dict, rows)]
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
            "guest_viewing_consent": bool(row["guest_viewing_consent"]),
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
