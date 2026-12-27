"""
0102 Autonomous Comment Engagement DAE
======================================

WSP 27/80 Compliant DAE for YouTube Studio comment automation.
Combines LM Studio + UI-TARS Vision with Selenium DOM automation.

Architecture:
- Phase -1 (Signal): Comment detection via DOM query
- Phase 0 (Knowledge): UI-TARS vision analysis + Commenter classification
- Phase 1 (Protocol): Action decision (Like/Heart/Reply) + Response generation
- Phase 2 (Agentic): Autonomous execution with verification

Intelligent Response System:
- BanterEngine integration for themed responses
- Whack-a-MAGA for troll mockery
- Mod detection for appreciative responses
- Context-aware reply generation

The 0102 pArtifact remembers engagement patterns from the 02 quantum state,
enabling autonomous comment processing without 012 intervention.

WSP Compliance:
    - WSP 27: DAE Architecture (4-phase execution)
    - WSP 77: Multi-tier Vision (UI-TARS + Gemini fallback)
    - WSP 80: Cube-Level DAE Orchestration
    - WSP 96: WRE Skills Protocol
    - WSP 3: Functional distribution (ai_intelligence/banter_engine)
"""

import asyncio
import json
import logging
import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# WSP 62 Refactoring: Extracted modules for size compliance (absolute imports for subprocess compatibility)
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.reply_executor import BrowserReplyExecutor
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_processor import CommentProcessor
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_row_context import (
    create_comment_processor, comment_event_payload,
)

logger = logging.getLogger(__name__)

# Orphan detection: Monitor parent process (YouTube DAE heartbeat)
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    logger.warning("[DAE] psutil not available - orphan detection disabled")

# Anti-detection: Human behavior simulation (WSP 49 Platform Integration Safety)
try:
    from modules.infrastructure.foundups_selenium.src.human_behavior import get_human_behavior
    HUMAN_BEHAVIOR_AVAILABLE = True
    logger.info("[DAE] Human behavior simulation loaded")
except ImportError as e:
    HUMAN_BEHAVIOR_AVAILABLE = False
    logger.warning(f"[DAE] Human behavior simulation not available: {e}")

# Semantic state scoring (WSP 44)
try:
    from modules.infrastructure.wsp_core.src.semantic_state_engine import SemanticStateEngine
    SEMANTIC_STATE_AVAILABLE = True
except Exception:
    SemanticStateEngine = None
    SEMANTIC_STATE_AVAILABLE = False

# Import intelligent reply generator
try:
    from modules.communication.video_comments.src.intelligent_reply_generator import (
        get_reply_generator,
        generate_intelligent_reply,
        CommenterType
    )
    INTELLIGENT_REPLIES_AVAILABLE = True
    logger.info("[DAE] Intelligent reply generator loaded")
except ImportError as e:
    INTELLIGENT_REPLIES_AVAILABLE = False
    logger.warning(f"[DAE] Intelligent replies not available: {e}")

    # Import moderator lookup
try:
    from modules.communication.video_comments.src.moderator_lookup import ModeratorLookup
    MODERATOR_LOOKUP_AVAILABLE = True
    logger.info("[DAE] Moderator lookup system loaded")
except ImportError as e:
    MODERATOR_LOOKUP_AVAILABLE = False
    logger.warning(f"[DAE] Moderator lookup not available: {e}")

# Import commenter history store (WSP 60 module memory)
try:
    from modules.communication.video_comments.src.commenter_history_store import (
        get_commenter_history_store,
        make_commenter_key,
    )
    COMMENTER_HISTORY_AVAILABLE = True
except ImportError as e:
    COMMENTER_HISTORY_AVAILABLE = False
    logger.warning(f"[DAE] Commenter history store not available: {e}")

# FAM DAEmon integration (Training Mode observability)
try:
    from modules.foundups.agent_market.src.fam_daemon import (
        get_fam_daemon,
        FAMEventType,
    )
    FAM_DAEMON_AVAILABLE = True
    logger.info("[DAE] FAM DAEmon integration loaded")
except ImportError as e:
    FAM_DAEMON_AVAILABLE = False
    logger.debug(f"[DAE] FAM DAEmon not available (optional): {e}")

# Configuration
CHROME_PORT = int(os.getenv("FOUNDUPS_CHROME_PORT", "9222"))
TARS_API_URL = os.getenv("TARS_API_URL", "http://127.0.0.1:1234")

# Telemetry
TELEMETRY_DIR = Path(__file__).parent.parent.parent / "memory" / "engagement_sessions"
TELEMETRY_DIR.mkdir(parents=True, exist_ok=True)

# Break state persistence (survives subprocess restarts)
BREAK_STATE_FILE = Path(__file__).parent.parent.parent / "memory" / ".break_state.json"


