#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Universal Tile Video Feedback service + fail-closed FastAPI routes.

Attaches reviewed <=60s AutoPost / synthetic video feedback to ANY permitted
Fractal Mall tile, document revision/passage, or video clip/timestamp.

Security & separation invariants:
  - Separate from WAVE `/api/wave/attachments` (which stays 503 fail-closed
    without an approved malware scanner; zero fallback/substitution here).
  - Server verifies principal, origin, tenant/tile write grant, expiry,
    source revision CAS (`409` on changed source), 60-second limit, explicit
    unlisted consent, idempotency (`idempotency_key`), audience isolation,
    and moderation removal.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_TILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:._/-]{0,159}$")
_REV_RE = re.compile(r"^[A-Za-z0-9._:-]{1,96}$")
_ANCHOR_RE = re.compile(r"^[A-Za-z0-9:._/#-]{1,160}$")
_PROVIDER_VIDEO_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
_ALLOWED_AUDIENCES = frozenset({"private", "members", "team", "unlisted_link", "public"})
_ALLOWED_PROVIDERS = frozenset({"access_controlled_local", "synthetic_fixture", "autopost_local", "youtube_unlisted"})
_ALLOWED_TARGET_KINDS = frozenset({"tile", "document", "video"})
_ALLOWED_MODERATION = frozenset({"hide", "remove", "restore"})
_VALID_MEMBERSHIP_STATES = frozenset({"active", "free", "invite_only", "expired", "revoked", "pending", "unknown", "guest"})
_RESERVED_SLUGS = frozenset({"constructor", "prototype", "__proto__"})
_MAX_DURATION_SEC = 60
_DEFAULT_TTL_SEC = 900
_MAX_JSON_BYTES = 16 * 1024
_MAX_MEDIA_BYTES = 8 * 1024 * 1024
_MEDIA_ID_RE = re.compile(r"^fb_med_[a-f0-9]{16}$")
_RANGE_RE = re.compile(r"^bytes=(\d+)-(\d*)$")
_ALLOWED_MEDIA_MIMES = {
    "video/webm": ".webm",
    "video/mp4": ".mp4",
}

_PRIVATE_HEADERS = {
    "Cache-Control": "private, no-store",
    "Vary": "Authorization, Origin",
    "X-Content-Type-Options": "nosniff",
}


