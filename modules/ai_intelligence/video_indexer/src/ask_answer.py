"""Validate the exact structured Ask Studio answer before reuse or description editing."""

import hashlib
import json
import re


def response_digest(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()


def _has_content(value):
    return isinstance(value, str) and any(char.isalnum() for char in value) and value.strip().casefold() not in {
        "topic", "summary", "topic1", "topic2", "n/a", "tbd", "placeholder",
    }


def answer_summary(raw, video_id):
    """Accept only a whole per-video JSON answer with populated segment summaries."""
    if not isinstance(raw, str) or not video_id:
        return None
    try:
        answer = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(answer, dict) or answer.get("source_video_id") != video_id:
        return None
    topics = answer.get("topics")
    segments = answer.get("segments")
    if (not _has_content(answer.get("content_category"))
            or not isinstance(topics, list) or not topics or not all(map(_has_content, topics))
            or not isinstance(segments, list) or not segments):
        return None
    summaries = []
    for segment in segments:
        if (not isinstance(segment, dict) or not _has_content(segment.get("summary"))
                or not re.fullmatch(r"(?:\d+:[0-5]\d|\d+):[0-5]\d", str(segment.get("time", "")))):
            return None
        summaries.append(segment["summary"].strip())
    return "\n".join(summaries)


def saved_ask_summary(index, video_id, channel_key):
    """Require capture evidence as well as the channel, video, and original answer bytes."""
    if (not isinstance(index, dict) or not isinstance(channel_key, str) or not channel_key
            or index.get("channel") != channel_key or index.get("video_id") != video_id
            or not index.get("indexed_at") or index.get("transcript_source") != "gemini_summary"
            or index.get("success") is False or index.get("error") or index.get("errors")):
        return None
    metadata = index.get("metadata")
    if not isinstance(metadata, dict) or metadata.get("retrieval_eligible") is not True:
        return None
    origin = metadata.get("provenance")
    summary = index.get("gemini_summary")
    if (not isinstance(origin, dict) or origin.get("provider") != "youtube_studio_ask"
            or origin.get("capture") != "settled_studio_edit_answer"
            or origin.get("identity_verified") is not True
            or origin.get("requested_video_id") != video_id or origin.get("response_video_id") != video_id
            or not isinstance(summary, dict)):
        return None
    raw = summary.get("ask_response")
    if not isinstance(raw, str) or response_digest(raw) != origin.get("response_sha256"):
        return None
    return answer_summary(raw, video_id)


def usable_creation_fields(answer):
    """New metadata requests need a title and viewer-facing copy in the actual answer."""
    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
        STUDIO_HIGHLIGHT_PREFIX, clean_clip_title, metadata_audit_issues,
    )
    title = answer.get("suggested_title") if isinstance(answer, dict) else None
    if isinstance(title, str) and STUDIO_HIGHLIGHT_PREFIX.match(title):
        title = clean_clip_title(title)
    return (isinstance(answer, dict) and _has_content(answer.get("suggested_title"))
            and _has_content(answer.get("viewer_description"))
            and not metadata_audit_issues(title, answer["viewer_description"]))


