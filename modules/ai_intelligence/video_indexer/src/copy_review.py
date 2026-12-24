"""Private, per-video work evidence for the existing Studio Ask and draft audit owners."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import unicodedata

from .video_index_metadata_db import _connect


def review_enabled():
    return os.getenv("YT_STUDIO_COPY_REVIEW", "0") == "1"


def _fingerprint(text):
    normalized = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    return hashlib.sha256(normalized.encode()).hexdigest() if normalized else ""


def _pair(title, description):
    body = description.split("[Ask Studio video index ", 1)[0].split("M2M_CONTEXT", 1)[0]
    return _fingerprint(title), _fingerprint(body)


def _ensure(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS studio_copy_review (
        channel_id TEXT NOT NULL, video_id TEXT NOT NULL, title_digest TEXT NOT NULL,
        body_digest TEXT NOT NULL, reason TEXT NOT NULL, notice TEXT, observed_at TEXT NOT NULL,
        PRIMARY KEY(channel_id,video_id))""")
    conn.execute("""CREATE INDEX IF NOT EXISTS studio_copy_pair
                    ON studio_copy_review(channel_id,title_digest,body_digest)""")


def observe_copy(channel_id, video_id, title, description, *, db_path, notice=None):
    """Called on a clean, identity-checked editor. Record digests only, even for the first sibling."""
    if (not re.fullmatch(r"UC[\w-]{22}", channel_id, re.ASCII)
            or not re.fullmatch(r"[\w-]{11}", video_id, re.ASCII)
            or not isinstance(title, str) or not isinstance(description, str)):
        raise ValueError("invalid_copy_source")
    a, b = _pair(title, description)
    at = datetime.now(timezone.utc).isoformat()
    with _connect(Path(db_path)) as conn, conn:
        _ensure(conn)
        # Acquire the SQLite write lock before comparing siblings, including on first observation.
        reason = "same_fields" if a and a == b else "observed"
        conn.execute("""INSERT INTO studio_copy_review VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(channel_id,video_id) DO UPDATE SET
            title_digest=excluded.title_digest,body_digest=excluded.body_digest,
            reason=CASE WHEN title_digest=excluded.title_digest AND body_digest=excluded.body_digest
                        THEN reason ELSE excluded.reason END,
            notice=excluded.notice,observed_at=excluded.observed_at""",
            (channel_id, video_id, a, b, reason, notice, at))
        if a and b and conn.execute("""SELECT 1 FROM studio_copy_review
                WHERE channel_id=? AND video_id<>? AND title_digest=? AND body_digest=?""",
                (channel_id, video_id, a, b)).fetchone():
            conn.execute("""UPDATE studio_copy_review SET reason='reused_pair'
                WHERE channel_id=? AND title_digest=? AND body_digest=?""", (channel_id, a, b))
        return _current(conn, channel_id, video_id, a, b)


def _current(conn, channel_id, video_id, a, b):
    row = conn.execute("""SELECT reason,notice FROM studio_copy_review
            WHERE channel_id=? AND video_id=? AND title_digest=? AND body_digest=?""",
            (channel_id, video_id, a, b)).fetchone()
    if not row:
        return None
    reason, notice = row
    return notice or (reason if reason != "observed" else None)


def current_review(channel_id, video_id, title, description, *, db_path):
    if not Path(db_path).is_file():
        return None
    with _connect(Path(db_path)) as conn:
        if not _has_reviews(conn):
            return None
        return _current(conn, channel_id, video_id, *_pair(title, description))


def _has_reviews(conn):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='studio_copy_review'").fetchone()


def pending_reviews(channel_id, *, db_path):
    """Use only to order IDs from the same, currently observed catalog."""
    if not Path(db_path).is_file():
        return []
    with _connect(Path(db_path)) as conn:
        if not _has_reviews(conn):
            return []
        return [r[0] for r in conn.execute("""SELECT video_id FROM studio_copy_review WHERE channel_id=?
                AND (reason<>'observed' OR notice IS NOT NULL)
                ORDER BY notice IS NOT NULL, observed_at, video_id""", (channel_id,))]


def replacement_copy(title, body, payload, video_id):
    """Use one bound Ask answer and keep existing links. Reject unchanged or unsafe suggestions."""
    from .ask_answer import answer_summary, indexed_description
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import metadata_audit_issues
    if not answer_summary(payload, video_id):
        raise ValueError("unbound_answer")
    answer = json.loads(payload)
    new_title = answer.get("suggested_title")
    new_body = answer.get("viewer_description")
    if (not all(isinstance(s, str) and s.strip() for s in (new_title, new_body))
            or any(c in new_title for c in "\r\n<>") or any(c in new_body for c in "<>")
            or len(new_title.encode("utf-16-le")) // 2 > 100
            or _fingerprint(new_title) == _fingerprint(new_body)
            or _fingerprint(new_title) == _fingerprint(title) or _fingerprint(new_body) == _pair(title, body)[1]
            or re.search(r"(?i)(?:https?://|www\.)", new_title + "\n" + new_body)
            or metadata_audit_issues(new_title, new_body)):
        raise ValueError("insufficient_clip_copy")
    # Validate any existing index before discarding the prior viewer text.
    indexed_description(body, payload, video_id)
    if "M2M_CONTEXT" in body:
        raise ValueError("legacy_context_present")
    authored = body.split("[Ask Studio video index ", 1)[0]
    if "[/Ask Studio video index]" in body:
        authored += "\n" + body.split("[/Ask Studio video index]", 1)[1]
    links = list(dict.fromkeys(re.findall(r"(?i)(?:https?://|www\.)[^\s<>]+", authored)))
    revised = "\n\n".join(filter(None, (new_body.strip(), "\n".join(links))))
    return new_title.strip(), indexed_description(revised, payload, video_id)
