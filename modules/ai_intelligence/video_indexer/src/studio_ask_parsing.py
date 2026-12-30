# -*- coding: utf-8 -*-
"""
Ask Studio Selectors, Prompt Builders, and Response/JSON Index Parsers.

Extracted from studio_ask_indexer.py per WSP 62 (< 900 LOC ai_intelligence limit).
Inherited directly by StudioAskIndexer so all class/instance attributes remain 100% compatible.
"""

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.ai_intelligence.video_indexer.src.video_index_store import IndexData

logger = logging.getLogger(__name__)


@dataclass
class AskResult:
    """Result from YouTube's Ask Gemini feature."""
    video_id: str
    title: str
    response_text: str
    topics: List[str]
    timestamps: List[Dict[str, str]]
    success: bool
    # Content category detected from browser Gemini (no API needed)
    content_category: str = "other"  # ffcpln_music, personal_vlog, ice_remix, educational, other
    # RAW Gemini content_category string BEFORE enum normalization. Gemini often
    # returns a richer label ("Educational Philosophy & Future Trends") than the
    # 5-value enum. _parse_ask_response MAPS the raw label to the closest enum for
    # content_category, but PRESERVES the original here (+ in the saved index) so
    # the rich label is never lost. Equals content_category for an exact enum hit.
    content_category_raw: Optional[str] = None
    error: Optional[str] = None
    # Identity/provenance fields used to prevent one Ask Studio answer from
    # being persisted under several video IDs when a prior chat response remains
    # visible in the channel-level assistant.
    response_video_id: Optional[str] = None
    identity_verified: bool = False
    response_sha256: Optional[str] = None
    capture: Optional[str] = None


