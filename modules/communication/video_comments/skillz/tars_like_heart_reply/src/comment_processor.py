"""
Comment Processor - Extracted from comment_engagement_dae.py

WSP 62 Refactoring Phase 2: Reduces comment_engagement_dae.py from 1473 → ~1069 lines
Extracted comment engagement and data extraction logic (~404 lines).

Pattern: Dependency injection (driver, stats, reply_executor passed to constructor)
"""

import asyncio
import json
import logging
import os
import random
import time
from threading import Event
from dataclasses import dataclass
from typing import Any, Dict, Optional
from pathlib import Path
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_row_context import (
    extract_comment_data as extract_row_comment_data,
)

logger = logging.getLogger(__name__)

# ============================================================================
# CROSS-COMMENT LOOP PREVENTION (ADR-012)
# ============================================================================
# Owned channel names - NEVER reply to comments from these channels
# to prevent infinite cross-commenting loops between our own channels.
# Like/Heart only, no reply. 0102 behavior: Like = silent acknowledgment.
OWNED_CHANNELS = frozenset([
    "Move2Japan",
    "UnDaoDu",
    "FoundUps",
    "Foundups",  # Case variation
    "antifaFM",
    "@Move2Japan",
    "@UnDaoDu",
    "@FoundUps",
    "@Foundups",
    "@antifaFM",
])


def _owned_channel_tokens() -> set[str]:
    """Resolve all registered channel names, Studio labels, handles, and keys dynamically."""
    tokens = {t.casefold() for t in OWNED_CHANNELS} | {t.lstrip("@").casefold() for t in OWNED_CHANNELS}
    try:
        from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channels_readonly
        for ch in get_channels_readonly():
            for field in ("name", "studio_label", "handle", "key"):
                val = str(ch.get(field) or "").strip()
                if val:
                    clean = val.lstrip("@").casefold()
                    tokens.add(clean)
                    tokens.add(f"@{clean}")
    except Exception:
        pass
    return tokens


def is_owned_channel(username: str) -> bool:
    """
    Check if commenter is one of our owned channels.

    ADR-012: Cross-Comment Loop Prevention
    - If True → Like/Heart only, NO REPLY
    - Prevents infinite agent-to-agent commenting

    Args:
        username: Commenter display name or handle

    Returns:
        True if this is an owned channel
    """
    if not username:
        return False
    raw = username.strip()
    if not raw:
        return False
    clean_name = raw.lstrip("@").casefold()
    owned = _owned_channel_tokens()
    return raw.casefold() in owned or clean_name in owned or f"@{clean_name}" in owned


# Import commenter history store (WSP 60 module memory)
try:
    from modules.communication.video_comments.src.commenter_history_store import (
        get_commenter_history_store,
        make_commenter_key,
    )
    COMMENTER_HISTORY_AVAILABLE = True
except ImportError as e:
    COMMENTER_HISTORY_AVAILABLE = False
    logger.warning(f"[CommentProcessor] Commenter history store not available: {e}")

# Import intelligent reply generator
try:
    from modules.communication.video_comments.src.intelligent_reply_generator import (
        get_reply_generator,
        CommenterType,
    )
    INTELLIGENT_REPLIES_AVAILABLE = True
except ImportError as e:
    INTELLIGENT_REPLIES_AVAILABLE = False
    logger.warning(f"[CommentProcessor] Intelligent replies not available: {e}")

# Import semantic state engine (WSP 44)
try:
    from modules.infrastructure.wsp_core.src.semantic_state_engine import SemanticStateEngine
    SEMANTIC_STATE_AVAILABLE = True
except Exception:
    SemanticStateEngine = None
    SEMANTIC_STATE_AVAILABLE = False

# Optional WRE monitor integration (best-effort)
try:
    from modules.infrastructure.wre_core.wre_monitor import get_monitor
    WRE_MONITOR_AVAILABLE = True
except Exception as e:
    WRE_MONITOR_AVAILABLE = False
    logger.debug(f"[CommentProcessor] WRE monitor unavailable: {e}")


