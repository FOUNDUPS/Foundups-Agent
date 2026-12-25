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


# =============================================================================
# Studio Ask SEO Audit, Prompt Builder, Chapter Composer & Related-Video Matcher
# =============================================================================

_SEO_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "about",
    "what", "when", "where", "how", "why", "who", "are", "was", "were", "have",
    "has", "had", "not", "but", "you", "our", "out", "all", "can", "will", "just",
})

_RAW_SLUG_RE = re.compile(
    r"^(?:img|vid|mvi|dsc|mov|pxl|clip|part|test|recording|replay|livestream|stream|raw|cut|edit|draft)"
    r"(?:[\s_#-]*\d+[\w\s_#.-]*)?$",
    re.IGNORECASE,
)

_CLIP_RANGE_OR_STREAM_DUMP_RE = re.compile(
    r"^(?:\d+(?::\d+){0,2}\s*-\s*\d+(?::\d+){1,2}\s+from\b|(?:clip|highlight|cut)\s+from\b|#\w+\s+.*\b\d{1,2}\s+\d{1,2}\s+20\d{2}\b)",
    re.IGNORECASE,
)

_CHAPTER_LINE_RE = re.compile(r"(?m)^\s*0:00\b")


def seo_enhance_enabled() -> bool:
    """True when live SEO audit/enhancement is enabled via YT_STUDIO_SEO_ENHANCE=1."""
    return os.getenv("YT_STUDIO_SEO_ENHANCE", "0").strip().lower() in {"1", "true", "yes", "on"}


def _human_body(description: str) -> str:
    return (description or "").split("[Ask Studio video index ", 1)[0].split("M2M_CONTEXT", 1)[0].strip()


def _prose_without_tags_or_urls(text: str) -> str:
    cleaned = re.sub(r"(?i)(?:https?://|www\.)\S+", " ", text or "")
    cleaned = re.sub(r"(?:^|\s)#\w+", " ", cleaned)
    return " ".join(cleaned.split())


def _content_tokens(text: str) -> set:
    words = re.findall(r"[A-Za-z0-9]{3,}", (text or "").casefold())
    return {w for w in words if w not in _SEO_STOPWORDS and not w.isdigit()}


def _parsed_ask_answer(index, video_id: str):
    from .ask_answer import answer_summary
    if not isinstance(index, dict):
        return None
    raw = (index.get("gemini_summary") or {}).get("ask_response") if isinstance(index.get("gemini_summary"), dict) else None
    if not isinstance(raw, str) or not answer_summary(raw, video_id):
        return None
    try:
        parsed = json.loads(raw)
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def load_channel_rsi_signals(channel_key: str, *, base_dir=None) -> dict:
    """Read persisted channel-relative top-performer insights (_rsi_view_cohort.json) if available."""
    if not isinstance(channel_key, str) or not channel_key.strip():
        return {}
    from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import get_index_base_dir
    root = Path(base_dir) if base_dir is not None else get_index_base_dir()
    path = root / channel_key.strip().lower() / "_rsi_view_cohort.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def audit_video_seo(
    title: str,
    description: str,
    *,
    video_id: str = "",
    content_type: str = "short",
    index=None,
) -> list:
    """Audit title and description for YouTube search/discovery SEO gaps.

    Returns ordered diagnostic reason codes (empty list when copy is already SEO-sound).
    Never mutates DOM or artifacts.
    """
    from .ask_answer import usable_creation_fields
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import metadata_audit_issues

    issues = list(metadata_audit_issues(title or "", description or ""))
    title_prose = _prose_without_tags_or_urls(title or "")
    inline_title_hashtags = re.findall(r"(?:^|\s)#\w+", title or "")
    if "title_missing_or_placeholder" not in issues:
        if len(title_prose) < 18 or _RAW_SLUG_RE.fullmatch(title_prose) or "_" in (title or ""):
            issues.append("seo_title_filename_or_stub")
        elif (
            _CLIP_RANGE_OR_STREAM_DUMP_RE.search((title or "").strip())
            or len(inline_title_hashtags) >= 3
            or (len(title_prose) >= 18 and any(ch.isalpha() for ch in title_prose) and title_prose == title_prose.lower())
        ):
            issues.append("seo_title_ask_upgrade_recommended")

    body = _human_body(description or "")
    body_prose = _prose_without_tags_or_urls(body)
    if "description_missing" not in issues and len(body_prose) < 60:
        issues.append("seo_description_thin")

    answer = _parsed_ask_answer(index, video_id) if video_id and isinstance(index, dict) else None
    if isinstance(index, dict) and video_id and answer is not None:
        if not usable_creation_fields(answer):
            issues.append("seo_creation_fields_missing")
        category = str(answer.get("content_category") or "").strip().casefold()
        if (
            category != "ffcpln_music"
            and (answer.get("title_optimized") is False or answer.get("title_needs_upgrade") is True)
            and "seo_title_filename_or_stub" not in issues
            and "seo_title_ask_upgrade_recommended" not in issues
        ):
            issues.append("seo_title_ask_upgrade_recommended")
        topics = [t for t in (answer.get("topics") or ()) if isinstance(t, str) and t.strip()]
        if category and category != "ffcpln_music" and topics and "seo_title_filename_or_stub" not in issues:
            topic_tokens = set()
            for t in topics:
                topic_tokens |= _content_tokens(t)
            suggested_tokens = _content_tokens(str(answer.get("suggested_title") or ""))
            reference_tokens = topic_tokens | suggested_tokens
            title_tokens = _content_tokens(title_prose)
            if reference_tokens and title_tokens and not (title_tokens & reference_tokens) and len(title_prose) < 42:
                issues.append("seo_title_weak_topic_alignment")

        if content_type == "upload":
            segments = answer.get("segments") or []
            if (isinstance(segments, list) and len(segments) >= 2
                    and str((segments[0] or {}).get("time") or "").strip() in {"0:00", "00:00"}
                    and not _CHAPTER_LINE_RE.search(body)):
                issues.append("seo_chapters_missing")

    return list(dict.fromkeys(issues))


