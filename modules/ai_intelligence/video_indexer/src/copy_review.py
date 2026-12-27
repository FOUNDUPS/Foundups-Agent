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
    return os.getenv("YT_STUDIO_COPY_REVIEW", "0").strip().lower() in {"1", "true", "yes", "on"}


def no_ad_appeal_enabled(*, channel_id: str = "", channel_key: str = "", channel_entry=None) -> bool:
    """Explicit default-OFF opt-in gate (YT_AUTO_REFRAME_AND_APPEAL_NO_AD=1/true); always False on COPPA kids channels."""
    raw = os.getenv("YT_AUTO_REFRAME_AND_APPEAL_NO_AD", "0").strip().lower()
    if raw not in {"1", "true", "yes", "on"}:
        return False
    if channel_id or channel_key or isinstance(channel_entry, dict):
        try:
            from modules.infrastructure.shared_utilities.youtube_channel_registry import is_coppa_kids_channel
            if is_coppa_kids_channel(channel_id=channel_id, channel_key=channel_key, channel_entry=channel_entry):
                return False
        except Exception:
            pass
    return True


_COPPA_DISALLOWED_CTA_PATTERNS = (
    re.compile(r"(?i)\b(?:leave|drop|write|post)\s+(?:a\s+|your\s+)?comments?\b[^.\n!]*[.!]?"),
    re.compile(r"(?i)\bcomment\s+(?:down\s+)?below\b[^.\n!]*[.!]?"),
    re.compile(r"(?i)\blet\s+(?:us|me)\s+know\s+in\s+the\s+comments\b[^.\n!]*[.!]?"),
    re.compile(r"(?i)\b(?:turn\s+on|ring|hit|smash)\s+(?:the\s+|all\s+)?(?:notification\s+bell|notifications|bell)\b[^.\n!]*[.!]?"),
    re.compile(r"(?i)\b(?:follow|dm|message)\s+(?:us|me)\s+on\b[^.\n!]*[.!]?"),
    re.compile(r"(?i)\bjoin\s+(?:our|the)\s+(?:discord|patreon|telegram)\b[^.\n!]*[.!]?"),
)


def sanitize_coppa_kids_metadata(title: str, description: str) -> tuple:
    """Sanitize title and description for COPPA made_for_kids channels while preserving index blocks intact."""
    clean_title = str(title or "").strip()
    for pat in _COPPA_DISALLOWED_CTA_PATTERNS:
        clean_title = pat.sub("", clean_title)
    clean_title = re.sub(r"(?i)(?:https?://|www\.)\S+", "", clean_title)
    clean_title = " ".join(clean_title.split()).strip(" -–—|,:;") or str(title or "").strip()

    raw_desc = str(description or "")
    ask_block = ""
    m2m_block = ""
    working = raw_desc
    if "[Ask Studio video index " in working and "[/Ask Studio video index]" in working:
        head_a, _, rest_a = working.partition("[Ask Studio video index ")
        inner_a, _, tail_a = rest_a.partition("[/Ask Studio video index]")
        ask_block = f"[Ask Studio video index {inner_a}[/Ask Studio video index]"
        working = f"{head_a.rstrip()}\n{tail_a.lstrip()}".strip()
    if "\n\nM2M_CONTEXT\n" in working:
        head_m, _, tail_m = working.rpartition("\n\nM2M_CONTEXT\n")
        m2m_block = f"M2M_CONTEXT\n{tail_m}"
        working = head_m

    cleaned_lines = []
    for raw_line in working.splitlines():
        line = raw_line
        for pat in _COPPA_DISALLOWED_CTA_PATTERNS:
            line = pat.sub("", line)
        line = re.sub(r"(?i)(?:https?://|www\.)\S+", "", line)
        tokens = []
        for tok in line.split():
            low_tok = tok.casefold()
            if any(bad in low_tok for bad in _ADVERTISER_UNSAFE_TAG_TOKENS):
                continue
            tokens.append(tok)
        rebuilt = " ".join(tokens).strip()
        if rebuilt:
            cleaned_lines.append(rebuilt)
        elif cleaned_lines and cleaned_lines[-1] != "":
            cleaned_lines.append("")

    while cleaned_lines and cleaned_lines[-1] == "":
        cleaned_lines.pop()
    prose_body = "\n".join(cleaned_lines).strip()
    parts = [p for p in (prose_body, ask_block, m2m_block) if p]
    return clean_title, "\n\n".join(parts)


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