def description_payload(index, video_id, channel_key):
    """Serialize the full captured object, including older answers without a title suggestion."""
    if not saved_ask_summary(index, video_id, channel_key):
        raise ValueError("unbound_answer")
    def distinct_fields(fields):
        if len(dict(fields)) != len(fields):
            raise ValueError("duplicate_answer_field")
        return dict(fields)
    answer = json.loads(index["gemini_summary"]["ask_response"], object_pairs_hook=distinct_fields)
    if "suggested_title" in answer and (
            not _has_content(answer["suggested_title"]) or len(answer["suggested_title"]) > 100):
        raise ValueError("invalid_suggested_title")
    if "viewer_description" in answer and not _has_content(answer["viewer_description"]):
        raise ValueError("invalid_viewer_description")
    # Unicode escapes preserve the JSON value for characters Studio excludes.
    return json.dumps(answer, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c").replace(">", "\\u003e")


def _repair_studio_copy(original, payload, video_id):
    """Studio Copy may Markdown-escape JSON. Repair only the exact verified object."""
    expected = json.loads(payload)
    if expected.get("source_video_id") != video_id:
        raise ValueError("foreign_index")
    # Never unescape authored text, links, or a JSON string value in isolation.
    if r'"source\_video\_id"' not in original:
        return None
    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("duplicate_paste_field")
        return dict(pairs)
    try:
        pasted = json.loads(re.sub(r"\\([_#])", r"\1", original.strip()), object_pairs_hook=unique)
    except ValueError as exc:
        raise ValueError("ambiguous_studio_paste") from exc
    if pasted != expected or not answer_summary(payload, video_id):
        raise ValueError("different_studio_paste")
    return expected.get("viewer_description") or answer_summary(payload, video_id)


def indexed_description(original, payload, video_id):
    """Replace one intact, same-video index block and preserve every other character."""
    prefix = "[Ask Studio video index "
    end = "[/Ask Studio video index]"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    block = f"{prefix}{video_id} {digest}]\n{payload}\n{end}"
    if prefix in payload or end in payload:
        raise ValueError("reserved_index_marker")
    if prefix in original or end in original:
        pattern = re.escape(prefix + video_id + " ") + r"([0-9a-f]{64})\]\n([^\n]+)\n" + re.escape(end)
        match = re.search(pattern, original)
        if (not match or original.count(prefix) != 1 or original.count(end) != 1
                or hashlib.sha256(match[2].encode("utf-8")).hexdigest() != match[1]
                or not answer_summary(match[2], video_id)):
            raise ValueError("existing_index_block_changed")
        result = original[:match.start()] + block + original[match.end():]
    elif manually_pasted_answer(original, payload):
        result = original
    else:
        restored = _repair_studio_copy(original, payload, video_id)
        if restored is not None:
            original = restored
        result = original + ("\n\n" if original else "") + block
    if len(result.encode("utf-16-le")) // 2 > 5000:
        raise ValueError("description_too_long")
    return result


def manually_pasted_answer(description, payload):
    """Recognize a complete, stand-alone JSON object a person already pasted."""
    expected = json.loads(payload)
    decoder = json.JSONDecoder()
    for start in re.finditer(r"(?m)^\s*(?=\{)", description):
        try:
            value, size = decoder.raw_decode(description[start.end():])
        except ValueError:
            continue
        tail = description[start.end() + size:].partition("\n")[0]
        if not tail.strip() and value == expected:
            return True
    return False


NO_CAPTION_PROSE_MARKERS = (
    "no captions or description available",
    "no transcript, captions, or description available",
    "there's no transcript",
    "share a quick summary or paste a transcript",
    "not able to watch the video directly",
    "unable to watch the video directly",
    "without a transcript or summary",
    "paste a rough transcript",
    "can't review the actual content",
    "cannot review the actual content",
    "no transcript or captions available",
    "there is no transcript available",
    "there are no captions available",
)


def is_missing_transcript_prose(text: str) -> bool:
    """Detect Ask Studio's prose response when a video clip lacks YouTube captions/transcript."""
    if not isinstance(text, str) or not text.strip():
        return False
    stripped = text.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict) and obj.get("segments"):
                return False
        except ValueError:
            pass
    low = " ".join(stripped.lower().split())
    if any(marker in low for marker in NO_CAPTION_PROSE_MARKERS):
        return True
    has_caption_word = ("captions" in low or "transcript" in low)
    has_unable_word = any(w in low for w in ("can't review", "cannot review", "unable to review", "without a transcript", "no captions"))
    return bool(has_caption_word and has_unable_word)


def format_rough_transcript_followup(
    video_id: str,
    segments,
    *,
    title: str = "",
    content_type: str = "upload",
    max_chars: int = 2400,
) -> str:
    """Build a single-line grounded Ask Studio follow-up prompt pasting local Whisper transcript lines."""
    lines = []
    for seg in (segments or ()):
        if isinstance(seg, dict):
            t_raw = seg.get("time")
            sec = seg.get("start_time", seg.get("start", 0))
            txt = str(seg.get("text") or "").strip()
        else:
            t_raw = getattr(seg, "time", None)
            sec = getattr(seg, "start_time", 0)
            txt = str(getattr(seg, "text", "") or "").strip()
        if not txt:
            continue
        if isinstance(t_raw, str) and re.fullmatch(r"(?:\d+:[0-5]\d|\d+):[0-5]\d", t_raw.strip()):
            stamp = t_raw.strip()
        else:
            total_s = max(0, int(float(sec or 0)))
            stamp = f"{total_s // 60}:{total_s % 60:02d}"
        clean_txt = " ".join(txt.split())
        lines.append(f"[{stamp}] {clean_txt}")

    if not lines:
        return ""

    header = (
        f"Here is the timestamped transcript for video {video_id}. "
        f"Using ONLY this transcript, return ONLY one valid JSON object with keys "
        f'\"source_video_id\":\"{video_id}\", \"content_category\", \"topics\" (3-6 search terms), '
        f'\"title_optimized\":false, \"suggested_title\" (<=95 chars, specific & search-friendly), '
        f'\"viewer_description\" (2-sentence grounded hook), and \"segments\" ([{{\"time\":\"M:SS\",\"topic\":\"...\",\"summary\":\"...\"}}]). '
        f"Transcript: "
    )
    budget = max(300, int(max_chars) - len(header))
    transcript_body = " ".join(lines)
    if len(transcript_body) > budget:
        transcript_body = transcript_body[: budget - 3].rsplit(" ", 1)[0] + "..."
    return (header + transcript_body).replace("\n", " ").strip()