def build_youtube_chapters(segments, *, max_chapters: int = 12) -> str:
    """Build a YouTube-compliant 0:00-anchored chapter block from verified Ask Studio segments."""
    from .ask_answer import _has_content
    if not isinstance(segments, (list, tuple)) or len(segments) < 2:
        return ""
    lines = []
    seen_times = set()
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        ts = str(seg.get("time") or "").strip()
        if not re.fullmatch(r"(?:\d+:[0-5]\d|\d+):[0-5]\d", ts) or ts in seen_times:
            continue
        label_src = str(seg.get("topic") or "").strip()
        if not _has_content(label_src) or label_src.casefold() in {"introduction", "intro", "main point", "conclusion"}:
            summary_src = str(seg.get("summary") or "").strip()
            label_src = summary_src.split(".", 1)[0].strip() or label_src
        label = re.sub(r"[\r\n<>]+", " ", label_src).strip()
        if len(label) > 64:
            label = label[:61].rstrip() + "..."
        if not label:
            continue
        seen_times.add(ts)
        lines.append(f"{ts} {label}")
        if len(lines) >= max_chapters:
            break
    if len(lines) < 2 or not lines[0].startswith(("0:00 ", "00:00 ")):
        return ""
    if lines[0].startswith("00:00 "):
        lines[0] = "0:00 " + lines[0][6:]
    return "Chapters:\n" + "\n".join(lines)


def build_seo_ask_prompt(
    title: str,
    video_id: str,
    *,
    content_type: str = "short",
    channel_entry=None,
    winning_topics=(),
) -> str:
    """Build a single-line, video-ID-pinned Ask Studio prompt tailored for SEO title & description quality."""
    safe_title = " ".join((title or "").split()).replace('"', "'")
    kind_rule = (
        "Format is Long-Form Video (16:9): craft a compelling 50-85 char search-intent suggested_title, "
        "a 2-paragraph keyword-rich viewer_description (180-420 chars, strongest search hook in the first 140 chars), "
        "and accurate 0:00-anchored chapter segments."
        if content_type == "upload"
        else "Format is YouTube Short (9:16): craft a punchy 40-75 char curiosity + search-keyword suggested_title "
             "and a crisp 2-sentence above-the-fold viewer_description (110-240 chars) grounded strictly in the clip."
    )
    voice_clause = ""
    if isinstance(channel_entry, dict):
        ch_name = " ".join(str(channel_entry.get("name") or "").split()).replace('"', "'")
        shorts_cfg = channel_entry.get("shorts") or {}
        if shorts_cfg.get("made_for_kids") is True:
            voice_clause = f" Channel is {ch_name} (family-friendly kids storytime tone; no adult/political framing)."
        elif ch_name:
            voice_clause = f" Align tone with channel {ch_name} while staying 100% faithful to this video's actual audio/visuals."

    clean_winners = [
        " ".join(str(t).split()).replace('"', "'")
        for t in (winning_topics or ())
        if isinstance(t, str) and str(t).strip()
    ][:4]
    cohort_clause = (
        f" Where factually relevant to this video, weave natural phrasing related to top channel themes ({', '.join(clean_winners)})."
        if clean_winners
        else ""
    )
    return (
        f'Analyze and SEO-audit the video titled "{safe_title}" (video id {video_id}, '
        f"studio.youtube.com/video/{video_id}). {kind_rule}{voice_clause}{cohort_clause} "
        "Audit the current title and replace dated, filename, or generic phrasing with specific searchable terms grounded in the video; "
        "never invent links or URLs. Use real timestamps starting at 0:00 and replace every placeholder. "
        f'Respond ONLY with a JSON index: {{"source_video_id":"{video_id}",'
        '"content_category":"...","topics":["..."],"suggested_title":"...","viewer_description":"...",'
        '"segments":[{"time":"0:00","topic":"...","summary":"..."}]}'
    )