def clip_title_suggestion(title, suggested):
    """For an inherited Studio title, require a usable title from the bound clip answer."""
    from .ask_answer import clean_suggested_title
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
        is_studio_highlight_placeholder, metadata_audit_issues,
    )
    if not is_studio_highlight_placeholder(title or ""):
        return suggested
    if not isinstance(suggested, str) or re.search(r"[\r\n<>]|https?://|www\.", suggested, re.I):
        raise ValueError("insufficient_clip_copy")
    clean = clean_suggested_title(suggested)
    if metadata_audit_issues(clean, "Valid description.") or len(clean.encode("utf-16-le")) // 2 > 100:
        raise ValueError("insufficient_clip_copy")
    return clean


def replacement_copy(title, body, payload, video_id):
    """Use one bound Ask answer and keep existing links. Reject unchanged or unsafe suggestions."""
    from .ask_answer import answer_summary, indexed_description
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import metadata_audit_issues
    if not answer_summary(payload, video_id):
        raise ValueError("unbound_answer")
    answer = json.loads(payload)
    new_title = clip_title_suggestion(title, answer.get("suggested_title"))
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
    r"(?:^(?:\d+(?::\d+){0,2}\s*[-–—]\s*\d+(?::\d+){1,2}\s+from\b|(?:clip|highlights?|cut)\b.*\bfrom\b|#\w+\s+.*\b\d{1,2}\s+\d{1,2}\s+20\d{2}\b)|\bis\s+live!|\bhighlights?\b)",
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
    from .ask_answer import clean_viewer_description_highlights, usable_creation_fields
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
        is_highlight_title,
        metadata_audit_issues,
    )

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

    existing_hashtags = re.findall(r"(?<!\w)#\w{2,60}", body)
    answer = _parsed_ask_answer(index, video_id) if video_id and isinstance(index, dict) else None
    if isinstance(index, dict) and video_id and answer is not None:
        if not usable_creation_fields(answer):
            issues.append("seo_creation_fields_missing")
        raw_vdesc = clean_viewer_description_highlights(str(answer.get("viewer_description") or "").strip())
        if (
            is_highlight_title(title or "")
            and raw_vdesc
            and raw_vdesc[:48].casefold() not in body.casefold()
            and "description_missing" not in issues
        ):
            issues.append("seo_highlight_description_inherited")
        topics_for_tags = [
            t for t in (answer.get("topics") or ())
            if isinstance(t, str) and t.strip() and "highlight" not in t.casefold()
        ]
        if not existing_hashtags and (topics_for_tags or is_highlight_title(title or "")):
            issues.append("seo_hashtags_missing")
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
    from .ask_answer import clean_suggested_title
    safe_title = clean_suggested_title(title) or " ".join((title or "").split()).replace('"', "'")
    safe_title = safe_title.replace('"', "'")
    kind_rule = (
        "Format is Long-Form Video (16:9): craft a compelling 50-85 char search-intent suggested_title, "
        "a 2-paragraph keyword-rich viewer_description (180-420 chars, strongest search hook in the first 140 chars), "
        "and accurate 0:00-anchored chapter segments."
        if content_type == "upload"
        else "Format is YouTube Short (9:16): craft a punchy 40-75 char curiosity + search-keyword suggested_title "
             "and a crisp 2-sentence above-the-fold viewer_description (110-240 chars) grounded strictly in the clip."
    )
    voice_clause = ""
    is_kids_entry = False
    if isinstance(channel_entry, dict):
        ch_name = " ".join(str(channel_entry.get("name") or "").split()).replace('"', "'")
        try:
            from modules.infrastructure.shared_utilities.youtube_channel_registry import is_coppa_kids_channel
            is_kids_entry = is_coppa_kids_channel(channel_entry=channel_entry)
        except Exception:
            is_kids_entry = (channel_entry.get("shorts") or {}).get("made_for_kids") is True
        if is_kids_entry:
            voice_clause = (
                f" Channel is {ch_name} (COPPA made_for_kids children's channel: family-friendly kids storytime tone; "
                "do NOT include 'comment below', notification-bell CTAs, external social links, or adult/political framing)."
            )
        elif ch_name:
            voice_clause = f" Align tone with channel {ch_name} while staying 100% faithful to this video's actual audio/visuals."

    clean_winners = [
        " ".join(str(t).split()).replace('"', "'")
        for t in (winning_topics or ())
        if isinstance(t, str)
        and str(t).strip()
        and (not is_kids_entry or not any(bad in str(t).casefold() for bad in _ADVERTISER_UNSAFE_TAG_TOKENS))
    ][:4]
    cohort_clause = (
        f" Where factually relevant to this video, weave natural phrasing related to top channel themes ({', '.join(clean_winners)})."
        if clean_winners
        else ""
    )
    title_clause = f'titled "{safe_title}" ' if safe_title and "highlight" not in safe_title.casefold() else ""
    return (
        f"Analyze and SEO-audit the video {title_clause}(video id {video_id}, "
        f"studio.youtube.com/video/{video_id}). {kind_rule}{voice_clause}{cohort_clause} "
        "Audit the current title and replace dated, filename, 'Highlight', 'is live!', or generic phrasing with specific searchable terms grounded in the video "
        "(never include the word Highlight or Highlights or raw timestamp ranges in suggested_title); "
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
    channel_id: str = "",
    channel_key: str = "",
):
    """Compose upgraded (title, indexed_description) from a verified Ask Studio payload."""
    from .ask_answer import (
        _has_content,
        answer_summary,
        clean_suggested_title,
        clean_viewer_description_highlights,
        indexed_description,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
        is_highlight_title,
        metadata_audit_issues,
    )

    is_kids = False
    if channel_id or channel_key:
        try:
            from modules.infrastructure.shared_utilities.youtube_channel_registry import is_coppa_kids_channel
            is_kids = is_coppa_kids_channel(channel_id=channel_id, channel_key=channel_key)
        except Exception:
            is_kids = False

    if not answer_summary(payload, video_id):
        raise ValueError("unbound_answer")
    answer = json.loads(payload)
    issue_set = set(seo_issues or ())
    orig_was_highlight = is_highlight_title(title or "")

    new_title = (title or "").strip()
    raw_suggested = str(answer.get("suggested_title") or "").strip()
    suggested_title = (
        ""
        if any(c in raw_suggested for c in "\r\n<>") or re.search(r"(?i)(?:https?://|www\.)", raw_suggested)
        else clean_suggested_title(raw_suggested)
    )
    title_needs_upgrade = orig_was_highlight or bool(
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
    has_footer = "M2M_CONTEXT" in raw_desc or raw_desc.partition("[/Ask Studio video index]")[2].strip()
    if has_footer and not is_kids:
        # These descriptions carry publication data outside the viewer copy.
        # Refresh the bound block in place, including on retries after title repair.
        final_desc = indexed_description(raw_desc, payload, video_id)
        if metadata_audit_issues(new_title, final_desc):
            raise ValueError("seo_copy_failed_audit")
        return new_title, final_desc
    authored = _human_body(raw_desc)
    if "[/Ask Studio video index]" in raw_desc:
        tail_after = raw_desc.split("[/Ask Studio video index]", 1)[1].strip()
        if tail_after:
            authored = f"{authored}\n{tail_after}".strip() if authored else tail_after

    links = [] if is_kids else list(dict.fromkeys(re.findall(r"(?i)(?:https?://|www\.)[^\s<>]+", authored)))
    existing_tags = list(dict.fromkeys(re.findall(r"(?<!\w)#\w{2,60}", authored)))
    raw_vdesc = str(answer.get("viewer_description") or "").strip() or (answer_summary(payload, video_id) or "").strip()
    viewer_desc = clean_viewer_description_highlights(re.sub(r"[<>]+", "", raw_vdesc).strip())
    if is_kids and viewer_desc:
        _, viewer_desc = sanitize_coppa_kids_metadata("", viewer_desc)

    body = authored
    if allow_description_upgrade:
        needs_body_upgrade = bool(
            issue_set & {"description_missing", "seo_description_thin", "seo_highlight_description_inherited"}
        ) or (
            orig_was_highlight
            and viewer_desc
            and viewer_desc[:48].casefold() not in authored.casefold()
        )
        if needs_body_upgrade and viewer_desc:
            if not re.search(r"(?i)(?:https?://|www\.)", viewer_desc):
                parts = [viewer_desc]
                prose_only = _prose_without_tags_or_urls(authored)
                # When replacing an inherited Highlight livestream blurb, keep URLs/hashtags
                # but drop raw parent-stream dump copy ('is live', 'highlight', etc.).
                keep_prior_prose = (
                    not orig_was_highlight
                    and "seo_highlight_description_inherited" not in issue_set
                    and len(prose_only) >= 12
                    and prose_only.casefold() not in {"tbd", "n/a", "description", "none"}
                    and prose_only.casefold() not in viewer_desc.casefold()
                )
                if keep_prior_prose:
                    parts.append(prose_only)
                if links:
                    parts.append("\n".join(links))
                if existing_tags:
                    parts.append(" ".join(existing_tags))
                body = "\n\n".join(p for p in parts if p)

        has_chapters_ready = (
            content_type == "upload"
            and ("seo_chapters_missing" in issue_set or orig_was_highlight)
            and not _CHAPTER_LINE_RE.search(body)
        )
        if has_chapters_ready:
            chapters = build_youtube_chapters(answer.get("segments") or ())
            if chapters:
                body = f"{body.rstrip()}\n\n{chapters}".strip() if body.strip() else chapters

    if is_kids:
        new_title, body = sanitize_coppa_kids_metadata(new_title, body)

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
    from modules.infrastructure.shared_utilities.youtube_channel_registry import (
        get_channel_by_key,
        is_coppa_kids_channel,
    )
    if (
        is_coppa_kids_channel(channel_key=channel_key)
        and os.getenv("YT_COPPA_ALLOW_RELATED_VIDEO", "0").strip().lower() not in {"1", "true", "yes", "on"}
    ):
        return None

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


# =============================================================================
# "No ad earnings" Reframing + Hashtags + Monetization Appeal Ledger (YT-DAE-S14)
# =============================================================================

_ADVERTISER_UNSAFE_TAG_TOKENS = frozenset({
    "pedo", "p3do", "nazi", "naaazi", "fuck", "fck", "shit", "bitch",
    "porn", "nsfw", "rape", "suicide", "terror", "kill", "murder",
})


def _ensure_appeals(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS studio_monetization_appeals (
            channel_id TEXT NOT NULL,
            video_id TEXT NOT NULL,
            status TEXT NOT NULL,
            title_digest TEXT NOT NULL,
            body_digest TEXT NOT NULL,
            response_sha256 TEXT,
            appealed_at TEXT NOT NULL,
            detail TEXT,
            PRIMARY KEY(channel_id, video_id)
        )"""
    )


def _has_appeals_table(conn):
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='studio_monetization_appeals'"
    ).fetchone()


def record_monetization_appeal(
    channel_id: str,
    video_id: str,
    title: str,
    description: str,
    *,
    db_path,
    status: str = "appeal_submitted",
    response_sha256: str = "",
    detail: str = "",
) -> dict:
    """Persist durable per-video monetization appeal state so a clip is never appealed twice."""
    if (
        not re.fullmatch(r"UC[\w-]{22}", str(channel_id or ""), re.ASCII)
        or not re.fullmatch(r"[\w-]{11}", str(video_id or ""), re.ASCII)
    ):
        raise ValueError("invalid_appeal_identity")
    title_d, body_d = _pair(str(title or ""), str(description or ""))
    at = datetime.now(timezone.utc).isoformat()
    with _connect(Path(db_path)) as conn, conn:
        _ensure_appeals(conn)
        conn.execute(
            """INSERT INTO studio_monetization_appeals
               (channel_id, video_id, status, title_digest, body_digest, response_sha256, appealed_at, detail)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(channel_id, video_id) DO UPDATE SET
                   status=excluded.status,
                   title_digest=excluded.title_digest,
                   body_digest=excluded.body_digest,
                   response_sha256=CASE WHEN excluded.response_sha256<>'' THEN excluded.response_sha256 ELSE response_sha256 END,
                   appealed_at=excluded.appealed_at,
                   detail=excluded.detail""",
            (channel_id, video_id, str(status), title_d, body_d, str(response_sha256 or ""), at, str(detail or "")),
        )
    return {
        "channel_id": channel_id,
        "video_id": video_id,
        "status": str(status),
        "title_digest": title_d,
        "body_digest": body_d,
        "response_sha256": str(response_sha256 or ""),
        "appealed_at": at,
        "detail": str(detail or ""),
    }


def get_appeal_record(channel_id: str, video_id: str, *, db_path):
    """Read persisted monetization appeal record for (channel_id, video_id), or None."""
    if not db_path or not Path(db_path).is_file():
        return None
    with _connect(Path(db_path)) as conn:
        if not _has_appeals_table(conn):
            return None
        row = conn.execute(
            """SELECT status, title_digest, body_digest, response_sha256, appealed_at, detail
               FROM studio_monetization_appeals WHERE channel_id=? AND video_id=?""",
            (channel_id, video_id),
        ).fetchone()
    if not row:
        return None
    return {
        "channel_id": channel_id,
        "video_id": video_id,
        "status": row[0],
        "title_digest": row[1],
        "body_digest": row[2],
        "response_sha256": row[3] or "",
        "appealed_at": row[4],
        "detail": row[5] or "",
    }


def has_submitted_appeal(channel_id: str, video_id: str, *, db_path) -> bool:
    """Return True if this video has already had a Studio monetization appeal submitted or cleared."""
    rec = get_appeal_record(channel_id, video_id, db_path=db_path)
    if not isinstance(rec, dict):
        return False
    return str(rec.get("status") or "") in {"appeal_submitted", "already_under_review", "review_requested", "cleared"}


def pending_no_ad_reviews(channel_id: str, *, db_path) -> list:
    """Return observed 'no_ad_earnings' video_ids on channel_id that have not yet been appealed."""
    if not db_path or not Path(db_path).is_file():
        return []
    with _connect(Path(db_path)) as conn:
        if not _has_reviews(conn):
            return []
        appealed = set()
        if _has_appeals_table(conn):
            appealed = {
                r[0]
                for r in conn.execute(
                    """SELECT video_id FROM studio_monetization_appeals
                       WHERE channel_id=? AND status IN ('appeal_submitted','already_under_review','review_requested','cleared')""",
                    (channel_id,),
                )
            }
        rows = conn.execute(
            """SELECT video_id FROM studio_copy_review
               WHERE channel_id=? AND notice='no_ad_earnings'
               ORDER BY observed_at, video_id""",
            (channel_id,),
        ).fetchall()
    return [r[0] for r in rows if r[0] not in appealed]


def build_no_ad_reframe_ask_prompt(video_id: str, *, content_type: str = "short") -> str:
    """Build a single-line Ask Studio prompt for reframing a 'No ad earnings' clip.

    Intentionally omits the raw inherited parent-livestream title so profanity or trigger words
    from the parent stream never trip Ask Studio's prompt safety filter.
    """
    kind_hint = (
        "long-form video clip (include >=2 chronological timestamped segments starting at 0:00)"
        if content_type == "upload"
        else "Short clip (include >=1 timestamped segment starting at 0:00)"
    )
    prompt = (
        f"Analyze ONLY the actual spoken and visual content of the currently open YouTube {kind_hint} "
        f"(video ID {video_id}, https://studio.youtube.com/video/{video_id}/edit). "
        f"Ignore any inherited livestream title and generate clean, factual, advertiser-friendly metadata "
        f"that accurately reframes what this specific clip discusses. "
        f"Return ONLY one valid JSON object with no markdown fences: "
        f'{{"source_video_id":"{video_id}",'
        f'"content_category":"educational|personal_vlog|ice_remix|ffcpln_music|other",'
        f'"topics":["3 to 6 advertiser-friendly searchable topic phrases grounded in this clip"],'
        f'"title_optimized":false,'
        f'"suggested_title":"<=90 chars, specific, factual, advertiser-friendly search title with no profanity, no Highlight/Highlights label, no raw episode numbers, and no hashtags",'
        f'"viewer_description":"2 to 3 factual advertiser-friendly sentences summarizing what happens and why it matters in this clip (no URLs, no hashtags)",'
        f'"segments":[{{"time":"0:00","topic":"specific chapter label","summary":"factual summary"}}]}}'
    )
    return " ".join(prompt.replace("\r", " ").replace("\n", " ").split())


def build_advertiser_safe_hashtags(
    index_or_answer: dict,
    *,
    channel_id: str = "",
    channel_key: str = "",
    max_topic_tags: int = 4,
) -> list:
    """Build advertiser-friendly topic hashtags + canonical channel hashtag from Ask Studio topics."""
    topics = []
    if isinstance(index_or_answer, dict):
        if isinstance(index_or_answer.get("topics"), list):
            topics.extend(index_or_answer["topics"])
        meta_topics = (index_or_answer.get("metadata") or {}).get("topics")
        if isinstance(meta_topics, list):
            for item in meta_topics:
                if item not in topics:
                    topics.append(item)

    channel_tag = ""
    try:
        from modules.infrastructure.shared_utilities.youtube_channel_registry import (
            get_channel_by_id,
            get_channel_by_key,
        )
        reg = (get_channel_by_id(channel_id) if channel_id else None) or (
            get_channel_by_key(channel_key) if channel_key else None
        ) or {}
        raw_tag = reg.get("description_hashtag") or (reg.get("shorts") or {}).get("description_hashtag") or ""
        if isinstance(raw_tag, str) and re.fullmatch(r"#\w{2,60}", raw_tag.strip()):
            channel_tag = raw_tag.strip()
        elif isinstance(reg.get("name"), str):
            alnum_name = "".join(ch for ch in reg["name"] if ch.isalnum())
            if 2 <= len(alnum_name) <= 48:
                channel_tag = f"#{alnum_name}"
    except Exception:
        channel_tag = ""

    tags = []
    for raw_topic in topics:
        if not isinstance(raw_topic, str) or "highlight" in raw_topic.casefold():
            continue
        words = re.findall(r"[A-Za-z0-9]+", raw_topic)
        if not words:
            continue
        camel = "".join(w[:1].upper() + w[1:] for w in words)[:32]
        if len(camel) < 3:
            continue
        low_camel = camel.casefold()
        if any(bad in low_camel for bad in _ADVERTISER_UNSAFE_TAG_TOKENS):
            continue
        candidate = f"#{camel}"
        if channel_tag and candidate.casefold() == channel_tag.casefold():
            continue
        if all(candidate.casefold() != existing.casefold() for existing in tags):
            tags.append(candidate)
        if len(tags) >= max(1, int(max_topic_tags)):
            break

    if channel_tag and all(channel_tag.casefold() != existing.casefold() for existing in tags):
        tags.append(channel_tag)
    return tags


def compose_no_ad_reframe_copy(
    original_title: str,
    original_description: str,
    payload: str,
    video_id: str,
    *,
    channel_id: str = "",
    channel_key: str = "",
    content_type: str = "short",
    index=None,
) -> tuple:
    """Compose clean advertiser-friendly reframed (title, description_with_hashtags_and_index) from Ask Studio JSON."""
    from .ask_answer import (
        answer_summary,
        clean_suggested_title,
        clean_viewer_description_highlights,
        indexed_description,
        usable_creation_fields,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import metadata_audit_issues

    if not answer_summary(payload, video_id):
        raise ValueError("unbound_answer")
    answer = json.loads(payload)
    if not usable_creation_fields(answer):
        raise ValueError("insufficient_clip_copy")

    clean_title = clean_suggested_title(str(answer.get("suggested_title") or "").strip())
    clean_viewer_desc = clean_viewer_description_highlights(
        re.sub(r"[<>]", "", str(answer.get("viewer_description") or "").strip()).strip()
    )

    low_combined = (clean_title + " " + clean_viewer_desc).casefold()
    if (
        not clean_title
        or not clean_viewer_desc
        or any(c in clean_title for c in "\r\n<>")
        or len(clean_title.encode("utf-16-le")) // 2 > 100
        or _fingerprint(clean_title) == _fingerprint(original_title or "")
        or _fingerprint(clean_title) == _fingerprint(clean_viewer_desc)
        or any(bad in low_combined for bad in _ADVERTISER_UNSAFE_TAG_TOKENS)
        or re.search(r"(?i)(?:https?://|www\.)", clean_title + "\n" + clean_viewer_desc)
        or metadata_audit_issues(clean_title, clean_viewer_desc)
    ):
        raise ValueError("insufficient_clip_copy")

    # Preserve legitimate authored URLs while discarding inherited parent-livestream trigger prose.
    prior_authored = (original_description or "").split("[Ask Studio video index ", 1)[0].split("M2M_CONTEXT", 1)[0]
    if "[/Ask Studio video index]" in (original_description or ""):
        prior_authored += "\n" + (original_description or "").split("[/Ask Studio video index]", 1)[1]
    links = list(dict.fromkeys(re.findall(r"(?i)https?://[^\s<>]+", prior_authored)))

    sections = [clean_viewer_desc]
    if content_type == "upload":
        chapters = build_youtube_chapters(answer.get("segments") or [])
        if chapters:
            sections.append(chapters)
    if links:
        sections.append("\n".join(links[:6]))

    safe_tags = build_advertiser_safe_hashtags(
        index if isinstance(index, dict) else answer,
        channel_id=channel_id,
        channel_key=channel_key,
        max_topic_tags=4,
    )
    if safe_tags:
        sections.append(" ".join(safe_tags))

    reframed_body = "\n\n".join(s for s in sections if s and s.strip())
    return clean_title, indexed_description(reframed_body, payload, video_id)