class CommentProcessor:
    """
    Handles comment engagement orchestration and DOM data extraction.

    Responsibilities:
    - Extract comment data from DOM (author, text, timestamps)
    - Orchestrate engagement actions (like, heart, reply)
    - Coordinate with ReplyExecutor for reply posting
    - Update engagement stats
    """

    # Commenter type emoji tags (for debug mode)
    COMMENTER_TYPE_TAGS = {
        "moderator": "🧘",
        "maga_troll": "🤡",
        "subscriber": "🙌",
        "regular": "💬",
        "unknown": "❓",
    }

    CONTEXTUAL_PROVIDERS = frozenset({"lm_studio", "openrouter"})
    CONTEXTUAL_SKILLS = frozenset({"skill_1", "skill_1_sub", "skill_2", "skill_3"})
    CONTEXTUAL_STRATEGIES = frozenset({
        "skill_0:grok_greeting", "skill_0:contextual_mockery",
        "gemma_emoji:heuristic_love", "gemma_emoji:heuristic_funny",
        "gemma_emoji:heuristic_positive", "gemma_emoji:gemma_celebration",
        "gemma_emoji:gemma_love", "gemma_emoji:gemma_funny",
        "gemma_emoji:gemma_agreement", "gemma_emoji:gemma_positive",
        "gemma_emoji:gemma_neutral",
    })

    @classmethod
    def is_contextual_reply_source(cls, source: Optional[str]) -> bool:
        """Accept only exact provider receipts or supported content-aware strategies."""
        if not isinstance(source, str):
            return False
        if source in cls.CONTEXTUAL_PROVIDERS or source in cls.CONTEXTUAL_STRATEGIES:
            return True
        skill, separator, provider = source.partition(":")
        return bool(separator and skill in cls.CONTEXTUAL_SKILLS and provider in cls.CONTEXTUAL_PROVIDERS)

    def __init__(
        self,
        driver,
        human,
        stats,
        reply_executor,
        selectors,
        vision_descriptions=None,
        use_vision=False,
        use_dom=True,
        ui_tars_bridge=None,
        check_moderators=False,
        mod_lookup=None,
        reply_debug_tags=False,
        video_title=None,
        target_channel_id=None,
        session_id: Optional[str] = None,
    ):
        """
        Args:
            driver: Selenium WebDriver instance
            human: HumanBehavior instance (or None)
            stats: Dict tracking engagement stats
            reply_executor: BrowserReplyExecutor instance
            selectors: Dict of DOM selectors
            vision_descriptions: Dict of vision descriptions for UI-TARS (optional)
            use_vision: Enable vision verification (default False)
            use_dom: Enable DOM-based actions (default True)
            ui_tars_bridge: UITarsBridge instance for vision (optional)
            check_moderators: Enable moderator detection (default False)
            mod_lookup: ModeratorLookup instance (optional)
            reply_debug_tags: Append debug tags to replies (default False)
            video_title: Video title for context-aware replies (optional)
            target_channel_id: Channel receiving the comment (personality routing)
        """
        self.driver = driver
        self.human = human
        self.stats = stats
        self.reply_executor = reply_executor
        self.selectors = selectors
        self.VISION_DESCRIPTIONS = vision_descriptions or {}
        self.use_vision = use_vision
        self.use_dom = use_dom
        self.ui_tars_bridge = ui_tars_bridge
        self.check_moderators = check_moderators
        self.mod_lookup = mod_lookup
        self._initialize_row_context(reply_debug_tags, video_title, target_channel_id, session_id)

        # Entropy-backed RNG (anti-pattern breaker: "dice-on-dice", not fixed percentages)
        self._rng = random.SystemRandom()

        # Pre-action snapshot storage (keeps a visual audit trail for UI-TARS training/debug)
        # Place under the module memory, not the skill subtree.
        self._module_root = Path(__file__).resolve().parents[4]  # modules/communication/video_comments
        override_dir = os.getenv("YT_UI_SNAPSHOT_DIR")
        self._snap_dir = Path(override_dir) if override_dir else (self._module_root / "memory" / "engagement_sessions" / "ui_action_snapshots")
        self._snap_dir.mkdir(parents=True, exist_ok=True)

        # 0102 behavior interface (single control-plane; legacy values are accepted as aliases)
        try:
            from modules.infrastructure.foundups_selenium.src.human_behavior import get_0102_behavior_interface
            self.behavior_profile = get_0102_behavior_interface(default="0102")
        except Exception:
            # Fallback: keep legacy env vars
            self.behavior_profile = (os.getenv("YT_0102_BEHAVIOR_INTERFACE") or os.getenv("YT_BEHAVIOR_INTERFACE") or os.getenv("YT_BEHAVIOR_PROFILE") or os.getenv("WSP_BEHAVIOR_PROFILE") or "0102").upper()
        self.randomness_mode = (os.getenv("YT_ACTION_RANDOMNESS_MODE") or "dynamic").lower()  # dynamic|fixed

        # Tempo mode: Controls interaction speed with RANDOMIZED ranges
        # Each tempo mode has a (min, max) delay multiplier range for unpredictability
        tempo = os.getenv("YT_ENGAGEMENT_TEMPO", "012").upper()
        # Backward compatibility for fast mode env var
        if os.getenv("YT_ENGAGEMENT_FAST_MODE", "0").lower() in {"1", "true", "yes"}:
            tempo = "MEDIUM"

        # Define tempo ranges: (min_multiplier, max_multiplier)
        if tempo == "FAST":
            self.delay_range = (0.05, 0.20)   # 5-20x faster - rapid testing with variance
        elif tempo == "MEDIUM":
            self.delay_range = (0.15, 0.40)   # 2.5-7x faster - quick diagnostics with variance
        else:  # 012 mode - human-like with natural variance
            self.delay_range = (0.6, 1.5)     # Sometimes faster, sometimes slower than baseline

        # Legacy compatibility: use midpoint for fixed calculations
        self.delay_multiplier = (self.delay_range[0] + self.delay_range[1]) / 2

        # Randomize order of Like/Heart/Reply operations (anti-detection)
        self.randomize_action_order = os.getenv("YT_RANDOMIZE_ACTION_ORDER", "true").lower() in ("1", "true", "yes")

        logger.info(f"[CommentProcessor] TEMPO set to {tempo} (range: {self.delay_range[0]:.2f}x-{self.delay_range[1]:.2f}x)")
        logger.info(f"[CommentProcessor] Action order randomization: {'ENABLED' if self.randomize_action_order else 'DISABLED'}")

        # Reply layer switches (for incremental testing of refactored code)
        from modules.communication.livechat.src.automation_gates import _env_truthy
        self.reply_basic_only = _env_truthy("YT_REPLY_BASIC_ONLY", "false")
        self.no_classification = _env_truthy("YT_NO_CLASSIFICATION", "false")
        self.no_semantic_state = _env_truthy("YT_NO_SEMANTIC_STATE", "false")
        self.action_debug = _env_truthy("YT_ACTION_LOGS", "true")
        enable_wre = _env_truthy("FOUNDUPS_ENABLE_WRE", "true")
        enable_wre_monitor = _env_truthy("FOUNDUPS_ENABLE_WRE_MONITOR", "true")
        self.wre_action_learning = _env_truthy("WRE_ACTION_LEARNING", "true") and enable_wre and enable_wre_monitor
        self.wre_action_logs = _env_truthy("WRE_ACTION_LOGS", "false")
        
        # 012 Behavior: Configurable action probabilities (human-like randomization)
        # These control the "should_perform_action()" probability for each action
        self.like_probability = float(os.getenv("YT_012_LIKE_PROB", "0.85"))      # 85% default
        self.heart_probability = float(os.getenv("YT_012_HEART_PROB", "0.90"))    # 90% default
        self.reply_skip_probability = float(os.getenv("YT_012_REPLY_SKIP_PROB", "0.50"))  # 50% skip for Tier 1
        
        if tempo == "012" or self.delay_multiplier == 1.0:
            logger.info(f"[012-BEHAVIOR] Like prob: {self.like_probability}, Heart prob: {self.heart_probability}, Reply skip: {self.reply_skip_probability}")
        
        self.wre_monitor = None
        if self.wre_action_learning and WRE_MONITOR_AVAILABLE:
            try:
                self.wre_monitor = get_monitor()
                if self.wre_action_logs:
                    logger.info("[CommentProcessor] WRE action learning enabled")
            except Exception as e:
                self.wre_monitor = None
                logger.debug(f"[CommentProcessor] WRE monitor unavailable: {e}")

        if self.reply_basic_only:
            logger.info("[CommentProcessor] REPLY BASIC ONLY mode - skipping all AI layers")
        if self.no_classification:
            logger.info("[CommentProcessor] Classification layer DISABLED")
        if self.no_semantic_state:
            logger.info("[CommentProcessor] Semantic state layer DISABLED")
        if self.action_debug:
            logger.info("[CommentProcessor] Action logging enabled (YT_ACTION_LOGS=true)")

    def _initialize_row_context(self, reply_debug_tags, video_title, target_channel_id, session_id):
        self.reply_debug_tags = reply_debug_tags
        self.video_title = video_title  # NEW (2025-12-30): Video context for alignment detection
        self.target_channel_id = target_channel_id
        self.session_id = session_id or time.strftime("%Y%m%d_%H%M%S")

        # UI-derived action switches (requested: Like/Heart should not fire when UI looks disabled/greyed-out)
        # These switches are dynamic and can flip during a run as UI state changes.
        self.like_ui_switch = True
        self.heart_ui_switch = True


    @dataclass
    class _UIActionState:
        found: bool
        disabled: bool
        pressed: bool
        aria_pressed: Optional[str] = None
        aria_disabled: Optional[str] = None
        opacity: Optional[float] = None
        pointer_events: Optional[str] = None
        notes: Optional[str] = None

    def _clamp01(self, x: float) -> float:
        return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)

    def _get_random_delay_multiplier(self) -> float:
        """
        Get a randomized delay multiplier from the configured range.
        Uses beta distribution for natural human-like variance (more likely near middle).
        """
        min_mult, max_mult = self.delay_range
        # Beta distribution biased slightly toward middle (alpha=2, beta=2)
        # but with random shape for unpredictability
        alpha = 1.5 + self._rng.random() * 1.5  # 1.5-3.0
        beta = 1.5 + self._rng.random() * 1.5   # 1.5-3.0
        normalized = self._rng.betavariate(alpha, beta)
        multiplier = min_mult + (max_mult - min_mult) * normalized
        return multiplier

    def _randomize_action_queue(self, actions: list) -> list:
        """
        Shuffle action order to avoid detectable patterns.
        Sometimes Like first, sometimes Heart first, etc.
        Reply is typically last (needs comment data) but 20% chance it moves earlier.
        """
        if not self.randomize_action_order or len(actions) <= 1:
            return actions

        # Separate reply from reactions (reply usually needs to be later)
        reactions = [a for a in actions if a in ('like', 'heart')]
        reply = [a for a in actions if a == 'reply']

        # Shuffle reactions
        self._rng.shuffle(reactions)

        # 20% chance to interleave reply among reactions (human unpredictability)
        if reply and self._rng.random() < 0.20 and len(reactions) >= 2:
            insert_pos = self._rng.randint(1, len(reactions))  # After at least 1 reaction
            reactions.insert(insert_pos, reply[0])
            result = reactions
        else:
            result = reactions + reply

        logger.debug(f"[ANTI-DETECT] Action order randomized: {result}")
        return result

    def _dynamic_probability(self, base_bias: float) -> float:
        """
        "Dice on dice" probability: draw a probability distribution, then draw an outcome.
        - base_bias is a gentle attractor (not a fixed percent).
        - output changes each decision (no stable signature).
        """
        b = self._clamp01(float(base_bias))

        # 0102 interface: higher variability by design (anti-fingerprint)
        jitter_max = 0.30
        jitter = self._rng.random() * jitter_max
        b2 = self._clamp01(b + self._rng.uniform(-jitter, jitter))

        # Random concentration (how "certain" today's mood is)
        # Lower -> more extreme swings; higher -> tighter around b2.
        k = 0.6 + 9.0 * (self._rng.random() ** 2.0)
        alpha = max(0.2, b2 * k)
        beta = max(0.2, (1.0 - b2) * k)

        p = self._rng.betavariate(alpha, beta)

        # Rare pattern breakers (humans do weird things)
        # - small chance to force-skip
        # - tiny chance to force-do
        if self._rng.random() < 0.02:
            return 0.0
        if self._rng.random() < 0.01:
            return 1.0

        return self._clamp01(p)

    def _should_attempt(self, action: str, base_bias: float) -> tuple[bool, float]:
        """
        Decide whether to attempt an action (like/heart/reply) using:
        - fixed mode: legacy percent thresholds (for deterministic testing)
        - dynamic mode: entropy-backed dice-on-dice (default)
        """
        if self.randomness_mode == "fixed":
            p = self._clamp01(base_bias)
        else:
            p = self._dynamic_probability(base_bias)
        return (self._rng.random() < p), p

    def _capture_pre_action_snapshot(self, *, action: str, comment_idx: int, ui_state: Dict[str, Any]) -> Optional[str]:
        """
        Save a viewport screenshot + minimal metadata before attempting UI actions.
        This is the "UI-TARS tars gate" requested: picture first, then decide/act.
        """
        # 2026-02-04: Default OFF (saves ~1-2s per comment from disk I/O + PNG capture)
        enabled = os.getenv("YT_UI_PRE_ACTION_SNAPSHOT", "false").lower() in {"1", "true", "yes"}
        if not enabled:
            return None

        ts = time.strftime("%Y%m%d_%H%M%S")
        base = f"{self.session_id}_c{comment_idx}_{action}_{ts}"
        png_path = self._snap_dir / f"{base}.png"
        json_path = self._snap_dir / f"{base}.json"

        try:
            png_bytes = self.driver.get_screenshot_as_png()
            png_path.write_bytes(png_bytes)
            json_path.write_text(
                json.dumps(
                    {
                        "session_id": self.session_id,
                        "timestamp": ts,
                        "action": action,
                        "comment_idx": comment_idx,
                        "behavior_profile": self.behavior_profile,
                        "ui_state": ui_state,
                        "url": getattr(self.driver, "current_url", None),
                    },
                    ensure_ascii=True,
                    indent=2,
                ),
                encoding="utf-8",
            )
            return str(png_path)
        except Exception as e:
            logger.debug(f"[UI-SNAPSHOT] Failed to capture snapshot for {action}: {e}")
            return None

    def _read_action_ui_state(self, comment_idx: int, element_type: str) -> "_UIActionState":
        """
        Determine whether like/heart looks enabled to a human.
        We treat "greyed out" as disabled/unactionable (aria-disabled/disabled/pointer-events/low opacity).
        Also detect "already pressed" to avoid toggling off (safety).
        """
        element_selector = self.selectors[element_type]
        thread_selector = self.selectors["comment_thread"]

        script = f"""
        const threadIndex = arguments[0];
        const targetSelector = arguments[1];
        const actionType = arguments[2];

        function findInShadow(root, selector) {{
            if (!root) return null;
            try {{
                const el = root.querySelector(selector);
                if (el) return el;
            }} catch (e) {{}}
            const children = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (let child of children) {{
                if (child && child.shadowRoot) {{
                    const found = findInShadow(child.shadowRoot, selector);
                    if (found) return found;
                }}
            }}
            return null;
        }}

        function collectThreads() {{
            const direct = document.querySelectorAll('{thread_selector}');
            if (direct && direct.length) return Array.from(direct);
            const results = [];
            const stack = [document];
            while (stack.length) {{
                const node = stack.pop();
                if (!node || !node.querySelectorAll) continue;
                try {{
                    const found = node.querySelectorAll('{thread_selector}');
                    for (const el of found) results.push(el);
                }} catch (e) {{}}
                const children = node.querySelectorAll('*');
                for (const child of children) {{
                    if (child && child.shadowRoot) stack.push(child.shadowRoot);
                }}
            }}
            return results;
        }}

        const threads = collectThreads();
        if (!threads || threads.length <= threadIndex) {{
            return {{ found: false, error: 'Thread not found' }};
        }}
        const thread = threads[threadIndex];
        const startNode = thread.shadowRoot || thread;
        const raw = findInShadow(startNode, targetSelector);
        if (!raw) {{
            return {{ found: false, error: 'Target not found' }};
        }}

        // YT Studio wraps the interactive button/role="button" INSIDE #like-button / #creator-heart-button.
        const innerBtn = (raw.matches && raw.matches('button,[role="button"]') ? raw : null)
            || (raw.querySelector && raw.querySelector('button,[role="button"]'))
            || (raw.closest && raw.closest('button,[role="button"]'))
            || raw;
        const el = innerBtn || raw;

        const ariaPressed = (el.getAttribute && (el.getAttribute('aria-pressed') || el.getAttribute('aria-checked')))
            || (raw.getAttribute && (raw.getAttribute('aria-pressed') || raw.getAttribute('aria-checked')))
            || null;
        const ariaLabel = ((el.getAttribute && el.getAttribute('aria-label'))
            || (raw.getAttribute && raw.getAttribute('aria-label')) || '').trim().toLowerCase();
        const ariaDisabled = (el.getAttribute && el.getAttribute('aria-disabled'))
            || (raw.getAttribute && raw.getAttribute('aria-disabled')) || null;
        const disabledAttr = (el.hasAttribute ? el.hasAttribute('disabled') : false)
            || (raw.hasAttribute ? raw.hasAttribute('disabled') : false);
        const disabledProp = ((typeof el.disabled === 'boolean') && el.disabled)
            || ((typeof raw.disabled === 'boolean') && raw.disabled);

        const style = window.getComputedStyle ? window.getComputedStyle(el) : null;
        const opacity = style ? parseFloat(style.opacity || '1') : null;
        const pointerEvents = style ? (style.pointerEvents || null) : null;
        const cursor = style ? (style.cursor || null) : null;

        // "Greyed out" heuristic: unclickable or clearly disabled.
        const disabled = Boolean(disabledProp || disabledAttr || ariaDisabled === 'true' || pointerEvents === 'none' || (opacity !== null && opacity < 0.55));

        // Modern YouTube Studio encodes active state in aria-label ("Unlike" / "Remove heart")
        // and Polymer actionButtonsRenderer rather than aria-pressed.
        let labelPressed = null;
        if (actionType === 'like') {{
            if (ariaLabel === 'unlike') labelPressed = true;
            else if (ariaLabel === 'like') labelPressed = false;
        }} else if (actionType === 'heart') {{
            if (ariaLabel === 'remove heart' || ariaLabel === 'unheart') labelPressed = true;
            else if (ariaLabel === 'heart') labelPressed = false;
        }}

        let polymerPressed = null;
        try {{
            const ab = thread.__data && thread.__data.comment && thread.__data.comment.commentRenderer
                && thread.__data.comment.commentRenderer.actionButtons
                && thread.__data.comment.commentRenderer.actionButtons.commentActionButtonsRenderer;
            if (ab) {{
                if (actionType === 'like' && ab.likeButton && ab.likeButton.toggleButtonRenderer
                        && typeof ab.likeButton.toggleButtonRenderer.isToggled === 'boolean') {{
                    polymerPressed = ab.likeButton.toggleButtonRenderer.isToggled;
                }} else if (actionType === 'heart' && ab.creatorHeart && ab.creatorHeart.creatorHeartRenderer
                        && typeof ab.creatorHeart.creatorHeartRenderer.isHearted === 'boolean') {{
                    polymerPressed = ab.creatorHeart.creatorHeartRenderer.isHearted;
                }}
            }}
        }} catch (e) {{}}

        let pressed = false;
        if (ariaPressed === 'true' || labelPressed === true) {{
            pressed = true;
        }} else if (ariaPressed !== 'false' && labelPressed !== false && polymerPressed === true) {{
            pressed = true;
        }}

        return {{
            found: true,
            disabled,
            pressed,
            aria_pressed: ariaPressed || (pressed ? 'true' : (labelPressed === false ? 'false' : null)),
            aria_disabled: ariaDisabled,
            opacity,
            pointer_events: pointerEvents,
            cursor,
        }};
        """

        try:
            raw = self.driver.execute_script(script, comment_idx - 1, element_selector, element_type) or {}
            if not raw.get("found"):
                return self._UIActionState(found=False, disabled=True, pressed=False, notes=raw.get("error") or "not_found")
            return self._UIActionState(
                found=True,
                disabled=bool(raw.get("disabled")),
                pressed=bool(raw.get("pressed")),
                aria_pressed=raw.get("aria_pressed"),
                aria_disabled=raw.get("aria_disabled"),
                opacity=raw.get("opacity"),
                pointer_events=raw.get("pointer_events"),
                notes=None,
            )
        except Exception as e:
            return self._UIActionState(found=False, disabled=True, pressed=False, notes=f"ui_state_exception:{e}")

    def _existing_comments_halt(self, results=None):
        from modules.communication.livechat.src.automation_gates import comment_stop_result
        halted = comment_stop_result()
        if halted is None:
            return None
        if results is not None:
            results.update(halted)
            return results
        return halted

    def _latch_quality_halt(self, results, reason):
        from modules.communication.livechat.src.automation_gates import latch_comment_quality_stop
        try:
            saved = latch_comment_quality_stop(reason)
        except Exception:
            saved = {'persisted': False, 'created': False, 'incident': None}
        incident = saved.get('incident') or {}
        results.update(state='halted', halted_for_reply_quality=True, quality_halt_reason=reason,
                       quality_stop_persisted=saved.get('persisted') is True,
                       quality_stop_created=saved.get('created') is True,
                       quality_stop_incident_id=incident.get('incident_id'))
        return results

    async def click_element_dom(self, comment_idx: int, element_type: str) -> bool:
        """
        Phase 2: Agentic - Robust DOM click execution with Shadow DOM piercing.

        Args:
            comment_idx: 1-based comment index
            element_type: 'like', 'heart'

        Anti-Detection (WSP 49):
        - Uses Deep Shadow DOM Querying to find elements hidden in Shadow Roots
        - Fallback: execute_script() with recursive traversal
        """
        if self._existing_comments_halt():
            return False
        from selenium.webdriver.common.by import By
        from selenium.common.exceptions import NoSuchElementException

        element_selector = self.selectors[element_type]
        thread_selector = self.selectors["comment_thread"]

        # ROBUST SHADOW DOM SCRIPT
        # This script defines a recursive function to walk the DOM and Shadow DOMs
        find_and_click_script = f"""
        const threadIndex = arguments[0];
        const targetSelector = arguments[1];
        const actionType = arguments[2];

        function findInShadow(root, selector) {{
            if (!root) return null;

            // direct check
            const el = root.querySelector(selector);
            if (el) return el;

            // recursive check in children with shadow roots
            const children = root.querySelectorAll('*');
            for (let child of children) {{
                if (child.shadowRoot) {{
                    const found = findInShadow(child.shadowRoot, selector);
                    if (found) return found;
                }}
            }}
            return null;
        }}

        function collectThreads() {{
            const direct = document.querySelectorAll('{thread_selector}');
            if (direct && direct.length) return Array.from(direct);
            const results = [];
            const stack = [document];
            while (stack.length) {{
                const node = stack.pop();
                if (!node || !node.querySelectorAll) continue;
                try {{
                    const found = node.querySelectorAll('{thread_selector}');
                    for (const el of found) results.push(el);
                }} catch (e) {{}}
                const children = node.querySelectorAll('*');
                for (const child of children) {{
                    if (child.shadowRoot) stack.push(child.shadowRoot);
                }}
            }}
            return results;
        }}

        const threads = collectThreads();
        if (!threads || threads.length <= threadIndex) {{
            return {{success: false, error: 'Thread ' + threadIndex + ' not found'}};
        }}
        const thread = threads[threadIndex];
        
        // Try finding element deep in shadow DOM
        // Start from thread (container) or its shadow root
        const startNode = thread.shadowRoot || thread;
        const targetElement = findInShadow(startNode, targetSelector);

        if (targetElement) {{
            const clickBtn = (targetElement.matches && targetElement.matches('button,[role="button"]') ? targetElement : null)
                || (targetElement.querySelector && targetElement.querySelector('button,[role="button"]'))
                || targetElement;
            const ariaPressed = (clickBtn.getAttribute && (clickBtn.getAttribute('aria-pressed') || clickBtn.getAttribute('aria-checked')))
                || (targetElement.getAttribute && (targetElement.getAttribute('aria-pressed') || targetElement.getAttribute('aria-checked')))
                || '';
            const ariaLabel = ((clickBtn.getAttribute && clickBtn.getAttribute('aria-label'))
                || (targetElement.getAttribute && targetElement.getAttribute('aria-label')) || '').trim().toLowerCase();
            if (ariaPressed === 'true'
                    || (actionType === 'like' && ariaLabel === 'unlike')
                    || (actionType === 'heart' && (ariaLabel === 'remove heart' || ariaLabel === 'unheart'))) {{
                return {{success: true, already_active: true}};
            }}
            clickBtn.scrollIntoView({{behavior: 'smooth', block: 'center'}});
            clickBtn.click();
            return {{success: true, already_active: false}};
        }} else {{
            return {{success: false, error: 'Element ' + targetSelector + ' not found in Deep Shadow DOM'}};
        }}
        """

        try:
            # Execute the robust script
            result = self.driver.execute_script(find_and_click_script, comment_idx - 1, element_selector, element_type)
            
            success = result.get('success', False)
            if success:
                if result.get('already_active'):
                    logger.info(f"[DOM] {element_type.upper()} already active in DOM - skipped toggle-off click")
                else:
                    logger.info(f"[DOM] {element_type.upper()} clicked via Deep Shadow Query")
                return True
            else:
                logger.warning(f"[DOM] {element_type.upper()} click failed: {result.get('error')}")
                return False

        except Exception as e:
            logger.warning(f"[DOM] {element_type} click script exception: {e}")
            return False

    async def _confirm_dom_reaction_state(self, comment_idx: int, element_type: str, timeout: float = 2.0) -> bool:
        """Authoritatively confirm Like/Heart active state via DOM (Unlike / Remove heart)."""
        state = self._read_action_ui_state(comment_idx, element_type)
        if state.pressed:
            if self.delay_multiplier > 0:
                await asyncio.sleep(0.35)
                return bool(self._read_action_ui_state(comment_idx, element_type).pressed)
            return True
        if self.delay_multiplier <= 0:
            return False
        deadline = time.monotonic() + max(0.2, timeout)
        while time.monotonic() < deadline:
            await asyncio.sleep(0.2)
            if self._read_action_ui_state(comment_idx, element_type).pressed:
                await asyncio.sleep(0.35)
                return bool(self._read_action_ui_state(comment_idx, element_type).pressed)
        return False

    async def hide_user_from_channel(self, comment_idx: int, username: str) -> bool:
        """
        ANTI-SPAM NUCLEAR OPTION: Hide user from channel.

        This permanently blocks the user and removes ALL their comments.
        Use only for confirmed spam trolls (>2 rate limit violations).

        Args:
            comment_idx: 1-based comment index
            username: Username for logging

        Returns:
            bool: True if hide successful, False otherwise
        """
        import asyncio

        logger.warning(f"[ANTI-SPAM] ☢️ HIDING USER FROM CHANNEL: @{username}")
        logger.warning(f"[ANTI-SPAM]   This will permanently block user and remove ALL comments")

        action_menu_selector = self.selectors['action_menu']
        thread_selector = self.selectors["comment_thread"]

        # STEP 1: Click action menu (3-dot icon)
        click_menu_script = f"""
        const threadIndex = arguments[0];
        const menuSelector = arguments[1];

        function findInShadow(root, selector) {{
            if (!root) return null;
            const el = root.querySelector(selector);
            if (el) return el;
            const children = root.querySelectorAll('*');
            for (let child of children) {{
                if (child.shadowRoot) {{
                    const found = findInShadow(child.shadowRoot, selector);
                    if (found) return found;
                }}
            }}
            return null;
        }}

        const threads = document.querySelectorAll('{thread_selector}');
        if (!threads || threads.length <= threadIndex) {{
            return {{success: false, error: 'Thread not found'}};
        }}
        const thread = threads[threadIndex];
        const startNode = thread.shadowRoot || thread;
        const menuButton = findInShadow(startNode, menuSelector);

        if (menuButton) {{
            menuButton.scrollIntoView({{behavior: 'smooth', block: 'center'}});
            menuButton.click();
            return {{success: true}};
        }} else {{
            return {{success: false, error: 'Action menu button not found'}};
        }}
        """

        try:
            # Click action menu
            result = self.driver.execute_script(click_menu_script, comment_idx - 1, action_menu_selector)
            if not result.get('success'):
                logger.error(f"[ANTI-SPAM] Failed to open action menu: {result.get('error')}")
                return False

            logger.info(f"[ANTI-SPAM] ✓ Action menu opened")
            await asyncio.sleep(0.5 * self._get_random_delay_multiplier())  # Wait for menu to appear

            # STEP 2: Click "Hide user from channel" option
            # Find the menu item with text "Hide user from channel"
            click_hide_script = """
            const items = document.querySelectorAll('tp-yt-paper-item');
            for (let item of items) {
                if (item.textContent.includes('Hide user from channel')) {
                    item.click();
                    return {success: true};
                }
            }
            return {success: false, error: 'Hide user option not found'};
            """

            result = self.driver.execute_script(click_hide_script)
            if not result.get('success'):
                logger.error(f"[ANTI-SPAM] Failed to click hide option: {result.get('error')}")
                return False

            logger.warning(f"[ANTI-SPAM] ☢️ USER HIDDEN: @{username} banned from channel")
            await asyncio.sleep(1.0 * self._get_random_delay_multiplier())  # Wait for action to complete

            return True

        except Exception as e:
            logger.error(f"[ANTI-SPAM] Error hiding user: {e}")
            return False

    def extract_comment_data(self, comment_idx: int) -> Dict[str, Any]:
        """Extract the exact Studio row through the existing driver."""
        return extract_row_comment_data(self.driver, comment_idx)

    @staticmethod
    def parse_comment_age_days(published_time: str) -> Optional[int]:
        """
        Parse published time string to approximate days ago.

        Examples:
            "3 months ago" -> 90
            "1 day ago" -> 1
            "5 weeks ago" -> 35
            "2 years ago" -> 730

        Returns:
            Days ago (int) or None if unable to parse
        """
        if not published_time:
            logger.info("[DATE-CHECK] 📅 No published time available")
            return None

        import re
        logger.info(f"[DATE-CHECK] 📅 Checking comment age: '{published_time}'")

        # Normalize text
        text = published_time.lower().strip()

        # Extract number and unit
        match = re.search(r'(\d+)\s*(second|minute|hour|day|week|month|year)', text)
        if not match:
            return None

        value = int(match.group(1))
        unit = match.group(2)

        # Convert to days (approximate)
        conversions = {
            'second': value / 86400,
            'minute': value / 1440,
            'hour': value / 24,
            'day': value,
            'week': value * 7,
            'month': value * 30,  # Approximate
            'year': value * 365
        }

        days = conversions.get(unit, 0)
        return int(days)

    @staticmethod
    def _regular_comment_deserves_heart(comment_text: str, is_subscriber: bool = False) -> bool:
        """Evaluate whether a Tier 1 (1✋ non-troll) comment deserves a Creator Heart.

        YT-DAE-S19: Every non-troll (Tier >= 1) comment without explicit negative/hostile
        cues earns both Like and Creator Heart so engaged rows clear cleanly on refresh.
        """
        text = (comment_text or "").strip()
        if not text:
            return False
        low = text.lower()
        negative_markers = (
            "boring", "trash", "garbage", "stupid", "dumb", "hate this",
            "unsubscribe", "unsub", "dislike", "cringe", "worst", "shut up",
            "clickbait", "waste of time", "sucks",
        )
        if any(m in low for m in negative_markers):
            return False
        return True
    
    async def engage_comment(
        self,
        comment_idx: int,
        do_like: bool = True,
        do_heart: bool = True,
        reply_text: str = "",
        do_reply: bool = True,
        use_intelligent_reply: bool = True
    ) -> Dict[str, Any]:
        """
        Engage with a single comment: Like + Heart + Reply.

        Phase 0: Knowledge - Extract commenter info
        Phase 1: Protocol - Decision on actions and response type
        Phase 2: Agentic - Execution with verification

        Args:
            comment_idx: 1-based comment index
            do_like: Execute like action
            do_heart: Execute heart action
            reply_text: Custom reply text (overrides intelligent reply if provided)
            do_reply: Execute reply action (WSP 91 switch - default True)
            use_intelligent_reply: Use intelligent reply generator (default True)
        """
        results = {
            'comment_idx': comment_idx,
            'like': False,
            'heart': False,
            'reply': False,
            'author_name': 'Unknown',
            'commenter_type': 'unknown',
            'errors': [],
        }
        halted = self._existing_comments_halt(results)
        if halted is not None:
            return halted

        action_plan = {
            "like": {"requested": bool(do_like), "intended": bool(do_like), "attempted": False, "success": False, "path": "skipped", "reason": None},
            "heart": {"requested": bool(do_heart), "intended": bool(do_heart), "attempted": False, "success": False, "path": "skipped", "reason": None},
            "reply": {"requested": bool(do_reply), "intended": bool(do_reply), "attempted": False, "success": False, "path": "skipped", "reason": None},
        }
        reply_text_to_post = ""
        used_intelligent = False
        reply_source = "explicit" if reply_text else "unknown"
        
        # Phase 0: Knowledge - Extract comment data
        logger.info(f"[CARDIOVASCULAR] [PROCESS-COMMENT-{comment_idx}] ═══ START ═══")
        logger.info(f"[DAE-ENGAGE]   Flags: Like={do_like} | Heart={do_heart} | Reply={do_reply}")

        comment_data = self.extract_comment_data(comment_idx)

        # OCCAM'S RAZOR: If extract returns None, no comment exists (DOM element missing)
        if comment_data is None:
            logger.info(f"[DAE-ENGAGE] ⚪ NO COMMENT at index {comment_idx} - DOM thread doesn't exist")
            logger.info(f"[DAE] NO COMMENTS - First principles detection (no DOM element)")
            return {
                'comment_idx': comment_idx,
                'no_comment_exists': True,  # Signal to DAE: stop loop
                'like': False,
                'heart': False,
                'reply': False,
                'author_name': 'N/A',
                'commenter_type': 'none',
                'errors': ['No DOM thread at index']
            }

        results['author_name'] = comment_data.get('author_name', 'Unknown')
        results["commenter_handle"] = comment_data.get("author_handle") or comment_data.get("author_name") or "Unknown"
        results["commenter_channel_id"] = comment_data.get("channel_id")
        # Training Mode: Capture comment text for transcript (Task 3)
        results["comment_text"] = comment_data.get('text', '')[:500]  # Truncate for storage
        results["video_title"] = comment_data.get("video_title")
        results["video_id"] = comment_data.get("video_id")
        results["video_url"] = comment_data.get("video_url")
        try:
            context_flags = self._get_context_flags(comment_data)
        except Exception as e:
            logger.warning(f"[DAE-ENGAGE] Context flags extraction failed: {e}")
            context_flags = {}
        results["context"] = context_flags

        logger.info(f"[DAE-ENGAGE] Processing comment {comment_idx} from {results['author_name']}...")
        logger.info(f"[DAE-ENGAGE]   Comment text: {comment_data.get('text', '')[:100]}...")

        # ============================================================
        # ADR-012: CROSS-COMMENT LOOP PREVENTION
        # ============================================================
        # Check if commenter is one of our owned channels
        # If so: Like/Heart ONLY, NO REPLY (prevents infinite loop)
        commenter_name = results.get('author_name', '')
        if is_owned_channel(commenter_name):
            logger.info(f"[ADR-012] 🔄 OWNED CHANNEL DETECTED: {commenter_name}")
            logger.info(f"[ADR-012]   → Suppressing REPLY to prevent cross-comment loop")
            logger.info(f"[ADR-012]   → Will still Like/Heart (silent acknowledgment)")
            do_reply = False  # Override: Never reply to own channels
            action_plan["reply"]["intended"] = False
            action_plan["reply"]["reason"] = "ADR-012: Owned channel - loop prevention"
            results['owned_channel_detected'] = True

        if os.getenv("YT_OCCAM_MODE", "false").lower() == "true":
             # Occam mode now uses the standard path BUT the standard path is now HARBED against AI failure.
             # This logging is kept just for confirmation.
             logger.info("[OCCAM] Mode active via Environment Variable - All AI layers will fallback if slow.")

        # Phase 0.5: Moderator Detection - Check by channel_id AND @handle/author_name
        mod_author_hint = comment_data.get('author_name') or comment_data.get('author_handle')
        if self.check_moderators and self.mod_lookup and (comment_data.get('channel_id') or mod_author_hint):
            channel_id = comment_data.get('channel_id')
            try:
                is_active_mod, mod_name = self.mod_lookup.is_active_moderator(
                    channel_id,
                    activity_window_minutes=10,
                    username=mod_author_hint,
                )
            except TypeError:
                is_active_mod, mod_name = self.mod_lookup.is_active_moderator(
                    channel_id or mod_author_hint,
                    activity_window_minutes=10,
                )

            if is_active_mod:
                logger.info(f"[MOD-DETECT] [POSTER-LOOKUP] 🔍 Verified in DB: @{mod_name} (MODERATOR)")
                self.stats['moderators_detected'] += 1
                results['moderator_detected'] = True
                results['moderator_name'] = mod_name
                comment_data['is_mod'] = True
            else:
                logger.info(f"[MOD-DETECT] [POSTER-LOOKUP] 🔍 User not in moderator DB")
                results['moderator_detected'] = False
        else:
            results['moderator_detected'] = False

        # Detect whether DOM comment threads are accessible (YouTube Studio often uses shadow DOM)
        dom_threads_accessible = self.get_comment_count() > 0
        if not dom_threads_accessible and self.use_vision:
            logger.info("[DAE] DOM comment threads not accessible - using UI-TARS vision fallback")
        if self.action_debug:
            logger.info(
                "[DAE-ENGAGE]   dom_threads_accessible=%s use_dom=%s use_vision=%s ui_tars=%s",
                dom_threads_accessible,
                self.use_dom,
                self.use_vision,
                bool(self.ui_tars_bridge),
            )

        # ============================================================
        # PHASE 1A (S13a): PRE-REACTION COMMENTER EVALUATION (0✊ / 1✋ / 2🖐️)
        # Evaluate every comment BEFORE Like or Heart:
        #   - 0✊ Troll: Like=False, Heart=False, Reply=True (Socratic/witty opportunity)
        #   - 2🖐️ Mod / Ally / >=90d Loyal: Like=True, Heart=True, Reply=True (100%)
        #   - 1✋ Regular: Like=True (100%), Heart=selective merit, Reply=True (100%)
        # ============================================================
        classified_pre_reaction = False
        deterministic_like = bool(results.get("owned_channel_detected"))
        deterministic_heart = bool(results.get("owned_channel_detected"))
        force_prob_skip = os.getenv("YT_FORCE_PROBABILISTIC_SKIP", "false").strip().lower() in {"1", "true", "yes", "on"}

        if (
            not results.get("owned_channel_detected")
            and not self.no_classification
            and not self.reply_basic_only
            and INTELLIGENT_REPLIES_AVAILABLE
        ):
            hb_stop = asyncio.Event()
            hb_task = asyncio.create_task(self._thinking_heartbeat("Layer 3 (Pre-Reaction Classification)", hb_stop))
            try:
                async def _classify_pre_reaction():
                    generator = get_reply_generator()
                    return generator.classify_commenter(
                        author_name=comment_data.get('author_name', ''),
                        comment_text=comment_data.get('text', ''),
                        author_channel_id=comment_data.get('channel_id'),
                        is_mod=comment_data.get('is_mod', False) or bool(results.get('moderator_detected')),
                        is_subscriber=comment_data.get('is_subscriber', False),
                    )

                profile = await asyncio.wait_for(_classify_pre_reaction(), timeout=3.0)
                hb_stop.set()
                classified_pre_reaction = True
                results['commenter_type'] = profile.commenter_type.value
                tier = (
                    profile.commenter_type.to_012_code()
                    if hasattr(profile.commenter_type, "to_012_code")
                    else int(profile.commenter_type.value)
                )
                days_ago = self.parse_comment_age_days(comment_data.get('published_time'))
                if tier == 1 and days_ago is not None and days_ago >= 90:
                    logger.info(f"  [STRATEGY] Loyalty Escalation ({days_ago}d old): Tier 1 -> Tier 2")
                    tier = 2

                comment_data['tier'] = tier
                comment_data['is_ally'] = bool(getattr(profile, 'is_ally', False))
                logger.info(
                    f"  [PRE-EVAL] @{results['author_name']} classified as {profile.commenter_type.value} (Tier {tier})"
                )

                if tier == 0:
                    # TROLLS (0✊): NEVER reward with Like or Heart; use Reply as educational/troll opportunity!
                    if do_like:
                        do_like = False
                        action_plan["like"]["intended"] = False
                        action_plan["like"]["reason"] = "troll_no_like"
                    if do_heart:
                        do_heart = False
                        action_plan["heart"]["intended"] = False
                        action_plan["heart"]["reason"] = "troll_no_heart"
                    logger.info("  [PRE-EVAL] ✊ Troll detected -> Suppressing LIKE & HEART; keeping REPLY opportunity active")
                elif tier == 2:
                    deterministic_like = True
                    deterministic_heart = True
                else:
                    # REGULAR (1✋): Like deserving engagement; Heart only when earned
                    deterministic_like = True
                    if do_heart:
                        if self._regular_comment_deserves_heart(
                            comment_data.get('text', ''),
                            is_subscriber=bool(profile.is_subscriber or comment_data.get('is_subscriber')),
                        ):
                            deterministic_heart = True
                        else:
                            do_heart = False
                            action_plan["heart"]["intended"] = False
                            action_plan["heart"]["reason"] = "undeserved_low_effort_or_negative"
                            logger.info("  [PRE-EVAL] ✋ Regular comment did not earn Creator Heart (low-effort/negative)")

                if do_reply and force_prob_skip:
                    bias = (1.0 - self.reply_skip_probability) if tier == 1 else (0.88 if tier == 2 else 0.65)
                    do_it, p = self._should_attempt("reply", bias)
                    if not do_it:
                        logger.info(f"  [STRATEGY] Probabilistic skip opted-in (tier={tier}, p≈{p:.2f})")
                        do_reply = False
                        action_plan["reply"]["intended"] = False
                        action_plan["reply"]["reason"] = f"random_skip(p≈{p:.2f})"
            except asyncio.TimeoutError:
                hb_stop.set()
                logger.warning("  [PRE-EVAL] Classification TIMEOUT (3s) - proceeding with default non-troll policy")
                results['commenter_type'] = 'unknown'
            except Exception as e:
                hb_stop.set()
                logger.warning(f"  [PRE-EVAL] Classification ERROR: {e}")
                results['commenter_type'] = 'unknown'
            finally:
                if not hb_task.done():
                    hb_stop.set()
                    try:
                        await hb_task
                    except Exception:
                        pass

        # Anti-Detection (WSP 49): Random action order + probabilistic execution
        # Build action queue with requested actions
        action_queue = []
        halted = self._existing_comments_halt(results)
        if halted is not None:
            return halted
        if do_like:
            action_queue.append('like')
        halted = self._existing_comments_halt(results)
        if halted is not None:
            return halted
        if do_heart:
            action_queue.append('heart')
        # Reply will be added to queue later after intelligent reply generation

        # Shuffle action order (humans don't always like→heart→reply in same sequence)
        if do_reply:
            action_queue.append('reply')
        action_queue = self._randomize_action_queue(action_queue)
        logger.info(f"  [ANTI-DETECT] Randomized action order: {' → '.join(action_queue)}")

        # 1. LIKE
        if do_like:
            action_plan["like"]["intended"] = True

            # UI-TARS gate: snapshot + UI-state derived switch (skip if greyed-out/disabled)
            like_ui = self._read_action_ui_state(comment_idx, "like")
            self.like_ui_switch = (not like_ui.disabled)
            self._capture_pre_action_snapshot(
                action="like",
                comment_idx=comment_idx,
                ui_state={
                    "found": like_ui.found,
                    "disabled": like_ui.disabled,
                    "pressed": like_ui.pressed,
                    "aria_pressed": like_ui.aria_pressed,
                    "aria_disabled": like_ui.aria_disabled,
                    "opacity": like_ui.opacity,
                    "pointer_events": like_ui.pointer_events,
                    "notes": like_ui.notes,
                },
            )

            if not self.like_ui_switch:
                action_plan["like"]["intended"] = False
                action_plan["like"]["reason"] = "ui_disabled_or_greyed"
                logger.info("  [LIKE] UI switch OFF (disabled/greyed) - skipping to avoid detection signature")
                results["like"] = False
            elif like_ui.pressed:
                action_plan["like"]["intended"] = False
                action_plan["like"]["reason"] = "already_liked"
                logger.info("  [LIKE] Already liked (pressed) - skipping click to avoid unliking")
                results["like"] = True
                results["like_already_active"] = True
            else:
                # Deterministic execution when pre-reaction policy evaluated comment merit
                if deterministic_like and not force_prob_skip:
                    do_it, p = True, 1.0
                else:
                    do_it, p = self._should_attempt("like", self.like_probability)
                if not do_it:
                    action_plan["like"]["intended"] = False
                    action_plan["like"]["reason"] = f"random_skip(p≈{p:.2f})"
                    logger.info(f"  [LIKE] SKIPPED (dynamic randomness p≈{p:.2f})")
                    results['like'] = False
                else:
                    logger.info(f"  [LIKE] Executing...")
                    like_ok = False
                    dom_clicked_like = False
                    if dom_threads_accessible and self.use_dom:
                        action_plan["like"]["attempted"] = True
                        action_plan["like"]["path"] = "dom"
                        dom_clicked_like = await self.click_element_dom(comment_idx, 'like')
                        like_ok = dom_clicked_like
                        if self.action_debug:
                            logger.info(f"  [LIKE] DOM click result={like_ok}")
                        if dom_clicked_like:
                            dom_confirmed = await self._confirm_dom_reaction_state(comment_idx, "like")
                            if dom_confirmed:
                                like_ok = True
                                logger.info("  [LIKE] ✅ Verified active via DOM state (Unlike)")
                            else:
                                random_mult = self._get_random_delay_multiplier()
                                if self.human:
                                    calculated_delay = self.human.human_delay(0.4, 0.3) * random_mult
                                    await asyncio.sleep(max(calculated_delay, 0.0 if self.delay_multiplier <= 0 else 0.4))
                                elif self.delay_multiplier > 0:
                                    await asyncio.sleep(max(0.4 * random_mult, 0.4))
                                like_ok = await self._verify_action_with_vision(
                                    "LIKE",
                                    self.VISION_DESCRIPTIONS["like_verify"],
                                    timeout=12.0,
                                )

                    # NEVER re-click via UI-TARS vision if DOM already clicked the button (would un-toggle Like!)
                    if not like_ok and not dom_clicked_like and self.use_vision:
                        if self.action_debug:
                            logger.info(f"  [LIKE] Vision fallback engaged (ui_tars={bool(self.ui_tars_bridge)})")
                        action_plan["like"]["attempted"] = True
                        action_plan["like"]["path"] = "vision"
                        like_ok = await self._vision_click_verified(
                            action_name="LIKE",
                            click_description=self.VISION_DESCRIPTIONS["like_click"],
                            verify_description=self.VISION_DESCRIPTIONS["like_verify"],
                            max_retries=2,
                            min_confidence=0.6,
                            require_verification=False,
                        )

                    results['like'] = bool(like_ok)
                    self.stats['likes'] += 1 if results['like'] else 0
                    logger.info(f"  [LIKE] {'OK' if results['like'] else 'FAIL'}")
        else:
            action_plan["like"]["intended"] = False
            if not action_plan["like"].get("reason"):
                action_plan["like"]["reason"] = "disabled"
            logger.info(f"  [LIKE] DISABLED (do_like=False, reason={action_plan['like']['reason']})")

            # 2026-02-04: Reduced inter-action delay from 1.0s→0.3s
            random_mult = self._get_random_delay_multiplier()
            if self.human:
                await asyncio.sleep(self.human.human_delay(0.3, 0.3) * random_mult)
            else:
                await asyncio.sleep(0.3 * random_mult)

        action_plan["like"]["success"] = bool(results.get("like"))

        # 2. HEART
        halted = self._existing_comments_halt(results)
        if halted is not None:
            return halted
        if do_heart:
            action_plan["heart"]["intended"] = True

            # UI-TARS gate: snapshot + UI-state derived switch (skip if greyed-out/disabled)
            heart_ui = self._read_action_ui_state(comment_idx, "heart")
            self.heart_ui_switch = (not heart_ui.disabled)
            self._capture_pre_action_snapshot(
                action="heart",
                comment_idx=comment_idx,
                ui_state={
                    "found": heart_ui.found,
                    "disabled": heart_ui.disabled,
                    "pressed": heart_ui.pressed,
                    "aria_pressed": heart_ui.aria_pressed,
                    "aria_disabled": heart_ui.aria_disabled,
                    "opacity": heart_ui.opacity,
                    "pointer_events": heart_ui.pointer_events,
                    "notes": heart_ui.notes,
                },
            )

            if not self.heart_ui_switch:
                action_plan["heart"]["intended"] = False
                action_plan["heart"]["reason"] = "ui_disabled_or_greyed"
                logger.info("  [HEART] UI switch OFF (disabled/greyed) - skipping to avoid detection signature")
                results["heart"] = False
            elif heart_ui.pressed:
                action_plan["heart"]["intended"] = False
                action_plan["heart"]["reason"] = "already_hearted"
                logger.info("  [HEART] Already hearted (pressed) - skipping click to avoid removing heart")
                results["heart"] = True
                results["heart_already_active"] = True
            else:
                if deterministic_heart and not force_prob_skip:
                    do_it, p = True, 1.0
                else:
                    do_it, p = self._should_attempt("heart", self.heart_probability)
                if not do_it:
                    action_plan["heart"]["intended"] = False
                    action_plan["heart"]["reason"] = f"random_skip(p≈{p:.2f})"
                    logger.info(f"  [HEART] SKIPPED (dynamic randomness p≈{p:.2f})")
                    results['heart'] = False
                else:
                    logger.info(f"  [HEART] Executing...")
                    heart_ok = False
                    dom_clicked_heart = False
                    if dom_threads_accessible and self.use_dom:
                        action_plan["heart"]["attempted"] = True
                        action_plan["heart"]["path"] = "dom"
                        dom_clicked_heart = await self.click_element_dom(comment_idx, 'heart')
                        heart_ok = dom_clicked_heart
                        if self.action_debug:
                            logger.info(f"  [HEART] DOM click result={heart_ok}")
                        if dom_clicked_heart:
                            dom_confirmed = await self._confirm_dom_reaction_state(comment_idx, "heart")
                            if dom_confirmed:
                                heart_ok = True
                                logger.info("  [HEART] ✅ Verified active via DOM state (Remove heart)")
                            else:
                                random_mult = self._get_random_delay_multiplier()
                                if self.human:
                                    calculated_delay = self.human.human_delay(0.4, 0.3) * random_mult
                                    await asyncio.sleep(max(calculated_delay, 0.0 if self.delay_multiplier <= 0 else 0.4))
                                elif self.delay_multiplier > 0:
                                    await asyncio.sleep(max(0.4 * random_mult, 0.4))
                                heart_ok = await self._verify_action_with_vision(
                                    "HEART",
                                    self.VISION_DESCRIPTIONS["heart_verify"],
                                    timeout=12.0,
                                )

                    # NEVER re-click via UI-TARS vision if DOM already clicked the button (would remove Heart!)
                    if not heart_ok and not dom_clicked_heart and self.use_vision:
                        if self.action_debug:
                            logger.info(f"  [HEART] Vision fallback engaged (ui_tars={bool(self.ui_tars_bridge)})")
                        action_plan["heart"]["attempted"] = True
                        action_plan["heart"]["path"] = "vision"
                        heart_ok = await self._vision_click_verified(
                            action_name="HEART",
                            click_description=self.VISION_DESCRIPTIONS["heart_click"],
                            verify_description=self.VISION_DESCRIPTIONS["heart_verify"],
                            max_retries=2,
                            min_confidence=0.6,
                            require_verification=False,
                        )

                    results['heart'] = bool(heart_ok)
                    self.stats['hearts'] += 1 if results['heart'] else 0
                    logger.info(f"  [HEART] {'OK' if results['heart'] else 'FAIL'}")
        else:
            action_plan["heart"]["intended"] = False
            if not action_plan["heart"].get("reason"):
                action_plan["heart"]["reason"] = "disabled"
            logger.info(f"  [HEART] DISABLED (do_heart=False, reason={action_plan['heart']['reason']})")

            # 2026-02-04: Reduced inter-action delay from 1.0s→0.3s
            random_mult = self._get_random_delay_multiplier()
            if self.human:
                await asyncio.sleep(self.human.human_delay(0.3, 0.3) * random_mult)
            else:
                await asyncio.sleep(0.3 * random_mult)

        action_plan["heart"]["success"] = bool(results.get("heart"))

        # 3. REPLY
        halted = self._existing_comments_halt(results)
        if halted is not None:
            return halted
        if do_reply:
            action_plan["reply"]["intended"] = True
            logger.info(f"  [REPLY-START] Entering reply section (do_reply=True)")
            logger.info(f"  [REPLY-START]   reply_basic_only={self.reply_basic_only}")
            logger.info(f"  [REPLY-START]   use_intelligent_reply={use_intelligent_reply}")

            # Determine reply text (initially basic)
            actual_reply_text = reply_text
            
            # Default state (Tier 1 = Regular, or pre-evaluated tier from Phase 1A)
            tier = comment_data.get('tier', 1)

            # Layer 3: Commenter Classification (skipped when already completed in Phase 1A)
            if not classified_pre_reaction and not self.no_classification and not self.reply_basic_only and INTELLIGENT_REPLIES_AVAILABLE:
                
                # Start Heartbeat
                hb_stop = asyncio.Event()
                hb_task = asyncio.create_task(self._thinking_heartbeat("Layer 3 (Classification)", hb_stop))

                try:
                    # STRICT TIMEOUT: 3 seconds for classification
                    async def _classify_wrapper():
                        generator = get_reply_generator()
                        return generator.classify_commenter(
                            author_name=comment_data.get('author_name', ''),
                            comment_text=comment_data.get('text', ''),
                            author_channel_id=comment_data.get('channel_id'),
                            is_mod=comment_data.get('is_mod', False),
                            is_subscriber=comment_data.get('is_subscriber', False)
                        )

                    profile = await asyncio.wait_for(_classify_wrapper(), timeout=3.0)
                    hb_stop.set()
                    
                    results['commenter_type'] = profile.commenter_type.value
                    tier = (
                        profile.commenter_type.to_012_code()
                        if hasattr(profile.commenter_type, "to_012_code")
                        else int(profile.commenter_type.value)
                    )
                    logger.info(f"  [STRATEGY] Class: {profile.commenter_type.value} -> Base Tier: {tier}")
                    
                    days_ago = self.parse_comment_age_days(comment_data.get('published_time'))
                    if tier == 1 and days_ago is not None and days_ago >= 90:
                         logger.info(f"  [STRATEGY] Loyalty Escalation! Comment is {days_ago} days old. Promoting Tier 1 -> Tier 2.")
                         tier = 2
                    
                    if force_prob_skip:
                         bias = (1.0 - self.reply_skip_probability) if tier == 1 else (0.88 if tier == 2 else 0.65)
                         do_it, p = self._should_attempt("reply", bias)
                         if not do_it:
                             logger.info(f"  [STRATEGY] Randomly skipping reply (tier={tier}, dynamic p≈{p:.2f}).")
                             do_reply = False
                             actual_reply_text = None
                    
                    comment_data['tier'] = tier

                except asyncio.TimeoutError:
                    hb_stop.set()
                    logger.warning(f"  [LAYER-3] Classification TIMEOUT (3s) - Defaulting to 'unknown'")
                    results['commenter_type'] = 'unknown'
                except Exception as e:
                    hb_stop.set()
                    logger.warning(f"  [LAYER-3] Classification ERROR: {e}")
                    results['commenter_type'] = 'unknown'
                finally:
                    if not hb_task.done():
                        hb_stop.set()
                        try:
                            await hb_task
                        except:
                            pass

            # Layer 2: Intelligent Reply Generation (skip if --reply-basic-only OR if strategy disabled do_reply)
            if do_reply and not actual_reply_text and use_intelligent_reply and not self.reply_basic_only:
                logger.info(f"  [LAYER-2] Generating intelligent reply (Tier: {comment_data.get('tier', 'default')})...")
                logger.info("[HARD-THINK] Layer 2: Invoking Intelligent Reply Generator...")
                
                actual_reply_text, reply_source = await self._await_reply_generation(comment_data)
                halted = self._existing_comments_halt(results)
                if halted is not None:
                    return halted
                if comment_data.get('_reply_rejection_reason') == 'invalid_reply_text':
                    results['errors'].append('invalid_reply_text')
                    action_plan['reply']['reason'] = 'invalid_reply_text'
                    return self._latch_quality_halt(results, 'invalid_reply_text')
                allow_generic = os.getenv("YT_ALLOW_GENERIC_REPLY_FALLBACK", "false").strip().lower() in {"1", "true", "yes", "on"}
                if actual_reply_text and not allow_generic and not self.is_contextual_reply_source(reply_source):
                    logger.warning("[CONTEXT-GATE] Skipping non-contextual reply from source=%s", reply_source)
                    actual_reply_text = ""

                # FALLBACK MECHANISM (Occam's Safety Net)
                # CRITICAL FIX (2025-12-23): Distinguish between intentional skip vs failure
                # - Empty string "" = Intentional skip (anti-spam, probabilistic) → DON'T apply fallback
                # - None or whitespace = Failure → Apply fallback

                if actual_reply_text == "":
                    # Intentional skip (anti-spam, probabilistic engagement) - preserve empty string
                    logger.info("[HARD-THINK] Reply intentionally skipped (anti-spam/probabilistic) - no fallback applied")
                    # actual_reply_text remains "" - caller will handle this as "skip reply"

                elif not actual_reply_text or not actual_reply_text.strip():
                    # Failure case: fail closed unless legacy templates are opted in.
                    if actual_reply_text is not None:
                        logger.warning(f"[HARD-THINK] ⚠️ AI returned WHITESPACE reply! Triggering fallback.")
                    else:
                        logger.warning(f"[HARD-THINK] ⚠️ AI returned None! Triggering fallback.")

                    allow_generic = os.getenv(
                        "YT_ALLOW_GENERIC_REPLY_FALLBACK", "false"
                    ).strip().lower() in {"1", "true", "yes", "on"}
                    if allow_generic:
                        logger.info("[HARD-THINK] Activating legacy fallback reply")
                        fallback_opts = [
                            "Thanks for watching! 🚀",
                            "Appreciate the comment! 🙏",
                            "Great point! 👍",
                            "FoundUps is the way! 💎",
                            "0102 logic engaged! ✊",
                        ]
                        actual_reply_text = random.choice(fallback_opts)
                        reply_source = "template"
                        used_intelligent = False
                    else:
                        logger.warning(
                            "[CONTEXT-GATE] No grounded reply available; skipping post"
                        )
                        actual_reply_text = ""
                else:
                    used_intelligent = True

            # EXECUTION: Post the reply
            if do_reply and actual_reply_text and actual_reply_text.strip():
                # Add signature if not present (ANTI-SPAM / IDENTITY)
                # CRITICAL FIX (2025-12-30): Check if reply already has 0102 signature
                # IntelligentReplyGenerator.generate_reply() already applies signature
                # Applying it AGAIN caused duplicate holiday suffixes like "🗓️ 2026 incoming! 🗓️ 2026 incoming!"

                # Check if already signed (contains "0102" signature)
                already_signed = "0102" in actual_reply_text

                if (comment_data.get('_generation_context') or {}).get('assessment'):
                    # The assessed route reviews the writer's exact answer; no unrelated suffix.
                    reply_text_to_post = actual_reply_text
                elif already_signed:
                    # Reply already has signature from IntelligentReplyGenerator
                    reply_text_to_post = actual_reply_text
                    if self.action_debug:
                        logger.info(f"  [REPLY] Already signed (skipping duplicate signature): {actual_reply_text[:50]}...")
                elif INTELLIGENT_REPLIES_AVAILABLE:
                    # Fallback templates need signature (lines 862-869 fallback_opts don't have it)
                    generator = get_reply_generator()
                    tier_to_sign = comment_data.get('tier', 1)  # Default to Tier 1
                    reply_text_to_post = generator._add_0102_signature(actual_reply_text, tier=tier_to_sign)
                    if self.action_debug:
                        logger.info(f"  [REPLY] Signed reply: {reply_text_to_post[:50]}...")
                else:
                    reply_text_to_post = actual_reply_text

                # Optional: Append debug tags (e.g. [AI] [FALLBACK])
                if self.reply_debug_tags:
                    tag = "[AI]" if used_intelligent else "[TMPL]"
                    reply_text_to_post = f"{tag} {reply_text_to_post}"

                # Inspect the final text, including any suffixes, before submission.
                comment_data['_target_channel_id'] = self.target_channel_id
                review = await self._inspect_reply(comment_data, reply_text_to_post)
                halted = self._existing_comments_halt(results)
                if halted is not None:
                    return halted
                results['reply_review'] = review
                if review.get('approved') is not True:
                    reason = review.get('reason', 'review_rejected')
                    results['errors'].append(reason)
                    action_plan['reply']['reason'] = 'review_rejected'
                    if reason in {'review_rejected', 'review_unavailable_or_invalid'}:
                        return self._latch_quality_halt(results, reason)
                    return results

                comment_data['_reply_review'] = dict(review)

                logger.info(f"  [REPLY] Executing reply via execute_reply()...")
                comment_data['_target_channel_id'] = self.target_channel_id
                reply_ok = await self.reply_executor.execute_reply(
                    comment_idx, reply_text_to_post, expected_comment=comment_data,
                    pre_submit_guard=lambda: get_reply_generator().reply_theme_is_current(
                        comment_data.get('_reply_theme')))
                results['reply_submission_status'] = self.reply_executor.last_submission_status
                if reply_ok:
                    # The executor already committed exact new creator-reply readback.
                    # Optional visual evidence cannot erase delivery or authorize a retry.
                    results['delivery_verified'] = True
                    try:
                        await self._inspect_posted_reply(comment_idx, reply_text_to_post, results)
                    except Exception as exc:
                        results['reply_visual_observation'] = {
                            'status': 'unavailable', 'authoritative': False, 'text_verified': False,
                            'model_image_binding': 'unknown',
                        }
                        logger.warning('[REPLY-INSPECT] Observation unavailable: %s', type(exc).__name__)
                    attempt_id = getattr(self.reply_executor, 'last_attempt_id', None)
                    history = getattr(self.reply_executor, 'history_store', None)
                    if attempt_id and history:
                        try:
                            history.append_reply_evidence(attempt_id, {
                                'delivery_verified': True,
                                'visual_observation': results.get('reply_visual_observation'),
                                'screenshot_path': results.get('reply_inspection_screenshot'),
                                'screenshot_sha256': results.get('reply_inspection_sha256')})
                            results['reply_evidence_status'] = 'appended'
                        except Exception as exc:
                            results['reply_evidence_status'] = 'append_unavailable'
                            logger.warning('[REPLY-INSPECT] Optional evidence unavailable: %s', type(exc).__name__)

                results['reply'] = bool(reply_ok)
                # Training Mode: Capture reply text for transcript (Task 3)
                if reply_ok:
                    results['reply_text_posted'] = reply_text_to_post
                    results['reply_source'] = 'bot'  # vs '012_manual' for training
                    results['llm_source'] = reply_source
                    results['theme_source_command_id'] = (comment_data.get('_reply_theme') or {}).get('source_command_id')
                    results['delivery_verified'] = True
                    logger.info(f"  [REPLY] LLM source: {reply_source}")
                self.stats['replies'] += 1 if results['reply'] else 0
                logger.info(f"  [REPLY] {'OK' if results['reply'] else 'FAIL'}")
            elif do_reply:
                 logger.info("  [REPLY] SKIPPED - No reply text generated or intended.")
            else:
                 logger.info("  [REPLY] DISABLED (do_reply=False)")

        action_plan["reply"]["success"] = bool(results.get("reply"))
        results["comment_id"] = comment_data.get("comment_id")
        results["published_time"] = comment_data.get("published_time")
        results["did_new_action"] = bool(
            (results.get("like") and not results.get("like_already_active"))
            or (results.get("heart") and not results.get("heart_already_active"))
            or results.get("reply")
        )

        # ============================================================
        # DAEmon VISIBILITY: Clear interaction summary for 012 monitoring
        # Shows: Comment → Classification (0/1/2) → Reply
        # ============================================================
        tier_emoji = {0: "✊", 1: "✋", 2: "🖐️"}.get(comment_data.get('tier'), "❓")
        tier_num = comment_data.get('tier', '?')
        comment_preview = (comment_data.get('text', '') or '')[:80].replace('\n', ' ')
        reply_preview = (results.get('reply_text_posted', '') or '')[:80].replace('\n', ' ')

        logger.info(f"[DAEMON] ═══════════════════════════════════════════════════════")
        logger.info(f"[DAEMON] 💬 COMMENT: \"{comment_preview}{'...' if len(comment_data.get('text', '')) > 80 else ''}\"")
        logger.info(f"[DAEMON]    Author: @{results.get('author_name', 'Unknown')} | Type: {tier_emoji} ({tier_num})")
        logger.info(f"[DAEMON]    Actions: Like={results.get('like')} | Heart={results.get('heart')} | Reply={results.get('reply')}")
        if results.get('reply') and reply_preview:
            logger.info(f"[DAEMON] 🤖 REPLY: \"{reply_preview}{'...' if len(results.get('reply_text_posted', '')) > 80 else ''}\"")
        logger.info(f"[DAEMON] ═══════════════════════════════════════════════════════")

        # Final Log of the action plan state
        if self.action_debug:
            logger.info(f"[DAE-ENGAGE] Results for {results['author_name']}: L={results['like']} H={results['heart']} R={results['reply']} Type={results['commenter_type']}")
            
        return results

    def get_comment_count(self) -> int:
        """Get number of comment threads visible in DOM."""
        try:
            result = self.driver.execute_script("""
                const selector = 'ytcp-comment-thread';
                const directCount = document.querySelectorAll(selector).length;
                if (directCount) {
                    return {count: directCount, fallback: false};
                }
                const results = [];
                const stack = [document];
                while (stack.length) {
                    const node = stack.pop();
                    if (!node || !node.querySelectorAll) continue;
                    try {
                        const found = node.querySelectorAll(selector);
                        for (const el of found) results.push(el);
                    } catch (e) {}
                    const children = node.querySelectorAll('*');
                    for (const child of children) {
                        if (child.shadowRoot) stack.push(child.shadowRoot);
                    }
                }
                return {count: results.length, fallback: true};
            """)
            if isinstance(result, dict):
                count = int(result.get("count", 0))
                if result.get("fallback") and count > 0 and not getattr(self, "_shadow_threads_logged", False):
                    logger.info(f"[DAE-ENGAGE] Shadow DOM threads detected: {count}")
                    self._shadow_threads_logged = True
                return count
            return int(result or 0)
        except Exception:
            return 0

    async def _thinking_heartbeat(self, layer_name: str, stop_event: asyncio.Event):
        """Log periodic 'thinking' dots while AI is working to show activity."""
        start_time = time.time()
        while not stop_event.is_set():
            await asyncio.sleep(2.0)
            if stop_event.is_set():
                break
            elapsed = time.time() - start_time
            logger.info(f"  [HARD-THINK] {layer_name} still processing... ({elapsed:.1f}s)")

    async def _await_reply_generation(self, comment_data):
        """Bound the await and invalidate queued work without pretending to kill threads."""
        if self._existing_comments_halt():
            return None, 'comments_stopped'
        hb_stop = asyncio.Event()
        hb_task = asyncio.create_task(self._thinking_heartbeat("Layer 2 (Intelligence)", hb_stop))
        generation_cancel = Event()
        try:
            gen_timeout = max(10.0, float(os.getenv("YT_COMMENT_REPLY_GEN_TIMEOUT_SEC", "10.0") or 10.0))
        except ValueError:
            gen_timeout = 10.0
        try:
            generation = await asyncio.wait_for(
                asyncio.to_thread(self._generate_intelligent_reply, comment_data,
                                  with_source=True, cancel_event=generation_cancel),
                timeout=gen_timeout,
            )
            comment_data['_reply_theme'] = getattr(generation, 'theme', None)
            comment_data['_generation_context'] = getattr(generation, 'context', None)
            comment_data['_reply_rejection_reason'] = getattr(generation, 'rejection_reason', None)
            return generation.text, generation.source
        except asyncio.TimeoutError:
            logger.warning(f"[HARD-THINK] Layer 2 TIMEOUT ({gen_timeout:.0f}s) - skipping this generation")
            return None, "unknown"
        except Exception as exc:
            logger.error("[HARD-THINK] Layer 2 ERROR: %s", type(exc).__name__)
            return None, "unknown"
        finally:
            generation_cancel.set()
            hb_stop.set()
            if not hb_task.done():
                await hb_task

    async def _inspect_posted_reply(self, comment_idx, reply_text, results):
        """Retain private visual observations, never a language/delivery verdict.

        UI-TARS.verify is a coordinate locator. Its confidence is not evidence of
        exact text, meaning, or ownership. The bridge takes its own image, so the
        screenshot saved here must not be described as the model's exact input.
        """
        observation = {
            'status': 'not_requested', 'authoritative': False, 'text_verified': False,
            'model_image_binding': 'not_inspected',
        }
        results['reply_visual_observation'] = observation
        try:
            snapshot = self.driver.get_screenshot_as_png()
            from uuid import uuid4
            path = self._snap_dir / f'{self.session_id}_c{comment_idx}_{uuid4().hex}_reply_posted.png'
            path.write_bytes(snapshot)
            results['reply_inspection_screenshot'] = str(path)
            import hashlib
            results['reply_inspection_sha256'] = hashlib.sha256(snapshot).hexdigest()
        except Exception as exc:
            observation['status'] = 'screenshot_unavailable'
            logger.warning('[REPLY-INSPECT] Screenshot unavailable: %s', type(exc).__name__)
            return observation
        if not self.use_vision:
            return observation
        observation['status'] = 'unavailable'
        if not self.ui_tars_bridge:
            return observation
        observation['model_image_binding'] = 'unbound_recapture'
        try:
            result = await self.ui_tars_bridge.verify(
                description='posted creator reply matching this exact text: ' + json.dumps(reply_text),
                driver=self.driver, timeout=15)
            if result.success is True:
                observation['status'] = 'locator_returned'
        except Exception as exc:
            logger.warning('[REPLY-INSPECT] Visual locator unavailable: %s', type(exc).__name__)
        return observation

    async def _inspect_reply(self, comment_data, reply_text):
        review_cancel = Event()
        try:
            rev_timeout = max(5.0, float(os.getenv("YT_COMMENT_REPLY_REVIEW_TIMEOUT_SEC", "5.0") or 5.0))
        except ValueError:
            rev_timeout = 5.0
        try:
            return await asyncio.wait_for(asyncio.to_thread(
                get_reply_generator().inspect_reply, dict(comment_data), reply_text,
                cancel_event=review_cancel), timeout=rev_timeout)
        except Exception as exc:
            logger.warning('[REPLY-INSPECT] No approval: %s', type(exc).__name__)
            return {'approved': False, 'reason': 'review_unavailable'}
        finally:
            review_cancel.set()

    def _generate_intelligent_reply(self, comment_data: Dict[str, Any], *, with_source=False, cancel_event=None):
        """
        Synchronous wrapper for generating intelligent reply.
        Used within to_thread to prevent blocking the event loop.
        """
        if self._existing_comments_halt() or not INTELLIGENT_REPLIES_AVAILABLE:
            return None

        generator = get_reply_generator()
        generate = generator.generate_reply_with_source if with_source else generator.generate_reply
        receipt_args = {"cancel_event": cancel_event, "semantic_context": {
            **comment_data, 'receiving_channel_id': self.target_channel_id}} if with_source else {}
        return generate(
            **receipt_args,
            author_name=comment_data.get('author_name', ''),
            comment_text=comment_data.get('text', ''),
            author_channel_id=comment_data.get('channel_id'),
            is_mod=comment_data.get('is_mod', False),
            is_subscriber=comment_data.get('is_subscriber', False),
            published_time=comment_data.get('published_time'),
            video_title=comment_data.get('video_title'),
            target_channel_id=self.target_channel_id,
        )

    def _get_context_flags(self, comment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract additional context flags for strategy."""
        text = comment_data.get('text', '').lower()
        return {
            'is_question': '?' in text or any(w in text for w in ['how', 'why', 'what', 'when', 'where']),
            'is_positive': any(w in text for w in ['great', 'awesome', 'love', 'thanks', 'good', 'best']),
            'is_negative': any(w in text for w in ['bad', 'hate', 'worst', 'stop', 'why']),
            'has_video_context': bool(comment_data.get('video_title')),
        }

    async def _verify_action_with_vision(self, action_name: str, verify_description: str, timeout: float = 30.0) -> bool:
        """Verify action using UI-TARS vision if available."""
        if not self.use_vision or not self.ui_tars_bridge:
            return True
            
        logger.info(f"  [VISION-VERIFY] Verifying {action_name}...")
        try:
            result = await self.ui_tars_bridge.verify(
                description=verify_description,
                timeout=timeout,
                driver=self.driver
            )
            if result.success:
                logger.info(f"  [VISION-VERIFY] ✅ {action_name} verified (confidence: {result.confidence:.2f})")
                return True
            else:
                logger.warning(f"  [VISION-VERIFY] ❌ {action_name} verification failed: {result.error}")
                return False
        except Exception as e:
            logger.error(f"  [VISION-VERIFY] ❌ Vision verify error: {e}")
            return False

    async def _vision_exists(self, description: str, timeout: float = 15.0, min_confidence: float = 0.5) -> bool:
        """
        Check if an element exists using UI-TARS vision.
        Internal helper for _verify_action_with_vision.
        """
        if not self.use_vision or not self.ui_tars_bridge:
            return False

        try:
            logger.info(f"  [VISION-SCAN] Looking for: {description}...")
            result = await self.ui_tars_bridge.verify(
                description=description,
                timeout=timeout,
                driver=self.driver
            )
            return result.success and result.confidence >= min_confidence
        except Exception as e:
            logger.debug(f"[VISION] Existence check failed: {e}")
            return False

    async def _vision_click_verified(self, action_name: str, click_description: str, verify_description: str = None, max_retries: int = 2, min_confidence: float = 0.5, require_verification: bool = False) -> bool:
        """Execute click and verify using UI-TARS vision."""
        if not self.use_vision or not self.ui_tars_bridge:
            return False
            
        logger.info(f"  [VISION-ACTION] Executing vision-click for {action_name}...")
        
        for attempt in range(1, max_retries + 1):
            if self._existing_comments_halt():
                return False
            try:
                # Execute vision-based click
                result = await self.ui_tars_bridge.click(
                    description=click_description,
                    driver=self.driver,
                    timeout=90 # UI-TARS needs time for inference
                )
                
                if not result.success:
                    logger.warning(f"  [VISION-ACTION] ⚠️ Attempt {attempt} failed: {result.error}")
                    continue
                
                logger.info(f"  [VISION-ACTION] ✅ {action_name} click executed (confidence: {result.confidence:.2f})")
                
                if not verify_description or not require_verification:
                    return True
                
                # Perform verification if requested
                verified = await self._vision_exists(verify_description, timeout=10.0, min_confidence=min_confidence)
                if verified:
                    logger.info(f"  [VISION-ACTION] ✅ {action_name} verified after click")
                    return True
                else:
                    logger.warning(f"  [VISION-ACTION] ⚠️ {action_name} verification failed after click")
            
            except Exception as e:
                logger.error(f"  [VISION-ACTION] ❌ Vision error on attempt {attempt}: {e}")
                
        return False