def compose_seo_copy(
    title: str,
    description: str,
    payload: str,
    video_id: str,
    *,
    content_type: str = "short",
    seo_issues=(),
    allow_title_upgrade: bool = True,
    allow_description_upgrade: bool = True,
):
    """Compose upgraded (title, indexed_description) from a verified Ask Studio payload."""
    from .ask_answer import _has_content, answer_summary, indexed_description
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import metadata_audit_issues

    if not answer_summary(payload, video_id):
        raise ValueError("unbound_answer")
    answer = json.loads(payload)
    issue_set = set(seo_issues or ())

    new_title = (title or "").strip()
    suggested_title = str(answer.get("suggested_title") or "").strip()
    title_needs_upgrade = bool(
        issue_set & {
            "title_missing_or_placeholder",
            "seo_title_filename_or_stub",
            "seo_title_weak_topic_alignment",
            "seo_title_ask_upgrade_recommended",
        }
    )
    if (allow_title_upgrade and title_needs_upgrade and _has_content(suggested_title)
            and not any(c in suggested_title for c in "\r\n<>")
            and not re.search(r"(?i)(?:https?://|www\.)", suggested_title)
            and len(suggested_title.encode("utf-16-le")) // 2 <= 100
            and "title_missing_or_placeholder" not in metadata_audit_issues(suggested_title, "Valid description.")):
        new_title = suggested_title

    raw_desc = description or ""
    authored = _human_body(raw_desc)
    if "[/Ask Studio video index]" in raw_desc:
        tail_after = raw_desc.split("[/Ask Studio video index]", 1)[1].strip()
        if tail_after:
            authored = f"{authored}\n{tail_after}".strip() if authored else tail_after

    links = list(dict.fromkeys(re.findall(r"(?i)(?:https?://|www\.)[^\s<>]+", authored)))
    existing_tags = list(dict.fromkeys(re.findall(r"(?<!\w)#\w{2,60}", authored)))
    viewer_desc = str(answer.get("viewer_description") or "").strip() or (answer_summary(payload, video_id) or "").strip()
    viewer_desc = re.sub(r"[<>]+", "", viewer_desc).strip()

    body = authored
    if allow_description_upgrade:
        if ("description_missing" in issue_set or "seo_description_thin" in issue_set) and viewer_desc:
            if not re.search(r"(?i)(?:https?://|www\.)", viewer_desc):
                parts = [viewer_desc]
                prose_only = _prose_without_tags_or_urls(authored)
                if (len(prose_only) >= 12
                        and prose_only.casefold() not in {"tbd", "n/a", "description", "none"}
                        and prose_only.casefold() not in viewer_desc.casefold()):
                    parts.append(prose_only)
                if links:
                    parts.append("\n".join(links))
                if existing_tags:
                    parts.append(" ".join(existing_tags))
                body = "\n\n".join(p for p in parts if p)

        if content_type == "upload" and "seo_chapters_missing" in issue_set and not _CHAPTER_LINE_RE.search(body):
            chapters = build_youtube_chapters(answer.get("segments") or ())
            if chapters:
                body = f"{body.rstrip()}\n\n{chapters}".strip() if body.strip() else chapters

    final_desc = indexed_description(body, payload, video_id)
    if metadata_audit_issues(new_title, final_desc):
        raise ValueError("seo_copy_failed_audit")
    return new_title, final_desc


def _max_segment_seconds(index: dict, video_id: str) -> int:
    """Return max verified segment timestamp in seconds (Long-Form >= 180s heuristic when tracker absent)."""
    ans = _parsed_ask_answer(index, video_id)
    segments = (ans or {}).get("segments") if isinstance(ans, dict) else None
    if not isinstance(segments, list):
        segments = ((index.get("audio") or {}).get("segments") if isinstance(index.get("audio"), dict) else None) or []
    best = 0
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        ts = str(seg.get("time") or "").strip()
        parts = ts.split(":")
        try:
            if len(parts) == 2:
                sec = int(parts[0]) * 60 + int(parts[1])
            elif len(parts) == 3:
                sec = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            else:
                continue
            best = max(best, sec)
        except ValueError:
            continue
    return best


