"""Private excerpt reviews and independent public reach observations in the index catalog.

These records cannot authorize Studio writes or establish causality.
"""

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3

from .video_index_metadata_db import DEFAULT_DB_PATH, _connect, _init_db


def _utc(value):
    at = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if at.utcoffset() is None:
        raise ValueError("timezone_required")
    return at.astimezone(timezone.utc).isoformat(timespec="microseconds")


def record_public_views(*, channel_id, requested_ids, items, observed_at, db_path: Path = DEFAULT_DB_PATH):
    """Ingest one successful videos.list response. Fail closed on foreign or duplicate rows."""
    if (not isinstance(channel_id, str) or not re.fullmatch(r"UC[\w-]{22}", channel_id, re.ASCII)
            or not isinstance(requested_ids, (tuple, list)) or not 1 <= len(requested_ids) <= 50
            or not all(isinstance(v, str) and re.fullmatch(r"[\w-]{11}", v, re.ASCII) for v in requested_ids)
            or len(set(requested_ids)) != len(requested_ids) or not isinstance(items, list)):
        raise ValueError("invalid_public_batch")
    observed = _utc(observed_at)
    seen = set()
    rows = {}
    for item in items:
        video = item["id"]
        snippet, status = item["snippet"], item["status"]
        if video not in requested_ids or video in seen or snippet["channelId"] != channel_id:
            raise ValueError("video_identity_mismatch")
        seen.add(video)
        if (status.get("privacyStatus") != "public" or status.get("uploadStatus") != "processed"
                or snippet.get("liveBroadcastContent") != "none"):
            continue
        count = (item.get("statistics") or {}).get("viewCount")
        if not isinstance(count, str) or not re.fullmatch(r"[0-9]+", count):
            continue
        published = _utc(snippet["publishedAt"])
        if published <= observed:
            rows[video] = (published, int(count))
    with _connect(db_path) as conn, conn:
        _init_db(conn)
        conn.execute("""CREATE TABLE IF NOT EXISTS video_view_observations (
            channel_id TEXT NOT NULL, video_id TEXT NOT NULL, observed_at TEXT NOT NULL,
            published_at TEXT, view_count INTEGER CHECK(view_count >= 0),
            PRIMARY KEY (channel_id, video_id, observed_at))""")
        # Missing, hidden and live rows suppress an older public result. Never
        # convert an unavailable counter to zero or silently rewrite a receipt.
        for video in requested_ids:
            key = (channel_id, video, observed)
            values = rows.get(video, (None, None))
            conn.execute("INSERT OR IGNORE INTO video_view_observations VALUES (?,?,?,?,?)", key + values)
            stored = conn.execute("""SELECT published_at, view_count FROM video_view_observations
                WHERE channel_id=? AND video_id=? AND observed_at=?""", key).fetchone()
            if stored != values:
                raise ValueError("conflicting_view_observation")
    return len(rows)


def archive_review(*, channel_id, published_before, limit, db_path: Path = DEFAULT_DB_PATH, video_ids=None):
    """Return the most viewed older public videos, with growth only for comparable observations."""
    if type(limit) is not int or limit < 1:
        raise ValueError("positive_limit_required")
    if not db_path.is_file():
        return []
    cutoff = _utc(published_before)
    with _connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='video_view_observations'").fetchone():
            return []
        conn.row_factory = sqlite3.Row
        # Limit only after filtering to this page, or popular off-page rows displace all visible ones.
        scope = ""
        args = [channel_id]
        if video_ids is not None:
            scope = " AND video_id IN (SELECT value FROM json_each(?))"
            args.append(json.dumps(list(video_ids)))
        rows = conn.execute("""
            WITH scoped AS (
                SELECT *, ROW_NUMBER() OVER by_video AS recency,
                       LEAD(observed_at) OVER by_video AS prior_time,
                       LEAD(view_count) OVER by_video AS prior_count,
                       LEAD(published_at) OVER by_video AS prior_publication
                FROM video_view_observations WHERE channel_id=?""" + scope + """
                WINDOW by_video AS (PARTITION BY video_id ORDER BY observed_at DESC)
            )
            SELECT * FROM scoped WHERE recency=1 AND view_count IS NOT NULL AND published_at < ?
            ORDER BY view_count DESC, published_at, video_id LIMIT ?
        """, (*args, cutoff, limit)).fetchall()
    current, prior = [], []
    for row in rows:
        current.append({k: row[k] for k in ("channel_id", "video_id", "published_at", "observed_at", "view_count")})
        if row["prior_publication"] == row["published_at"]:
            prior.append(dict(video_id=row["video_id"], observed_at=row["prior_time"], view_count=row["prior_count"]))
    # Catalog indexing does not require the optional Shorts publishing stack.
    from modules.communication.youtube_shorts.src.kids_research import rank_observed_growth
    growth = rank_observed_growth({"videos": current}, {"videos": prior})
    return sorted(growth, key=lambda v: (-v["view_count"], v["published_at"], v["video_id"]))