class StudioAskParsingMixin:
    """Static Ask Studio selectors, creator prompt builders, and JSON/prose parsers."""

    TITLE_TEXTAREA_SELECTOR = "ytcp-social-suggestions-textbox#title-textarea"

    ASK_STUDIO_SELECTORS = {
        # Header entry button that opens the Ask Studio dialog.
        # PRIMARY (live-grounded): the "spark" creator-chat trigger chain
        # ytcp-creator-chat-trigger -> ytcp-icon-button (NOT aria-label="Ask Studio").
        "header_button": [
            ["ytcp-creator-chat-trigger", "ytcp-icon-button"],
            ["ytcp-creator-chat-trigger", "ytcp-creator-chat-spark", "ytcp-icon-button"],
            "ytcp-creator-chat-trigger",
            # Legacy flat fallbacks (resilience only; not present on live page).
            'ytcp-icon-button[aria-label="Ask Studio"]',
            'ytcp-icon-button[aria-label*="Ask Studio"]',
            'button[aria-label="Ask Studio"]',
            'button[aria-label*="Ask Studio"]',
        ],
        # Dialog container shown after clicking the header button. Live-observed:
        # the dialog HOST computes visible:false while its CHILDREN are visible,
        # so callers confirm "opened" via the PROMPT BOX / STREAM, not the dialog.
        "dialog": [
            "tp-yt-paper-dialog#dialog",
            "ytcp-dialog",
            # Legacy flat fallback.
            'ytcp-dialog#dialog',
        ],
        # Contenteditable prompt box inside the dialog (live-grounded class).
        "prompt_box": [
            'div.ytcpCreatorChatEntityAttachmentInlineFlowPromptBox[contenteditable="true"][aria-label="Ask something"]',
            'div.ytcpCreatorChatEntityAttachmentInlineFlowPromptBox[contenteditable="true"]',
            # Legacy flat fallbacks.
            'div[contenteditable][aria-label="Ask something"]',
            'div[contenteditable="true"][aria-label*="Ask"]',
        ],
        # Send / submit button inside the dialog. PREFERRED submission path
        # (mirror reply_executor's button-click submit, NEVER Enter-spam).
        "send_button": [
            # 012 live-grounded: the Ask Studio prompt-box send/action button
            # (ytcp-ask-studio-input-view-model -> ...ActionButton -> ytcp-icon-button#action-button).
            # Tried FIRST; the aria-label variants + the Enter fallback (_submit_prompt) remain.
            "ytcp-icon-button#action-button",
            'ytcp-icon-button[aria-label="Send"]',
            'ytcp-icon-button[aria-label*="Send"]',
            'button[aria-label="Send"]',
            'button[aria-label*="Send"]',
            'button[aria-label*="Submit"]',
        ],
        # Streaming / response container (live-grounded). DOM text, NOT clipboard.
        "response_stream": [
            "ytcp-engagement-panel-section-list-renderer#PAcreator_chat_streaming",
            "#PAcreator_chat_streaming",
            # Legacy flat fallbacks.
            'div.ytcpCreatorChatEntityResponse',
            'ytcp-creator-chat-response',
            '[class*="CreatorChat"][class*="Response"]',
        ],
    }

    ZERO_STATE_SELECTOR = "ytcp-ask-studio-zero-state-view-model"

    ZERO_STATE_MARKERS = (
        "how can ask studio help",
        "how can i help you",
        "summarize comments",
        "summarize the comments",
        # Suggestion-chip variant (live-captured 106-char false success).
        "suggest new video ideas",
        "summarize my channel performance",
        "more suggestions",
        "a/b testing",
        # Channel greeting line ("Hello, <ChannelName>") that heads the zero-state.
        "hello,",
    )

    REFUSAL_MARKERS = (
        "query unsuccessful",
        "i didn't quite understand",
        "i'm not quite sure what you're asking",
        "transcript is unavailable",
        "i cannot analyze",
        "you canceled this response",
        "i can't help with that",
        "i cannot help with that",
        "i'm unable to help",
        "can you try something else",
        "try asking something else",
        "i'm still learning how to answer",
    )

    RESPONSE_STABLE_POLLS = 3

    MIN_SUBSTANTIAL_PROSE_CHARS = 400

    GEMINI_READY_MARKER = "how can i help"

    GEMINI_READY_TIMEOUT_SECONDS = 16.0

    GEMINI_MAX_LOAD_ATTEMPTS = 5

    DISCLAIMER_MARKERS = (
        "ai can make mistakes",
        "you are responsible for the content you publish",
    )

    PROCESSING_MARKERS = (
        "reviewing your request",
        "looking through your content",
    )

    SELECTORS = {
        "content_tab": "a[href*='/channel/'][href*='/videos']",
        "video_row": "ytcp-video-row",
        "video_title": "a#video-title",

        # FALLBACK WATCH PAGE: Ask button is in #actions > ytd-menu-renderer > #flexible-item-buttons
        "watch_ask_button": "#flexible-item-buttons button, yt-button-view-model button",
        "watch_actions": "#actions ytd-menu-renderer",

        # FALLBACK STUDIO POPUP: Menu trigger to open popup where old Ask lived
        "studio_menu_trigger": "ytd-menu-renderer button, button[aria-label='More actions'], #button-shape button",
        # Ask button is inside popup menu as tp-yt-paper-item
        "studio_ask_popup_item": "tp-yt-paper-item.style-scope.ytd-menu-service-item-renderer",
        "popup_menu": "ytd-menu-popup-renderer, tp-yt-iron-dropdown",

        # Gemini chat interface (legacy fallback input/response)
        "ask_input": "textarea[placeholder*='Ask'], input[placeholder*='Ask'], .gemini-input textarea",
        "ask_response": ".gemini-response, .ask-response-content, .gemini-chat-response",
        "video_details_link": "a[href*='/video/'][href*='/edit']",
    }

    USE_WATCH_PAGE = False

    RESPONSE_TIMEOUT_SECONDS = 60.0

    NON_STUDIO_TARGET_URL_MARKERS = (
        "chrome://glic",
        "chrome-untrusted://glic",
        "gemini.google.com/glic",
        "/glic",
        "rotatecookiespage",
        "accounts.google.com/rotatecookies",
    )

    ACCEPTABLE_TARGET_URL_PREFIXES = (
        "https://studio.youtube.com",
        "https://www.youtube.com",
        "https://youtube.com",
    )

    ACCEPTABLE_NORMAL_URL_PREFIXES = (
        "https://",
        "http://",
        "about:blank",
        "chrome://newtab",
    )

    WRONG_CONTEXT_MARKERS = (
        "oops",
        "not found",
        "no access",
        "don't have access",
        "permission",
        "unavailable",
        "switch account",
        "choose an account",
        "sign in",
        "this page isn",
        "something went wrong",
    )

    ASK_PROMPT = """Analyze this video and respond in JSON format:
{
  "content_category": "ffcpln_music|personal_vlog|ice_remix|educational|other",
  "topics": ["topic1", "topic2"],
  "segments": [
    {"time": "0:00", "topic": "Introduction", "summary": "..."},
    {"time": "1:30", "topic": "Main point", "summary": "..."}
  ]
}

CONTENT CATEGORY (pick ONE):
- ffcpln_music: Music video, no speech, instrumental/electronic, visualizers
- personal_vlog: Person talking, daily life, conversational, personal stories
- ice_remix: Political content, ICE/immigration, news clips, activist
- educational: Tutorial, how-to, teaching, informational
- other: None of the above"""

    CHANNEL_PROMPTS = {
        "undaodu": """Analyze this UnDaoDu video and respond in JSON format:
{
  "content_category": "personal_vlog|educational|ice_remix|other",
  "topics": ["topic1", "topic2"],
  "segments": [
    {"time": "0:00", "topic": "Introduction", "summary": "..."},
    {"time": "1:30", "topic": "Main point", "summary": "..."}
  ]
}
Focus on the spoken ideas: identity, consciousness, pAVS/FoundUps themes.
Include timestamped segments for the key points discussed.""",
        "foundups": """Analyze this FoundUps video and respond in JSON format:
{
  "content_category": "educational|personal_vlog|other",
  "topics": ["topic1", "topic2"],
  "segments": [
    {"time": "0:00", "topic": "Introduction", "summary": "..."},
    {"time": "1:30", "topic": "Main point", "summary": "..."}
  ]
}
Focus on startup / autonomous-venture themes and the key points discussed.
Include timestamped segments.""",
        # Lighter prompt for FFCPLN / music channels (Move2Japan, antifaFM):
        # mostly instrumental, no full transcript expected.
        "ffcpln": """Analyze this music/short video and respond in JSON format:
{
  "content_category": "ffcpln_music|other",
  "topics": ["mood", "genre"],
  "segments": []
}
This is a music or short visual piece. Do NOT produce a full transcript.
Give a brief category and a few mood/genre topics only.""",
    }

    @classmethod
    def _prompt_for_channel(cls, channel_entry: Optional[Dict[str, Any]]) -> str:
        """
        Select the Ask Studio prompt for a channel.

        Resolution order:
          1. channel registry `shorts.description_template` -> CHANNEL_PROMPTS
          2. unknown / missing -> generic ASK_PROMPT (safe default)

        Does NOT invent a new registry; reads existing description_template.
        """
        template = ""
        if channel_entry:
            template = str(
                (channel_entry.get("shorts") or {}).get("description_template", "")
            ).strip().lower()
        return cls.CHANNEL_PROMPTS.get(template, cls.ASK_PROMPT)

    @staticmethod
    def _sanitize_title_for_ask_prompt(title: str) -> str:
        """Strip raw hashtag/mention prefixes and 'Highlight <ts> - <ts> from' wrappers that bias or trip Ask Studio."""
        lines = [
            ln.strip()
            for ln in str(title or "").splitlines()
            if ln.strip()
            and ln.strip().casefold() not in {"title (required)", "suggested hashtags", "a/b testing"}
        ]
        cleaned = " ".join(" ".join(lines).split()).replace('"', "'")
        cleaned = re.sub(
            r"(?i)^\s*(?:live\s+)?(?:highlights?|clips?)\s+\d{1,2}:\d{2}(?::\d{2})?\s*[-–—]\s*\d{1,2}:\d{2}(?::\d{2})?\s+from\s+",
            "",
            cleaned,
        )
        cleaned = re.sub(r"(?i)\b(?:live\s+)?highlights?\b", " ", cleaned)
        cleaned = re.sub(r"(?i)\b(?:show\s+)?is\s+live!?", " ", cleaned)
        cleaned = re.sub(r"(?:^|\s)[#@]+(?=\w)", " ", cleaned)
        cleaned = " ".join(cleaned.split()).strip(" -–—:|,;")
        return cleaned[:120]

    @classmethod
    def _build_video_prompt(cls, title: str, video_id: str) -> str:
        """
        Build a SINGLE-LINE creator prompt that NAMES the exact video (title + video id +
        studio URL) and requests a CLEAN JSON index without trigger imperatives.
        """
        safe_title = cls._sanitize_title_for_ask_prompt(title)
        title_clause = f'titled "{safe_title}" ' if safe_title else ""
        return (
            f"Please help me review my video {title_clause}(video id {video_id}, "
            f"studio.youtube.com/video/{video_id}) using only this clip. "
            "Summarize its factual high-intent searchable topic terms grounded in the video's actual content, "
            "suggest one clear, accurate search-friendly title up to 100 characters "
            "(replacing any raw date, filename, or 'Highlight' / 'is live' label — never use the word Highlight or Highlights in suggested_title, with no URLs), "
            "and draft a short 2-sentence viewer description "
            "hook in the first 160 characters grounded strictly in this video (no URLs), plus real chapter timestamps starting at 0:00. "
            f'Please format the summary as this JSON index: {{"source_video_id":"{video_id}",'
            '"content_category":"...","topics":["..."],"suggested_title":"...","viewer_description":"...",'
            '"segments":[{"time":"0:00","topic":"...","summary":"..."}]}'
        )

    @staticmethod
    def _build_gentle_video_prompt(video_id: str) -> str:
        """Title-free creator fallback prompt used once if a raw video title trips Ask Studio's input filter."""
        return (
            f"Could you summarize the spoken topics and key timestamps starting at 0:00 for my video "
            f"(video id {video_id}, studio.youtube.com/video/{video_id}), along with a clear search-friendly "
            "title idea up to 100 characters (never using the word Highlight or Highlights) and a brief 2-sentence viewer description (no URLs)? "
            f'Please share it in JSON format: {{"source_video_id":"{video_id}",'
            '"content_category":"...","topics":["..."],"suggested_title":"...","viewer_description":"...",'
            '"segments":[{"time":"0:00","topic":"...","summary":"..."}]}'
        )

    @staticmethod
    def _response_sha256(response_text: str) -> str:
        """Return a stable digest for cross-video duplicate detection."""
        normalized = " ".join((response_text or "").split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def _extract_video_id_from_url(self, url: str) -> Optional[str]:
        """Extract video ID from YouTube URL."""
        match = re.search(r'/video/([^/?]+)', url)
        if match:
            return match.group(1)
        match = re.search(r'[?&]v=([^&]+)', url)
        if match:
            return match.group(1)
        return None

    @staticmethod
    def _index_exists(index_root: Path, channel_key: str, video_id: str) -> bool:
        if not channel_key or not video_id:
            return False
        path = index_root / channel_key / f"{video_id}.json"
        return path.exists()

    @staticmethod
    def _find_duplicate_response(
        index_root: Path,
        channel_key: str,
        video_id: str,
        response_sha256: Optional[str],
    ) -> Optional[str]:
        """Return the other video ID owning an identical Ask response digest."""
        if not response_sha256:
            return None
        channel_dir = index_root / channel_key
        if not channel_dir.exists():
            return None
        for path in channel_dir.glob("*.json"):
            if path.stem == video_id:
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                provenance = (data.get("metadata") or {}).get("provenance") or {}
                if provenance.get("response_sha256") == response_sha256:
                    return str(data.get("video_id") or path.stem)
            except Exception:
                continue
        return None

    @staticmethod
    def _parse_timestamp(ts: str) -> Optional[float]:
        """Convert 'M:SS' or 'H:MM:SS' to seconds."""
        if not ts:
            return None
        try:
            parts = ts.split(":")
            if len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        except (ValueError, IndexError):
            return None
        return None

    @staticmethod
    def _ask_result_to_index_data(
        ask_result: AskResult,
        channel_key: str,
        content_type: str = "upload",
    ) -> IndexData:
        """Build IndexData from Ask Gemini response.

        ``content_type`` records WHICH Studio list pass produced this artifact
        ("upload" long-form vs "short"); it is stored in metadata so shorts and
        long-form indices are distinguishable downstream (INDEXER_SHORTS_PASS).
        """
        segments = []
        for seg in ask_result.timestamps or []:
            start = StudioAskParsingMixin._parse_timestamp(seg.get("time", ""))
            summary = seg.get("summary") or seg.get("topic") or ""
            if not summary:
                continue
            segments.append(
                {
                    "start": start if start is not None else 0,
                    "end": None,
                    "text": summary,
                    "speaker": "",
                }
            )

        audio = {
            "segments": segments,
            "transcript_summary": ask_result.response_text or "",
        }

        return IndexData(
            video_id=ask_result.video_id,
            channel=channel_key,
            title=ask_result.title or "",
            duration=0,
            indexed_at=datetime.now().isoformat(),
            audio=audio,
            visual={"description": "", "keyframes": []},
            moments=[],
            clips=[],
            metadata={
                "topics": ask_result.topics or [],
                "key_points": [],
                "summary": ask_result.response_text or "",
                # Which Studio list pass produced this artifact ("short" | "upload").
                # Lets shorts and long-form indices be told apart (INDEXER_SHORTS_PASS).
                "content_type": content_type,
                "content_category": ask_result.content_category or "other",
                # PRESERVE Gemini's raw (pre-normalization) category in the saved
                # index so the rich label is never lost. None if Gemini returned no
                # category string (parse failure / prose fallback edge).
                "content_category_raw": ask_result.content_category_raw,
                "provenance": {
                    "provider": "youtube_studio_ask",
                    "requested_video_id": ask_result.video_id,
                    "response_video_id": ask_result.response_video_id,
                    "identity_verified": ask_result.identity_verified,
                    "response_sha256": ask_result.response_sha256,
                    **({"capture": ask_result.capture} if getattr(ask_result, "capture", None) else {}),
                },
                # Ask Studio/Gemini text is an index/teacher label, not a
                # verbatim 012 utterance. It is retrieval-eligible but must not
                # enter SFT/DPO/voice corpora as ground truth.
                "retrieval_eligible": True,
                "training_eligible": False,
                "training_exclusion_reason": "gemini_summary_not_verbatim",
            },
            gemini_summary={
                "ask_response": ask_result.response_text or "",
                "ask_topics": ask_result.topics or [],
                "ask_segments": ask_result.timestamps or [],
            },
            transcript_source="gemini_summary",
        )

    CONTENT_CATEGORY_ENUM = ("educational", "personal_vlog", "ice_remix", "ffcpln_music", "other")

    @classmethod
    def _normalize_content_category(cls, raw: Any) -> str:
        """
        Map an arbitrary Gemini content_category string to the closest enum value.

        Gemini frequently returns a RICHER label than the 5-value enum (e.g.
        "Educational Philosophy & Future Trends"). An EXACT enum value passes
        through unchanged. Otherwise we keyword-map (case-insensitive substring):
          contains "educat"                              -> educational
          "vlog"/"personal"/"daily"/"diary"             -> personal_vlog
          "ice"/"immigration"/"politic"/"activist"/"news"-> ice_remix
          "music"/"instrumental"/"visualizer"           -> ffcpln_music
          else                                          -> other
        The RAW string is preserved separately (content_category_raw) by callers
        so the rich label is never lost; this method only resolves the enum slot.
        """
        if not isinstance(raw, str):
            return "other"
        low = raw.strip().lower()
        if low in cls.CONTENT_CATEGORY_ENUM:
            return low
        if "educat" in low:
            return "educational"
        if any(kw in low for kw in ("vlog", "personal", "daily", "diary")):
            return "personal_vlog"
        if any(kw in low for kw in ("ice", "immigration", "politic", "activist", "news")):
            return "ice_remix"
        if any(kw in low for kw in ("music", "instrumental", "visualizer")):
            return "ffcpln_music"
        return "other"

    def _parse_ask_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse the Ask Studio answer: the JSON index block FIRST (Gemini returns a
        clean JSON index for the JSON-requesting prompt - live-proven:
        content_category + topics[] + segments[{time,topic,summary}]), then a
        prose/keyword fallback if no JSON block parses. Strict JSON is NOT
        required (prose tolerance is the documented fallback).

        CONTENT_CATEGORY NORMALIZE + PRESERVE: a content_category NOT in the enum
        (e.g. "Educational Philosophy & Future Trends") is MAPPED to the closest
        enum value (_normalize_content_category) for content_category, while the
        ORIGINAL Gemini string is preserved in content_category_raw (never lost).
        An exact enum value passes through unchanged with raw == that same value.
        """
        try:
            # JSON BLOCK FIRST: the last balanced {...} with topics /
            # content_category (the proven Gemini JSON index). Tolerant: try the
            # extracted block, falling back to the legacy non-greedy match.
            json_block = self._extract_json_block(response_text)
            if json_block:
                try:
                    parsed = json.loads(json_block)
                    return self._apply_category_normalization(parsed)
                except Exception:
                    pass  # malformed JSON block -> try legacy match, then prose
            json_match = re.search(r'\{[\s\S]*?"topics"[\s\S]*?\}(?=\s*$|\s*```)', response_text)
            if json_match:
                parsed = json.loads(json_match.group())
                return self._apply_category_normalization(parsed)

            # Fallback: extract topics manually + detect category from keywords
            topics = re.findall(r'"([^"]+)"', response_text)
            category = "other"
            text_lower = response_text.lower()
            if any(kw in text_lower for kw in ["music", "instrumental", "beat", "melody"]):
                category = "ffcpln_music"
            elif any(kw in text_lower for kw in ["vlog", "talking", "personal", "daily"]):
                category = "personal_vlog"
            elif any(kw in text_lower for kw in ["ice", "immigration", "deport", "resist"]):
                category = "ice_remix"
            elif any(kw in text_lower for kw in ["tutorial", "how to", "learn", "explain"]):
                category = "educational"
            return {
                "topics": topics[:10],
                "segments": [],
                "content_category": category,
                "content_category_raw": category,
            }
        except Exception as e:
            logger.warning(f"[STUDIO-ASK] JSON parse failed: {e}")
            return {
                "topics": [],
                "segments": [],
                "content_category": "other",
                "content_category_raw": None,
                "raw": response_text,
            }

    def _apply_category_normalization(self, parsed: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize ``parsed["content_category"]`` to the enum + preserve the RAW
        Gemini string in ``parsed["content_category_raw"]``. A non-string / missing
        category yields content_category="other" with raw=None; an exact enum value
        passes through with raw == that same value; a rich label is mapped to the
        closest enum while raw keeps the original. Mutates and returns ``parsed``.
        """
        raw = parsed.get("content_category")
        parsed["content_category"] = self._normalize_content_category(raw)
        parsed["content_category_raw"] = raw if isinstance(raw, str) else None
        return parsed

    @classmethod
    def _is_gemini_ready(cls, text: str) -> bool:
        """
        True if the stream text shows Gemini has INITIALIZED: the proven
        zero-state greeting ("how can i help") OR the Ask Studio zero-state
        suggestion view ("How can Ask Studio help me? / Summarize comments ...").
        Either greeting proves the chat loaded (not the BLANK disclaimer-only
        placeholder). A blank/disclaimer-only stream is NOT ready (-> retry).
        """
        if not text:
            return False
        low = text.lower()
        if cls.GEMINI_READY_MARKER in low:
            return True
        return any(m in low for m in cls.ZERO_STATE_MARKERS)

    @classmethod
    def _strip_boilerplate(cls, text: str) -> str:
        """
        Remove Ask Studio boilerplate from a stream block: the persistent
        zero-state greeting + suggestion list, the transient PROCESSING lines
        ("Reviewing your request", "Looking through your content"), and the
        DISCLAIMER footer ("AI can make mistakes..."). Returns the remaining body
        text. NOTE: this is used to decide whether a REAL answer is present -- it
        does NOT zero the stream merely because the persistent greeting is there
        (the proven scraper bug). Pure string helper (no DOM).
        """
        if not text:
            return ""
        kept: List[str] = []
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()
            if any(m in low for m in cls.ZERO_STATE_MARKERS):
                continue
            if any(m in low for m in cls.PROCESSING_MARKERS):
                continue
            if any(m in low for m in cls.DISCLAIMER_MARKERS):
                continue
            if low == "learn more":
                continue
            kept.append(line)
        return "\n".join(kept).strip()

    @staticmethod
    def _extract_json_block(text: str) -> Optional[str]:
        """
        Return the LAST balanced ``{...}`` block in ``text`` that contains a
        ``topics`` or ``content_category`` key (the JSON index Gemini returns for
        the JSON prompt), else None. Scans balanced brace runs so prompt-echo
        JSON examples ABOVE the answer don't shadow the real (last) answer block.
        """
        if not text or "{" not in text:
            return None
        best: Optional[str] = None
        depth = 0
        start = -1
        for i, ch in enumerate(text):
            if ch == "{":
                if depth == 0:
                    start = i
                depth += 1
            elif ch == "}":
                if depth > 0:
                    depth -= 1
                    if depth == 0 and start >= 0:
                        block = text[start : i + 1]
                        low = block.lower()
                        if '"topics"' in low or '"content_category"' in low:
                            best = block  # keep LAST qualifying block
                        start = -1
        return best

    def _extract_answer(self, stream_text: str, prompt: str = "") -> str:
        """
        Extract the REAL answer from the Ask Studio stream, fixing BOTH the
        false-success scrape AND the greeting-zeroing bug.

        The stream PERSISTS the greeting + suggestions + prompt echo ABOVE the
        answer, so we must NOT reject the whole stream just because the greeting
        ("how can i help") is present. Instead:
          1. Prefer the JSON index block (last balanced {...} with topics /
             content_category) -- returned verbatim for tolerant JSON parsing.
          2. Else strip boilerplate (greeting/suggestions/processing/disclaimer)
             and the prompt echo, returning the remaining prose body.
        Returns "" only when nothing but boilerplate/greeting/disclaimer remains
        (caller fails closed "ask_studio_no_answer").
        """
        if not stream_text:
            return ""
        # 1) JSON index block (proven happy path for the JSON-requesting prompt).
        json_block = self._extract_json_block(stream_text)
        if json_block:
            return json_block
        # 2) Prose fallback: drop boilerplate, then drop the echoed prompt lines.
        body = self._strip_boilerplate(stream_text)
        if not body:
            return ""
        if prompt:
            prompt_lines = {ln.strip() for ln in prompt.splitlines() if ln.strip()}
            body = "\n".join(
                ln for ln in body.splitlines() if ln.strip() not in prompt_lines
            ).strip()
        return body