def select_related_longform_video(
    channel_key: str,
    short_video_id: str,
    short_index,
    *,
    short_title: str = "",
    base_dir=None,
    schedule_dir=None,
):
    """Select the highest-overlap same-channel Long-Form (`upload`) video to link as a Short's Related Video.

    Fail-closed: never links a Short to itself, never links without >= 1 shared topic/title token,
    and requires Long-Form provenance (`schedule_upload_<channel_id>.json`, `schedule_<channel_id>_videos.json`,
    explicit `content_type == "upload"`, or verified timestamps >= 180s such as 5-minute highlights).
    """
    if not isinstance(channel_key, str) or not channel_key.strip() or not short_video_id:
        return None
    from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import get_index_base_dir
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key

    root = Path(base_dir) if base_dir is not None else get_index_base_dir()
    ch_dir = root / channel_key.strip().lower()
    if not ch_dir.is_dir():
        return None

    short_topics = set()
    if isinstance(short_index, dict):
        for t in ((short_index.get("metadata") or {}).get("topics") or ()):
            if isinstance(t, str):
                short_topics |= _content_tokens(t)
        ans = _parsed_ask_answer(short_index, short_video_id)
        if isinstance(ans, dict):
            for t in (ans.get("topics") or ()):
                if isinstance(t, str):
                    short_topics |= _content_tokens(t)
            short_topics |= _content_tokens(str(ans.get("suggested_title") or ""))
    short_title_tokens = _content_tokens(short_title or str((short_index or {}).get("title") or ""))
    query_tokens = short_topics | short_title_tokens
    if not query_tokens:
        return None

    known_upload_ids = set()
    entry = get_channel_by_key(channel_key) or {}
    ch_id = str(entry.get("id") or "").strip()
    sched_root = (
        Path(schedule_dir)
        if schedule_dir is not None
        else Path("modules/platform_integration/youtube_shorts_scheduler/memory")
    )
    if ch_id:
        for fname in (f"schedule_upload_{ch_id}.json", f"schedule_{ch_id}_videos.json"):
            v_sched = sched_root / fname
            if v_sched.is_file():
                try:
                    sdata = json.loads(v_sched.read_text(encoding="utf-8"))
                    for slot_vids in (sdata.get("schedule") or {}).values():
                        if isinstance(slot_vids, list):
                            known_upload_ids.update(str(v) for v in slot_vids if isinstance(v, str))
                    for row in (sdata.get("occupied_slots") or ()):
                        if isinstance(row, dict) and isinstance(row.get("video_id"), str):
                            known_upload_ids.add(row["video_id"])
                except (OSError, ValueError):
                    pass

    rsi = load_channel_rsi_signals(channel_key, base_dir=root)
    top_rank = {vid: idx for idx, vid in enumerate(((rsi.get("cohort") or {}).get("top_video_ids") or ()))}

    best_choice = None
    for cand_file in sorted(ch_dir.glob("*.json")):
        if cand_file.name.startswith("_"):
            continue
        cand_id = cand_file.stem
        if cand_id == short_video_id or not re.fullmatch(r"[\w-]{11}", cand_id, re.ASCII):
            continue
        try:
            cdata = json.loads(cand_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(cdata, dict):
            continue
        is_longform = (
            cand_id in known_upload_ids
            or str(cdata.get("content_type") or "").strip().lower() == "upload"
            or str((cdata.get("metadata") or {}).get("content_type") or "").strip().lower() == "upload"
            or _max_segment_seconds(cdata, cand_id) >= 180
        )
        if not is_longform:
            continue

        cand_ans = _parsed_ask_answer(cdata, cand_id)
        cand_title = str((cand_ans or {}).get("suggested_title") or cdata.get("title") or "").strip()
        cand_topics = set()
        for t in ((cdata.get("metadata") or {}).get("topics") or ()):
            if isinstance(t, str):
                cand_topics |= _content_tokens(t)
        if isinstance(cand_ans, dict):
            for t in (cand_ans.get("topics") or ()):
                if isinstance(t, str):
                    cand_topics |= _content_tokens(t)
        cand_title_tokens = _content_tokens(cand_title)

        shared_topics = short_topics & (cand_topics | cand_title_tokens)
        shared_titles = short_title_tokens & (cand_topics | cand_title_tokens)
        shared_all = shared_topics | shared_titles
        if not shared_all:
            continue

        score = 2 * len(shared_topics) + len(shared_titles)
        top_bonus = 100 - top_rank[cand_id] if cand_id in top_rank else 0
        indexed_at = str(cdata.get("indexed_at") or "")
        sort_key = (score, top_bonus, indexed_at)
        payload = {
            "related_video_id": cand_id,
            "related_title": cand_title,
            "score": score,
            "shared_tokens": sorted(shared_all),
        }
        if best_choice is None or sort_key > best_choice[0]:
            best_choice = (sort_key, payload)

    return best_choice[1] if best_choice is not None else None