def prioritize_visible_work(candidates, *, occupied, unresolved, reviewed):
    """Order only eligible, same-catalogue IDs. Never invent work from a past snapshot."""
    visible = dict.fromkeys(candidates)
    for video in unresolved:
        visible.pop(video, None)
    order = dict.fromkeys(v for v in occupied if v in visible)
    order.update((v, None) for v in reviewed if v in visible)
    order.update(visible)
    return list(order)


def rank_catalog_work(candidates, channel_id, index_root):
    """Use the existing channel ledger for priority only. Reservations alone are not proof."""
    from modules.communication.livechat.src.operator_command_queue import get_unresolved_scheduling_claims
    from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker

    if not candidates:
        return []
    unresolved = [q["video_id"] for q in get_unresolved_scheduling_claims(channel_id)]
    tracker = ScheduleTracker(channel_id, persist=False)
    from .copy_review import pending_reviews, review_enabled
    pending = pending_reviews(channel_id, db_path=Path(index_root) / "metadata.sqlite3") if review_enabled() else []
    priority = set(pending)
    occupied = sorted((row["video_id"] for row in tracker.occupied_slots), key=lambda v: v not in priority)
    # Published reach is only an observation. Leave a discovery opportunity
    # for unassessed work even when the first page has many reviewed clips.
    reviews = find_clip_reviews(channel_id=channel_id, db_path=Path(index_root) / "metadata.sqlite3",
                                video_ids=candidates)
    rated = dict.fromkeys(row["video_id"] for row in reviews)
    protected = set(occupied) | set(unresolved)
    unseen = [v for v in candidates if v not in rated and v not in protected]
    return prioritize_visible_work(candidates, occupied=occupied, unresolved=unresolved,
                                   reviewed=[*pending, *unseen[:1], *rated])

# WSP 15 editorial adaptation. These dimensions describe a source excerpt.
# An execution backlog has a separate MPS score and owner.
CLIP_DIMENSIONS = ("historical_relevance", "standalone_narrative", "novelty", "channel_fit")


def _clip_key(channel_id, video_id, start, end):
    if (not isinstance(channel_id, str) or not re.fullmatch(r"UC[\w-]{22}", channel_id, re.ASCII)
            or not isinstance(video_id, str) or not re.fullmatch(r"[\w-]{11}", video_id, re.ASCII)
            or not all(type(t) in (float, int) and math.isfinite(t) for t in (start, end))
            or not 0 <= round(start * 1000) < round(end * 1000)):
        raise ValueError("invalid_clip_identity")
    return channel_id, video_id, round(start * 1000), round(end * 1000)