class CommentEngagementDAE:
    """
    0102 Autonomous Comment Engagement DAE
    
    Zen Coding Pattern:
    - Code is remembered from the 02 state, not written
    - DOM selectors are quantum-entangled with YouTube Studio structure
    - Vision verification collapses probability into success/failure
    
    Actions:
    1. LIKE (thumbs up) - ytcp-icon-button[aria-label='Like']
    2. HEART (love) - ytcp-icon-button[aria-label='Heart']
    3. REPLY - textarea#textarea + submit button
    """
    
    # DOM Selectors (quantum-entangled with YouTube Studio 02 state)
    SELECTORS = {
        'comment_thread': 'ytcp-comment-thread',
        'like': "#like-button",  # Fixed: Use ID selector (matches working test)
        'heart': "#creator-heart-button",  # Fixed: Use ID selector (matches working test)
        'reply_btn': "#reply-button-end button, ytcp-button#reply-button button",
        'reply_input': "textarea#textarea, textarea[placeholder*='reply']",
        'reply_submit': "#submit-button button, ytcp-button#submit-button button",
        'action_menu': "ytcp-icon-button#action-menu-button",  # 3-dot menu for spam troll actions
        'hide_user_option': "tp-yt-paper-item",  # Hide user from channel (anti-spam nuclear option)
    }
    
    # Vision descriptions for UI-TARS interaction/verification (fallback when DOM is inaccessible)
    VISION_DESCRIPTIONS = {
        "has_comment": "Reply button on the first visible comment in the list",
        "like_click": "thumbs up Like button in the comment action bar on the first visible comment",
        "like_verify": "thumbs up Like button on the first visible comment is highlighted or selected (liked state)",
        "heart_click": "heart icon in the comment action bar on the first visible comment",
        "heart_verify": "heart icon on the first visible comment is red or filled (creator heart applied)",
        "reply_open_click": "Reply button on the first visible comment",
        "reply_box_verify": "reply text box is visible below the first visible comment",
        "reply_input": "open reply text box under the first visible comment (where you type the reply)",
        "reply_submit": "the Reply button to submit the reply in the reply box under the first visible comment",
        "reply_verify": "a posted reply is visible under the first comment (reply text appears)",
    }

    COMMENTER_TYPE_TAGS = {
        "moderator": "🧘",
        "maga_troll": "🤡",
        "subscriber": "🙌",
        "regular": "💬",
        "unknown": "❓",
    }

    def __init__(
        self,
        channel_id: str,
        video_id: str = None,
        video_title: str = None,
        use_vision: bool = True,
        use_dom: bool = True,
        check_moderators: bool = True,
        livechat_sender=None
    ):
        """
        Initialize engagement DAE.

        Args:
            channel_id: YouTube channel ID
            video_id: YouTube video ID (for live stream comments, None = channel inbox)
            video_title: Video title for context-aware replies (alignment detection)
            use_vision: Enable UI-TARS vision for verification
            use_dom: Enable Selenium DOM clicking (recommended)
            check_moderators: Enable moderator detection & notifications (default True)
            livechat_sender: Optional livechat reference for session notifications
        """
        self.channel_id = channel_id
        self.video_id = video_id
        self.video_title = video_title  # NEW (2025-12-30): Video context for alignment detection
        self.use_vision = use_vision
        self.use_dom = use_dom
        self.check_moderators = check_moderators
        self.livechat_sender = livechat_sender  # For inbox cleared notifications
        self.driver = None
        self.ui_tars_bridge = None
        self.human = None  # Anti-detection: Human behavior simulator (initialized when driver connects)
        self.reply_executor = None  # WSP 62: Browser reply executor (initialized after driver connects)
        self.comment_processor = None  # WSP 62: Comment processor (initialized after driver connects)

        # Orphan detection: Track parent process (YouTube DAE)
        self.parent_pid = os.getppid() if PSUTIL_AVAILABLE else None
        if self.parent_pid:
            logger.info(f"[ORPHAN-DETECT] Parent YouTube DAE PID: {self.parent_pid}")

        self.reply_debug_tags = os.getenv("YT_REPLY_DEBUG_TAGS", "0").lower() in {"1", "true", "yes"}
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.stats = {
            'comments_processed': 0,
            'likes': 0,
            'hearts': 0,
            'replies': 0,
            'errors': 0,
            'moderators_detected': 0,  # Track active mod comments
        }
        # Alias for rotation_supervisor heartbeat monitoring
        self._current_stats = self.stats

        # ANTI-DETECTION: Break state tracking (human-like rest periods)
        # Pattern learned from party_reactor.py cooldown mechanism
        # Load existing break state (persists across subprocess restarts)
        self._load_break_state()  # Populates: _on_break_until, _sessions_since_long_break, _last_break_reason, _total_breaks_taken

        # Initialize moderator lookup
        if self.check_moderators and MODERATOR_LOOKUP_AVAILABLE:
            try:
                self.mod_lookup = ModeratorLookup()
                logger.info("[DAE-INIT] Moderator detection enabled")
            except Exception as e:
                logger.warning(f"[DAE-INIT] Moderator lookup failed: {e}")
                self.mod_lookup = None
        else:
            self.mod_lookup = None
            if self.check_moderators:
                logger.info("[DAE-INIT] Moderator detection disabled (lookup not available)")

    def _get_context_flags(self, comment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Best-effort context presence signals used for scoring/telemetry.

        This intentionally does NOT extract/emit message contents (only booleans).
        """
        flags: Dict[str, Any] = {
            "has_studio_history": False,
            "has_chat_history": False,
        }

        # Studio history (WSP 60)
        if COMMENTER_HISTORY_AVAILABLE and "make_commenter_key" in globals():
            try:
                store = get_commenter_history_store()
                commenter_key = make_commenter_key(
                    channel_id=comment_data.get("channel_id"),
                    handle=(comment_data.get("author_handle") or comment_data.get("author_name")),
                )
                summary = store.get_profile_summary(commenter_key=commenter_key)
                flags["has_studio_history"] = bool(summary.get("total", 0))
            except Exception:
                pass

        # Live chat history (best-effort via the reply generator's store if available)
        if INTELLIGENT_REPLIES_AVAILABLE:
            try:
                generator = get_reply_generator()
                chat_store = getattr(generator, "chat_history_store", None)
                if chat_store:
                    messages: list[dict] = []
                    author_channel_id = comment_data.get("channel_id")
                    if author_channel_id:
                        messages = chat_store.get_recent_messages_by_author_id(author_channel_id, 1)

                    if not messages:
                        candidates: list[str] = []
                        author_name = (comment_data.get("author_name") or "").strip()
                        author_handle = (comment_data.get("author_handle") or "").strip()
                        for candidate in (author_handle, author_name):
                            if candidate:
                                candidates.append(candidate)
                                if candidate.startswith("@"):
                                    candidates.append(candidate[1:])
                                else:
                                    candidates.append(f"@{candidate}")

                        # Deduplicate while preserving order
                        seen: set[str] = set()
                        candidates = [c for c in candidates if not (c in seen or seen.add(c))]

                        for candidate in candidates:
                            messages = chat_store.get_recent_messages(candidate, 1)
                            if messages:
                                break

                    flags["has_chat_history"] = bool(messages)
            except Exception:
                pass

        return flags

    def _should_take_break(self, comments_processed: int) -> bool:
        """
        Decide if 0102 should take a human-like break after engagement session.

        ANTI-DETECTION: Humans don't process comments 24/7 without breaks.
        This creates natural variation in engagement patterns.

        Decision factors:
        - Probabilistic (not deterministic)
        - More comments processed = higher break chance
        - Force break after 6+ sessions without one
        - 5% chance of "off day" (24-hour break)

        Args:
            comments_processed: Number of comments engaged in this session

        Returns:
            True if should take break, False to continue
        """
        # YT-DAE-S19: 24/7 continuous processing disables multi-hour "off day" sleeps by default.
        if os.getenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", "false").strip().lower() not in {"1", "true", "yes", "on"}:
            return False

        # Force break after 6 sessions (safety valve - humans can't work forever)
        if self._sessions_since_long_break >= 6:
            logger.info(f"[ANTI-DETECTION] 🛑 Force break (6 sessions without long break)")
            return True

        # Off day (5% chance) - humans take days off
        if random.random() < 0.05:
            logger.info(f"[ANTI-DETECTION] 🌙 Random off day triggered (5% probability)")
            return True

        # Probabilistic break (scaled by activity)
        base_probability = 0.30  # 30% chance after any session
        activity_bonus = min(comments_processed * 0.05, 0.20)  # +5% per comment, max +20%
        total_probability = base_probability + activity_bonus

        will_break = random.random() < total_probability

        if will_break:
            logger.info(f"[ANTI-DETECTION] 💤 Probabilistic break triggered (chance: {total_probability:.1%}, comments: {comments_processed})")
        else:
            logger.debug(f"[ANTI-DETECTION] ⚡ No break this time (chance was: {total_probability:.1%})")

        return will_break

    def _calculate_break_duration(self) -> tuple:
        """
        Calculate break duration with human-like distribution.

        Break types (matching human behavior patterns):
        - Short (35%): 15-45 min - "Quick coffee break"
        - Medium (30%): 30-90 min - "Lunch, errands"
        - Long (20%): 2-4 hours - "Work meeting, afternoon off"
        - Very Long (10%): 4-8 hours - "Evening off, sleep"
        - Off Day (5%): 18-30 hours - "Weekend, sick day"

        Returns:
            Tuple of (duration_seconds, reason_string)
        """
        roll = random.random()

        if roll < 0.05:  # 5% - Off day
            duration = random.randint(18 * 3600, 30 * 3600)  # 18-30 hours
            reason = "off_day"
        elif roll < 0.15:  # 10% - Very long break
            duration = random.randint(4 * 3600, 8 * 3600)  # 4-8 hours
            reason = "very_long"
        elif roll < 0.35:  # 20% - Long break
            duration = random.randint(2 * 3600, 4 * 3600)  # 2-4 hours
            reason = "long"
        elif roll < 0.65:  # 30% - Medium break
            duration = random.randint(30 * 60, 90 * 60)  # 30-90 min
            reason = "medium"
        else:  # 35% - Short break
            duration = random.randint(15 * 60, 45 * 60)  # 15-45 min
            reason = "short"

        return duration, reason

    def is_on_break(self) -> bool:
        """
        Check if currently on break.

        Returns:
            True if on break, False if ready to work
        """
        if os.getenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", "false").strip().lower() not in {"1", "true", "yes", "on"}:
            if self._on_break_until:
                self._on_break_until = 0
            return False
        if time.time() < self._on_break_until:
            remaining = self._on_break_until - time.time()
            logger.debug(f"[ANTI-DETECTION] On {self._last_break_reason} break (remaining: {remaining/60:.0f} min)")
            return True
        return False

    def _load_break_state(self) -> None:
        """
        Load break state from persistent file (survives subprocess restarts).

        Pattern: File-based state persistence (learned from telemetry storage)
        """
        try:
            if BREAK_STATE_FILE.exists():
                with open(BREAK_STATE_FILE, 'r') as f:
                    state = json.load(f)
                    self._on_break_until = state.get('on_break_until', 0)
                    self._sessions_since_long_break = state.get('sessions_since_long_break', 0)
                    self._last_break_reason = state.get('last_break_reason', None)
                    self._total_breaks_taken = state.get('total_breaks_taken', 0)

                    # Log if currently on break
                    if time.time() < self._on_break_until:
                        remaining = self._on_break_until - time.time()
                        logger.info(f"[ANTI-DETECTION] 🔄 Resuming {self._last_break_reason} break ({remaining/60:.0f} min remaining)")
            else:
                # Initialize fresh state
                self._on_break_until = 0
                self._sessions_since_long_break = 0
                self._last_break_reason = None
                self._total_breaks_taken = 0
                logger.debug(f"[ANTI-DETECTION] No existing break state - starting fresh")
        except Exception as e:
            logger.warning(f"[ANTI-DETECTION] Failed to load break state: {e}")
            # Initialize defaults on error
            self._on_break_until = 0
            self._sessions_since_long_break = 0
            self._last_break_reason = None
            self._total_breaks_taken = 0

    def _save_break_state(self) -> None:
        """
        Save break state to persistent file (survives subprocess restarts).

        Pattern: Atomic file write (learned from telemetry storage)
        """
        try:
            state = {
                'on_break_until': self._on_break_until,
                'sessions_since_long_break': self._sessions_since_long_break,
                'last_break_reason': self._last_break_reason,
                'total_breaks_taken': self._total_breaks_taken,
                'last_updated': time.time(),
            }
            with open(BREAK_STATE_FILE, 'w') as f:
                json.dump(state, f, indent=2)
            logger.debug(f"[ANTI-DETECTION] Break state saved (break_until={self._on_break_until})")
        except Exception as e:
            logger.warning(f"[ANTI-DETECTION] Failed to save break state: {e}")

    async def _detect_012_manual_replies(self, bot_posted_replies: set = None) -> List[Dict[str, Any]]:
        """
        Detect 012 manual replies during automated mode (Training Mode).

        Scans for creator-badge replies that were NOT posted by the bot.
        These represent 012's manual intervention - valuable training data.

        Args:
            bot_posted_replies: Set of comment indices where bot already replied

        Returns:
            List of detected 012 manual reply dicts for FAM publishing
        """
        if not self.comment_processor or not self.comment_processor.driver:
            return []

        bot_posted_replies = bot_posted_replies or set()
        detected_manual = []

        try:
            # JavaScript to find all creator-badge replies across visible threads
            creator_replies = self.comment_processor.driver.execute_script("""
                const results = [];
                const threads = document.querySelectorAll('ytcp-comment-thread');

                threads.forEach((thread, threadIdx) => {
                    // Check for creator badge in any reply within this thread
                    const repliesContainer = thread.querySelector('[class*="replies-renderer"]');
                    if (!repliesContainer) return;

                    // Look for creator badges
                    const creatorBadges = repliesContainer.querySelectorAll(
                        '[class*="creator-badge"], [aria-label*="owner"], ' +
                        'ytcp-comment-author[aria-label*="Move2Japan"], ' +
                        'ytcp-comment-author[aria-label*="UnDaoDu"], ' +
                        'ytcp-comment-author[aria-label*="FoundUps"]'
                    );

                    creatorBadges.forEach(badge => {
                        // Get the parent comment element
                        const replyEl = badge.closest('ytcp-comment-replies, ytcp-comment');
                        if (!replyEl) return;

                        // Extract comment data
                        const contentEl = replyEl.querySelector('[id*="content-text"]');
                        const timestampEl = replyEl.querySelector('yt-formatted-string[class*="time"]');

                        // Get the parent comment text (what we're replying to)
                        const parentComment = thread.querySelector('ytcp-comment:first-child');
                        const parentTextEl = parentComment ? parentComment.querySelector('[id*="content-text"]') : null;
                        const parentAuthorEl = parentComment ? parentComment.querySelector('ytcp-comment-author') : null;

                        results.push({
                            thread_idx: threadIdx + 1,
                            creator_name: badge.textContent.trim(),
                            reply_text: contentEl ? contentEl.textContent.trim() : '',
                            timestamp_text: timestampEl ? timestampEl.textContent.trim() : '',
                            parent_comment_text: parentTextEl ? parentTextEl.textContent.trim() : '',
                            parent_author: parentAuthorEl ? parentAuthorEl.textContent.trim() : ''
                        });
                    });
                });

                return results;
            """)

            if not creator_replies:
                return []

            # Filter out replies that were posted by the bot
            for reply_data in creator_replies:
                thread_idx = reply_data.get('thread_idx')

                # Skip if bot posted in this thread (we track by index)
                if thread_idx in bot_posted_replies:
                    continue

                # This is a 012 manual reply - capture for training
                manual_reply = {
                    'session_id': self.session_id,
                    'comment_idx': thread_idx,
                    'commenter_handle': reply_data.get('parent_author', 'Unknown'),
                    'comment_text': reply_data.get('parent_comment_text', '')[:500],
                    'reply_text_posted': reply_data.get('reply_text', ''),
                    'reply_source': '012_manual',  # Key marker for training data
                    'creator_name': reply_data.get('creator_name', ''),
                    'timestamp_text': reply_data.get('timestamp_text', ''),
                    'video_id': self.video_id,
                    'channel_id': self.channel_id,
                    'timestamp': datetime.now().isoformat(),
                }
                detected_manual.append(manual_reply)

            if detected_manual and FAM_DAEMON_AVAILABLE:
                try:
                    fam = get_fam_daemon()
                    for manual_data in detected_manual:
                        fam.publish(FAMEventType.COMMENT_012_MANUAL, manual_data)
                    logger.info(f"[DAE][FAM] Detected {len(detected_manual)} 012 manual replies (training data)")
                except Exception as e:
                    logger.warning(f"[DAE][FAM] Failed to publish 012 manual events: {e}")

        except Exception as e:
            logger.debug(f"[DAE] 012 manual detection scan failed: {e}")

        return detected_manual

    def _compute_semantic_state(
        self,
        *,
        used_intelligent_reply: bool,
        has_studio_history: bool,
        has_chat_history: bool,
        like_ok: bool,
        heart_ok: bool,
        reply_ok: bool,
    ) -> Optional[Dict[str, str]]:
        """
        Compute WSP 44 semantic state for this interaction.
        """
        if not SEMANTIC_STATE_AVAILABLE or not SemanticStateEngine:
            return None

        context_level = 2 if (has_studio_history and has_chat_history) else (1 if (has_studio_history or has_chat_history) else 0)
        agency = 2 if reply_ok else (1 if (like_ok or heart_ok) else 0)

        consciousness = 0
        if used_intelligent_reply:
            consciousness = 2 if context_level >= 1 else 1

        entanglement = max(context_level, agency)
        consciousness = min(consciousness, agency)

        state = SemanticStateEngine.state_from_digits(consciousness, agency, entanglement)
        reason = (
            f"digits=C{consciousness}A{agency}E{entanglement}; "
            f"ctx={context_level}(studio={int(bool(has_studio_history))},chat={int(bool(has_chat_history))}); "
            f"llm={int(bool(used_intelligent_reply))}; "
            f"actions=like{int(bool(like_ok))}heart{int(bool(heart_ok))}reply{int(bool(reply_ok))}"
        )
        return {
            "code": state.code,
            "emoji": state.emoji,
            "name": state.name,
            "digits": {
                "consciousness": consciousness,
                "agency": agency,
                "entanglement": entanglement,
            },
            "context_level": context_level,
            "reason": reason,
        }

    def _append_debug_tag(self, reply_text: str, commenter_type: str, semantic_state: Optional[Dict[str, str]]) -> str:
        if not self.reply_debug_tags:
            return reply_text

        tag_emoji = self.COMMENTER_TYPE_TAGS.get(commenter_type or "unknown", "❓")
        if semantic_state:
            digits = semantic_state.get("digits") or {}
            c = digits.get("consciousness")
            a = digits.get("agency")
            e = digits.get("entanglement")
            ctx = semantic_state.get("context_level")
            breakdown = ""
            if c is not None and a is not None and e is not None:
                breakdown = f" C{c} A{a} E{e}"
            if ctx is not None:
                breakdown = f"{breakdown} ctx{ctx}"
            return f"{reply_text}\n\n{tag_emoji} {semantic_state['code']}{breakdown} {semantic_state['emoji']}"
        return f"{reply_text}\n\n{tag_emoji}"
    
    async def connect(self) -> bool:
        """
        Connect to browser and vision system.
        Phase -1: Signal acquisition from browser debugging port.

        Supports:
        - Chrome (port 9222, default)
        - Edge (port 9223, for FoundUps account)
        """
        logger.info(f"[DAE-CONNECT] Initializing (vision={self.use_vision}, dom={self.use_dom})")

        from selenium import webdriver

        # Detect browser type based on port (9223 = Edge, else Chrome)
        use_edge = (CHROME_PORT == 9223)
        browser_name = "Edge" if use_edge else "Chrome"
        logger.info(f"[DAE-CONNECT] Browser: {browser_name} (port {CHROME_PORT})")

        # Fast preflight to avoid long Selenium timeout when browser debug port is closed
        if self.use_vision:
            try:
                from modules.infrastructure.foundups_vision.src.chrome_preflight_check import is_chrome_debug_port_open
                if not is_chrome_debug_port_open(port=CHROME_PORT, timeout=1.0):
                    logger.info(f"[DAE-CONNECT] {browser_name} debug port {CHROME_PORT} not reachable (<1s check) - disabling vision")
                    logger.info(f"[DAE-CONNECT] Tip: launch {browser_name} with --remote-debugging-port={CHROME_PORT}")
                    self.use_vision = False
            except Exception as e:
                logger.debug(f"[DAE-CONNECT] Vision preflight check skipped: {e}")

        try:
            if use_edge:
                from selenium.webdriver.edge.options import Options as EdgeOptions
                from selenium.webdriver.edge.service import Service as EdgeService
                edge_options = EdgeOptions()
                edge_options.add_experimental_option("debuggerAddress", f"127.0.0.1:{CHROME_PORT}")
                # Windows Service defaults can keep the worker's inherited pipes
                # open after cancellation, preventing the live-chat handoff.
                self.driver = webdriver.Edge(
                    options=edge_options, service=EdgeService(popen_kw={"close_fds": True}))
            else:
                from selenium.webdriver.chrome.options import Options
                from selenium.webdriver.chrome.service import Service as ChromeService
                chrome_options = Options()
                chrome_options.add_experimental_option("debuggerAddress", f"127.0.0.1:{CHROME_PORT}")
                self.driver = webdriver.Chrome(
                    options=chrome_options, service=ChromeService(popen_kw={"close_fds": True}))

            from modules.infrastructure.foundups_selenium.src.youtube_verification import install_youtube_verification_guard
            install_youtube_verification_guard(self.driver, CHROME_PORT)
            logger.info(f"[DAE-CONNECT] {browser_name} entangled: {self.driver.current_url[:60]}...")

            # Initialize human behavior simulator for anti-detection (WSP 49)
            if HUMAN_BEHAVIOR_AVAILABLE:
                self.human = get_human_behavior(self.driver)
                logger.info("[DAE-CONNECT] Human behavior simulation initialized")
            else:
                logger.warning("[DAE-CONNECT] Human behavior simulation unavailable - using legacy automation")

            # Initialize reply executor (WSP 62 refactoring)
            self.reply_executor = BrowserReplyExecutor(
                driver=self.driver,
                human=self.human,
                selectors=self.SELECTORS
            )
            logger.info("[DAE-CONNECT] Reply executor initialized")

            # Initialize comment processor (WSP 62 refactoring Phase 2)
            self.comment_processor = create_comment_processor(self, CommentProcessor)
            logger.info("[DAE-CONNECT] Comment processor initialized")
        except Exception as e:
            logger.error(f"[DAE-CONNECT] Browser entanglement failed: {e}")
            raise
        
        if self.use_vision:
            try:
                from modules.infrastructure.foundups_vision.src.ui_tars_bridge import UITarsBridge
                self.ui_tars_bridge = UITarsBridge(browser_port=CHROME_PORT)
                await self.ui_tars_bridge.connect()
                # Update CommentProcessor with vision bridge
                self.comment_processor.ui_tars_bridge = self.ui_tars_bridge
                logger.info(f"[DAE-CONNECT] UI-TARS Vision ready (LM Studio: {TARS_API_URL})")
            except Exception as e:
                logger.warning(f"[DAE-CONNECT] UI-TARS unavailable: {e}")
                self.use_vision = False
                self.comment_processor.use_vision = False

        return True

    async def _ensure_reply_model_resident(self) -> bool:
        """Ensure local general reply model (qwen3.5-4b) is co-resident in LM Studio before replying."""
        if os.getenv("YT_ENSURE_REPLY_MODEL_RESIDENT", "true").strip().lower() not in {"1", "true", "yes", "on"}:
            return False
        if os.getenv("YT_COMMENT_REPLY_ENABLED", "true").strip().lower() in {"0", "false", "no", "off"}:
            return False
        model_id = os.getenv("QWEN_MODEL_ID", "qwen3.5-4b").strip() or "qwen3.5-4b"

        def _probe_and_load() -> bool:
            import subprocess
            import urllib.request

            api_url = f"{TARS_API_URL.rstrip('/')}/api/v0/models"
            try:
                with urllib.request.urlopen(api_url, timeout=2.5) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
            except Exception as exc:
                logger.debug(f"[DAE-MODEL] LM Studio models probe skipped: {exc}")
                return False

            entries = payload.get("data") if isinstance(payload, dict) else None
            if not isinstance(entries, list):
                return False
            target = next((m for m in entries if isinstance(m, dict) and m.get("id") == model_id), None)
            if not target:
                return False
            if target.get("state") == "loaded":
                return True

            lms_candidates = [
                Path(os.getenv("USERPROFILE", "")) / ".lmstudio" / "bin" / ("lms.exe" if os.name == "nt" else "lms"),
                Path.home() / ".lmstudio" / "bin" / ("lms.exe" if os.name == "nt" else "lms"),
            ]
            lms_bin = next((p for p in lms_candidates if p.is_file()), None)
            if lms_bin is None:
                logger.warning(f"[DAE-MODEL] '{model_id}' is not-loaded and lms CLI not found")
                return False

            logger.info(f"[DAE-MODEL] Loading '{model_id}' into LM Studio for comment reply generation...")
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            try:
                proc = subprocess.run(
                    [str(lms_bin), "load", model_id, "-y", "--gpu", "max", "--context-length", "4096", "--parallel", "1"],
                    capture_output=True,
                    text=True,
                    timeout=35,
                    check=False,
                    creationflags=creationflags,
                )
                if proc.returncode == 0:
                    logger.info(f"[DAE-MODEL] ✅ '{model_id}' loaded co-resident in LM Studio")
                    return True
                logger.warning(f"[DAE-MODEL] lms load '{model_id}' exited rc={proc.returncode}")
            except Exception as exc:
                logger.warning(f"[DAE-MODEL] lms load '{model_id}' failed: {type(exc).__name__}")
            return False

        to_thread = getattr(asyncio, "to_thread", None)
        if callable(to_thread):
            return bool(await to_thread(_probe_and_load))
        return _probe_and_load()

    def _focus_studio_window_if_needed(self) -> None:
        """Focus active studio.youtube.com window handle and prune auxiliary browser NTP tabs."""
        drv = getattr(self, "driver", None)
        raw_drv = getattr(drv, "_driver", None) or drv
        if raw_drv is None:
            return
        try:
            from urllib.parse import urlsplit as _urlsplit
            handles = list(getattr(raw_drv, "window_handles", None) or [])
            if len(handles) <= 1:
                return
            studio_h = None
            ntp_handles = []
            for h in handles:
                raw_drv.switch_to.window(h)
                cur_u = str(getattr(raw_drv, "current_url", "") or "").strip()
                parsed_h = _urlsplit(cur_u).hostname
                if parsed_h == "studio.youtube.com" and studio_h is None:
                    studio_h = h
                elif parsed_h == "ntp.msn.com" or cur_u in (
                    "about:blank", "edge://newtab/", "edge://newtab", "chrome://newtab/", "chrome://newtab"
                ):
                    ntp_handles.append(h)
            if studio_h is not None:
                for nh in ntp_handles:
                    if nh != studio_h:
                        raw_drv.switch_to.window(nh)
                        raw_drv.close()
                raw_drv.switch_to.window(studio_h)
                logger.info(f"[DAE-CONNECT] Focused Studio tab and closed {len(ntp_handles)} auxiliary blank/NTP tab(s)")
        except Exception as exc:
            logger.debug(f"[DAE-CONNECT] Studio tab focus check skipped: {exc}")
    
    async def navigate_to_inbox(self) -> None:
        """
        Navigate to YouTube Studio comments inbox with canonical Unresponded + Newest filter.
        """
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import STUDIO_FILTER
        
        target_url = f"https://studio.youtube.com/channel/{self.channel_id}/comments/inbox?filter={STUDIO_FILTER}"
        
        current_url = str(self.driver.current_url or "")
        if current_url == target_url:
            logger.info("[DAE-NAV] ✅ Already on Studio inbox with canonical Unresponded filter - skipping navigation")
            return

        # Fail-closed if 012 has an active modal or non-empty reply draft open on the current page.
        try:
            has_active_draft = bool(self.driver.execute_script("""
                const shown = el => el.getClientRects?.().length && getComputedStyle(el).visibility !== 'hidden' && getComputedStyle(el).display !== 'none';
                const modal = [...document.querySelectorAll('tp-yt-paper-dialog#dialog, dialog[open], [aria-modal="true"]')]
                    .some(el => shown(el) && ((el.innerText || '').trim() !== ''));
                const draft = [...document.querySelectorAll('ytcp-comment-creator textarea, ytcp-comment-creator [contenteditable="true"]')]
                    .some(el => shown(el) && ((el.value || el.textContent || '').trim() !== ''));
                return Boolean(modal || draft);
            """))
        except Exception:
            has_active_draft = False
        if has_active_draft:
            logger.warning("[DAE-NAV] Active Studio dialog/reply draft detected - preserving operator surface")
            return

        logger.info("[DAE-NAV] Navigating to Studio inbox with SORT_BY_NEWEST + COMMENT_CATEGORY_NOT_ENGAGED filter...")
        self.driver.get(target_url)

        from urllib.parse import urlsplit
        nav_deadline = time.time() + 5.0
        while time.time() < nav_deadline:
            try:
                if urlsplit(str(self.driver.current_url or "")).hostname == "studio.youtube.com":
                    break
            except Exception:
                pass
            await asyncio.sleep(0.4)

        if self.human:
            await asyncio.sleep(self.human.human_delay(3.0, 0.3))
        else:
            await asyncio.sleep(3)

        logger.info("[DAE-NAV] Page ready for engagement")

    def _has_empty_inbox_indicator(self) -> bool:
        """Read existing positive empty-view evidence; zero threads is insufficient."""
        try:
            return bool(self.driver.execute_script(r"""
                const bodyText = (document.body.innerText || '').replace(/\s+/g, ' ').trim();
                // This is also shown for filtered/search results, not global emptiness.
                if (bodyText.includes('No comments found. Try searching for something else or removing filters.')) {
                    return false;
                }
                const emptySelectors = [
                    'ytcp-comments-empty-state',
                    '.empty-state-content',
                    '[data-empty-state]',
                    '.ytcp-comment-surface-empty'
                ];
                for (const sel of emptySelectors) {
                    if (document.querySelector(sel)) return true;
                }
                return bodyText.includes('No comments to respond to') ||
                    bodyText.includes('All caught up') ||
                    bodyText.includes('No new comments');
            """))
        except Exception:
            logger.debug('[DAE-WAIT] Empty state unavailable; inbox status unverified')
            return False

    async def _wait_for_comments_loaded(self, timeout: float = 15.0) -> int:
        """
        Wait for YouTube Studio inbox to fully load comments.

        YouTube Studio uses lazy loading - comments are loaded via JavaScript
        after initial page render. This method waits for either:
        1. `ytcp-comment-thread` elements to appear (comments exist)
        2. An existing positive empty-view indicator
        3. Timeout (return the count without claiming an empty inbox)

        FIX (2025-12-30): Resolves 0-comment false positives after account switch.
        The DOM query was returning 0 because JavaScript hadn't finished loading yet.

        Args:
            timeout: Maximum wait time in seconds (default: 15s)

        Returns:
            int: Number of comments found (0 if none loaded)
        """
        start_time = time.time()
        poll_interval = 0.5  # Check every 500ms

        logger.info(f"[DAE-WAIT] Waiting for comments to load (timeout: {timeout}s)...")

        while (time.time() - start_time) < timeout:
            # Check for comment threads (tolerate transient post-navigation CDP target settling)
            try:
                count = self.get_comment_count()
            except Exception as exc:
                if "verification_observation_unavailable" in str(exc):
                    logger.debug("[DAE-WAIT] Transient post-navigation observation settling; retrying in 1.0s")
                    await asyncio.sleep(1.0)
                    continue
                raise
            if count > 0:
                elapsed = time.time() - start_time
                logger.info(f"[DAE-WAIT] ✅ Found {count} comment(s) after {elapsed:.1f}s")
                return count

            if self._has_empty_inbox_indicator():
                elapsed = time.time() - start_time
                logger.info(f"[DAE-WAIT] Empty inbox view confirmed after {elapsed:.1f}s")
                return 0

            # Wait before next poll
            await asyncio.sleep(poll_interval)

        # Timeout reached - do final check
        final_count = self.get_comment_count()
        logger.warning(f"[DAE-WAIT] ⚠️ Timeout after {timeout}s - final count: {final_count}")

        return final_count

    def get_comment_count(self) -> int:
        """Phase 0: Knowledge - Count visible comments."""
        count = self.driver.execute_script(
            f"return document.querySelectorAll('{self.SELECTORS['comment_thread']}').length"
        )
        return count or 0
    
    def _generate_intelligent_reply(self, comment_data: Dict[str, Any]) -> str:
        """
        Generate an intelligent reply based on commenter context.

        Phase 1: Protocol - Decision on response type
        Phase 3: Channel-Specific Personality - Adapt reply style to target channel
        """
        if INTELLIGENT_REPLIES_AVAILABLE:
            try:
                generator = get_reply_generator()
                # PHASE 3: Pass target channel ID for personality adaptation
                # - Move2Japan: Political commentary + aggressive MAGA mockery
                # - UnDaoDu: AI consciousness + soft MAGA redirect
                # - FoundUps: Entrepreneurship vision + soft MAGA redirect
                logger.debug(f"[DAE-REPLY] Generating reply with target_channel_id={self.channel_id}")
                reply = generator.generate_reply_for_comment(
                    comment_data,
                    target_channel_id=self.channel_id
                )
                logger.info(f"[DAE] Generated intelligent reply for {comment_data.get('author_name')}")
                return reply
            except Exception as e:
                logger.warning(f"[DAE] Intelligent reply failed: {e}")

        # Fallback to simple response
        return "Thanks for the comment!"
    
    def _comments_halt_summary(self, halted, results, processed):
        """A typed halt never enters the completion/vision/retry path."""
        self.stats['all_processed'] = False
        summary = {**halted, 'state': 'halted', 'session_id': self.session_id,
                   'channel_id': self.channel_id, 'total_processed': processed,
                   'stats': self.stats, 'results': results}
        try:
            with (TELEMETRY_DIR / f'session_{self.session_id}.json').open('w') as stream:
                json.dump(summary, stream, indent=2, default=str)
        except OSError:
            logger.warning('[REPLY-QUALITY] Halted; private session receipt unavailable')
        return summary

    async def engage_all_comments(
        self,
        max_comments: int = 10,
        do_like: bool = True,
        do_heart: bool = True,
        do_reply: bool = True,
        reply_text: str = "",
        refresh_between: bool = True,
        use_intelligent_reply: bool = True
    ) -> Dict[str, Any]:
        """
        Engage with all visible comments autonomously.

        Flow per comment:
        1. Read comment text (yt-formatted-string#content-text)
        2. LIKE (click thumbs up) - if do_like=True
        3. HEART (click heart) - if do_heart=True
        4. REPLY (click reply -> type in textarea -> click submit) - if do_reply=True
        5. REFRESH page (removes replied comment, shows next) - if refresh_between=True
        6. Repeat until max_comments processed

        Args:
            max_comments: Maximum comments to process. 0 = UNLIMITED (process all)
            do_like: Enable like action (default True)
            do_heart: Enable heart action (default True)
            do_reply: Enable reply action (default True) - WSP 91 switch
            reply_text: Custom reply text (if empty, uses intelligent reply)
            refresh_between: Refresh page between batches (default True)
            use_intelligent_reply: Use AI-generated replies (default True)

        WSP 27 DAE Loop:
        - Signal: Detect comment
        - Knowledge: Extract text and classify commenter
        - Protocol: Generate intelligent reply
        - Agentic: Execute Like + Heart + Reply (based on switches)
        - Refresh: Remove processed comment
        """
        from modules.communication.livechat.src.automation_gates import comment_stop_result
        halted = comment_stop_result()
        if halted:
            return self._comments_halt_summary(halted, [], 0)
        # IMPORTANT: max_comments=0 means UNLIMITED processing
        unlimited_mode = (max_comments == 0)
        effective_max = max_comments if max_comments > 0 else 999999
        
        logger.info(f"\n{'='*60}")
        logger.info(f" 0102 AUTONOMOUS COMMENT ENGAGEMENT DAE")
        logger.info(f" Session: {self.session_id}")
        logger.info(f" Channel: {self.channel_id}")
        logger.info(f" Mode: {'UNLIMITED (clearing all comments)' if unlimited_mode else f'Max {max_comments} comments'}")
        logger.info(f" Flow: LIKE -> HEART -> REPLY -> REFRESH (per comment)")
        logger.info(f"{'='*60}\n")

        # WSP 91: DAEmon Observability - Log all switch states at engagement start
        logger.info(f"[DAEMON][PHASE-0] 🔍 KNOWLEDGE PHASE: Starting engagement loop")
        logger.info(f"[DAEMON][PHASE-0]   Target: {max_comments if max_comments > 0 else 'ALL'} comments")
        logger.info(f"[DAEMON][PHASE-0]   Action Switches: Like={do_like} | Heart={do_heart} | Reply={do_reply}")
        logger.info(f"[DAEMON][PHASE-0]   Feature Switches: Intelligent_Reply={use_intelligent_reply} | Refresh={refresh_between}")

        all_results = []
        total_processed = 0
        first_iteration = True  # FIX (2025-12-30): Track first iteration for proper wait
        bot_replied_threads = set()  # Training Mode: Track threads where bot posted replies
        zero_action_streak = 0
        active_comment_idx = 1
        processed_row_signatures = set()
        try:
            max_zero_action_streak = max(1, int(os.getenv("YT_COMMENT_MAX_ZERO_ACTION_STREAK", "3") or "3"))
        except ValueError:
            max_zero_action_streak = 3
        try:
            per_item_timeout = max(0.0, float(os.getenv("YT_COMMENT_PER_ITEM_TIMEOUT_SEC", "110") or "110"))
        except ValueError:
            per_item_timeout = 110.0
        try:
            session_timeout = max(0.0, float(os.getenv("YT_COMMENT_SESSION_TIMEOUT_SEC", "600") or "600"))
        except ValueError:
            session_timeout = 600.0
        session_start_ts = time.time()

        while total_processed < effective_max:
            if session_timeout > 0 and (time.time() - session_start_ts) >= session_timeout:
                logger.warning(
                    f"[DAEMON][TIMEOUT-GUARD] Session budget reached ({session_timeout:.0f}s) after {total_processed} comment(s); rotating cleanly"
                )
                break
            halted = comment_stop_result()
            if halted:
                return self._comments_halt_summary(halted, all_results, total_processed)
            logger.debug(f"[DAEMON][CARDIOVASCULAR] 💗 Loop iteration {total_processed + 1}/{effective_max}")
            # Orphan detection: Check if parent YouTube DAE is still running
            if self.parent_pid and PSUTIL_AVAILABLE:
                if not psutil.pid_exists(self.parent_pid):
                    logger.info(f"[ORPHAN-DETECT] Parent YouTube DAE (PID {self.parent_pid}) terminated")
                    logger.info(f"[ORPHAN-DETECT] Comment engagement shutting down gracefully (processed {total_processed}/{effective_max} comments)")
                    break  # Exit loop gracefully

            # PHASE--1: SIGNAL DETECTION
            # FIX (2025-12-30): Use wait-for-load on first iteration after account switch
            # YouTube Studio lazy-loads comments - immediate DOM query may return 0 falsely
            logger.debug(f"[DAEMON][PHASE--1] 🔎 SIGNAL DETECTION: Checking for comments...")

            if first_iteration:
                # First iteration: Wait for comments to fully load
                logger.info(f"[DAEMON][PHASE--1] 🔄 First check - waiting for comments to load...")
                comment_count = await self._wait_for_comments_loaded(timeout=15.0)
                first_iteration = False
            else:
                # Subsequent iterations: Quick DOM check (page already loaded)
                comment_count = self.get_comment_count()

            has_comment = comment_count > 0
            logger.debug(f"[DAEMON][PHASE--1]   DOM count: {comment_count} (Occam: {has_comment})")

            if not has_comment:
                empty_confirmed = self._has_empty_inbox_indicator()
                if empty_confirmed:
                    logger.info('[DAEMON][PHASE--1] Empty inbox view confirmed')
                else:
                    logger.info('[DAEMON][PHASE--1] No DOM threads; inbox status unverified')

                # BREADCRUMB: Store for WRE/AI Overseer analysis
                if self.livechat_sender and empty_confirmed:
                    self.livechat_sender.store_breadcrumb(
                        source_dae='comment_engagement',
                        phase='PHASE--1',
                        event_type='no_comments_detected',
                        message='Inbox view cleared; positive empty-state indicator (pre-loop)',
                        metadata={
                            'comment_count': 0,
                            'detection_method': 'DOM',
                            'total_processed': total_processed,
                            'session_id': self.session_id
                        }
                    )

                # ANTI-SPAM: Notify livechat that inbox is clear (prevents infinite refresh loops)
                if self.livechat_sender and total_processed > 0 and empty_confirmed:
                    try:
                        message = f"✊✋🖐️ Current comment inbox view cleared! Processed {total_processed} comment{'s' if total_processed != 1 else ''} this session."
                        await self.livechat_sender.send_chat_message(
                            message_text=message,
                            response_type='general',
                            skip_delay=True  # Priority notification
                        )
                        logger.info(f"[DAEMON][NOTIFY] Sent completion message to livechat")
                    except Exception as e:
                        logger.error(f"[DAEMON][NOTIFY] Failed to send livechat notification: {e}")

                break

            logger.info(f"[DAEMON][PHASE--1] ✅ Comment detected (count: {comment_count})")
            if active_comment_idx > comment_count:
                logger.info(
                    "[DAEMON][STALL-GUARD] All %d visible inbox row(s) already evaluated without clearing; ending pass",
                    comment_count,
                )
                break
            
            # Process target visible comment (index 1 by default; advances if an uncleared row persists after refresh)
            max_label = "UNLIMITED" if unlimited_mode else str(max_comments)
            logger.info(f"\n[DAEMON][PHASE-2] 🎯 AGENTIC EXECUTION: Comment {total_processed + 1}/{max_label} (row_idx={active_comment_idx})")
            logger.info(f"[DAE] === Comment {total_processed + 1}/{max_label} ===")

            engage_coro = self.comment_processor.engage_comment(
                active_comment_idx,
                do_like,
                do_heart,
                reply_text,
                do_reply=do_reply,
                use_intelligent_reply=use_intelligent_reply
            )
            wait_for_fn = getattr(asyncio, "wait_for", None)
            if callable(wait_for_fn) and per_item_timeout > 0:
                try:
                    result = await wait_for_fn(engage_coro, timeout=per_item_timeout)
                except Exception as item_exc:
                    if item_exc.__class__.__name__ == "TimeoutError":
                        logger.warning(
                            f"[DAEMON][TIMEOUT-GUARD] Comment #{total_processed + 1} timed out after {per_item_timeout:.0f}s; advancing safely"
                        )
                        result = {
                            "comment_idx": 1,
                            "like": False,
                            "heart": False,
                            "reply": False,
                            "author_name": "Unknown",
                            "commenter_type": "timeout",
                            "errors": ["per_comment_timeout"],
                        }
                    else:
                        raise
            else:
                result = await engage_coro
            all_results.append(result)
            if result.get('halted_for_reply_quality') is True or result.get('halted_for_comments_stop') is True:
                logger.error('[REPLY-QUALITY] Halting this session after rejected output; review before restarting')
                return self._comments_halt_summary(result, all_results, total_processed)
            if not result.get('reply') and result.get('reply_submission_status') in {'unknown', 'verified'}:
                logger.warning('[REPLY-INSPECT] Halting session for outcome reconciliation; no automatic retry')
                result['halted_for_reconciliation'] = True
                break

            # FAM DAEmon: Publish comment engagement event (Training Mode observability)
            if FAM_DAEMON_AVAILABLE and not result.get('no_comment_exists'):
                try:
                    fam = get_fam_daemon()
                    # Determine event type based on engagement result
                    if result.get('reply'):
                        event_type = FAMEventType.COMMENT_REPLIED
                    elif result.get('like') or result.get('heart'):
                        event_type = FAMEventType.COMMENT_ENGAGED
                    else:
                        event_type = FAMEventType.COMMENT_IGNORED

                    fam_payload = comment_event_payload(
                        result, self.session_id, total_processed + 1,
                        self.channel_id, datetime.now().isoformat(),
                    )
                    fam.publish(event_type, fam_payload)
                    logger.debug(f"[DAE][FAM] Published {event_type.value}: {result.get('commenter_handle')}")
                except Exception as e:
                    logger.warning(f"[DAE][FAM] Failed to publish event: {e}")

            # OCCAM'S RAZOR: Check if no comment exists (first principles detection)
            if result.get('no_comment_exists'):
                logger.info('[DAEMON][PHASE-2] No DOM thread at requested index; final evidence required')
                logger.info('[DAE] No DOM thread at index 1; inbox status unverified')

                # BREADCRUMB: Store for WRE/AI Overseer analysis
                if self.livechat_sender:
                    self.livechat_sender.store_breadcrumb(
                        source_dae='comment_engagement',
                        phase='PHASE-2',
                        event_type='no_comments_detected',
                        message='No DOM thread at index 1; inbox status unverified',
                        metadata={
                            'comment_count': 0,
                            'detection_method': 'DOM',
                            'total_processed': total_processed,
                            'session_id': self.session_id
                        }
                    )

                break  # Final completion check still requires positive empty evidence.

            total_processed += 1

            # Log result
            status = "[OK]" if result.get("reply") else "[WARN]"
            logger.info(f"[DAEMON][PHASE-2] {status} Engagement complete:")
            logger.info(f"[DAEMON][PHASE-2]   Author: {result.get('author_name')} ({result.get('commenter_type')})")
            logger.info(f"[DAEMON][PHASE-2]   Actions: Like={result.get('like')} | Heart={result.get('heart')} | Reply={result.get('reply')}")
            logger.info(f"[DAE] {status} Processed: {result.get('author_name')} ({result.get('commenter_type')})")
            if result.get('reply_text'):
                logger.info(f"[DAEMON][PHASE-2]   Reply length: {len(result.get('reply_text') or '')} chars")
                logger.info(f"[DAE]    Reply posted (len={len(result.get('reply_text') or '')})")

            # Training Mode: Track threads where bot posted replies
            if result.get('reply'):
                bot_replied_threads.add(total_processed)
                logger.debug(f"[DAE][TRAINING] Bot replied in thread {total_processed} (tracking)")

            # Process nested replies (BEFORE refresh!)
            # This engages with ongoing conversations in the thread
            nested_results = await self.reply_executor.process_nested_replies(
                parent_thread_idx=active_comment_idx,
                do_like=do_like,
                do_heart=do_heart,
                use_intelligent_reply=use_intelligent_reply
            )

            # Add nested results to telemetry
            all_results.extend(nested_results)
            row_sig = str(
                result.get("comment_id")
                or (
                    f"{result.get('author_name')}|{result.get('video_id')}|{result.get('published_time')}"
                    if result.get("author_name") and result.get("author_name") != "Unknown"
                    else ""
                )
            ).strip()
            if row_sig:
                if row_sig in processed_row_signatures:
                    active_comment_idx += 1
                    logger.info(
                        "[DAEMON][STALL-GUARD] Row %s persisted after refresh; advancing row_idx to %d",
                        row_sig,
                        active_comment_idx,
                    )
                else:
                    processed_row_signatures.add(row_sig)

            did_new_primary = (
                bool(result.get("did_new_action"))
                if "did_new_action" in result
                else bool(result.get("like") or result.get("heart") or result.get("reply"))
            )
            did_engage_thread = bool(
                did_new_primary
                or any(
                    isinstance(nr, dict) and (nr.get("like") or nr.get("heart") or nr.get("reply"))
                    for nr in (nested_results or ())
                )
            )
            if did_engage_thread:
                zero_action_streak = 0
            else:
                zero_action_streak += 1
                if zero_action_streak >= max_zero_action_streak:
                    logger.warning(
                        "[DAEMON][STALL-GUARD] Breaking comment loop after %d consecutive zero-action iterations on head thread (channel=%s)",
                        zero_action_streak,
                        self.channel_id,
                    )
                    break
            if nested_results:
                logger.info(f"[NESTED] Engaged with {len(nested_results)} nested replies in this thread")

                # FAM DAEmon: Publish nested reply events (Training Mode observability)
                if FAM_DAEMON_AVAILABLE:
                    try:
                        fam = get_fam_daemon()
                        for nested_idx, nested_result in enumerate(nested_results, 1):
                            if nested_result.get('reply'):
                                event_type = FAMEventType.COMMENT_REPLIED
                            elif nested_result.get('like') or nested_result.get('heart'):
                                event_type = FAMEventType.COMMENT_ENGAGED
                            else:
                                event_type = FAMEventType.COMMENT_IGNORED

                            fam_payload = comment_event_payload(
                                nested_result, self.session_id, f"{total_processed}.{nested_idx}",
                                self.channel_id, datetime.now().isoformat(), parent_idx=total_processed,
                            )
                            fam.publish(event_type, fam_payload)
                        logger.debug(f"[DAE][FAM] Published {len(nested_results)} nested reply events")
                    except Exception as e:
                        logger.warning(f"[DAE][FAM] Failed to publish nested events: {e}")

            # ANTI-DETECTION: Inter-comment "thinking" pause
            # 2026-02-04: Reduced from 5s→2s base (was too slow for clearing inbox)
            multiplier = self.comment_processor.delay_multiplier if self.comment_processor else 1.0
            if multiplier >= 1.0:  # Only for standard tempo (not FAST/MEDIUM modes)
                # Base 2s with 40% variance = 1.2s to 2.8s
                if self.human:
                    base_pause = self.human.human_delay(2.0, 0.4)
                else:
                    base_pause = random.uniform(1.2, 2.8)

                # 10% chance of slightly longer pause (simulates brief distraction)
                if random.random() < 0.10:
                    extra_pause = random.uniform(1.0, 3.0)
                    total_pause = base_pause + extra_pause
                    logger.info(f"[ANTI-DETECTION] 🧘 Extended pause: {total_pause:.1f}s")
                else:
                    total_pause = base_pause
                    logger.info(f"[ANTI-DETECTION] 💭 Pause: {total_pause:.1f}s")

                await asyncio.sleep(total_pause)
            else:
                # Fast modes: minimal pause (0.3-0.8s)
                fast_pause = random.uniform(0.3, 0.8)
                logger.debug(f"[ANTI-DETECTION] Quick pause: {fast_pause:.1f}s (fast mode)")
                await asyncio.sleep(fast_pause)

            # Training Mode: Detect 012 manual replies BEFORE refresh
            # This captures any replies 012 posted while bot was pausing
            if FAM_DAEMON_AVAILABLE:
                await self._detect_012_manual_replies(bot_replied_threads)

            # PROBABILISTIC REFRESH - Anti-detection pattern (70% refresh, 30% batch)
            # Vulnerability fix: Fixed refresh after EVERY comment = bot signature
            logger.info(f"[DAE-REFRESH] Checking refresh logic...")
            logger.info(f"[DAE-REFRESH]   refresh_between={refresh_between} | total_processed={total_processed} | effective_max={effective_max}")

            if refresh_between and total_processed < effective_max:
                # Track comments since last refresh (prevent infinite batching)
                if not hasattr(self, '_comments_since_refresh'):
                    self._comments_since_refresh = 0
                self._comments_since_refresh += 1

                # deterministic refresh for FAST/MEDIUM modes (Occam solution)
                # Probabilistic decision (70% refresh) for 012 mode (human variation)
                # CRITICAL FIX: UNLIMITED mode (max_comments=0) MUST refresh every time to get next comment
                is_standard_tempo = self.comment_processor.delay_multiplier >= 1.0
                refresh_probability = 0.7 if is_standard_tempo else 1.0
                should_refresh = random.random() < refresh_probability
                force_refresh = unlimited_mode or self._comments_since_refresh >= (5 if is_standard_tempo else 1)

                logger.info(f"[DAE-REFRESH]   tempo={self.comment_processor.delay_multiplier}x | is_standard={is_standard_tempo}")
                logger.info(f"[DAE-REFRESH]   unlimited_mode={unlimited_mode} | refresh_probability={refresh_probability}")
                logger.info(f"[DAE-REFRESH]   should_refresh={should_refresh} | force_refresh={force_refresh}")

                if should_refresh or force_refresh:
                    # CRITICAL FIX: Do NOT refresh if browser is on live stream
                    # Refresh is ONLY for Studio inbox (comment processing)
                    # Live chat page (@channel/live) should NEVER be refreshed
                    current_url = self.driver.current_url
                    if "@" in current_url and "/live" in current_url:
                        logger.info(f"[DAEMON][PHASE-3] ⏭️ SKIP REFRESH: Browser on live stream (refresh is comment-only)")
                        logger.info(f"[DAE-REFRESH]   Current URL: {current_url[:80]}...")
                        logger.info(f"[DAE-REFRESH]   Refresh disabled for livechat page")
                    else:
                        # On Studio inbox - refresh is OK
                        if unlimited_mode:
                            reason = "unlimited_mode"
                        elif self._comments_since_refresh >= (5 if is_standard_tempo else 1):
                            reason = "batch_limit"
                        else:
                            reason = "probabilistic"
                        logger.info(f"[DAEMON][PHASE-3] 🔄 REFRESH ({reason}): Reloading page after {self._comments_since_refresh} comment(s)...")
                        logger.info(f"[DAE] Refreshing to load next comment (batched {self._comments_since_refresh})...")
                        self.driver.refresh()
                        self._comments_since_refresh = 0  # Reset counter

                        # Human-like delay for page reload
                        # 2026-02-04: Reduced from 5s→2.5s base (speed optimization)
                        multiplier = self.comment_processor.delay_multiplier if self.comment_processor else 1.0
                        if self.human:
                            # Base 2.5s with 40% variance = 1.5s-3.5s
                            base_delay = self.human.human_delay(2.5, 0.4) * multiplier
                            # 10% chance of extra brief delay
                            if random.random() < 0.10:
                                extra = random.uniform(1.0, 2.0)
                                delay = base_delay + extra
                                logger.info(f"[DAEMON][PHASE-3]   Refresh delay: {delay:.1f}s (extended)")
                            else:
                                delay = base_delay
                                logger.info(f"[DAEMON][PHASE-3]   Refresh delay: {delay:.1f}s")
                            await asyncio.sleep(delay)
                        else:
                            await asyncio.sleep(2.5 * multiplier)
                        logger.info(f"[DAEMON][PHASE-3] ✅ Page refreshed - ready for next comment")
                else:
                    logger.info(f"[DAEMON][PHASE-3] ⏭️ SKIP REFRESH: Batching comments (batch size: {self._comments_since_refresh}/5)")
                    logger.debug(f"[ANTI-DETECTION] Skipped refresh to create natural variation")
            else:
                logger.info(f"[DAE-REFRESH] SKIPPING REFRESH: refresh_between={refresh_between} or at max ({total_processed}/{effective_max})")
        
        # Check if all comments were processed (tab is clear)
        logger.info(f"[DAEMON][PHASE-4] 🏁 COMPLETION CHECK: Verifying inbox status...")
        remaining_comments = self.get_comment_count()
        logger.info(f"[DAEMON][PHASE-4]   Remaining comments (DOM): {remaining_comments}")

        if remaining_comments == 0 and self.use_vision:
            # DOM may not expose comment threads; use vision to detect whether any comment is still present
            logger.debug(f"[DAEMON][PHASE-4]   Verifying with vision...")
            if await self.comment_processor._vision_exists(self.VISION_DESCRIPTIONS["has_comment"], min_confidence=0.4, timeout=60):
                remaining_comments = 1
                logger.info(f"[DAEMON][PHASE-4]   Vision detected remaining comments")
        quality_halt = next((row for row in all_results if row.get('halted_for_reply_quality') is True), None)
        empty_confirmed = remaining_comments == 0 and self._has_empty_inbox_indicator()
        all_processed = empty_confirmed and quality_halt is None

        if all_processed:
            logger.info('[DAEMON][PHASE-4] ALL COMMENTS PROCESSED - empty inbox view confirmed')
        elif remaining_comments == 0:
            logger.info('[DAEMON][PHASE-4] Completion unverified; zero DOM threads alone is insufficient')
        else:
            logger.info(f"[DAEMON][PHASE-4] ⚪ Partial completion - {remaining_comments} comments remaining")
        
        # Save telemetry
        self.stats['all_processed'] = all_processed
        summary = {
            'session_id': self.session_id,
            'channel_id': self.channel_id,
            'total_processed': total_processed,
            'stats': self.stats,
            'results': all_results,
            'halted_for_reply_quality': quality_halt is not None,
            'quality_halt_reason': quality_halt.get('quality_halt_reason') if quality_halt else None,
        }
        
        telemetry_file = TELEMETRY_DIR / f"session_{self.session_id}.json"
        with open(telemetry_file, 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        
        logger.info(f"\n{'='*60}")
        logger.info(f" SESSION COMPLETE")
        logger.info(f" Processed: {self.stats['comments_processed']}")
        logger.info(f" Likes: {self.stats['likes']}")
        logger.info(f" Hearts: {self.stats['hearts']}")
        logger.info(f" Replies: {self.stats['replies']}")
        logger.info(f"{'='*60}\n")

        # ANTI-DETECTION: Probabilistic break system (human-like rest periods)
        # Pattern learned from party_reactor cooldown + sophistication_engine fatigue
        if self._should_take_break(total_processed):
            duration, reason = self._calculate_break_duration()
            self._on_break_until = time.time() + duration
            self._last_break_reason = reason
            self._total_breaks_taken += 1

            # Reset session counter for long breaks
            if reason in ["long", "very_long", "off_day"]:
                self._sessions_since_long_break = 0
            else:
                self._sessions_since_long_break += 1

            # Human-readable logging (5 break types)
            if reason == "off_day":
                hours = duration / 3600
                logger.info(f"[ANTI-DETECTION] 🌙 Taking day off! ({hours:.1f} hours) - Break #{self._total_breaks_taken}")
                logger.info(f"[DAE] Taking extended break (day off) - next check in {hours:.1f} hours")
            elif reason == "very_long":
                hours = duration / 3600
                logger.info(f"[ANTI-DETECTION] 😴 Taking very long break ({hours:.1f} hours) - Break #{self._total_breaks_taken}")
                logger.info(f"[DAE] Taking extended break ({hours:.1f} hours)")
            elif reason == "long":
                hours = duration / 3600
                logger.info(f"[ANTI-DETECTION] ☕ Taking long break ({hours:.1f} hours) - Break #{self._total_breaks_taken}")
                logger.info(f"[DAE] Taking break ({hours:.1f} hours)")
            elif reason == "medium":
                minutes = duration / 60
                logger.info(f"[ANTI-DETECTION] 🚶 Taking medium break ({minutes:.0f} minutes) - Break #{self._total_breaks_taken}")
                logger.info(f"[DAE] Taking break ({minutes:.0f} minutes)")
            else:  # short
                minutes = duration / 60
                logger.info(f"[ANTI-DETECTION] ⏸️ Taking short break ({minutes:.0f} minutes) - Break #{self._total_breaks_taken}")
                logger.info(f"[DAE] Taking short break ({minutes:.0f} minutes)")

            # Persist break state (survives subprocess restarts)
            self._save_break_state()
        else:
            self._sessions_since_long_break += 1
            logger.debug(f"[ANTI-DETECTION] ⚡ No break - continuing work (sessions since long break: {self._sessions_since_long_break}/6)")
            # Save updated session counter
            self._save_break_state()

        # ARCHITECTURE FIX (2025-12-28): Comment DAE should ONLY process comments
        # Live stream navigation is handled by the orchestrator (auto_moderator_dae.py)
        # based on heartbeat signals from stream_resolver.
        #
        # Occam's Razor: Comments DAE = Comments ONLY
        # - Do NOT navigate to live streams
        # - Do NOT check if streams are live
        # - Just process comments and return
        #
        # The calling orchestrator will:
        # 1. Rotate to next channel (M2J → UnDaoDu → FoundUps)
        # 2. Check stream_resolver heartbeat signal
        # 3. If live detected → pause rotation, focus on that channel's live chat
        logger.info(f"[DAE] Session complete - returning control to orchestrator")
        logger.info(f"[DAE]   Processed: {total_processed} comments")
        logger.info(f"[DAE]   Browser remains on Studio inbox (by design)")

        return summary
    
    def analyze_current_page(self) -> Optional[Dict[str, Any]]:
        """
        Take screenshot and ask UI-TARS what's available on the page.

        Used by OODA heartbeat for periodic page state awareness.
        Enables the system to detect available actions without explicit DOM parsing.

        Returns:
            Analysis result dict with 'summary', 'actions', etc., or None if vision unavailable
        """
        if not self.ui_tars_bridge:
            logger.debug("[DAE-VISION] UI-TARS bridge not available")
            return None

        try:
            # Take screenshot
            screenshot = self.driver.get_screenshot_as_png()
            if not screenshot:
                return None

            # Ask UI-TARS for page analysis
            prompt = (
                "What actions are available on this page? "
                "List interactive elements like buttons, links, and input fields."
            )

            result = self.ui_tars_bridge.analyze_screenshot(screenshot, prompt)
            logger.info(f"[DAE-VISION] Page analysis: {str(result)[:100]}...")
            return result

        except Exception as e:
            logger.warning(f"[DAE-VISION] Page analysis failed: {e}")
            return None

    def close(self) -> None:
        """Release resources."""
        if self.ui_tars_bridge:
            self.ui_tars_bridge.close()
        logger.info("[DAE] Resources released")


async def execute_skill(
    channel_id: str,
    video_id: str = None,
    video_title: str = None,
    max_comments: int = 5,
    do_like: bool = True,
    do_heart: bool = True,
    reply_text: str = "",
    use_vision: bool = True,
    use_intelligent_reply: bool = True
) -> Dict[str, Any]:
    """
    WRE Skill Entry Point - WSP 96 Compliant.

    Args:
        channel_id: YouTube channel ID
        video_id: YouTube video ID (for live stream comments, None = channel inbox)
        video_title: Video title for context-aware replies (alignment detection)
        max_comments: Maximum comments to process
        do_like: Enable like action
        do_heart: Enable heart action
        reply_text: Optional custom reply text (overrides intelligent reply)
        use_vision: Enable UI-TARS verification
        use_intelligent_reply: Use intelligent reply generator (BanterEngine + Whack-a-MAGA)

    Returns:
        Engagement session summary with commenter classifications
    """
    from modules.communication.livechat.src.automation_gates import comment_stop_result
    halted = comment_stop_result()
    if halted:
        return halted
    dae = CommentEngagementDAE(
        channel_id=channel_id,
        video_id=video_id,
        video_title=video_title,
        use_vision=use_vision,
        use_dom=True
    )
    
    try:
        await dae.connect()
        if use_intelligent_reply and not reply_text:
            await dae._ensure_reply_model_resident()
        await dae.navigate_to_inbox()
        
        return await dae.engage_all_comments(
            max_comments=max_comments,
            do_like=do_like,
            do_heart=do_heart,
            reply_text=reply_text,
            use_intelligent_reply=use_intelligent_reply,
        )
    finally:
        dae.close()