class TileFeedbackError(Exception):
    """Fail-closed domain error with explicit HTTP status and error code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        detail: str,
        *,
        extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.extra = dict(extra) if isinstance(extra, dict) else {}


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _valid_slug(value: Any, *, field: str) -> str:
    if not isinstance(value, str) or not _SLUG_RE.fullmatch(value) or value in _RESERVED_SLUGS:
        raise TileFeedbackError(400, "invalid_field", f"Invalid {field}.")
    return value


def _valid_tile(value: Any) -> str:
    if (
        not isinstance(value, str)
        or not _TILE_RE.fullmatch(value)
        or "//" in value
        or ".." in value.split("/")
    ):
        raise TileFeedbackError(400, "invalid_field", "Invalid tile_id.")
    return value


def _validate_video_container(raw: bytes, raw_content_type: Optional[str]) -> Tuple[str, str]:
    """Validate bounded non-empty recorded video bytes by container magic bytes."""
    if not isinstance(raw_content_type, str) or not raw_content_type.strip():
        raise TileFeedbackError(400, "invalid_media_format", "Content-Type header required.")
    mime = raw_content_type.split(";", 1)[0].strip().lower()
    ext = _ALLOWED_MEDIA_MIMES.get(mime)
    if ext is None:
        raise TileFeedbackError(
            400,
            "invalid_media_format",
            "Only video/webm or video/mp4 recordings are accepted.",
        )
    if not raw:
        raise TileFeedbackError(400, "invalid_media", "Recorded video payload is empty.")
    if len(raw) > _MAX_MEDIA_BYTES:
        raise TileFeedbackError(413, "payload_too_large", "Recorded video payload exceeds limit.")
    if mime == "video/webm":
        if len(raw) < 4 or raw[:4] != b"\x1a\x45\xdf\xa3":
            raise TileFeedbackError(
                400,
                "invalid_media_format",
                "Invalid WebM video container header.",
            )
    elif mime == "video/mp4":
        if len(raw) < 12 or raw[4:8] != b"ftyp":
            raise TileFeedbackError(
                400,
                "invalid_media_format",
                "Invalid MP4 video container header.",
            )
    return mime, ext


def _valid_optional_text(value: Any, *, max_len: int, field: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise TileFeedbackError(400, "invalid_field", f"Invalid {field}.")
    cleaned = value.strip()
    if len(cleaned) > max_len:
        raise TileFeedbackError(400, "invalid_field", f"{field} exceeds {max_len} characters.")
    return cleaned


class TileFeedbackService:
    """SQLite WAL durable store & permissioned controller for tile video feedback."""

    def __init__(
        self,
        db_path: Path | str,
        *,
        grant_checker: Optional[Callable[[Optional[str], str, str, str], bool]] = None,
        entitlement_checker: Optional[Callable[[Optional[str]], str]] = None,
        source_revision_resolver: Optional[Callable[[str, str], Optional[str]]] = None,
        media_loader: Optional[Callable[[Dict[str, Any]], Tuple[bytes, str]]] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._media_dir = (self._db_path.parent / f"{self._db_path.stem}_media").resolve()
        self._grant_checker = grant_checker
        self._entitlement_checker = entitlement_checker
        self._revision_resolver = source_revision_resolver
        self._media_loader = media_loader
        self._clock = clock
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._db_path), isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tile_feedback_intents (
                    intent_id TEXT PRIMARY KEY,
                    token_hash TEXT UNIQUE NOT NULL,
                    principal_id TEXT NOT NULL,
                    foundup_id TEXT NOT NULL,
                    tile_id TEXT NOT NULL,
                    level INTEGER NOT NULL DEFAULT 0,
                    target_kind TEXT NOT NULL,
                    source_revision TEXT,
                    passage_anchor TEXT,
                    video_id TEXT,
                    timestamp_sec INTEGER,
                    audience TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    consumed_reply_id TEXT
                );

                CREATE TABLE IF NOT EXISTS tile_feedback_replies (
                    reply_id TEXT PRIMARY KEY,
                    intent_id TEXT UNIQUE NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    foundup_id TEXT NOT NULL,
                    tile_id TEXT NOT NULL,
                    level INTEGER NOT NULL DEFAULT 0,
                    target_kind TEXT NOT NULL,
                    source_revision TEXT,
                    passage_anchor TEXT,
                    video_id TEXT,
                    timestamp_sec INTEGER,
                    audience TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    provider_video_id TEXT NOT NULL,
                    duration_sec INTEGER NOT NULL,
                    consent_unlisted INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    caption TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'attached',
                    playback_state TEXT NOT NULL DEFAULT 'access_controlled',
                    moderation_reason TEXT NOT NULL DEFAULT '',
                    media_id TEXT NOT NULL DEFAULT '',
                    media_mime TEXT NOT NULL DEFAULT '',
                    media_bytes INTEGER NOT NULL DEFAULT 0,
                    media_sha256 TEXT NOT NULL DEFAULT '',
                    media_relpath TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    UNIQUE (principal_id, foundup_id, tile_id, idempotency_key)
                );

                CREATE TABLE IF NOT EXISTS tile_feedback_media (
                    media_id TEXT PRIMARY KEY,
                    intent_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    foundup_id TEXT NOT NULL,
                    tile_id TEXT NOT NULL,
                    media_mime TEXT NOT NULL,
                    media_bytes INTEGER NOT NULL,
                    media_sha256 TEXT NOT NULL,
                    relpath TEXT NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_tile_feedback_lookup
                    ON tile_feedback_replies (foundup_id, tile_id, status, created_at DESC);

                CREATE TABLE IF NOT EXISTS tile_feedback_audit (
                    audit_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    actor_id TEXT,
                    foundup_id TEXT NOT NULL,
                    tile_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    detail_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                """
            )
            cols = {row["name"] for row in conn.execute("PRAGMA table_info(tile_feedback_replies)").fetchall()}
            if "playback_state" not in cols:
                conn.execute(
                    "ALTER TABLE tile_feedback_replies ADD COLUMN playback_state TEXT NOT NULL DEFAULT 'access_controlled'"
                )
            for col_name, ddl in (
                ("media_id", "TEXT NOT NULL DEFAULT ''"),
                ("media_mime", "TEXT NOT NULL DEFAULT ''"),
                ("media_bytes", "INTEGER NOT NULL DEFAULT 0"),
                ("media_sha256", "TEXT NOT NULL DEFAULT ''"),
                ("media_relpath", "TEXT NOT NULL DEFAULT ''"),
            ):
                if col_name not in cols:
                    conn.execute(
                        f"ALTER TABLE tile_feedback_replies ADD COLUMN {col_name} {ddl}"
                    )

    def resolve_membership_status(self, principal_id: Optional[str]) -> str:
        """Resolve authoritative membership status without leaking content."""
        if not isinstance(principal_id, str) or not principal_id.strip():
            return "guest"
        if self._entitlement_checker is None:
            return "unknown"
        try:
            raw = str(self._entitlement_checker(principal_id) or "unknown").strip().lower()
        except Exception:
            return "unknown"
        return raw if raw in _VALID_MEMBERSHIP_STATES else "unknown"

    def _require_active_membership(self, principal_id: Optional[str]) -> str:
        status = self.resolve_membership_status(principal_id)
        if status != "active":
            raise TileFeedbackError(
                403,
                "membership_required",
                "Active qualifying membership required.",
                extra={"membership_status": status, "minimum_commitment_months": 6},
            )
        return status

    def _has_grant(
        self, principal_id: Optional[str], foundup_id: str, tile_id: str, action: str
    ) -> bool:
        if self._grant_checker is None:
            return False
        try:
            return bool(self._grant_checker(principal_id, foundup_id, tile_id, action))
        except Exception:
            return False

    def _require_grant(
        self, principal_id: Optional[str], foundup_id: str, tile_id: str, action: str
    ) -> None:
        if action in ("write", "write_team", "read_team", "moderate") and not principal_id:
            raise TileFeedbackError(401, "not_authorized", "Authentication required.")
        if not self._has_grant(principal_id, foundup_id, tile_id, action):
            raise TileFeedbackError(
                403,
                "access_denied",
                f"Action '{action}' denied for {foundup_id}/{tile_id}.",
            )

    @staticmethod
    def _row_to_reply(row: sqlite3.Row) -> Dict[str, Any]:
        keys = row.keys()
        playback_state = row["playback_state"] if "playback_state" in keys else "access_controlled"
        media_id = row["media_id"] if "media_id" in keys else ""
        media_mime = row["media_mime"] if "media_mime" in keys else ""
        media_bytes = int(row["media_bytes"]) if "media_bytes" in keys and row["media_bytes"] else 0
        media_sha256 = row["media_sha256"] if "media_sha256" in keys else ""
        media_relpath = row["media_relpath"] if "media_relpath" in keys else ""
        playback_url = (
            f"/pfmall/tile-feedback/media/{row['reply_id']}"
            if playback_state == "access_controlled" and row["status"] == "attached"
            else None
        )
        return {
            "reply_id": row["reply_id"],
            "intent_id": row["intent_id"],
            "foundup_id": row["foundup_id"],
            "tile_id": row["tile_id"],
            "level": row["level"],
            "target_kind": row["target_kind"],
            "source_revision": row["source_revision"],
            "passage_anchor": row["passage_anchor"],
            "video_id": row["video_id"],
            "timestamp_sec": row["timestamp_sec"],
            "audience": row["audience"],
            "provider": row["provider"],
            "provider_video_id": row["provider_video_id"],
            "duration_sec": row["duration_sec"],
            "consent_unlisted": bool(row["consent_unlisted"]),
            "title": row["title"],
            "caption": row["caption"],
            "status": row["status"],
            "playback_state": playback_state,
            "playback_url": playback_url,
            "media_id": media_id or None,
            "media_mime": media_mime or None,
            "media_bytes": media_bytes,
            "media_sha256": media_sha256 or None,
            "has_media": bool(media_relpath),
            "author_id": row["principal_id"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def create_intent(
        self,
        *,
        principal_id: str,
        foundup_id: str,
        tile_id: str,
        target_kind: str = "tile",
        level: int = 0,
        source_revision: Optional[str] = None,
        passage_anchor: Optional[str] = None,
        video_id: Optional[str] = None,
        timestamp_sec: Optional[int] = None,
        audience: str = "private",
        ttl_seconds: int = _DEFAULT_TTL_SEC,
    ) -> Dict[str, Any]:
        fid = _valid_slug(foundup_id, field="foundup_id")
        tid = _valid_tile(tile_id)
        if not isinstance(principal_id, str) or not principal_id.strip():
            raise TileFeedbackError(401, "not_authorized", "Valid principal required.")
        if target_kind not in _ALLOWED_TARGET_KINDS:
            raise TileFeedbackError(400, "invalid_target", "Unsupported target_kind.")
        if audience not in _ALLOWED_AUDIENCES:
            raise TileFeedbackError(400, "invalid_audience", "Unsupported audience.")
        if not isinstance(level, int) or isinstance(level, bool) or level < 0 or level > 64:
            raise TileFeedbackError(400, "invalid_field", "Invalid level.")
        if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool) or ttl_seconds <= 0 or ttl_seconds > 3600:
            raise TileFeedbackError(400, "invalid_field", "Invalid ttl_seconds.")

        clean_rev: Optional[str] = None
        if source_revision is not None and source_revision != "":
            if not isinstance(source_revision, str) or not _REV_RE.fullmatch(source_revision):
                raise TileFeedbackError(400, "invalid_field", "Invalid source_revision.")
            clean_rev = source_revision

        clean_anchor: Optional[str] = None
        if passage_anchor is not None and passage_anchor != "":
            if not isinstance(passage_anchor, str) or not _ANCHOR_RE.fullmatch(passage_anchor):
                raise TileFeedbackError(400, "invalid_field", "Invalid passage_anchor.")
            clean_anchor = passage_anchor

        clean_video: Optional[str] = None
        clean_ts: Optional[int] = None
        if target_kind == "video":
            if not isinstance(video_id, str) or not _ANCHOR_RE.fullmatch(video_id):
                raise TileFeedbackError(400, "invalid_field", "video_id required for video feedback target.")
            clean_video = video_id
            if timestamp_sec is not None:
                if (
                    not isinstance(timestamp_sec, int)
                    or isinstance(timestamp_sec, bool)
                    or timestamp_sec < 0
                    or timestamp_sec > 86400
                ):
                    raise TileFeedbackError(400, "invalid_field", "Invalid timestamp_sec.")
                clean_ts = timestamp_sec
        elif video_id:
            if not isinstance(video_id, str) or not _ANCHOR_RE.fullmatch(video_id):
                raise TileFeedbackError(400, "invalid_field", "Invalid video_id.")
            clean_video = video_id

        self._require_active_membership(principal_id)
        self._require_grant(principal_id, fid, tid, "write")
        if audience == "team":
            self._require_grant(principal_id, fid, tid, "write_team")
        if self._revision_resolver is not None and clean_rev is not None:
            current_rev = self._revision_resolver(fid, tid)
            if current_rev is not None and current_rev != clean_rev:
                raise TileFeedbackError(
                    409,
                    "source_revision_mismatch",
                    f"Target {fid}/{tid} moved from {clean_rev} to {current_rev}.",
                )

        now = float(self._clock())
        expires_at = now + float(ttl_seconds)
        intent_id = "fb_int_" + uuid.uuid4().hex[:16]
        intent_token = "fb_tok_" + secrets.token_urlsafe(24)

        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """
                    INSERT INTO tile_feedback_intents (
                        intent_id, token_hash, principal_id, foundup_id, tile_id,
                        level, target_kind, source_revision, passage_anchor,
                        video_id, timestamp_sec, audience, created_at, expires_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        intent_id,
                        _hash_token(intent_token),
                        principal_id,
                        fid,
                        tid,
                        level,
                        target_kind,
                        clean_rev,
                        clean_anchor,
                        clean_video,
                        clean_ts,
                        audience,
                        now,
                        expires_at,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO tile_feedback_audit (
                        audit_id, event_type, actor_id, foundup_id, tile_id,
                        target_id, detail_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "aud_" + uuid.uuid4().hex[:16],
                        "FEEDBACK_INTENT_CREATED",
                        principal_id,
                        fid,
                        tid,
                        intent_id,
                        json.dumps({"target_kind": target_kind, "audience": audience}),
                        now,
                    ),
                )
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {
            "intent_id": intent_id,
            "intent_token": intent_token,
            "foundup_id": fid,
            "tile_id": tid,
            "level": level,
            "target_kind": target_kind,
            "source_revision": clean_rev,
            "passage_anchor": clean_anchor,
            "video_id": clean_video,
            "timestamp_sec": clean_ts,
            "audience": audience,
            "max_duration_sec": _MAX_DURATION_SEC,
            "expires_at": expires_at,
        }

    def store_media(
        self,
        *,
        principal_id: str,
        intent_token: str,
        content: bytes,
        content_type: str,
    ) -> Dict[str, Any]:
        """Validate, store, and bind recorded WebM/MP4 video bytes to an active intent."""
        if not isinstance(principal_id, str) or not principal_id.strip():
            raise TileFeedbackError(401, "not_authorized", "Authentication required.")
        if not isinstance(intent_token, str) or not intent_token.strip():
            raise TileFeedbackError(400, "invalid_intent", "intent_token required.")
        mime, ext = _validate_video_container(content, content_type)
        token_hash = _hash_token(intent_token)
        now = float(self._clock())

        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                intent = conn.execute(
                    "SELECT * FROM tile_feedback_intents WHERE token_hash = ?",
                    (token_hash,),
                ).fetchone()
                if intent is None:
                    raise TileFeedbackError(403, "invalid_intent", "Unknown or revoked reply intent.")
                if intent["principal_id"] != principal_id:
                    raise TileFeedbackError(403, "principal_mismatch", "Intent belongs to another principal.")
                self._require_active_membership(principal_id)
                self._require_grant(principal_id, intent["foundup_id"], intent["tile_id"], "write")
                if intent["audience"] == "team":
                    self._require_grant(principal_id, intent["foundup_id"], intent["tile_id"], "write_team")
                if now > float(intent["expires_at"]):
                    raise TileFeedbackError(410, "intent_expired", "Reply intent has expired.")
                if intent["consumed_reply_id"] is not None:
                    raise TileFeedbackError(409, "intent_consumed", "Reply intent already attached.")

                media_id = "fb_med_" + uuid.uuid4().hex[:16]
                if not _MEDIA_ID_RE.fullmatch(media_id):
                    raise TileFeedbackError(500, "invalid_media_id", "Invalid generated media_id.")
                relpath = f"{media_id}{ext}"
                self._media_dir.mkdir(parents=True, exist_ok=True)
                target_path = (self._media_dir / relpath).resolve()
                if target_path.parent != self._media_dir:
                    raise TileFeedbackError(400, "invalid_path", "Unsafe media path rejected.")
                tmp_path = (self._media_dir / f".{relpath}.tmp").resolve()
                tmp_path.write_bytes(content)
                tmp_path.replace(target_path)

                sha256 = hashlib.sha256(content).hexdigest()
                conn.execute(
                    """
                    INSERT INTO tile_feedback_media (
                        media_id, intent_id, principal_id, foundup_id, tile_id,
                        media_mime, media_bytes, media_sha256, relpath, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        media_id,
                        intent["intent_id"],
                        principal_id,
                        intent["foundup_id"],
                        intent["tile_id"],
                        mime,
                        len(content),
                        sha256,
                        relpath,
                        now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO tile_feedback_audit (
                        audit_id, event_type, actor_id, foundup_id, tile_id,
                        target_id, detail_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "aud_" + uuid.uuid4().hex[:16],
                        "FEEDBACK_MEDIA_UPLOADED",
                        principal_id,
                        intent["foundup_id"],
                        intent["tile_id"],
                        media_id,
                        json.dumps({"media_mime": mime, "media_bytes": len(content), "sha256": sha256}),
                        now,
                    ),
                )
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {
            "status": "uploaded",
            "media_id": media_id,
            "media_mime": mime,
            "media_bytes": len(content),
            "media_sha256": sha256,
        }

    def attach_reply(
        self,
        *,
        principal_id: str,
        intent_token: str,
        idempotency_key: str,
        provider: str,
        provider_video_id: str,
        duration_sec: int,
        consent_unlisted: bool,
        current_source_revision: Optional[str] = None,
        media_id: Optional[str] = None,
        title: str = "",
        caption: str = "",
    ) -> Dict[str, Any]:
        if not isinstance(principal_id, str) or not principal_id.strip():
            raise TileFeedbackError(401, "not_authorized", "Authentication required.")
        if not isinstance(intent_token, str) or not intent_token.strip():
            raise TileFeedbackError(400, "invalid_intent", "intent_token required.")
        if not isinstance(idempotency_key, str) or not _REV_RE.fullmatch(idempotency_key):
            raise TileFeedbackError(400, "invalid_idempotency_key", "Valid idempotency_key required.")
        if provider not in _ALLOWED_PROVIDERS:
            raise TileFeedbackError(400, "invalid_provider", "Unsupported provider.")
        if not isinstance(provider_video_id, str) or not _PROVIDER_VIDEO_RE.fullmatch(provider_video_id):
            raise TileFeedbackError(400, "invalid_field", "Invalid provider_video_id.")
        if (
            not isinstance(duration_sec, int)
            or isinstance(duration_sec, bool)
            or duration_sec <= 0
            or duration_sec > _MAX_DURATION_SEC
        ):
            raise TileFeedbackError(
                400,
                "duration_limit_exceeded",
                f"Video feedback duration must be between 1 and {_MAX_DURATION_SEC} seconds.",
            )
        if not isinstance(consent_unlisted, bool):
            raise TileFeedbackError(400, "invalid_field", "consent_unlisted must be boolean.")

        clean_title = _valid_optional_text(title, max_len=120, field="title")
        clean_caption = _valid_optional_text(caption, max_len=500, field="caption")
        token_hash = _hash_token(intent_token)
        now = float(self._clock())

        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                intent = conn.execute(
                    "SELECT * FROM tile_feedback_intents WHERE token_hash = ?",
                    (token_hash,),
                ).fetchone()
                if intent is None:
                    raise TileFeedbackError(403, "invalid_intent", "Unknown or revoked reply intent.")
                if intent["principal_id"] != principal_id:
                    raise TileFeedbackError(403, "principal_mismatch", "Intent belongs to another principal.")

                # Recheck active membership & tenant/tile permission before accepting attachment.
                self._require_active_membership(principal_id)
                self._require_grant(principal_id, intent["foundup_id"], intent["tile_id"], "write")
                if intent["audience"] == "team":
                    self._require_grant(principal_id, intent["foundup_id"], intent["tile_id"], "write_team")

                # Idempotency check (retry on same intent or same idempotency_key).
                existing = conn.execute(
                    """
                    SELECT * FROM tile_feedback_replies
                    WHERE intent_id = ?
                       OR (principal_id = ? AND foundup_id = ? AND tile_id = ? AND idempotency_key = ?)
                    """,
                    (
                        intent["intent_id"],
                        principal_id,
                        intent["foundup_id"],
                        intent["tile_id"],
                        idempotency_key,
                    ),
                ).fetchone()
                if existing is not None:
                    conn.execute("COMMIT")
                    return {"status": "already_attached", "reply": self._row_to_reply(existing)}

                if now > float(intent["expires_at"]):
                    raise TileFeedbackError(410, "intent_expired", "Reply intent has expired.")

                audience = intent["audience"]
                if audience in ("unlisted_link", "public") and not consent_unlisted:
                    raise TileFeedbackError(
                        400,
                        "consent_required",
                        "Explicit unlisted sharing consent is required for shared video replies.",
                    )

                playback_state = (
                    "blocked_unprotected_source"
                    if audience in ("private", "members", "team") and provider == "youtube_unlisted"
                    else "access_controlled"
                )

                expected_rev = intent["source_revision"]
                if expected_rev is not None:
                    if current_source_revision is not None and current_source_revision != expected_rev:
                        raise TileFeedbackError(
                            409,
                            "source_revision_mismatch",
                            f"Source revision changed from {expected_rev} to {current_source_revision}.",
                        )
                    if self._revision_resolver is not None:
                        live_rev = self._revision_resolver(intent["foundup_id"], intent["tile_id"])
                        if live_rev is not None and live_rev != expected_rev:
                            raise TileFeedbackError(
                                409,
                                "source_revision_mismatch",
                                f"Source revision moved from {expected_rev} to {live_rev}.",
                            )

                media_id_val = ""
                media_mime_val = ""
                media_bytes_val = 0
                media_sha_val = ""
                media_rel_val = ""
                if media_id is not None and media_id != "":
                    if not isinstance(media_id, str) or not _MEDIA_ID_RE.fullmatch(media_id):
                        raise TileFeedbackError(400, "invalid_field", "Invalid media_id.")
                    med_row = conn.execute(
                        "SELECT * FROM tile_feedback_media WHERE media_id = ?",
                        (media_id,),
                    ).fetchone()
                    if (
                        med_row is None
                        or med_row["intent_id"] != intent["intent_id"]
                        or med_row["principal_id"] != principal_id
                    ):
                        raise TileFeedbackError(
                            403,
                            "media_binding_mismatch",
                            "Uploaded media does not match this principal and intent.",
                        )
                    media_id_val = med_row["media_id"]
                    media_mime_val = med_row["media_mime"]
                    media_bytes_val = int(med_row["media_bytes"])
                    media_sha_val = med_row["media_sha256"]
                    media_rel_val = med_row["relpath"]

                reply_id = "fb_rep_" + uuid.uuid4().hex[:16]
                conn.execute(
                    """
                    INSERT INTO tile_feedback_replies (
                        reply_id, intent_id, idempotency_key, principal_id,
                        foundup_id, tile_id, level, target_kind,
                        source_revision, passage_anchor, video_id, timestamp_sec,
                        audience, provider, provider_video_id, duration_sec,
                        consent_unlisted, title, caption, status, playback_state,
                        media_id, media_mime, media_bytes, media_sha256, media_relpath,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'attached', ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reply_id,
                        intent["intent_id"],
                        idempotency_key,
                        principal_id,
                        intent["foundup_id"],
                        intent["tile_id"],
                        intent["level"],
                        intent["target_kind"],
                        expected_rev,
                        intent["passage_anchor"],
                        intent["video_id"],
                        intent["timestamp_sec"],
                        audience,
                        provider,
                        provider_video_id,
                        duration_sec,
                        1 if consent_unlisted else 0,
                        clean_title,
                        clean_caption,
                        playback_state,
                        media_id_val,
                        media_mime_val,
                        media_bytes_val,
                        media_sha_val,
                        media_rel_val,
                        now,
                        now,
                    ),
                )
                conn.execute(
                    "UPDATE tile_feedback_intents SET consumed_reply_id = ? WHERE intent_id = ?",
                    (reply_id, intent["intent_id"]),
                )
                conn.execute(
                    """
                    INSERT INTO tile_feedback_audit (
                        audit_id, event_type, actor_id, foundup_id, tile_id,
                        target_id, detail_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "aud_" + uuid.uuid4().hex[:16],
                        "FEEDBACK_REPLY_ATTACHED",
                        principal_id,
                        intent["foundup_id"],
                        intent["tile_id"],
                        reply_id,
                        json.dumps({"audience": audience, "duration_sec": duration_sec, "provider": provider}),
                        now,
                    ),
                )
                created = conn.execute(
                    "SELECT * FROM tile_feedback_replies WHERE reply_id = ?",
                    (reply_id,),
                ).fetchone()
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {"status": "attached", "reply": self._row_to_reply(created)}

    def list_replies(
        self,
        *,
        principal_id: Optional[str],
        foundup_id: str,
        tile_id: Optional[str] = None,
        source_revision: Optional[str] = None,
        video_id: Optional[str] = None,
        timestamp_sec: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        fid = _valid_slug(foundup_id, field="foundup_id")
        tid = _valid_tile(tile_id) if tile_id else None
        # Membership required BEFORE disclosing counts, titles, or metadata.
        self._require_active_membership(principal_id)
        self._require_grant(principal_id, fid, tid or fid, "read")

        clauses = ["foundup_id = ?", "status = 'attached'"]
        params: List[Any] = [fid]
        if tid is not None:
            clauses.append("tile_id = ?")
            params.append(tid)
        if source_revision:
            clauses.append("source_revision = ?")
            params.append(source_revision)
        if video_id:
            clauses.append("video_id = ?")
            params.append(video_id)
        if timestamp_sec is not None:
            clauses.append("timestamp_sec = ?")
            params.append(int(timestamp_sec))

        sql = (
            "SELECT * FROM tile_feedback_replies WHERE "
            + " AND ".join(clauses)
            + " ORDER BY created_at DESC"
        )
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()

        visible: List[Dict[str, Any]] = []
        for row in rows:
            # Enforce per-tile read grant on every row so FoundUp-wide queries cannot leak restricted tiles.
            if not self._has_grant(principal_id, row["foundup_id"], row["tile_id"], "read"):
                continue
            audience = row["audience"]
            owner = row["principal_id"]
            if audience == "private":
                if not principal_id or principal_id != owner:
                    continue
            elif audience == "team":
                if not self._has_grant(principal_id, row["foundup_id"], row["tile_id"], "read_team"):
                    continue
            elif audience not in ("members", "unlisted_link", "public"):
                continue
            visible.append(self._row_to_reply(row))
        return visible

    def authorize_media_playback(
        self,
        *,
        principal_id: Optional[str],
        reply_id: str,
    ) -> Dict[str, Any]:
        """Authorize access-controlled video feedback media playback."""
        if not isinstance(reply_id, str) or not _REV_RE.fullmatch(reply_id):
            raise TileFeedbackError(400, "invalid_field", "Invalid reply_id.")
        self._require_active_membership(principal_id)
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tile_feedback_replies WHERE reply_id = ?",
                (reply_id,),
            ).fetchone()
        if row is None or row["status"] != "attached":
            raise TileFeedbackError(404, "not_found", "Reply media not found.")
        self._require_grant(principal_id, row["foundup_id"], row["tile_id"], "read")
        audience = row["audience"]
        if audience == "private" and principal_id != row["principal_id"]:
            raise TileFeedbackError(403, "access_denied", "Private reply media denied.")
        if audience == "team" and not self._has_grant(principal_id, row["foundup_id"], row["tile_id"], "read_team"):
            raise TileFeedbackError(403, "access_denied", "Team reply media denied.")
        playback_state = row["playback_state"] if "playback_state" in row.keys() else "access_controlled"
        if playback_state != "access_controlled":
            raise TileFeedbackError(
                403,
                "unprotected_source_blocked",
                "Unprotected or reshareable source is blocked for protected playback.",
            )
        reply = self._row_to_reply(row)
        media_relpath = row["media_relpath"] if "media_relpath" in row.keys() else ""
        media_mime = row["media_mime"] if "media_mime" in row.keys() else ""
        if media_relpath:
            safe_path = (self._media_dir / media_relpath).resolve()
            if safe_path.parent != self._media_dir or not safe_path.is_file():
                raise TileFeedbackError(404, "media_not_found", "Stored video media file is unavailable.")
            return {
                "reply": reply,
                "content": safe_path.read_bytes(),
                "media_type": media_mime or "video/webm",
            }
        if self._media_loader is not None:
            content, media_type = self._media_loader(reply)
            return {"reply": reply, "content": content, "media_type": media_type}
        raise TileFeedbackError(
            404,
            "media_not_uploaded",
            "No recorded video media has been uploaded for this reply.",
        )

    def moderate_reply(
        self,
        *,
        operator_id: str,
        reply_id: str,
        action: str,
        reason: str = "",
    ) -> Dict[str, Any]:
        if not isinstance(operator_id, str) or not operator_id.strip():
            raise TileFeedbackError(401, "not_authorized", "Operator authentication required.")
        if action not in _ALLOWED_MODERATION:
            raise TileFeedbackError(400, "invalid_action", "Unsupported moderation action.")
        clean_reason = _valid_optional_text(reason, max_len=240, field="reason")
        new_status = {
            "hide": "moderated",
            "remove": "removed",
            "restore": "attached",
        }[action]
        now = float(self._clock())

        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT * FROM tile_feedback_replies WHERE reply_id = ?",
                    (reply_id,),
                ).fetchone()
                if row is None:
                    raise TileFeedbackError(404, "not_found", "Reply not found.")
                self._require_grant(operator_id, row["foundup_id"], row["tile_id"], "moderate")
                conn.execute(
                    """
                    UPDATE tile_feedback_replies
                    SET status = ?, moderation_reason = ?, updated_at = ?
                    WHERE reply_id = ?
                    """,
                    (new_status, clean_reason, now, reply_id),
                )
                conn.execute(
                    """
                    INSERT INTO tile_feedback_audit (
                        audit_id, event_type, actor_id, foundup_id, tile_id,
                        target_id, detail_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "aud_" + uuid.uuid4().hex[:16],
                        f"FEEDBACK_REPLY_{action.upper()}",
                        operator_id,
                        row["foundup_id"],
                        row["tile_id"],
                        reply_id,
                        json.dumps({"reason": clean_reason, "status": new_status}),
                        now,
                    ),
                )
                updated = conn.execute(
                    "SELECT * FROM tile_feedback_replies WHERE reply_id = ?",
                    (reply_id,),
                ).fetchone()
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {"status": new_status, "reply": self._row_to_reply(updated)}


def _reject_forged_identity(request: Request, body: Optional[Mapping[str, Any]] = None) -> None:
    forbidden_headers = ("x-principal-id", "x-wave-principal", "x-actor-id")
    for h in forbidden_headers:
        if request.headers.get(h) is not None:
            raise TileFeedbackError(403, "forged_identity", f"Client-asserted header {h!r} forbidden.")
    for qp_key in ("principal", "principal_id", "actor_id"):
        if qp_key in request.query_params:
            raise TileFeedbackError(403, "forged_identity", f"Client-asserted query '{qp_key}' forbidden.")
    if body is not None:
        for body_key in ("principal_id", "actor_id", "operator_id"):
            if body_key in body:
                raise TileFeedbackError(403, "forged_identity", f"Client-asserted body field '{body_key}' forbidden.")


def _check_origin(request: Request) -> Optional[str]:
    origins = request.headers.getlist("origin")
    if len(origins) > 1:
        raise TileFeedbackError(403, "invalid_origin", "Duplicate Origin headers forbidden.")
    origin = origins[0] if origins else None
    allowed = getattr(request.app.state, "tile_feedback_allowed_origins", None)
    if allowed is not None:
        if origin not in allowed:
            raise TileFeedbackError(403, "origin_denied", "Origin not allowed.")
    return origin


def _headers(origin: Optional[str]) -> Dict[str, str]:
    out = dict(_PRIVATE_HEADERS)
    if origin:
        out["Access-Control-Allow-Origin"] = origin
    return out


def _resolve_principal(request: Request, *, required: bool) -> Optional[str]:
    auth_fn = getattr(request.app.state, "tile_feedback_auth", None)
    if callable(auth_fn):
        principal = auth_fn(request)
        if required and not principal:
            raise TileFeedbackError(401, "not_authorized", "Authentication required.")
        return principal

    clerk_policy = getattr(request.app.state, "clerk_intake_policy", None)
    if clerk_policy is None:
        if required:
            raise TileFeedbackError(503, "feedback_auth_unavailable", "Feedback auth policy unavailable.")
        return None

    from modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake import (
        ClerkIntakePolicy,
        _verify_session,
    )

    if type(clerk_policy) is not ClerkIntakePolicy:
        raise TileFeedbackError(503, "feedback_auth_unavailable", "Invalid Clerk policy.")
    if not request.headers.get("authorization"):
        if required:
            raise TileFeedbackError(401, "not_authorized", "Missing Bearer token.")
        return None
    ctx = _verify_session(dict(request.headers), clerk_policy)
    if not ctx.authenticated or not ctx.requester_handle:
        raise TileFeedbackError(401, "not_authorized", "Invalid session.")
    return ctx.requester_handle


async def _read_bounded_json(request: Request) -> Dict[str, Any]:
    ct = request.headers.get("content-type", "").lower().replace(" ", "")
    if not ct.startswith("application/json"):
        raise TileFeedbackError(400, "invalid_content_type", "Expected application/json.")
    raw = await request.body()
    if len(raw) > _MAX_JSON_BYTES:
        raise TileFeedbackError(413, "payload_too_large", "JSON body exceeds limit.")
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TileFeedbackError(400, "invalid_json", "Malformed JSON body.") from exc
    if type(parsed) is not dict:
        raise TileFeedbackError(400, "invalid_json", "JSON body must be an object.")
    return parsed


def create_tile_feedback_router() -> APIRouter:
    """Create the fail-closed FastAPI router mounted at /pfmall/tile-feedback/*."""
    router = APIRouter(prefix="/pfmall/tile-feedback", tags=["pfmall_tile_feedback"])

    def _service(request: Request) -> TileFeedbackService:
        svc = getattr(request.app.state, "tile_feedback_service", None)
        if not isinstance(svc, TileFeedbackService):
            raise TileFeedbackError(503, "feedback_unavailable", "Tile feedback service is unavailable.")
        return svc

    def _err_resp(origin: Optional[str], exc: TileFeedbackError) -> JSONResponse:
        payload: Dict[str, Any] = {"detail": exc.detail, "code": exc.code}
        if exc.extra:
            payload.update(exc.extra)
        return JSONResponse(
            payload,
            status_code=exc.status_code,
            headers=_headers(origin),
        )

    @router.get("/entitlement")
    def get_feedback_entitlement(request: Request) -> JSONResponse:
        origin = None
        try:
            origin = _check_origin(request)
            svc = _service(request)
            _reject_forged_identity(request)
            principal_id = _resolve_principal(request, required=False)
            status = svc.resolve_membership_status(principal_id)
            return JSONResponse(
                {
                    "authenticated": bool(principal_id),
                    "membership_status": status,
                    "active": status == "active",
                    "minimum_commitment_months": 6,
                },
                status_code=200,
                headers=_headers(origin),
            )
        except TileFeedbackError as exc:
            return _err_resp(origin, exc)

    @router.post("/intent")
    async def post_feedback_intent(request: Request) -> JSONResponse:
        origin = None
        try:
            origin = _check_origin(request)
            svc = _service(request)
            body = await _read_bounded_json(request)
            _reject_forged_identity(request, body)
            principal_id = _resolve_principal(request, required=True)
            res = svc.create_intent(
                principal_id=principal_id,
                foundup_id=body.get("foundup_id"),
                tile_id=body.get("tile_id"),
                target_kind=body.get("target_kind", "tile"),
                level=body.get("level", 0),
                source_revision=body.get("source_revision"),
                passage_anchor=body.get("passage_anchor"),
                video_id=body.get("video_id"),
                timestamp_sec=body.get("timestamp_sec"),
                audience=body.get("audience", "private"),
                ttl_seconds=body.get("ttl_seconds", _DEFAULT_TTL_SEC),
            )
            return JSONResponse(res, status_code=200, headers=_headers(origin))
        except TileFeedbackError as exc:
            return _err_resp(origin, exc)

    @router.post("/media-upload")
    async def post_feedback_media_upload(request: Request) -> JSONResponse:
        origin = None
        try:
            origin = _check_origin(request)
            svc = _service(request)
            _reject_forged_identity(request)
            principal_id = _resolve_principal(request, required=True)
            intent_token = request.headers.get("x-feedback-intent-token", "")
            content_type = request.headers.get("content-type", "")
            raw = await request.body()
            if len(raw) > _MAX_MEDIA_BYTES:
                raise TileFeedbackError(413, "payload_too_large", "Recorded video payload exceeds limit.")
            res = svc.store_media(
                principal_id=principal_id,
                intent_token=intent_token,
                content=raw,
                content_type=content_type,
            )
            return JSONResponse(res, status_code=200, headers=_headers(origin))
        except TileFeedbackError as exc:
            return _err_resp(origin, exc)

    @router.post("/attach")
    async def post_feedback_attach(request: Request) -> JSONResponse:
        origin = None
        try:
            origin = _check_origin(request)
            svc = _service(request)
            body = await _read_bounded_json(request)
            _reject_forged_identity(request, body)
            principal_id = _resolve_principal(request, required=True)
            res = svc.attach_reply(
                principal_id=principal_id,
                intent_token=body.get("intent_token"),
                idempotency_key=body.get("idempotency_key"),
                provider=body.get("provider"),
                provider_video_id=body.get("provider_video_id"),
                duration_sec=body.get("duration_sec"),
                consent_unlisted=body.get("consent_unlisted"),
                current_source_revision=body.get("current_source_revision"),
                media_id=body.get("media_id"),
                title=body.get("title", ""),
                caption=body.get("caption", ""),
            )
            return JSONResponse(res, status_code=200, headers=_headers(origin))
        except TileFeedbackError as exc:
            return _err_resp(origin, exc)

    @router.get("/list")
    def get_feedback_list(request: Request) -> JSONResponse:
        origin = None
        try:
            origin = _check_origin(request)
            svc = _service(request)
            _reject_forged_identity(request)
            principal_id = _resolve_principal(request, required=False)
            qp = request.query_params
            ts_raw = qp.get("timestamp_sec")
            ts_val: Optional[int] = None
            if ts_raw is not None and ts_raw != "":
                try:
                    ts_val = int(ts_raw)
                except ValueError as exc:
                    raise TileFeedbackError(400, "invalid_field", "Invalid timestamp_sec.") from exc
            items = svc.list_replies(
                principal_id=principal_id,
                foundup_id=qp.get("foundup_id"),
                tile_id=qp.get("tile_id") or None,
                source_revision=qp.get("source_revision") or None,
                video_id=qp.get("video_id") or None,
                timestamp_sec=ts_val,
            )
            return JSONResponse(
                {"status": "ready", "replies": items},
                status_code=200,
                headers=_headers(origin),
            )
        except TileFeedbackError as exc:
            return _err_resp(origin, exc)

    @router.get("/media/{reply_id}")
    def get_feedback_media(request: Request, reply_id: str) -> Response:
        origin = None
        try:
            origin = _check_origin(request)
            svc = _service(request)
            _reject_forged_identity(request)
            principal_id = _resolve_principal(request, required=True)
            media = svc.authorize_media_playback(principal_id=principal_id, reply_id=reply_id)
            raw_bytes: bytes = media["content"]
            total = len(raw_bytes)
            hdrs = _headers(origin)
            hdrs["Accept-Ranges"] = "bytes"
            range_hdr = request.headers.get("range", "").strip()
            if range_hdr and total > 0:
                m = _RANGE_RE.fullmatch(range_hdr)
                if m is None:
                    raise TileFeedbackError(416, "invalid_range", "Unsatisfiable byte range.")
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else total - 1
                if start >= total or end < start:
                    raise TileFeedbackError(416, "invalid_range", "Unsatisfiable byte range.")
                end = min(end, total - 1)
                hdrs["Content-Range"] = f"bytes {start}-{end}/{total}"
                hdrs["Content-Length"] = str(end - start + 1)
                return Response(
                    content=raw_bytes[start : end + 1],
                    status_code=206,
                    media_type=media["media_type"],
                    headers=hdrs,
                )
            hdrs["Content-Length"] = str(total)
            return Response(
                content=raw_bytes,
                media_type=media["media_type"],
                headers=hdrs,
            )
        except TileFeedbackError as exc:
            return _err_resp(origin, exc)

    @router.post("/moderate")
    async def post_feedback_moderate(request: Request) -> JSONResponse:
        origin = None
        try:
            origin = _check_origin(request)
            svc = _service(request)
            body = await _read_bounded_json(request)
            _reject_forged_identity(request, body)
            operator_id = _resolve_principal(request, required=True)
            res = svc.moderate_reply(
                operator_id=operator_id,
                reply_id=body.get("reply_id", ""),
                action=body.get("action", ""),
                reason=body.get("reason", ""),
            )
            return JSONResponse(res, status_code=200, headers=_headers(origin))
        except TileFeedbackError as exc:
            return _err_resp(origin, exc)

    return router