def index_clip_candidates(channel_id, video_id, candidates, *, db_path=DEFAULT_DB_PATH):
    """Index timed evidence, preserving prior reviews and rejecting conflicting input."""
    rows = []
    for clip in candidates:
        key = _clip_key(channel_id, video_id, clip.start_time, clip.end_time)
        if (clip.source_video != video_id or not clip.moments
                or not all(clip.start_time <= m["start"] < m["end"] <= clip.end_time for m in clip.moments)
                or not any(m["content"].strip() for m in clip.moments)):
            raise ValueError("clip_source_mismatch")
        rows.append((*key, json.dumps(clip.moments, ensure_ascii=False)))
    if not rows:
        return
    with _connect(Path(db_path)) as conn, conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS clip_candidates (
            channel_id TEXT NOT NULL, video_id TEXT NOT NULL, start_ms INTEGER NOT NULL,
            end_ms INTEGER NOT NULL, moments TEXT NOT NULL, review TEXT,
            PRIMARY KEY(channel_id,video_id,start_ms,end_ms))""")
        conn.executemany("""INSERT OR IGNORE INTO clip_candidates
            (channel_id,video_id,start_ms,end_ms,moments) VALUES (?,?,?,?,?)""", rows)
        for *key, moments in rows:
            stored, = conn.execute("""SELECT moments FROM clip_candidates
                WHERE channel_id=? AND video_id=? AND start_ms=? AND end_ms=?""", key).fetchone()
            if json.loads(stored) != json.loads(moments):
                raise ValueError("conflicting_clip_evidence")


def review_indexed_clip(channel_id, clip, *, source_path, duration, source_item, destination,
                        scores, topics, rationale, clarity, confidence, reviewer,
                        db_path=DEFAULT_DB_PATH):
    """Record a private, versioned editorial judgement against exact indexed source evidence.

    A source file and human/model review are required. Neither an Ask summary nor
    a view count supplies missing assessments. Rights and publication stay external.
    """
    key = _clip_key(channel_id, clip.source_video, clip.start_time, clip.end_time)
    path = Path(source_path)
    if (path.stem != clip.source_video or not path.is_file() or not path.stat().st_size
            or type(duration) not in (int, float) or not math.isfinite(duration) or duration < clip.end_time
            or not isinstance(destination, str) or not re.fullmatch(r"UC[\w-]{22}", destination, re.ASCII)):
        raise ValueError("source_file_or_destination_mismatch")
    if (not isinstance(scores, dict) or set(scores) != set(CLIP_DIMENSIONS)
            or not all(type(v) is int and 1 <= v <= 5 for v in scores.values())
            or not isinstance(topics, (list, tuple)) or not topics
            or not all(isinstance(t, str) and t.strip() for t in [*topics, reviewer, rationale, clarity])
            or confidence not in ("high", "medium", "low")):
        raise ValueError("incomplete_editorial_evidence")
    if (not isinstance(source_item, dict) or source_item.get("id") != clip.source_video
            or not isinstance(source_item.get("snippet"), dict)
            or source_item["snippet"].get("channelId") != channel_id
            or not isinstance(source_item["snippet"].get("publishedAt"), str)):
        raise ValueError("clip_source_mismatch")
    published = _utc(source_item["snippet"]["publishedAt"])
    with path.open("rb") as media:
        digest = hashlib.file_digest(media, "sha256").hexdigest()
    total = sum(scores.values())
    review = dict(version="clip_editorial_v1", scores=scores, total=total,
                  priority=next(p for minimum, p in ((16, "P0"), (13, "P1"), (10, "P2"), (7, "P3"), (4, "P4"))
                                if total >= minimum),
                  reviewer=reviewer, rationale=rationale, clarity=clarity, confidence=confidence,
                  topics=sorted({t.strip().casefold() for t in topics}), destination=destination,
                  published_at=published, source_sha256=digest, rights_status="unverified")
    with _connect(Path(db_path)) as conn, conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='clip_candidates'").fetchone():
            raise ValueError("unknown_clip")
        match = conn.execute("""SELECT moments,review FROM clip_candidates
            WHERE channel_id=? AND video_id=? AND start_ms=? AND end_ms=?""", key).fetchone()
        if not match or json.loads(match[0]) != clip.moments:
            raise ValueError("unknown_clip")
        if match[1]:
            if json.loads(match[1]) != review:
                raise ValueError("conflicting_clip_review")
            return review
        changed = conn.execute("""UPDATE clip_candidates SET review=?
            WHERE channel_id=? AND video_id=? AND start_ms=? AND end_ms=? AND review IS NULL""",
            (json.dumps(review, ensure_ascii=False), *key))
        if changed.rowcount != 1:
            raise ValueError("concurrent_clip_review")
    return review


def find_clip_reviews(*, channel_id, db_path=DEFAULT_DB_PATH, topic=None, destination=None,
                      published_before=None, video_ids=None):
    """Retrieve grounded excerpts within the requested channel and evidence window."""
    path = Path(db_path)
    if not path.is_file():
        return []
    with _connect(path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='clip_candidates'").fetchone():
            return []
        sql = """SELECT video_id,start_ms,end_ms,review FROM clip_candidates
                 WHERE channel_id=? AND review IS NOT NULL"""
        args = [channel_id]
        if video_ids is not None:
            sql += " AND video_id IN (SELECT value FROM json_each(?))"
            args.append(json.dumps(list(video_ids)))
        if topic is not None:
            sql += " AND ? IN (SELECT value FROM json_each(review,'$.topics'))"
            args.append(topic.strip().casefold())
        if destination is not None:
            sql += " AND json_extract(review,'$.destination')=?"
            args.append(destination)
        if published_before is not None:
            sql += " AND json_extract(review,'$.published_at')<?"
            args.append(_utc(published_before))
        sql += " ORDER BY json_extract(review,'$.total') DESC, video_id, start_ms, end_ms"
        return [dict(json.loads(r), channel_id=channel_id, video_id=v, start_ms=a, end_ms=b)
                for v, a, b, r in conn.execute(sql, args)]
