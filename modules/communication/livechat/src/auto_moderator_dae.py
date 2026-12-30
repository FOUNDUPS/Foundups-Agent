"""
Auto Moderator DAE (Domain Autonomous Entity)
WSP-Compliant: WSP 27 (Universal DAE Architecture), WSP 3 (Module Organization)

This is the WSP-compliant version using livechat_core.
Orchestrates all chat moderation components following DAE architecture.

NAVIGATION: YouTube DAE lifecycle orchestrator.
-> Called by: main.py::monitor_youtube
-> Delegates to: StreamResolver, LiveChatCore, youtube_auth credential handlers
-> Related: NAVIGATION.py -> MODULE_GRAPH["core_flows"]["stream_detection_flow"]
-> Quick ref: NAVIGATION.py -> NEED_TO["boot auto moderator dae"]
"""

import asyncio
import logging
import os
import random
import re
import threading
import time
from datetime import datetime
from typing import Optional, Dict
from modules.platform_integration.youtube_auth.src.youtube_auth import get_authenticated_service
from modules.platform_integration.youtube_auth.src.monitored_youtube_service import create_monitored_service
from modules.platform_integration.stream_resolver.src.stream_resolver import StreamResolver

# Import WSP-compliant livechat_core
from .livechat_core import LiveChatCore
# Channel -> credential mapping helper
from .persona_registry import resolve_channel_credential_set
# Import extracted services (WSP 72: Module Independence, WSP 62: Large File Refactoring)
from .stream_discovery_service import StreamDiscoveryService
from .multi_channel_coordinator import MultiChannelCoordinator
from .engagement_lifecycle import (
    _await_owned_completion, run_confirmed_live_chat, cancel_browser_tasks,
    run_owned_rotation, dispatch_comment_engagement,
)
# RotationSupervisor: Task-based rotation with heartbeat stall detection (WSP 77)
from .rotation_supervisor import RotationSupervisor, OperationType as RotationOperation
# Activity Router for breadcrumb-based activity coordination (WSP 77)
from modules.infrastructure.activity_control.src.activity_control import (
    get_activity_router, ActivityType
)
from modules.infrastructure.shared_utilities.youtube_channel_registry import (
    get_channel_ids,
    get_rotation_order,
    get_channel_by_key,
    group_channels_by_browser,
)

logger = logging.getLogger(__name__)


def _env_truthy(name: str, default: str = "false") -> bool:
    """Environment variable truthy check - WSP-compliant utility function."""
    try:
        value = os.getenv(name, default).strip().lower()
        return value in ("1", "true", "yes", "y", "on")
    except Exception:
        return default.strip().lower() in ("1", "true", "yes", "y", "on")


def _is_session_error(error_text: Optional[str]) -> bool:
    if not error_text:
        return False
    lowered = error_text.lower()
    return any(fragment in lowered for fragment in (
        "invalid session id",
        "not connected to devtools",
        "session deleted",
        "disconnected",
        "session not created",
        "cannot connect to chrome",
        "cannot connect to microsoft edge",
    ))


class AutoModeratorDAE:
    """
    WSP-Compliant Auto Moderator DAE
    
    Phases per WSP 27:
    -1: Signal - YouTube chat messages
     0: Knowledge - User profiles, chat history
     1: Protocol - Moderation rules, consciousness responses
     2: Agentic - Autonomous moderation and interaction
    """
    
    def __init__(self, enable_ai_monitoring: bool = False):
        """
        Initialize the Auto Moderator DAE.

        Args:
            enable_ai_monitoring: Enable AI Overseer (Qwen/Gemma) monitoring for error detection
        """
        logger.info("[ROCKET] Initializing Auto Moderator DAE (WSP-Compliant)")

        self.service = None
        self.credentials = None
        self.credential_set = None
        self.livechat = None
        self.stream_resolver = None
        self._last_stream_id = None
        self.transition_start = None
        self.start_time = time.time()
        self.enable_ai_monitoring = enable_ai_monitoring
        self.heartbeat_service = None
        self.operator_manifest_task = None

        # Comment engagement subprocess tracking (prevent dual-process race condition)
        self._comment_engagement_task = None  # Active async task reference
        self._live_chat_active = False  # Mutex: True when live chat monitoring active
        self._comment_engagement_status = {}
        self._comment_engagement_active_channel = None
        self._live_stream_pending = False

        # Extracted services (WSP 62: Large File Refactoring)
        self.multi_channel_coordinator = None  # Lazy init

        # YouTube DAE Telemetry Store (WSP 91: DAEMON Observability)
        try:
            from .youtube_telemetry_store import YouTubeTelemetryStore
            self.telemetry = YouTubeTelemetryStore()
            logger.info("[DATA] YouTube DAE telemetry store initialized")
        except Exception as e:
            logger.warning(f"Telemetry store initialization failed: {e}")
            self.telemetry = None

        # Stream tracking for telemetry
        self.current_stream_id = None  # SQLite stream session ID
        self.last_heartbeat_time = time.time()
        
        # WRE Integration for recursive learning
        if _env_truthy("FOUNDUPS_ENABLE_WRE", "true"):
            try:
                from modules.infrastructure.wre_core.recursive_improvement.src.wre_integration import (
                    record_error, record_success, get_optimized_approach
                )
                self.wre_record_error = record_error
                self.wre_record_success = record_success
                self.wre_get_optimized = get_optimized_approach
                logger.info("[0102] WRE Recursive Learning connected to DAE")
            except Exception as e:
                logger.debug(f"WRE Integration not available: {e}")
                self.wre_record_error = None
                self.wre_record_success = None
                self.wre_get_optimized = None
        else:
            logger.info("[0102] WRE disabled (FOUNDUPS_ENABLE_WRE=0)")
            self.wre_record_error = None
            self.wre_record_success = None
            self.wre_get_optimized = None

        # QWEN Intelligence Integration for smart decision making
        if _env_truthy("FOUNDUPS_ENABLE_QWEN", "true"):
            try:
                from holo_index.qwen_advisor.intelligent_monitor import IntelligentMonitor, MonitoringContext
                from holo_index.qwen_advisor.rules_engine import ComplianceRulesEngine
                self.qwen_monitor = IntelligentMonitor()
                self.qwen_rules = ComplianceRulesEngine()
                self.MonitoringContext = MonitoringContext  # Store class reference for later use
                logger.info("[BOT][AI] [QWEN-DAE] Intelligence layer connected - YouTube DAE now has a brain")
            except Exception as e:
                logger.debug(f"[BOT][AI] [QWEN-DAE] Integration not available: {e}")
                self.qwen_monitor = None
                self.qwen_rules = None
                self.MonitoringContext = None
        else:
            logger.info("[BOT][AI] [QWEN-DAE] Disabled (FOUNDUPS_ENABLE_QWEN=0)")
            self.qwen_monitor = None
            self.qwen_rules = None
            self.MonitoringContext = None

        # QWEN YouTube Integration for channel prioritization
        if _env_truthy("FOUNDUPS_ENABLE_QWEN", "true"):
            try:
                from .qwen_youtube_integration import get_qwen_youtube
                self.qwen_youtube = get_qwen_youtube()  # Use singleton for shared intelligence
                logger.info("[BOT][AI] [QWEN-YOUTUBE] Channel prioritization intelligence connected")
            except Exception as e:
                logger.debug(f"[BOT][AI] [QWEN-YOUTUBE] Integration not available: {e}")
                self.qwen_youtube = None
        else:
            self.qwen_youtube = None

        self.high_priority_pending = False
        self.priority_reason = None

        # Community Monitor for YouTube comments (Phase 3 integration)
        self.community_monitor = None  # Initialized in run() when channel_id is known

        # AI Overseer singleton (initialized once, reused forever - saves 490-505ms every 5 minutes)
        self.ai_overseer = None  # Lazy init on first heartbeat

        # Phase 4H: Account rotation for Studio logic
        self.current_studio_channel_index = 0
        self.studio_runner = None
        self.studio_repo_root = None
        # Rotation cycle tracking - when all 4 done, trigger shorts scheduling
        self._rotation_processed_channels: set = set()
        self._shorts_scheduling_triggered = False

        # Shorts scheduling health tracking (2026-01-29: Hardened diagnostics)
        self._shorts_scheduler_available = False
        self._shorts_last_cycle_result = None  # {"timestamp", "total_scheduled", "channels", "errors"}
        self._shorts_total_cycles = 0
        self._shorts_total_scheduled = 0
        try:
            from modules.platform_integration.youtube_shorts_scheduler.src.scheduler import YouTubeShortsScheduler
            self._shorts_scheduler_available = True
            logger.info("[SHORTS] Scheduler module: AVAILABLE (YouTubeShortsScheduler imported OK)")
        except ImportError as ie:
            logger.warning(f"[SHORTS] Scheduler module: NOT AVAILABLE ({ie})")
            logger.warning("[SHORTS] Shorts scheduling will be SKIPPED in comment engagement loop")
        except Exception as e:
            logger.warning(f"[SHORTS] Scheduler module: IMPORT ERROR ({e})")

        # Extracted services (WSP 72: Module Independence)
        self.stream_discovery_service: Optional[StreamDiscoveryService] = None  # Lazy init

        # WRE Skill Triggers (WSP 46/96: Fire youtube-domain skills each cycle)
        self._skill_trigger = None
        try:
            from modules.infrastructure.wre_core.src.skill_trigger import SkillTriggerMixin
            self._skill_trigger = SkillTriggerMixin()
            self._skill_trigger.init_skill_triggers(
                domain="youtube",
                cadence_minutes=int(os.getenv("WRE_YOUTUBE_SKILL_CADENCE_MINUTES", "10")),
            )
            logger.info("[WRE-TRIGGER] YouTube skill triggers initialized")
        except Exception as trigger_exc:
            logger.debug(f"[WRE-TRIGGER] Skill triggers unavailable: {trigger_exc}")

        logger.info("[OK] Auto Moderator DAE initialized")

    @staticmethod
    def _studio_channel_id_from_url(url: str) -> Optional[str]:
        if not url:
            return None
        match = re.search(r"studio\.youtube\.com/channel/([^/?#]+)/comments", url)
        return match.group(1) if match else None

    @classmethod
    def _is_studio_comments_url(cls, url: str) -> bool:
        return bool(cls._studio_channel_id_from_url(url))

    def _log_studio_context(self, channel_id: str, label: str = "", driver=None) -> None:
        url = None
        if driver is not None:
            try:
                url = driver.current_url
            except Exception:
                url = None

        if not url:
            try:
                from modules.infrastructure.foundups_vision.src.studio_account_switcher import get_account_switcher
                switcher = get_account_switcher()
                if switcher._connect_to_chrome():
                    url = switcher.driver.current_url
            except Exception as e:
                logger.debug(f"[STUDIO] Unable to read Studio URL: {e}")

        label_text = f" {label}" if label else ""
        if url:
            url_channel_id = self._studio_channel_id_from_url(url) or "unknown"
            url_base = url.split("#", 1)[0].split("?", 1)[0]
            logger.info(f"[STUDIO]{label_text} channel_id={channel_id} url={url_base} url_channel_id={url_channel_id}")
        else:
            logger.info(f"[STUDIO]{label_text} channel_id={channel_id} url=unknown")

    async def _verify_studio_inbox_clear(
        self,
        driver,
        channel_id: str,
        account_name: str,
        timeout_seconds: float,
    ) -> Optional[bool]:
        if not driver:
            logger.warning(f"[VERIFY] {account_name} inbox check skipped: no browser driver")
            return None

        from modules.infrastructure.dependency_launcher.src.dae_dependencies import STUDIO_FILTER
        base_inbox_url = f"https://studio.youtube.com/channel/{channel_id}/comments/inbox"
        target_url = f"{base_inbox_url}?filter={STUDIO_FILTER}"
        try:
            current_url = driver.current_url
        except Exception as e:
            logger.warning(f"[VERIFY] {account_name} inbox check skipped: browser session error ({e})")
            return None

        if not str(current_url or "").startswith(base_inbox_url):
            logger.info(f"[VERIFY] Navigating to {account_name} inbox for final check: {target_url}")
            try:
                driver.get(target_url)
            except Exception as e:
                logger.warning(f"[VERIFY] {account_name} inbox navigation failed: {e}")
                return None
            await asyncio.sleep(5)

        self._log_studio_context(channel_id, label=f"{account_name} verify", driver=driver)

        start_time = time.time()
        last_count = None
        did_refresh = False
        while (time.time() - start_time) < timeout_seconds:
            try:
                last_count = driver.execute_script(
                    "return document.querySelectorAll('ytcp-comment-thread').length"
                )
            except Exception as e:
                logger.warning(f"[VERIFY] {account_name} DOM count failed: {e}")
                return None

            if last_count and last_count > 0:
                logger.info(f"[VERIFY] {account_name} inbox NOT clear (threads={last_count})")
                return False

            try:
                oops_page = bool(driver.execute_script(
                    "const t=(document.body&&document.body.innerText)||'';"
                    "return t.includes('Oops') || t.includes(\"don't have permission\") || t.includes('You have been blocked');"
                ))
            except Exception:
                oops_page = False

            if oops_page:
                logger.warning(f"[VERIFY] {account_name} OOPS/permission page - cannot verify inbox")
                return None

            try:
                loading_state = bool(driver.execute_script(
                    "return !!(document.querySelector('ytcp-loading-paper') || "
                    "document.querySelector('paper-spinner-lite') || "
                    "document.querySelector('ytcp-progress-bar'));"
                ))
            except Exception:
                loading_state = False

            if loading_state:
                await asyncio.sleep(0.5)
                continue

            try:
                permission_error = bool(driver.execute_script(
                    "const t=(document.body&&document.body.innerText)||'';"
                    "return t.includes(\"don't have permission\") || t.includes('Oops, you don\\'t have permission');"
                ))
            except Exception:
                permission_error = False

            if permission_error:
                logger.warning(f"[VERIFY] {account_name} permission error page - cannot verify inbox")
                return None

            try:
                empty_state = bool(driver.execute_script(
                    "const emptySelectors = ["
                    "'ytcp-comments-empty-state',"
                    "'.empty-state-content',"
                    "'[data-empty-state]',"
                    "'.ytcp-comment-surface-empty',"
                    "'ytcp-comment-empty-state'"
                    "];"
                    "for (const sel of emptySelectors) {"
                    "  if (document.querySelector(sel)) return true;"
                    "}"
                    "const bodyText = (document.body && document.body.innerText) || '';"
                    "return bodyText.includes('No comments to respond to') || "
                    "bodyText.includes('All caught up') || "
                    "bodyText.includes('No new comments') || "
                    "bodyText.includes('Nothing to review');"
                ))
            except Exception:
                empty_state = False

            if empty_state:
                logger.info(f"[VERIFY] {account_name} inbox empty state confirmed")
                return True

            if last_count == 0 and not did_refresh and (time.time() - start_time) > (timeout_seconds * 0.5):
                logger.info(f"[VERIFY] {account_name} no threads + no empty state; refreshing inbox for recheck")
                try:
                    driver.refresh()
                    did_refresh = True
                except Exception as e:
                    logger.warning(f"[VERIFY] {account_name} refresh failed: {e}")
                    return None
                await asyncio.sleep(4)
                continue

            await asyncio.sleep(0.5)

        logger.warning(f"[VERIFY] {account_name} inbox verification timeout (last_count={last_count})")
        return None

    async def _reconnect_chrome_driver(self, chrome_port: int, max_retries: int = 3):
        """Reconnect to Chrome with retry logic. Launches Chrome if not running."""
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import launch_chrome

        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"[ROTATE] Chrome reconnect attempt {attempt}/{max_retries}...")

                chrome_ok, chrome_msg = launch_chrome()
                if not chrome_ok:
                    logger.warning(f"[ROTATE] Chrome auto-launch failed: {chrome_msg}")
                    if attempt < max_retries:
                        await asyncio.sleep(3)
                        continue
                    return None

                # Wait a bit for browser to fully initialize
                await asyncio.sleep(2)

                opts = Options()
                opts.add_experimental_option("debuggerAddress", f"127.0.0.1:{chrome_port}")
                driver = await asyncio.to_thread(webdriver.Chrome, options=opts)
                from modules.infrastructure.foundups_selenium.src.youtube_verification import install_youtube_verification_guard
                install_youtube_verification_guard(driver, chrome_port)

                # Verify connection works
                try:
                    await asyncio.to_thread(driver.execute_script, "return document.readyState")
                    logger.info(f"[ROTATE] ✅ Chrome reconnected successfully")
                    return driver
                except Exception as verify_err:
                    logger.warning(f"[ROTATE] Chrome connection verify failed: {verify_err}")
                    if attempt < max_retries:
                        await asyncio.sleep(3)
                        continue
                    return None

            except Exception as e:
                logger.warning(f"[ROTATE] Chrome reconnect attempt {attempt} failed: {e}")
                if attempt < max_retries:
                    await asyncio.sleep(3)
                    continue
                return None

        logger.error(f"[ROTATE] Chrome reconnect failed after {max_retries} attempts")
        return None

    async def _reconnect_edge_driver(self, edge_port: int, max_retries: int = 3):
        """Reconnect to Edge with retry logic. Launches Edge if not running."""
        from selenium import webdriver
        from selenium.webdriver.edge.options import Options as EdgeOptions
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import launch_edge

        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"[ROTATE] Edge reconnect attempt {attempt}/{max_retries}...")

                edge_ok, edge_msg = launch_edge()
                if not edge_ok:
                    logger.warning(f"[ROTATE] Edge auto-launch failed: {edge_msg}")
                    if attempt < max_retries:
                        await asyncio.sleep(3)
                        continue
                    return None

                # Wait a bit for browser to fully initialize
                await asyncio.sleep(2)

                edge_opts = EdgeOptions()
                edge_opts.add_experimental_option("debuggerAddress", f"127.0.0.1:{edge_port}")
                driver = await asyncio.to_thread(webdriver.Edge, options=edge_opts)
                from modules.infrastructure.foundups_selenium.src.youtube_verification import install_youtube_verification_guard
                install_youtube_verification_guard(driver, edge_port)

                # Verify connection works
                try:
                    await asyncio.to_thread(driver.execute_script, "return document.readyState")
                    logger.info(f"[ROTATE] ✅ Edge reconnected successfully")
                    return driver
                except Exception as verify_err:
                    logger.warning(f"[ROTATE] Edge connection verify failed: {verify_err}")
                    if attempt < max_retries:
                        await asyncio.sleep(3)
                        continue
                    return None

            except Exception as e:
                logger.warning(f"[ROTATE] Edge reconnect attempt {attempt} failed: {e}")
                if attempt < max_retries:
                    await asyncio.sleep(3)
                    continue
                return None

        logger.error(f"[ROTATE] Edge reconnect failed after {max_retries} attempts")
        return None
    
    def connect(self) -> bool:
        """
        Phase -1/0: Connect to YouTube - NO-QUOTA mode by default.
        Only use API tokens when we actually find a stream.
        AUTOMATICALLY REFRESHES TOKENS on startup to keep them fresh!

        Returns:
            Success status
        """
        logger.info("[NO-QUOTA] Starting in NO-QUOTA mode to preserve API tokens...")

        # TOKEN REFRESH DISABLED DURING STARTUP - Prevents blocking on OAuth
        # Token refresh should be done before starting the daemon using:
        # python modules/platform_integration/youtube_auth/scripts/auto_refresh_tokens.py
        logger.info("[IDEA] Token refresh happens on-demand when authentication is needed")
        logger.info("   To manually refresh: python modules/platform_integration/youtube_auth/scripts/auto_refresh_tokens.py")

        # Default to NO-QUOTA mode for stream searching
        # We'll only authenticate when we actually find a stream
        self.service = None
        self.credential_set = "NO-QUOTA"
        logger.info("[NO-QUOTA] Using web scraping for stream discovery")
        logger.info("[NO-QUOTA] Smart verification: NO-QUOTA first, API only for live/uncertain videos")
        logger.info("[NO-QUOTA] Maximum API preservation - API only when posting is possible")

        return True
    
    def find_livestream(self) -> Optional[Dict[str, Optional[str]]]:
        """
        Find active livestream on the channel.
        Delegates to StreamDiscoveryService (WSP 72: Module Independence).

        Returns:
            Stream metadata dict containing video_id, live_chat_id, channel_id, and channel_name, or None
        """
        # Lazy init StreamDiscoveryService
        if not self.stream_discovery_service:
            self.stream_discovery_service = StreamDiscoveryService(
                service=self.service,
                telemetry=self.telemetry,
                qwen_monitor=self.qwen_monitor,
                qwen_youtube=self.qwen_youtube,
                monitoring_context_class=self.MonitoringContext,
            )
            # Sync last stream ID for duplicate detection
            self.stream_discovery_service.set_last_stream_id(self._last_stream_id)

        # Delegate to service
        result = self.stream_discovery_service.find_livestream()

        # Sync state back from service
        if result:
            self._last_stream_id = result.get('video_id')
            self.current_stream_id = self.stream_discovery_service.get_current_stream_id()
            self.high_priority_pending = self.stream_discovery_service.high_priority_pending
            self.priority_reason = self.stream_discovery_service.priority_reason
            # Share stream_resolver for monitor_chat
            self.stream_resolver = self.stream_discovery_service.stream_resolver

        return result

    async def monitor_chat(self):
        """
        Phase 2: Autonomous chat monitoring and moderation.

        This is the main execution loop with intelligent throttling.
        Returns when stream ends/becomes inactive for seamless switching.
        """
        # Import the intelligent delay calculator and trigger
        # WSP 3 Phase 4: calculate_enhanced_delay moved to infrastructure/shared_utilities
        from modules.infrastructure.shared_utilities.delay_utils import DelayUtils
        delay_utils = DelayUtils()
        from modules.communication.livechat.src.stream_trigger import StreamTrigger, create_intelligent_delay
        
        # Initialize trigger mechanism
        trigger = StreamTrigger()
        trigger.create_trigger_instructions()
        
        # Keep looking for livestream until found
        retry_count = 0
        consecutive_failures = 0
        previous_delay = None
        quick_check_mode = False  # Flag for rapid checking after stream end
        
        while True:
            # Check for manual trigger
            if trigger.check_trigger():
                logger.info("[ALERT] Manual trigger detected! Checking for stream immediately...")
                consecutive_failures = 0  # Reset failures on manual trigger
                previous_delay = None
                trigger.reset()
            
            # Force fresh search if in quick check mode (after stream ended)
            if quick_check_mode:
                # Clear any cached data to ensure we find NEW streams
                if self.stream_resolver:
                    self.stream_resolver.clear_cache()
                    logger.info("[SEARCH] Quick check mode - cleared cache, searching for NEW stream")
            
            result = self.find_livestream()
            if result:
                # Reset counters on success
                retry_count = 0
                consecutive_failures = 0
                quick_check_mode = False  # Reset quick mode

                # Gate live chat handoff until the current inbox is cleared
                self._live_stream_pending = True
                if _env_truthy("YT_WAIT_FOR_INBOX_CLEAR", "true"):
                    await self._wait_for_inbox_clear()
                break
            
            # Calculate intelligent delay based on retries and failures
            if consecutive_failures > 0:
                # Exponential backoff for consecutive failures
                delay = min(60 * (2 ** (consecutive_failures - 1)), 1800)  # Max 30 mins
            else:
                # Normal retry interval
                delay = 300  # 5 minutes
            
            if not _env_truthy("YT_STREAM_RESOLVER_ENABLED", "true"):
                logger.debug(f"[SEARCH] Stream resolver DISABLED. Polling loop sleeping for {delay}s...")
            else:
                logger.info(f"[SEARCH] No live stream found. Retrying in {delay}s...")
            # Use trigger-aware delay for better idle behavior
            if quick_check_mode:
                priority_mode = getattr(self, 'high_priority_pending', False)
                base_step = 8 if priority_mode else 20
                max_quick = 24 if priority_mode else 45
                delay = min(max_quick, base_step * (consecutive_failures + 1))
                logger.info(f"[LIGHTNING] Quick check mode: Checking again in {delay}s for new stream")
            else:
                priority_mode = getattr(self, 'high_priority_pending', False)
                min_delay = 20.0 if priority_mode else 30.0
                max_delay = 120.0 if priority_mode else 600.0
                delay = create_intelligent_delay(
                    consecutive_failures=consecutive_failures,
                    previous_delay=previous_delay,
                    has_trigger=False,
                    min_delay=min_delay,
                    max_delay=max_delay
                )

                if priority_mode:
                    delay = min(delay, 90.0)
                    if self.priority_reason and consecutive_failures == 0:
                        logger.info(f"[BOT][AI] [QWEN-WATCH] {self.priority_reason}; tightening delay to {delay:.0f}s")
                else:
                    try:
                        from modules.infrastructure.shared_utilities.delay_utils import (
                            get_012_pacer,
                        )
                        sweep_cd = get_012_pacer().record_discovery_sweep(
                            found_live=False,
                            live_override=False,
                        )
                        cd_wait = float(sweep_cd.get("wait_sec") or 0.0)
                        if sweep_cd.get("on_break") and cd_wait > 0:
                            delay = max(delay, cd_wait)
                            logger.info(
                                "[012-COOLDOWN] 012 Digital Twin on %s break (%.1fm remaining, JST=%02d:00) — wakes immediately on StreamTrigger",
                                sweep_cd.get("reason") or "short",
                                delay / 60.0,
                                int(sweep_cd.get("tokyo_hour") or 0),
                            )
                        elif cd_wait > 0:
                            delay = delay + cd_wait
                            logger.info(
                                "[012-COOLDOWN] Added %.0fs 012 micro-pause jitter (next check in %.0fs)",
                                cd_wait,
                                delay,
                            )
                    except Exception as cd_exc:
                        logger.debug(f"[012-COOLDOWN] Sweep pacing fallback: {cd_exc}")

                # Show different messages based on delay length
                if delay < 60:
                    logger.info(f"[STREAM] No stream found. Checking again in {delay:.0f} seconds...")
                elif delay < 300:
                    logger.info(f"[IDLE] No stream found. Waiting {delay/60:.1f} minutes (adaptive idle)...")
                else:
                    logger.info(f"[IDLE] Idle mode: {delay/60:.1f} minutes (adaptive)")
            
            # Wait with intelligent delay, but check for triggers every 5 seconds
            elapsed = 0
            check_interval = 5  # Check for triggers every 5 seconds
            last_activity_check = 0  # Track when we last checked activity router
            
            while elapsed < delay:
                # Wait for shorter interval
                wait_time = min(check_interval, delay - elapsed)
                await asyncio.sleep(wait_time)
                elapsed += wait_time
                
                # Check for trigger during wait
                if trigger.check_trigger():
                    logger.info("[ALERT] Trigger activated! Checking for stream now...")
                    consecutive_failures = 0  # Reset on trigger
                    previous_delay = None
                    trigger.reset()
                    break
                
                # ACTIVITY ROUTER CHECK: Every 5 minutes, check for available work
                # This closes GAP 1/2 from the agentic orchestration analysis
                if elapsed - last_activity_check >= 300:
                    last_activity_check = elapsed
                    try:
                        router = get_activity_router()
                        decision = router.get_next_activity()
                        router.emit_work_check_breadcrumb(decision)
                        
                        # Log if non-idle work is available (informational only)
                        if decision.next_activity != ActivityType.IDLE:
                            logger.info(f"[ACTIVITY] Work available: {decision.next_activity.name} on {decision.browser}")
                            logger.info(f"[ACTIVITY] Reason: {decision.reason}")
                    except Exception as e:
                        logger.debug(f"[ACTIVITY] Router check failed: {e}")
            
            # Update counters
            retry_count += 1
            consecutive_failures += 1
            previous_delay = delay


            # HEALTH CHECK: Auto-restart comment engagement task if it crashed
            # 2026-01-30: The comment task can die from transient WebDriver errors,
            # network timeouts, or unhandled exceptions.  Without this watchdog,
            # commenting stops forever until the process is manually restarted.
            if self._comment_engagement_task and self._comment_engagement_task.done():
                # Retrieve and log the exception that killed the task
                try:
                    exc = self._comment_engagement_task.exception()
                    logger.error(f"[WATCHDOG] Comment engagement task CRASHED: {exc}", exc_info=exc)
                except (asyncio.CancelledError, asyncio.InvalidStateError):
                    logger.warning("[WATCHDOG] Comment engagement task ended (cancelled or invalid state)")

                # RESTART the task
                if self.studio_runner:
                    interval_minutes = int(os.getenv("COMMUNITY_ENGAGEMENT_INTERVAL_MINUTES", "10"))
                    exec_mode = os.getenv("COMMUNITY_EXEC_MODE", "subprocess")
                    startup_max = int(os.getenv("COMMUNITY_STARTUP_MAX_COMMENTS", "0"))
                    logger.info(f"[WATCHDOG] RESTARTING comment engagement task (interval={interval_minutes}m, mode={exec_mode})")
                    self._comment_engagement_task = asyncio.create_task(
                        self._comment_engagement_loop(
                            self.studio_runner,
                            max_comments=startup_max,
                            mode=exec_mode,
                            interval_minutes=interval_minutes,
                        )
                    )
                    logger.info("[WATCHDOG] Comment engagement task RESTARTED successfully")
                else:
                    logger.error("[WATCHDOG] Cannot restart comment engagement - no studio_runner available")

            # Phase 4H: ACCOUNT ROTATION FALLBACK
            # If no live stream found, switch account to process Studio comments for others
            if not result and _env_truthy("YT_ACCOUNT_ROTATION_ENABLED", "true"):
                logger.info("[ROTATE] No live streams found on any channel. Rotating Studio account...")
                try:
                    # Skip rotation while comment engagement is active
                    if self._comment_engagement_task and not self._comment_engagement_task.done():
                        logger.info("[ROTATE] Comment engagement active - skipping Studio account rotation")
                    else:
                        from modules.infrastructure.foundups_vision.src.studio_account_switcher import get_account_switcher
                        switcher = get_account_switcher()

                        skip_rotation = False
                        # If already on a Studio comments page, avoid rotating away
                        if _env_truthy("YT_STUDIO_LOCK_ON_COMMENTS", "true"):
                            if switcher._connect_to_chrome():
                                current_url = switcher.driver.current_url
                                if self._is_studio_comments_url(current_url):
                                    permission_error = False
                                    comment_count = 0
                                    try:
                                        permission_error = bool(switcher.driver.execute_script(
                                            "const t=(document.body&&document.body.innerText)||'';"
                                            "return t.includes(\"don't have permission\") || "
                                            "t.includes('Oops, you don\\'t have permission');"
                                        ))
                                    except Exception:
                                        permission_error = False

                                    # FIX 2026-02-06: Check if comments exist BEFORE allowing rotation
                                    # User requirement: "stay on commenting till they're all commented"
                                    if not permission_error:
                                        try:
                                            comment_count = switcher.driver.execute_script(
                                                "return document.querySelectorAll('ytcp-comment-thread').length || 0"
                                            ) or 0
                                        except Exception as dom_err:
                                            logger.debug(f"[ROTATE] DOM comment count failed: {dom_err}")
                                            comment_count = 0

                                    if permission_error:
                                        logger.warning("[ROTATE] Studio comments page shows permission error - allowing rotation")
                                    elif comment_count > 0:
                                        # FIX: Comments exist - DO NOT rotate, stay on this channel
                                        logger.info(f"[ROTATE] {comment_count} comments PENDING on current page - STAYING to process them")
                                        skip_rotation = True
                                    else:
                                        logger.info(f"[ROTATE] Studio comments page clear (0 comments) - allowing rotation")
                        if skip_rotation:
                            continue

                        # Channels to rotate through (names matching StudioAccountSwitcher list, registry-driven)
                        rotation_accounts = []
                        for key in get_rotation_order(role="comments"):
                            ch = get_channel_by_key(key)
                            if ch and ch.get("name"):
                                rotation_accounts.append(ch["name"])
                        if not rotation_accounts:
                            rotation_accounts = ["Move2Japan", "UnDaoDu", "FoundUps", "antifaFM"]
                        self.current_studio_channel_index = (self.current_studio_channel_index + 1) % len(rotation_accounts)
                        target_account = rotation_accounts[self.current_studio_channel_index]

                        logger.info(f"[ROTATE] Switching Studio account to: {target_account} (Index {self.current_studio_channel_index})")
                        switch_result = await switcher.switch_to_account(target_account)

                        if switch_result.get("success"):
                            logger.info(f"[ROTATE] ✅ Successfully switched to {target_account}")

                            # Restart comment engagement for the new account
                            if self.studio_runner:
                                # Kill existing task if any
                                await self.terminate_comment_engagement()

                                target_channel_id = switch_result.get("channel_id")
                                exec_mode = os.getenv("COMMUNITY_EXEC_MODE", "subprocess")
                                startup_max = int(os.getenv("COMMUNITY_STARTUP_MAX_COMMENTS", "0"))

                                logger.info(f"[ROTATE] Starting comment engagement for {target_account} ({target_channel_id})...")
                                self._comment_engagement_task = asyncio.create_task(
                                    self._run_comment_engagement(self.studio_runner, target_channel_id, video_id=None, max_comments=startup_max, mode=exec_mode)
                                )
                        else:
                            logger.warning(f"[ROTATE] ⚠️ Account switch failed: {switch_result.get('error')}")

                except Exception as e:
                    error_str = str(e)
                    logger.error(f"[ROTATE] ❌ Account rotation error: {error_str}")

                    # Session recovery: if session died, reset driver and retry once
                    if _is_session_error(error_str):
                        logger.warning("[ROTATE] Session error detected - attempting recovery...")
                        try:
                            from modules.infrastructure.foundups_vision.src.studio_account_switcher import get_account_switcher
                            # Reset the switcher's driver to force reconnect
                            switcher = get_account_switcher()
                            switcher.driver = None

                            # Attempt reconnect
                            if switcher._connect_to_chrome():
                                logger.info("[ROTATE] Chrome reconnected - retrying account switch")
                                switch_result = await switcher.switch_to_account(target_account)
                                if switch_result.get("success"):
                                    logger.info(f"[ROTATE] ✅ Recovery successful - switched to {target_account}")
                                else:
                                    logger.warning(f"[ROTATE] Recovery switch failed: {switch_result.get('error')}")
                            else:
                                logger.error("[ROTATE] Chrome reconnect failed - session unrecoverable")
                        except Exception as recovery_err:
                            logger.error(f"[ROTATE] Recovery attempt failed: {recovery_err}")

        # Normalize result into dict (resolve_stream can return a tuple in some branches)
        if isinstance(result, tuple):
            # Tuple format: (video_id, chat_id)
            video_id, chat_id = (result + (None, None))[:2] if isinstance(result, tuple) else (None, None)
            result = {
                'video_id': video_id,
                'live_chat_id': chat_id,
                'channel_id': None,
                'channel_name': 'Unknown (tuple)'
            }

        stream_info = result or {}
        video_id = stream_info.get('video_id')
        live_chat_id = stream_info.get('live_chat_id')
        channel_id = stream_info.get('channel_id') or os.getenv('MOVE2JAPAN_CHANNEL_ID', 'UC-LSSlOZwpGIRIYihaz8zCw')
        channel_name = stream_info.get('channel_name') or 'Default Channel'

        # Set current_video_id for heartbeat tracking (fixes "Stream: None" issue)
        self.current_video_id = video_id
        logger.info(f"[FLOW-TRACE] Set current_video_id={video_id}")

        # Now that we found a stream, try to authenticate for full functionality
        # Authenticate FIRST, then get chat_id with API
        if not self.service and video_id:
            logger.info("[AUTH] Stream found! Attempting authentication for chat interaction...")
            try:
                # Function-local import (WSP coordination: avoid touching the
                # module-level import block another change may also edit).
                from modules.platform_integration.youtube_auth.src.youtube_auth import (
                    OAuthReauthRequiredError,
                )
                force_set_raw = os.getenv("YT_FORCE_CREDENTIAL_SET", "").strip()
                token_index = None
                if force_set_raw:
                    try:
                        token_index = int(force_set_raw)
                        if token_index <= 0:
                            token_index = None
                            logger.warning(f"[AUTH] Invalid YT_FORCE_CREDENTIAL_SET={force_set_raw}; using auto-rotation")
                        else:
                            logger.info(f"[AUTH] Forcing credential set {token_index} (YT_FORCE_CREDENTIAL_SET)")
                    except ValueError:
                        logger.warning(f"[AUTH] Invalid YT_FORCE_CREDENTIAL_SET={force_set_raw}; using auto-rotation")
                if token_index is None:
                    pinned_set = resolve_channel_credential_set(
                        channel_name=channel_name,
                        channel_id=channel_id,
                    )
                    if pinned_set:
                        token_index = pinned_set
                        logger.info(f"[AUTH] Pinning credential set {token_index} for channel {channel_name}")
                service = get_authenticated_service(token_index=token_index) if token_index else get_authenticated_service()
                if service:
                    self.service = create_monitored_service(service)
                    self.credential_set = getattr(service, '_credential_set', None)
                    # WSP 97: Truth signaling - distinguish real auth from fallback
                    if self.credential_set and self.credential_set != "Unknown":
                        logger.info(f"[OK] Authenticated with credential set {self.credential_set}")
                    else:
                        logger.warning(f"[FALLBACK] Using no-auth service (OAuth failed) - read-only operations only")

                    # Now try to get the chat_id with authenticated service
                    if not live_chat_id:
                        logger.info("[SEARCH] Getting chat ID with authenticated service...")
                        # Update existing resolver's service instead of creating new instance (prevents rapid init loop)
                        if self.stream_resolver:
                            self.stream_resolver.service = self.service
                        else:
                            self.stream_resolver = StreamResolver(self.service)
                        target_channel_id = channel_id or os.getenv('MOVE2JAPAN_CHANNEL_ID', 'UC-LSSlOZwpGIRIYihaz8zCw')
                        auth_result = self.stream_resolver.resolve_stream(target_channel_id)
                        if auth_result and len(auth_result) > 1:
                            resolved_video_id = auth_result[0]
                            if resolved_video_id and resolved_video_id != video_id:
                                logger.info(f"[API] Resolved stream {resolved_video_id} (replacing {video_id})")
                                video_id = resolved_video_id
                                stream_info['video_id'] = video_id
                            live_chat_id = auth_result[1]
                            stream_info['live_chat_id'] = live_chat_id
                            logger.info(f"[OK] Got chat ID with API: {live_chat_id[:20]}...")
                        else:
                            logger.warning("[WARN] Could not get chat ID even with API")
                            _nq = getattr(self.stream_resolver, "no_quota_checker", None)
                            if _nq is not None and hasattr(_nq, "record_false_live_video") and video_id:
                                try:
                                    _nq.record_false_live_video(video_id, target_channel_id)
                                except Exception:
                                    pass
            except OAuthReauthRequiredError as reauth_err:
                # Pinned credential set is dead (invalid_grant). Do NOT silently
                # authenticate via another account/set and do NOT log
                # "[OK] Authenticated". Surface the exact operator reauth command
                # with the Chrome/Edge hint so 012 can fix the pinned account.
                logger.critical(
                    f"[AUTH] Pinned credential set {reauth_err.set_id} requires "
                    f"re-authorization (invalid_grant) - NO silent fallback. "
                    f"Operator action: {reauth_err.operator_action} "
                    f"(Set 1 -> Chrome for UnDaoDu/Move2Japan, "
                    f"Set 10 -> Edge for FoundUps/antifaFM)"
                )
                logger.info("[NO-QUOTA] Continuing in NO-QUOTA mode (view-only)")
            except Exception as e:
                logger.warning(f"[WARN] Authentication failed: {e}")
                logger.info("[NO-QUOTA] Continuing in NO-QUOTA mode (view-only)")

        # WRE Monitor: Track stream transition completion
        if hasattr(self, 'wre_monitor') and self.wre_monitor:
            if self._last_stream_id and self.transition_start:
                transition_time = time.time() - self.transition_start
                self.wre_monitor.track_stream_transition(self._last_stream_id, video_id, transition_time)
            self._last_stream_id = video_id
            self.transition_start = time.time()

        # Create LiveChatCore instance
        self.livechat = LiveChatCore(
            youtube_service=self.service,
            video_id=video_id,
            live_chat_id=live_chat_id,
            channel_name=channel_name,
            channel_id=channel_id
        )

        # Initialize LiveChatCore (THIS TRIGGERS SOCIAL MEDIA POSTS!)
        logger.info("[ROCKET] Initializing LiveChatCore (includes social media posting)...")
        await self.livechat.initialize()

        # Phase 3: Initialize (or update) Community Monitor for YouTube comments
        # Phase 3P: Build channel rotation list for 24/7 processing
        channels_override = os.getenv("YT_CHANNELS_TO_CHECK", "").strip()
        if channels_override:
            all_channels = [ch.strip() for ch in channels_override.split(",") if ch.strip()]
        else:
            all_channels = get_channel_ids(role="comments")
        all_channels = [ch for ch in all_channels if ch]  # Filter empty strings

        try:
            from .community_monitor import get_community_monitor
            self.community_monitor = get_community_monitor(
                channel_id=channel_id,
                chat_sender=self.livechat,  # For posting announcements
                telemetry_store=self.telemetry,  # For tracking stats
                all_channels=all_channels  # Phase 3P: Channel rotation list
            )
            logger.info(f"[COMMUNITY] Monitor initialized for {len(all_channels)} channels (24/7 rotation)")

            # Phase 3R (2025-12-24): Set live stream priority for comment processing
            # CRITICAL: Commenting follows live chat (not round-robin rotation)
            if self.community_monitor and video_id:
                self.community_monitor.set_live_priority(channel_id, video_id)
                logger.info(f"[COMMUNITY] 🎯 Live priority set for comment processing")
                logger.info(f"[COMMUNITY]   Channel: {channel_id}")
                logger.info(f"[COMMUNITY]   Video: {video_id}")
        except Exception as e:
            logger.warning(f"[COMMUNITY] Failed to initialize monitor: {e}")
            self.community_monitor = None

        # Phase 4: Comment engagement is DISABLED during live chat
        # User requirement: "Once on live chat, do NOT return to comments"
        # Comment engagement runs ONLY at startup, before first stream found

        # Start monitoring
        logger.info("="*60)
        logger.info("MONITORING CHAT - WSP-COMPLIANT ARCHITECTURE")
        logger.info("="*60)

        await self._run_confirmed_live_chat()

    def _get_confirmed_live_channel(self) -> Optional[str]:
        """Session-scoped exclusion, also held while matching work is settling."""
        return getattr(self, "_confirmed_live_channel_id", None)

    async def _run_confirmed_live_chat(self):
        """Delegate session lifetime while retaining identity on this DAE."""
        return await run_confirmed_live_chat(self)


    async def terminate_comment_engagement(self, for_live_handoff: bool = False):
        """Settle one confirmed channel, or cancel/await the full supervisor by default."""
        if for_live_handoff:
            channel_id = self._get_confirmed_live_channel()
            if not channel_id:
                raise RuntimeError("Live handoff requires confirmed session identity")
            coordinator = getattr(self, "multi_channel_coordinator", None)
            if coordinator:
                await coordinator.settle_channel(channel_id)
            for supervisor in tuple(getattr(self, "_rotation_supervisors", {}).values()):
                await supervisor.settle_channel(channel_id)
            return

        task = self._comment_engagement_task
        if task and not task.done():
            task.cancel()
            cancelled = await _await_owned_completion(task)
            if not task.cancelled():
                task.result()
            self._comment_engagement_task = None
            if cancelled:
                raise asyncio.CancelledError
        elif task:
            self._comment_engagement_task = None

    async def _wait_for_inbox_clear(self):
        """
        Wait until the current Studio inbox is cleared before switching to live chat.

        This prevents account rotation or live chat takeover from interrupting
        a partially processed comments backlog.
        
        FIX (2025-12-31): Changed default from 0 (infinite) to 60 seconds.
        With UNLIMITED comment mode having 2-hour timeout, 0 would block live chat forever.
        """
        # FIX: Default to 60 seconds instead of 0 (infinite) to prevent blocking live chat forever
        timeout_seconds = int(os.getenv("YT_INBOX_CLEAR_TIMEOUT", "60"))
        start_time = time.time()

        logger.info(f"[LOCK] Live stream detected - waiting for inbox clear (timeout: {timeout_seconds}s)")

        # When a live stream is detected, ensure Edge channels (FoundUps → antifaFM) have
        # at least been ATTEMPTED once before handing off to live chat. Otherwise we can switch
        # to live chat immediately (no active channel set yet) and starve those channels.
        # WSP 50: never assume 'no active channel' means work is complete.
        required_edge_channels = []
        try:
            required_edge_channels = [
                str(channel.get("id", "")).strip()
                for channel in group_channels_by_browser(role="comments").get("edge", [])
                if channel.get("id")
            ]
        except Exception:
            required_edge_channels = []

        while True:
            # If engagement is still running, wait it out.
            if self._comment_engagement_task and not self._comment_engagement_task.done():
                await asyncio.sleep(5)
            else:
                if self._comments_halted():
                    logger.warning('[LOCK] Comments halted; settled comment task yields to live handoff without inbox-clear evidence')
                    return
                channel_id = self._comment_engagement_active_channel
                status = self._comment_engagement_status.get(channel_id or "", {})

                if channel_id and status.get("all_processed"):
                    logger.info(f"[LOCK] Inbox clear for channel {channel_id} - continuing to live chat")
                    return

                if not channel_id:
                    if not getattr(self, "studio_runner", None):
                        logger.warning("[LOCK] Comment engagement runner unavailable; proceeding to live chat")
                        return
                    # If we have required Edge channels, wait until we have at least one status update
                    # for each (attempted), or until timeout.
                    if required_edge_channels:
                        missing = [c for c in required_edge_channels if c not in self._comment_engagement_status]
                        if missing:
                            if timeout_seconds and (time.time() - start_time) > timeout_seconds:
                                logger.warning("[LOCK] Inbox-clear wait timed out; proceeding to live chat")
                                return
                            logger.info(
                                "[LOCK] No active channel yet; waiting for Edge comment attempt(s) before live chat. missing=%s",
                                missing,
                            )
                            await asyncio.sleep(5)
                            continue
                    logger.warning("[LOCK] No active channel for inbox-clear check; proceeding to live chat")
                    return

                if not self.studio_runner:
                    logger.warning("[LOCK] Comment engagement runner unavailable; proceeding to live chat")
                    return

                logger.info(f"[LOCK] Inbox not clear for {channel_id}; re-running comment engagement")
                exec_mode = os.getenv("COMMUNITY_EXEC_MODE", "subprocess")
                startup_max = int(os.getenv("COMMUNITY_STARTUP_MAX_COMMENTS", "0"))
                self._comment_engagement_task = asyncio.create_task(
                    self._run_comment_engagement(
                        self.studio_runner,
                        channel_id,
                        video_id=None,
                        max_comments=startup_max,
                        mode=exec_mode,
                    )
                )
                await asyncio.sleep(5)

            if timeout_seconds and (time.time() - start_time) > timeout_seconds:
                logger.warning("[LOCK] Inbox-clear wait timed out; proceeding to live chat")
                return

    def _comments_halted(self, result=None):
        """Retain this DAE's typed halt until settlement and a fresh owner."""
        from modules.communication.livechat.src.automation_gates import comment_stop_result, comments_exit_code, QUALITY_REASONS
        receipt = getattr(self, '_comments_halt_receipt', None) or comment_stop_result()
        if comments_exit_code(result) and not receipt:
            reason = result.get('quality_halt_reason')
            receipt = {'state': 'halted', 'all_processed': False,
                'halted_for_comments_stop': True,
                'halted_for_reply_quality': result.get('halted_for_reply_quality') is True,
                'quality_stop_persisted': result.get('quality_stop_persisted') is True,
                'quality_halt_reason': reason if isinstance(reason, str) and reason in QUALITY_REASONS else 'comments_halted_child',
                'stats': {'all_processed': False}}
        if receipt:
            self._comments_halt_receipt = receipt
        return receipt

    async def _run_comment_engagement(
        self,
        runner,
        channel_id: str,
        video_id: str,
        max_comments: int,
        mode: str
    ):
        """
        Run comment engagement with pluggable execution strategy.

        Sprint 1+2: Execution modes (subprocess|thread|inproc)
        - subprocess: Safest (SIGKILL guarantee), default
        - thread: Fast startup (<500ms), acceptable risk
        - inproc: Debug only (blocks event loop)

        This method is launched as an async task and does not block main DAE.
        """
        halted = self._comments_halted()
        if halted:
            self._comment_engagement_status[channel_id] = dict(halted, updated_at=time.time())
            return
        logger.info(f"[DAEMON][CARDIOVASCULAR] 🎬 _run_comment_engagement STARTED")
        logger.info(f"[DAEMON][CARDIOVASCULAR]   Channel: {channel_id}")
        logger.info(f"[DAEMON][CARDIOVASCULAR]   Video ID: {video_id}")
        logger.info(f"[DAEMON][CARDIOVASCULAR]   Max comments: {max_comments}")
        logger.info(f"[DAEMON][CARDIOVASCULAR]   Mode: {mode}")

        self._comment_engagement_active_channel = channel_id

        try:
            result = await dispatch_comment_engagement(
                self, runner, channel_id, video_id, max_comments, mode,
                group_channels_by_browser(role="comments"))
            logger.info(f"[DAEMON][CARDIOVASCULAR] ✅ runner.run_engagement() returned!")

            # A confirmed handoff is deferred work, not completed engagement.
            if result and result.get("deferred"):
                return
            result = result or {}
            halted = self._comments_halted(result)
            if halted:
                self._comment_engagement_status[channel_id] = dict(halted, updated_at=time.time())
                return
            stats = result.get('stats', {})
            error = result.get('error')

            self._comment_engagement_status[channel_id] = {
                "all_processed": bool(stats.get("all_processed", False)),
                "stats": stats,
                "error": error,
                "updated_at": time.time(),
            }

            if error:
                logger.error(f"[COMMUNITY] Engagement failed ({mode}): {error}")
                logger.error(f"[COMMUNITY] Stats: {stats}")
            else:
                logger.info(f"[COMMUNITY] Engagement complete ({mode}): {stats}")

        except Exception as e:
            logger.error(f"[COMMUNITY] Engagement exception ({mode}): {e}", exc_info=True)
            self._comment_engagement_status[channel_id] = {
                "all_processed": False,
                "stats": {},
                "error": str(e),
                "updated_at": time.time(),
            }

    async def _detect_current_channel_id(self, driver) -> Optional[str]:
        """
        Robustly detect the current channel ID from the browser state.
        Tries script execution first (most reliable), then improved regex.
        """
        if not driver:
            return None
            
        # 1. Try script execution (Internal YouTube config)
        try:
            channel_id = driver.execute_script(
                "return (window.yt && window.yt.config_ && window.yt.config_.CHANNEL_ID) || "
                "(window.ytcfg && typeof window.ytcfg.get === 'function' && window.ytcfg.get('CHANNEL_ID')) || "
                "null;"
            )
            if channel_id:
                logger.debug(f"[DETECT] Found channel ID via script: {channel_id}")
                return channel_id
        except Exception as e:
            logger.debug(f"[DETECT] Script detection failed: {e}")

        # 2. Try improved URL regex
        try:
            url = driver.current_url
            if not url:
                return None
                
            # Pattern 1: /channel/CHANNEL_ID/...
            match = re.search(r"studio\.youtube\.com/channel/([^/?#]+)", url)
            if match:
                return match.group(1)
                
            # Pattern 2: /video/VIDEO_ID/comments?d=CHANNEL_ID (sometimes present)
            # Pattern 3: Main site channel URLs
            match = re.search(r"youtube\.com/channel/([^/?#]+)", url)
            if match:
                return match.group(1)
        except Exception as e:
            logger.debug(f"[DETECT] URL detection failed: {e}")

        return None

    # NOTE: _studio_channel_id_from_url is defined at class top as @staticmethod (line 161-166)
    # This duplicate instance method was removed 2025-12-29 - was causing:
    # "missing 1 required positional argument: 'url'" when called via cls from @classmethod
    # Use _detect_current_channel_id(driver) for robust channel detection instead.

    async def _comment_engagement_loop(
        self,
        runner,
        max_comments: int,
        mode: str,
        interval_minutes: int = 10
    ):
        """
        INDEPENDENT comment engagement loop - runs regardless of stream state.

        Architecture (2026-01-30 Refactor — Per-Browser Parallel Loops):
        - Launches TWO independent loops: one for Chrome, one for Edge
        - Each browser cycles: Comments → Scheduling → Sleep independently
        - Chrome does NOT block Edge (and vice versa)
        - Phase 3 scheduling runs immediately after THAT browser's comments finish

        Previous architecture (2025-12-30 → 2026-01-29):
        - Single loop: Phase 1 (ALL comments) → Phase 3 (ALL scheduling) → sleep
        - Problem: Phase 1 blocked Phase 3 for up to 1 hour (UNLIMITED comments)

        Args:
            runner: EngagementRunner instance
            max_comments: Max comments per channel (0=UNLIMITED)
            mode: Execution mode (subprocess/thread/inproc)
            interval_minutes: Minutes between engagement cycles (default: 10)
        """
        logger.info("=" * 70)
        logger.info("[COMMENT-LOOP] PER-BROWSER PARALLEL ENGAGEMENT LOOPS STARTING")
        logger.info(f"[COMMENT-LOOP] Interval: {interval_minutes} minutes | Mode: {mode}")
        logger.info(f"[COMMENT-LOOP] Max per channel: {max_comments if max_comments > 0 else 'UNLIMITED'}")
        logger.info("[COMMENT-LOOP] Architecture: Each browser runs Comments ? Scheduling independently")
        groups = group_channels_by_browser(role="comments")
        chrome_names = [ch.get("name") or ch.get("key") for ch in groups.get("chrome", [])]
        edge_names = [ch.get("name") or ch.get("key") for ch in groups.get("edge", [])]
        chrome_desc = ", ".join(chrome_names) if chrome_names else "(none)"
        edge_desc = ", ".join(edge_names) if edge_names else "(none)"
        logger.info(f"[COMMENT-LOOP]   Chrome (9222): {chrome_desc}  -> schedule -> sleep")
        logger.info(f"[COMMENT-LOOP]   Edge   (9223): {edge_desc} -> schedule -> sleep")
        logger.info("[COMMENT-LOOP] Neither browser blocks the other")
        logger.info("=" * 70)

        # TOP-LEVEL RESILIENCE with INDEPENDENT LOOP SUPERVISION
        # 2026-01-30: Each browser loop is supervised independently.
        # If Chrome crashes, Edge keeps running (and vice versa).
        # Previously asyncio.gather() would cancel the healthy loop
        # when the other crashed — this was a critical bug.
        try:
            await self._ensure_multi_channel_coordinator(runner, mode)
        except Exception as e:
            logger.error(f"[COMMENT-LOOP] Coordinator init FAILED: {e}", exc_info=True)
            logger.info("[COMMENT-LOOP] Retrying coordinator init in 30s...")
            await asyncio.sleep(30)
            # Retry once more before giving up
            await self._ensure_multi_channel_coordinator(runner, mode)

        # Supervisor: manages both browser loops independently
        _browser_tasks: dict = {}  # {"chrome": Task, "edge": Task}
        _RESTART_DELAY = 30
        _HEALTH_CHECK_INTERVAL = 60  # seconds between health checks

        # 2026-02-01: Per-browser locks prevent Phase 1 (comments) and Phase 3
        # (scheduling) from touching the same browser simultaneously.
        # The thread leak from asyncio.to_thread can't be interrupted, but the
        # lock ensures the next cycle waits until the leaked thread releases.
        _browser_locks: dict = {
            "chrome": asyncio.Lock(),
            "edge": asyncio.Lock(),
        }
        self._browser_locks = _browser_locks
        # Stop events: set when Phase 3 times out so the scheduler thread
        # knows to stop touching the browser ASAP.
        _scheduler_stop_events: dict = {
            "chrome": threading.Event(),
            "edge": threading.Event(),
        }

        def _set_loop_state(b: str, st: str, reason: Optional[str] = None) -> None:
            recorder = getattr(self, "_record_browser_loop_state", None)
            if callable(recorder):
                recorder(b, st, reason)
                return
            states = getattr(self, "_browser_loop_states", None)
            if not isinstance(states, dict):
                states = {}
                self._browser_loop_states = states
            entry = {"state": st, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
            if reason:
                entry["reason"] = reason
            states[b] = entry

        def _create_browser_task(browser_name: str) -> asyncio.Task:
            """Create a browser engagement task."""
            task = asyncio.create_task(
                self._browser_engagement_loop(
                    browser_name=browser_name,
                    runner=runner,
                    max_comments=max_comments,
                    mode=mode,
                    interval_minutes=interval_minutes,
                    browser_lock=_browser_locks[browser_name],
                    scheduler_stop_event=_scheduler_stop_events[browser_name],
                ),
                name=f"engagement-{browser_name}",
            )
            _set_loop_state(browser_name, "running")
            def _on_browser_done(done_task, b=browser_name):
                if done_task.cancelled():
                    return
                exc = done_task.exception()
                if exc is not None:
                    _set_loop_state(b, "crashed", type(exc).__name__)
                elif isinstance(done_task.result(), dict) and done_task.result().get("status") == "operator_handoff_required":
                    _set_loop_state(b, "operator_handoff_required", "loop_handoff_required")
            task.add_done_callback(_on_browser_done)
            logger.info(f"[SUPERVISOR] {browser_name.upper()} loop task CREATED")
            return task

        # Launch process verification schema audit before starting browser loops
        if hasattr(self, "_execute_video_lab_daily_feeder_phase"):
            try:
                from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
                    run_dae_process_schema_audit,
                )
                _schema_report = await asyncio.to_thread(run_dae_process_schema_audit, probe_ports=True)
                _verdicts = {
                    k: bool(v.get("ok"))
                    for k, v in (_schema_report.get("schemas") or {}).items()
                    if isinstance(v, dict)
                }
                logger.info(
                    "[DAEMON-SCHEMA] Boot verification ok=%s schemas=%s",
                    _schema_report.get("ok"),
                    _verdicts,
                )
            except Exception as _schema_err:
                logger.debug("[DAEMON-SCHEMA] Boot verification skipped: %s", _schema_err)

        # Launch both loops
        for _browser in ("chrome", "edge"):
            _browser_tasks[_browser] = _create_browser_task(_browser)

        # Supervision loop: monitor both tasks, auto-rectify safe stalls, restart individually on failure
        while True:
            try:
                await asyncio.sleep(_HEALTH_CHECK_INTERVAL)

                # ACTIVITY CHECK: Should we yield for live stream? (GAP 1/2 fix)
                try:
                    router = get_activity_router()
                    interrupt = router.should_interrupt_for_higher_priority(ActivityType.COMMENT_ENGAGEMENT)
                    if interrupt and interrupt.next_activity == ActivityType.LIVE_CHAT:
                        logger.info("[SUPERVISOR] Live stream detected! Comment loops will yield at next cycle.")
                        # Emit breadcrumb for observability
                        router.emit_work_check_breadcrumb(interrupt)
                        # Note: We don't cancel tasks here - they will yield naturally
                        # when the orchestrator switches to live chat mode
                except Exception as _router_err:
                    logger.debug(f"[SUPERVISOR] Activity check skipped: {_router_err}")

                for _browser in ("chrome", "edge"):

                    _task = _browser_tasks.get(_browser)
                    if (_task is not None and _task.done() and not _task.cancelled()
                            and _task.exception() is None
                            and _task.result() == {'status': 'operator_handoff_required'}):
                        # An intentional editor handoff is not a crashed worker.
                        # When running inside AutoModeratorDAE, inspect for safe machine stalls
                        # (Oops Brand-Account mismatch / clean catalog) while preserving real 012 drafts.
                        _rectify_fn = getattr(self, "_try_rectify_stalled_browser", None)
                        if not callable(_rectify_fn) or not await _rectify_fn(_browser):
                            continue
                    if _task is None or _task.done():
                        _tag = _browser.upper()
                        # Log what happened
                        if _task is not None:
                            try:
                                _exc = _task.exception()
                                if _exc:
                                    logger.error(
                                        f"[SUPERVISOR] {_tag} loop CRASHED: {_exc}",
                                        exc_info=_exc,
                                    )
                                else:
                                    logger.warning(f"[SUPERVISOR] {_tag} loop EXITED without error")
                            except (asyncio.CancelledError, asyncio.InvalidStateError):
                                logger.warning(f"[SUPERVISOR] {_tag} loop was cancelled")

                        # Restart just this browser's loop
                        logger.info(f"[SUPERVISOR] Restarting {_tag} loop in {_RESTART_DELAY}s...")
                        await asyncio.sleep(_RESTART_DELAY)

                        # Re-init coordinator if needed
                        try:
                            await self._ensure_multi_channel_coordinator(runner, mode)
                        except Exception as _coord_err:
                            logger.error(f"[SUPERVISOR] Coordinator re-init failed: {_coord_err}")

                        _browser_tasks[_browser] = _create_browser_task(_browser)

            except asyncio.CancelledError:
                logger.info("[SUPERVISOR] Supervisor CANCELLED — shutting down browser loops")
                await cancel_browser_tasks(_browser_tasks)
                raise
            except Exception as _sup_err:
                logger.error(f"[SUPERVISOR] Health check error: {_sup_err}", exc_info=True)
                await asyncio.sleep(10)

    async def _try_rectify_stalled_browser(self, browser_name: str) -> bool:
        """Auto-rectify safe machine Studio stalls with escalating backoff and 3-strike circuit breaker (YT-DAE-S22)."""
        from modules.communication.livechat.src.ooda_activity_signal import (
            should_live_chat_defer_studio,
        )
        stop_fn = lambda: should_live_chat_defer_studio(
            browser_name,
            live_stream_pending=bool(getattr(self, "_live_stream_pending", False)),
            live_chat_active=bool(getattr(self, "_live_chat_active", False)),
            confirmed_live_channel_id=self._get_confirmed_live_channel() if hasattr(self, "_get_confirmed_live_channel") else None,
        )
        if stop_fn():
            return False
        tag = browser_name.upper()
        now_ts = time.time()
        backoff_map = getattr(self, "_rectify_backoff_state", None)
        if not isinstance(backoff_map, dict):
            backoff_map = {}
            self._rectify_backoff_state = backoff_map
        entry = backoff_map.get(browser_name)
        if not isinstance(entry, dict):
            entry = {"consecutive": 0, "cooldown_until": 0.0, "last_rectified_at": 0.0}
            backoff_map[browser_name] = entry
        cooldown_remaining = float(entry.get("cooldown_until", 0.0)) - now_ts
        if cooldown_remaining > 0:
            logger.info(
                f"[DAEMON-RECTIFY] {tag} cooling down ({cooldown_remaining:.0f}s remaining, "
                f"strikes={entry.get('consecutive', 0)}) — skipping browser retry"
            )
            return False
        try:
            relapse_window = max(60.0, float(os.getenv("YT_RECTIFY_RELAPSE_WINDOW_SEC", "900")))
        except ValueError:
            relapse_window = 900.0
        try:
            max_strikes = max(1, int(os.getenv("YT_RECTIFY_MAX_CONSECUTIVE", "3")))
        except ValueError:
            max_strikes = 3
        locks = getattr(self, "_browser_locks", None)
        lock = locks.get(browser_name) if isinstance(locks, dict) else None
        try:
            from modules.communication.livechat.src.studio_stall import rectify_safe_studio_stall
            if lock is not None:
                async with lock:
                    rect = await asyncio.to_thread(rectify_safe_studio_stall, browser_name, should_stop=stop_fn)
            else:
                rect = await asyncio.to_thread(rectify_safe_studio_stall, browser_name, should_stop=stop_fn)
        except Exception as rect_exc:
            rect = {"rectified": False, "reason": f"supervisor_error:{type(rect_exc).__name__}"}
        if not isinstance(rect, dict) or rect.get("rectified") is not True:
            reason = (rect or {}).get("reason", "unverified") if isinstance(rect, dict) else "unverified"
            recorder = getattr(self, "_record_browser_loop_state", None)
            if callable(recorder):
                recorder(browser_name, "operator_handoff_required", reason)
            else:
                states = getattr(self, "_browser_loop_states", None)
                if not isinstance(states, dict):
                    states = {}
                    self._browser_loop_states = states
                states[browser_name] = {
                    "state": "operator_handoff_required",
                    "reason": reason,
                    "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                }
            logger.info(f"[DAEMON-RECTIFY] {tag} hold retained ({reason})")
            return False
        last_rect = float(entry.get("last_rectified_at", 0.0))
        jitter_bp = random.randint(8500, 11500)
        rect_action = None
        try:
            from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
                RECTIFY_CIRCUIT_TRIPPED,
                evaluate_rectify_stall_live,
            )
            rect_action, strikes, cd_delta_ms = evaluate_rectify_stall_live(
                live_defer=False,
                is_safe_stall=True,
                now_ms=int(now_ts * 1000),
                last_rectified_ms=int(last_rect * 1000) if last_rect > 0 else 0,
                cooldown_until_ms=0,
                prev_strikes=int(entry.get("consecutive", 0)),
                relapse_window_ms=int(relapse_window * 1000),
                max_strikes=max_strikes,
                jitter_bp=jitter_bp,
            )
            entry["consecutive"] = strikes
            entry["last_rectified_at"] = now_ts
            cooldown = cd_delta_ms / 1000.0
            entry["cooldown_until"] = now_ts + cooldown
            if rect_action == RECTIFY_CIRCUIT_TRIPPED:
                logger.warning(
                    f"[DAEMON-RECTIFY] {tag} circuit breaker TRIPPED after {strikes} consecutive stalls "
                    f"— holding {cooldown/60:.0f}m (no browser retries)"
                )
                return False
        except Exception:
            if last_rect > 0 and (now_ts - last_rect) <= relapse_window:
                entry["consecutive"] = int(entry.get("consecutive", 0)) + 1
            else:
                entry["consecutive"] = 1
            entry["last_rectified_at"] = now_ts
            strikes = entry["consecutive"]
            if strikes >= max_strikes:
                cooldown = 3600.0 * (jitter_bp / 10000.0)
                entry["cooldown_until"] = now_ts + cooldown
                logger.warning(
                    f"[DAEMON-RECTIFY] {tag} circuit breaker TRIPPED after {strikes} consecutive stalls "
                    f"— holding {cooldown/60:.0f}m (no browser retries)"
                )
                return False
            base_cd = 300.0 if strikes == 1 else 900.0
            entry["cooldown_until"] = now_ts + base_cd * (jitter_bp / 10000.0)
        holds = getattr(self, "_index_editor_holds", None)
        if isinstance(holds, dict):
            holds.pop(browser_name, None)
        hb = getattr(self, "heartbeat_service", None)
        if hb is not None and hasattr(hb, "record_fix_applied"):
            hb.record_fix_applied(browser_name, str(rect.get("action") or "rectified"))
        logger.warning(
            f"[DAEMON-RECTIFY] {tag} stall auto-rectified ({rect.get('action')}, strike={strikes}/{max_strikes}) "
            f"-> restarting browser spool"
        )
        return True

    async def _ensure_multi_channel_coordinator(self, runner, mode: str):
        """Lazy-init MultiChannelCoordinator with DAE callbacks (called once)."""
        if not self.multi_channel_coordinator:
            self.multi_channel_coordinator = MultiChannelCoordinator(
                log_studio_context=self._log_studio_context,
                verify_studio_inbox_clear=self._verify_studio_inbox_clear,
                reconnect_chrome_driver=self._reconnect_chrome_driver,
                reconnect_edge_driver=self._reconnect_edge_driver,
                detect_current_channel_id=self._detect_current_channel_id,
                update_engagement_status=lambda cid, status: self._comment_engagement_status.update({cid: status}),
                set_active_channel=lambda cid: setattr(self, '_comment_engagement_active_channel', cid),
                is_live_stream_pending=lambda: self._live_stream_pending,
                get_confirmed_live_channel=self._get_confirmed_live_channel,
            )

    def _record_browser_loop_state(self, browser_name: str, state: str, reason: Optional[str] = None) -> None:
        if not hasattr(self, "_browser_loop_states"):
            self._browser_loop_states = {}
        entry: Dict[str, Any] = {"state": state, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if reason:
            entry["reason"] = reason
        self._browser_loop_states[browser_name] = entry

    async def _browser_engagement_loop(
        self,
        browser_name: str,
        runner,
        max_comments: int,
        mode: str,
        interval_minutes: int = 10,
        browser_lock: asyncio.Lock = None,
        scheduler_stop_event: threading.Event = None,
    ):
        """
        Per-browser engagement loop: Scheduling → Indexing → Comments → Sleep.

        2026-01-30: Each browser independently cycles through its own channels.
        Chrome and Edge run in parallel — neither blocks the other.

        2026-02-01: Added browser_lock (asyncio.Lock) and scheduler_stop_event
        (threading.Event) to prevent Phase 1 / Phase 3 contention. The lock
        ensures only one phase touches the browser at a time. The stop_event
        tells a leaked scheduler thread to stop driving the browser.

        Args:
            browser_name: "chrome" or "edge"
            runner: EngagementRunner instance
            max_comments: Max comments per channel (0=UNLIMITED)
            mode: Execution mode
            interval_minutes: Minutes between cycles
            browser_lock: asyncio.Lock preventing concurrent browser access
            scheduler_stop_event: threading.Event to signal scheduler thread to stop
        """
        tag = browser_name.upper()
        from modules.communication.livechat.src.studio_stall import report_schedule_stall, report_stall, schedule_receipts
        from .studio_stall import begin_studio, finish_studio
        stall_episodes = {}
        cycle_count = 0
        interval_seconds = interval_minutes * 60

        logger.info(f"[{tag}-LOOP] Browser loop STARTED — cycling Scheduling → Indexing → Comments every {interval_minutes} min")

        while True:
            try:
                try:
                    from modules.infrastructure.shared_utilities.delay_utils import (
                        get_012_pacer,
                    )
                    _live_override = bool(
                        getattr(self, "_live_stream_pending", False)
                        or getattr(self, "_live_chat_active", False)
                    )
                    _on_012_brk, _brk_rem, _brk_reason = get_012_pacer().get_active_cooldown(
                        live_override=_live_override
                    )
                    if _on_012_brk and _brk_rem > 0:
                        self._record_browser_loop_state(
                            browser_name, "o12_cooldown", reason=str(_brk_reason or "short")
                        )
                        _chunk = min(_brk_rem, 120.0)
                        logger.info(
                            f"[{tag}-LOOP] [012-COOLDOWN] 012 Digital Twin on {_brk_reason} break "
                            f"({_brk_rem/60:.1f}m remaining) — resting {tag} Studio browser ({_chunk:.0f}s slice)"
                        )
                        await asyncio.sleep(_chunk)
                        continue
                except Exception as _cd_err:
                    logger.debug(f"[{tag}-LOOP] [012-COOLDOWN] Check fallback: {_cd_err}")

                cycle_count += 1
                cycle_start = time.time()
                logger.info("")
                logger.info("=" * 60)
                logger.info(f"[{tag}-LOOP] CYCLE #{cycle_count} STARTING")
                logger.info(f"[{tag}-LOOP]   Shorts scheduling: {'ENABLED' if self._shorts_scheduler_available else 'UNAVAILABLE'}")
                logger.info("=" * 60)

                comments_processed = 0
                ran_comments_first = _env_truthy("YT_WSP15_COMMENTS_FIRST", "false")

                async def _execute_phase1_comments() -> int:
                    p1_hdr = "PHASE 1"
                    p1_start = time.time()
                    p1_timeout = int(os.getenv("COMMUNITY_PHASE1_TIMEOUT", "5400"))
                    p1_processed = 0
                    c_enabled = os.getenv("YT_COMMENTS_ENABLED", "true").lower() in ("1", "true", "yes")
                    logger.info(f"[{tag}-LOOP] {p1_hdr}: YT_COMMENTS_ENABLED={c_enabled}")
                    try:
                        from modules.communication.livechat.src.breadcrumb_telemetry import get_breadcrumb_telemetry
                        telemetry = get_breadcrumb_telemetry()
                        telemetry.store_breadcrumb(
                            source_dae="comment_engagement",
                            event_type="comment_engagement_active",
                            message=f"{tag} comment engagement starting cycle #{cycle_count}",
                            phase="COMMENT-ENGAGEMENT",
                            metadata={"browser": browser_name, "cycle": cycle_count},
                        )
                    except Exception:
                        pass

                    use_rot_sup = _env_truthy("YT_USE_ROTATION_SUPERVISOR", "false")
                    rot_result = None
                    if self._comments_halted():
                        logger.warning(f"[{tag}-LOOP] {p1_hdr} HALTED: comments require explicit recovery")
                    elif not c_enabled:
                        logger.info(f"[{tag}-LOOP] {p1_hdr} SKIPPED: comments disabled via YT_COMMENTS_ENABLED=false")
                    elif use_rot_sup:
                        logger.info(f"[{tag}-LOOP] {p1_hdr}: Using RotationSupervisor (stall detection ENABLED)")
                        try:
                            supervisor = RotationSupervisor(
                                browser=browser_name,
                                heartbeat_timeout=float(os.getenv("YT_ROTATION_HEARTBEAT_TIMEOUT", "60")),
                                task_timeout=float(os.getenv("YT_ROTATION_TASK_TIMEOUT", "300")),
                                get_confirmed_live_channel=self._get_confirmed_live_channel,
                            )
                            rot_result = await run_owned_rotation(
                                self, supervisor, browser_name, max_comments, RotationOperation.COMMENTS
                            )
                            p1_processed = rot_result.total_comments
                            if rot_result.halted:
                                self._comments_halted({'halted_for_comments_stop': True})
                            if rot_result.failed_channels and not rot_result.halted:
                                report_stall(stall_episodes, browser_name, "comments", "worker_failed", reason="rotation_channel_failed")
                            elif not rot_result.halted and not rot_result.deferred_channels:
                                stall_episodes.pop("comments", None)
                        except Exception as e:
                            if not self._comments_halted():
                                report_stall(stall_episodes, browser_name, "comments", "worker_failed", reason="rotation_supervisor_failed")
                            logger.error(f"[{tag}-LOOP] {p1_hdr} RotationSupervisor error: {e}", exc_info=True)
                            p1_processed = 0
                    else:
                        if browser_lock:
                            logger.info(f"[{tag}-LOOP] {p1_hdr}: Acquiring browser lock...")
                            await browser_lock.acquire()
                            logger.info(f"[{tag}-LOOP] {p1_hdr}: Browser lock ACQUIRED")
                        try:
                            logger.info(f"[{tag}-LOOP] {p1_hdr}: COMMENT ENGAGEMENT starting (timeout={p1_timeout}s)...")
                            try:
                                p1_processed = await asyncio.wait_for(
                                    self.multi_channel_coordinator.run_browser_engagement(
                                        browser=browser_name,
                                        runner=runner,
                                        max_comments=max_comments,
                                        mode=mode,
                                    ),
                                    timeout=p1_timeout,
                                )
                                if self.multi_channel_coordinator._comments_halt():
                                    self._comments_halted(self.multi_channel_coordinator._comments_halt_receipt)
                            except asyncio.TimeoutError:
                                report_stall(stall_episodes, browser_name, "comments", "timeout")
                                logger.error(f"[{tag}-LOOP] {p1_hdr} TIMEOUT after {p1_timeout}s — skipping to next phase")
                            else:
                                stall_episodes.pop("comments", None)
                        finally:
                            if browser_lock and browser_lock.locked():
                                browser_lock.release()
                                logger.debug(f"[{tag}-LOOP] {p1_hdr}: Browser lock RELEASED")
                    p1_elapsed = time.time() - p1_start
                    if self._comments_halted():
                        logger.warning(f"[{tag}-LOOP] {p1_hdr}: COMMENT ENGAGEMENT halted ({p1_elapsed:.1f}s)")
                    elif "comments" not in stall_episodes and c_enabled and not (
                        use_rot_sup and rot_result is not None and rot_result.deferred_channels
                    ):
                        logger.info(f"[{tag}-LOOP] {p1_hdr}: COMMENT ENGAGEMENT complete ({p1_elapsed:.1f}s, {p1_processed} comments)")
                        try:
                            activity_router = get_activity_router()
                            activity_router.signal_activity_complete(
                                ActivityType.COMMENT_ENGAGEMENT,
                                metadata={"cycle": cycle_count, "browser": browser_name, "comments": p1_processed},
                            )
                        except Exception as e:
                            logger.debug(f"[{tag}-LOOP] [ACTIVITY-ROUTER] Signal failed: {e}")
                    return p1_processed

                if ran_comments_first:
                    comments_processed = await _execute_phase1_comments()

                # ============================================
                # PHASE 3: SHORTS SCHEDULING (this browser only)
                # ============================================
                phase3_start = time.time()
                shorts_enabled = os.getenv("YT_SHORTS_SCHEDULING_ENABLED", "true").lower() in ("1", "true", "yes")
                scheduled_count = 0
                error_count = 0
                results = None
                schedule_settled = not shorts_enabled
                repeated_block = False
                pending_count = 0

                logger.info(f"[{tag}-LOOP] PHASE 3: SHORTS SCHEDULING")
                logger.info(f"[{tag}-LOOP]   Enabled: {shorts_enabled} | Module: {self._shorts_scheduler_available}")

                if not shorts_enabled:
                    logger.info(f"[{tag}-LOOP] PHASE 3 SKIPPED: disabled")
                elif not self._shorts_scheduler_available:
                    logger.warning(f"[{tag}-LOOP] PHASE 3 SKIPPED: module unavailable")
                else:
                    # 2026-02-01: Acquire browser lock for Phase 3 to prevent
                    # contention if next cycle's Phase 1 starts while this is running.
                    if browser_lock:
                        logger.info(f"[{tag}-LOOP] PHASE 3: Acquiring browser lock...")
                        await browser_lock.acquire()
                        logger.info(f"[{tag}-LOOP] PHASE 3: Browser lock ACQUIRED")

                    # Clear stop event at start (fresh for this cycle)
                    if scheduler_stop_event:
                        scheduler_stop_event.clear()

                    schedule_activity = begin_studio(self, browser_name, "scheduling", scheduler_stop_event)
                    scheduler_stop_event = schedule_activity.stop
                    try:
                        from modules.platform_integration.youtube_shorts_scheduler.scripts.launch import run_multi_channel_scheduler
                        max_shorts = int(os.getenv("YT_SHORTS_PER_CYCLE", "9999"))

                        phase3_timeout = int(os.getenv("YT_SHORTS_PHASE3_TIMEOUT", "3600"))  # 60 min default
                        manifest_queue = getattr(self, 'operator_manifest_queue', None)
                        stream_requests = (manifest_queue.get_pending_stream_schedule_requests()
                                           if manifest_queue is not None else [])
                        logger.info(f"[{tag}-LOOP] Running scheduler for {browser_name} (max {max_shorts}/ch, timeout={phase3_timeout}s)...")

                        # run_multi_channel_scheduler uses asyncio.run() internally,
                        # so it must run in a thread to avoid nested event loop.
                        # HARDENED: timeout prevents infinite hang on browser stall.
                        # 2026-02-01: stop_event lets us tell the thread to stop
                        # if the timeout fires (threads can't be interrupted directly).
                        request_worker = None
                        try:
                            if stream_requests:
                                request_worker = asyncio.create_task(asyncio.to_thread(
                                    run_multi_channel_scheduler, browser=browser_name,
                                    mode="schedule", max_per_channel=max_shorts,
                                    stop_event=scheduler_stop_event,
                                    stream_schedule_requests=stream_requests,
                                ))
                                results = await asyncio.wait_for(asyncio.shield(request_worker), timeout=phase3_timeout)
                            else:
                                request_worker = asyncio.create_task(asyncio.to_thread(
                                    run_multi_channel_scheduler, browser=browser_name,
                                    mode="schedule", max_per_channel=max_shorts,
                                    stop_event=scheduler_stop_event,
                                ))
                                results = await asyncio.wait_for(asyncio.shield(request_worker), timeout=phase3_timeout)
                        except asyncio.TimeoutError:
                            report_stall(stall_episodes, browser_name, "scheduling", "timeout")
                            logger.error(f"[{tag}-LOOP] PHASE 3 TIMEOUT after {phase3_timeout}s")
                            # Signal the owned thread and wait for it to settle below.
                            if scheduler_stop_event:
                                scheduler_stop_event.set()
                                logger.warning(f"[{tag}-LOOP] PHASE 3: Stop signal SENT to scheduler thread")
                            results = None
                        except asyncio.CancelledError:
                            if request_worker is not None:
                                if scheduler_stop_event:
                                    scheduler_stop_event.set()
                            raise
                        finally:
                            if request_worker is not None:
                                if not request_worker.done() and scheduler_stop_event:
                                    scheduler_stop_event.set()
                                # Existing settlement owner retains the browser
                                # lock even through repeated cancellation.
                                if await _await_owned_completion(request_worker):
                                    raise asyncio.CancelledError()
                                if stream_requests and not request_worker.cancelled():
                                    if request_worker.exception() is not None:
                                        results = {'operator_handoff_required': True}
                                    elif results is None:
                                        results = request_worker.result()

                        channels = results.get("channels") if isinstance(results, dict) else None
                        schedule_settled = (bool(channels) and isinstance(channels, dict) and not stream_requests
                                            and not any(results.get(k) for k in ("error", "operator_handoff_required",
                                                "aborted_by_stop_signal", "abort", "not_attempted_channels")))
                        submitted_count = pending_count = 0
                        for row in channels.values() if isinstance(channels, dict) else ():
                            if not isinstance(row, dict):
                                schedule_settled = False
                                continue
                            sent, saved = schedule_receipts(row)
                            submitted_count += len(sent)
                            scheduled_count += len(saved)
                            pending_count += len((sent | set(row.get("reserved_ids") or [])) - saved)
                            error_count += row.get("total_errors", 0)
                            confirmed = (
                                (saved and row.get("status") == "verified" and row.get("saved_state_verified") is True)
                                or (
                                    not sent
                                    and row.get("status") == "pipe_target_met"
                                    and row.get("saved_state_verified") is True
                                )
                            )
                            empty = (
                                (not sent and not row.get("scheduled") and not row.get("total_scheduled")
                                 and row.get("status") == "no_eligible_candidates"
                                 and (row.get("unlisted_inventory") or {}).get("complete") is True
                                 and row["unlisted_inventory"].get("remaining") == 0)
                                or (
                                    not sent
                                    and not row.get("total_scheduled")
                                    and row.get("skipped_reason") in {"no_unlisted_recent", "complete_channel_timeout"}
                                    and row.get("prior_empty_pass_settled") is True
                                )
                                or (
                                    not sent
                                    and not row.get("total_scheduled")
                                    and row.get("total_errors", 0) == 0
                                    and row.get("reason") in {"long_form_calendar_unqualified", "no_unlisted_uploads", "no_unlisted_shorts"}
                                )
                            )
                            if (not row.get("channel_id") or row.get("channel_id") != row.get("requested_channel_id")
                                    or row.get("error") or row.get("errors") or row.get("hold_reason")
                                    or row.get("editor_hold") or not (confirmed or empty)):
                                schedule_settled = False
                        phase3_elapsed = time.time() - phase3_start
                        schedule_settled = schedule_settled and not error_count and not pending_count
                        if schedule_settled:
                            stall_episodes.pop("scheduling", None)
                        elif not stream_requests and not (isinstance(results, dict) and results.get("aborted_by_stop_signal")):
                            repeated_block = report_schedule_stall(
                                stall_episodes, browser_name, "submission_readback_pending" if pending_count else "blocked_or_failed",
                                results, submitted=submitted_count, verified=scheduled_count)
                        logger.info("[%s-LOOP] Scheduling verified=%s submitted=%s pending=%s errors=%s",
                                    tag, scheduled_count, submitted_count, pending_count, error_count)

                        # Update DAE-level tracking (thread-safe: only one browser writes at a time per its own loop)
                        self._shorts_total_cycles += 1
                        self._shorts_total_scheduled += scheduled_count
                        self._shorts_last_cycle_result = {
                            "timestamp": datetime.now().isoformat(),
                            "cycle": cycle_count,
                            "browser": browser_name,
                            "total_scheduled": scheduled_count,
                            "total_errors": error_count,
                            "elapsed_seconds": phase3_elapsed,
                        }

                        if schedule_settled:
                            try:
                                get_activity_router().signal_activity_complete(
                                    ActivityType.SHORTS_SCHEDULING,
                                    metadata={"total_scheduled": scheduled_count, "browser": browser_name}
                                )
                            except Exception:
                                pass

                    except ImportError as ie:
                        logger.warning(f"[{tag}-LOOP] IMPORT FAILED: {ie}")
                    except Exception as e:
                        repeated_block = report_stall(stall_episodes, browser_name, "scheduling", "worker_failed")
                        logger.error(f"[{tag}-LOOP] PHASE 3 CRASHED: {e}", exc_info=True)
                    finally:
                        finish_studio(self, schedule_activity)
                        # 2026-02-01: ALWAYS release browser lock after Phase 3
                        if browser_lock and browser_lock.locked():
                            browser_lock.release()
                            logger.debug(f"[{tag}-LOOP] PHASE 3: Browser lock RELEASED")
                    if schedule_activity.inspected:
                        return {"status": "operator_handoff_required"}

                if isinstance(results, dict) and results.get('operator_handoff_required') is True:
                    logger.warning(f"[{tag}-LOOP] Stream scheduling owner settled; awaiting operator review")
                    return {'status': 'operator_handoff_required'}

                # ============================================
                if pending_count or (repeated_block and not scheduled_count):
                    logger.warning("[%s-LOOP] Same schedule failure without progress. Local review pending", tag)
                    return {"status": "operator_handoff_required"}

                # PHASE 2: VIDEO INDEXING (per-browser, optional)
                # 2026-06-18 (EDGE_LOOP_INDEXING_PHASE1): Run for WHICHEVER
                # browser drives this loop, not Chrome-only. The Chrome-only
                # gate left Edge channels (FoundUps/antifaFM, port 9223) never
                # indexed by the loop. run_video_indexing_cycle already filters
                # channels by the browser param (WSP 84 reuse), so passing
                # browser_name="edge" indexes FoundUps/antifaFM, "chrome" still
                # indexes Move2Japan/UnDaoDu. Same YT_VIDEO_INDEXING_ENABLED gate.
                # ============================================
                if not schedule_settled:
                    await asyncio.sleep(max(1, interval_seconds))
                    continue
                if os.getenv("YT_VIDEO_INDEXING_ENABLED", "false").lower() in ("1", "true", "yes"):
                    stop_indexing = threading.Event()
                    index_activity = begin_studio(self, browser_name, "indexing", stop_indexing)
                    try:
                        from modules.ai_intelligence.video_indexer.src.studio_ask_indexer import run_video_indexing_cycle
                        logger.info(f"[{tag}-LOOP] PHASE 2: VIDEO INDEXING starting...")
                        index_result = await run_video_indexing_cycle(browser=browser_name)
                        from modules.communication.livechat.src.studio_stall import index_failure
                        failure = index_failure(index_result)
                        if failure:
                            reason, channel = failure
                            repeated = report_stall(stall_episodes, browser_name, "indexing", "worker_failed",
                                                    reason=reason, channel=channel)
                            if repeated and not (isinstance(index_result, dict) and index_result.get("total_indexed")):
                                return {"status": "operator_handoff_required"}
                        elif not index_result.get("deferred") and index_result.get("skipped") is not True:
                            stall_episodes.pop("indexing", None)
                            try:
                                activity_router = get_activity_router()
                                activity_router.signal_activity_complete(
                                    ActivityType.VIDEO_INDEXING,
                                    metadata={"method": "studio_ask_indexer", "browser": browser_name}
                                )
                            except Exception:
                                pass
                    except ImportError:
                        logger.debug(f"[{tag}-LOOP] Video indexer not available")
                    except Exception as e:
                        report_stall(stall_episodes, browser_name, "indexing", "worker_failed")
                        logger.warning(f"[{tag}-LOOP] Video indexing failed: {e}")
                    finally:
                        finish_studio(self, index_activity)
                    if index_activity.inspected:
                        return {"status": "operator_handoff_required"}

                # ============================================
                # PHASE 1: COMMENT ENGAGEMENT (this browser only; skipped if already executed at P0 top of cycle)
                # ============================================
                if not ran_comments_first:
                    comments_processed = await _execute_phase1_comments()

                # ============================================
                # PHASE 2.5: VIDEO CREATION LAB DAILY FEEDER (per-browser, DAE auto-governed)
                # ============================================
                video_lab_enabled = os.getenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "false").strip().lower() in ("1", "true", "yes", "on", "auto")
                video_lab_minted = 0
                video_lab_scheduled = 0
                if video_lab_enabled and hasattr(self, "_execute_video_lab_daily_feeder_phase"):
                    video_lab_summary = await self._execute_video_lab_daily_feeder_phase(
                        browser_name=browser_name,
                        browser_lock=browser_lock,
                        cycle_count=cycle_count,
                    )
                    video_lab_minted = int(video_lab_summary.get("minted") or 0)
                    video_lab_scheduled = int(video_lab_summary.get("scheduled") or 0)
                if video_lab_scheduled > 0:
                    scheduled_count += video_lab_scheduled
                    self._shorts_total_scheduled += video_lab_scheduled

                # ============================================
                # PHASE 4: LINKEDIN FEED ENGAGEMENT (Edge only)
                # 2026-03-10: Trigger LinkedIn after YouTube tasks complete
                # antifaFM completion triggers LinkedIn feed commenting
                # ============================================
                linkedin_enabled = os.getenv("LN_FEED_ENGAGEMENT_ENABLED", "false").lower() in ("1", "true", "yes")
                linkedin_engaged = 0

                if browser_name == "edge" and linkedin_enabled:
                    phase4_start = time.time()
                    logger.info(f"[{tag}-LOOP] PHASE 4: LINKEDIN FEED ENGAGEMENT starting...")
                    try:
                        from modules.platform_integration.linkedin_agent.skillz.linkedin_feed_engagement.executor import execute_skill
                        ln_params = {
                            "mode": os.getenv("LN_FEED_MODE", "like_reply"),
                            "max_posts": os.getenv("LN_FEED_MAX_POSTS", "10"),
                            "max_engagements": os.getenv("LN_FEED_MAX_ENGAGEMENTS", "3"),
                            "dry_run": os.getenv("LN_FEED_DRY_RUN", "false"),
                            "agentic": os.getenv("LN_FEED_AGENTIC", "true"),
                        }
                        result = await execute_skill(ln_params)
                        linkedin_engaged = 1 if result.get("success") else 0
                        phase4_elapsed = time.time() - phase4_start
                        logger.info(f"[{tag}-LOOP] PHASE 4: LINKEDIN complete ({phase4_elapsed:.1f}s) success={result.get('success')}")

                        # Signal LinkedIn completion for activity routing
                        try:
                            activity_router = get_activity_router()
                            activity_router.signal_activity_complete(
                                ActivityType.LINKEDIN_ENGAGEMENT if hasattr(ActivityType, 'LINKEDIN_ENGAGEMENT') else ActivityType.COMMENT_ENGAGEMENT,
                                metadata={"cycle": cycle_count, "browser": browser_name, "linkedin_success": linkedin_engaged}
                            )
                        except Exception:
                            pass
                    except ImportError as ie:
                        logger.warning(f"[{tag}-LOOP] PHASE 4 IMPORT FAILED: {ie}")
                    except Exception as e:
                        logger.error(f"[{tag}-LOOP] PHASE 4 LINKEDIN CRASHED: {e}", exc_info=True)
                elif browser_name == "edge" and not linkedin_enabled:
                    logger.info(f"[{tag}-LOOP] PHASE 4 SKIPPED: LN_FEED_ENGAGEMENT_ENABLED=false")

                # ============================================
                # CYCLE SUMMARY + IDLE DETECTION
                # ============================================
                total_cycle_elapsed = time.time() - cycle_start
                is_idle = (
                    comments_processed == 0
                    and scheduled_count == 0
                    and video_lab_minted == 0
                    and error_count == 0
                )

                logger.info("")
                logger.info("-" * 50)
                logger.info(f"[{tag}-LOOP] CYCLE #{cycle_count} COMPLETE ({total_cycle_elapsed:.1f}s)")
                logger.info(
                    f"[{tag}-LOOP]   Comments: {comments_processed} | Scheduled: {scheduled_count} "
                    f"| VideoLab: {video_lab_minted} | Errors: {error_count}"
                )
                logger.info(f"[{tag}-LOOP]   Lifetime: {self._shorts_total_cycles} scheduling cycles, {self._shorts_total_scheduled} total videos")

                # Push status to Discord for 012 visibility
                try:
                    from .discord_status_pusher import push_cycle_complete
                    push_cycle_complete(browser_name, cycle_count, comments_processed, scheduled_count)
                except ImportError:
                    pass

                # 2026-02-01: IDLE DETECTION — if this browser did zero work,
                # signal activity router so orchestration layer can assign work.
                if is_idle:
                    logger.info(f"[{tag}-LOOP] [IDLE-DETECT] Browser {tag} is IDLE — 0 comments, 0 scheduled")
                    try:
                        activity_router = get_activity_router()
                        activity_router.signal_activity_complete(
                            ActivityType.COMMENT_ENGAGEMENT,
                            metadata={
                                "cycle": cycle_count,
                                "browser": browser_name,
                                "idle": True,
                                "comments": 0,
                                "scheduled": 0,
                            }
                        )
                    except Exception as idle_err:
                        logger.debug(f"[{tag}-LOOP] [IDLE-DETECT] Router signal failed: {idle_err}")

                    # Push idle status to Discord
                    try:
                        from .discord_status_pusher import push_idle
                        push_idle(browser_name)
                    except ImportError:
                        pass

                    # YT-DAE-S22: Lengthen idle backoff with human jitter instead of spinning faster when idle.
                    _idle_map = getattr(self, "_browser_idle_streaks", None)
                    if not isinstance(_idle_map, dict):
                        _idle_map = {}
                        self._browser_idle_streaks = _idle_map
                    _idle_streak = int(_idle_map.get(browser_name, 0)) + 1
                    _idle_map[browser_name] = _idle_streak
                    _idle_mult = 1.25 if _idle_streak == 1 else (1.75 if _idle_streak == 2 else 2.5)
                    try:
                        _idle_max = max(float(interval_seconds), float(os.getenv("YT_IDLE_MAX_SLEEP_SEC", "2700")))
                    except ValueError:
                        _idle_max = max(float(interval_seconds), 2700.0)
                    try:
                        from modules.infrastructure.shared_utilities.delay_utils import (
                            sample_012_bounded_delay,
                        )
                        _idle_jitter = sample_012_bounded_delay(0.82, 1.28, skew_alpha=2.1, skew_beta=3.0)
                    except Exception:
                        _idle_jitter = random.uniform(0.8, 1.2)
                    idle_sleep = min(float(interval_seconds) * _idle_mult, _idle_max) * _idle_jitter
                    logger.info(f"[{tag}-LOOP] [IDLE-DETECT] Escalating human sleep: {idle_sleep:.0f}s (streak={_idle_streak})")
                    logger.info("-" * 50)
                    await asyncio.sleep(idle_sleep)
                else:
                    _idle_map = getattr(self, "_browser_idle_streaks", None)
                    if isinstance(_idle_map, dict):
                        _idle_map[browser_name] = 0
                    if error_count == 0:
                        _bk_map = getattr(self, "_rectify_backoff_state", None)
                        if isinstance(_bk_map, dict) and browser_name in _bk_map:
                            _bk_map[browser_name]["consecutive"] = 0
                    # Fire WRE youtube skill triggers before sleeping
                    if self._skill_trigger:
                        try:
                            results = await self._skill_trigger.fire_pending_skills(
                                extra_context={"browser": browser_name, "cycle": cycle_count},
                            )
                            if results:
                                ok = sum(1 for r in results if r.get("success"))
                                logger.info(f"[{tag}-LOOP] [WRE-TRIGGER] {ok}/{len(results)} skills fired")
                        except Exception as skill_exc:
                            logger.debug(f"[{tag}-LOOP] [WRE-TRIGGER] Skill fire error: {skill_exc}")

                    try:
                        from modules.infrastructure.shared_utilities.delay_utils import (
                            get_012_pacer,
                            sample_012_bounded_delay,
                        )
                        _active_jitter = sample_012_bounded_delay(0.85, 1.35, skew_alpha=2.2, skew_beta=3.1)
                        _active_sleep = float(interval_seconds) * _active_jitter
                        _pacer = get_012_pacer()
                        _on_brk, _rem_brk, _rsn = _pacer.get_active_cooldown(
                            live_override=bool(
                                getattr(self, "_live_stream_pending", False)
                                or getattr(self, "_live_chat_active", False)
                            )
                        )
                        if (not _on_brk) and int(comments_processed or 0) == 0:
                            _roll = _pacer.roll_session_cooldown(
                                units_in_session=1,
                                live_override=bool(
                                    getattr(self, "_live_stream_pending", False)
                                    or getattr(self, "_live_chat_active", False)
                                ),
                                allow_micro_pause=True,
                            )
                            if _roll.get("on_break") and float(_roll.get("wait_sec") or 0.0) > 0:
                                _active_sleep = max(_active_sleep, min(float(_roll["wait_sec"]), 120.0))
                                logger.info(
                                    f"[{tag}-LOOP] [012-COOLDOWN] Triggered {_roll.get('reason')} break "
                                    f"({float(_roll['wait_sec'])/60:.1f}m total)"
                                )
                            elif float(_roll.get("wait_sec") or 0.0) > 0:
                                _active_sleep += float(_roll["wait_sec"])
                    except Exception:
                        _active_sleep = float(interval_seconds) * random.uniform(0.85, 1.25)
                    logger.info(f"[{tag}-LOOP] Sleeping {_active_sleep/60:.1f} minutes (012 jittered) before next cycle...")
                    logger.info("-" * 50)
                    # Wait before next cycle
                    await asyncio.sleep(_active_sleep)

            except asyncio.CancelledError:
                logger.info(f"[{tag}-LOOP] Loop CANCELLED after {cycle_count} cycles")
                raise
            except Exception as e:
                logger.error(f"[{tag}-LOOP] Cycle #{cycle_count} EXCEPTION: {e}", exc_info=True)
                # Wait before retry on error
                await asyncio.sleep(60)

    async def _execute_video_lab_daily_feeder_phase(
        self,
        *,
        browser_name: str,
        browser_lock: Optional[asyncio.Lock] = None,
        cycle_count: int = 0,
    ) -> dict:
        """Run per-browser WSP 15 goal-gated Video Creation Lab daily mint, Studio upload & scheduling."""
        tag = browser_name.upper()
        try:
            from modules.communication.livechat.src.automation_gates import stop_active
            from modules.communication.livechat.src.ooda_activity_signal import (
                should_live_chat_defer_studio,
            )
            from modules.platform_integration.youtube_shorts_scheduler.src.video_lab_daily_feeder import (
                feeder_runtime_enabled,
                run_daily_feeder_cycle,
            )
        except ImportError as ie:
            logger.debug(f"[{tag}-LOOP] [VIDEO-LAB] Feeder unavailable: {ie}")
            return {"status": "unavailable", "minted": 0, "uploaded": 0, "scheduled": 0}

        if not feeder_runtime_enabled():
            return {"status": "disabled", "minted": 0, "uploaded": 0, "scheduled": 0}

        def _should_defer(*, in_worker: bool = False) -> bool:
            if stop_active("scheduling") or stop_active("global"):
                return True
            q = getattr(self, "operator_command_queue", None) or getattr(self, "_operator_command_queue", None)
            if q is not None and callable(getattr(q, "studio_handoff", None)):
                handoff = q.studio_handoff(browser_name)
                if handoff is not None and (not in_worker or handoff.get("reason") != "operator_edit"):
                    return True
            live_cid = self._get_confirmed_live_channel() if hasattr(self, "_get_confirmed_live_channel") else None
            return should_live_chat_defer_studio(
                browser_name,
                live_stream_pending=bool(getattr(self, "_live_stream_pending", False)),
                live_chat_active=bool(getattr(self, "_live_chat_active", False)),
                confirmed_live_channel_id=live_cid,
            )

        if _should_defer():
            logger.info(f"[{tag}-LOOP] PHASE 2.5 [VIDEO-LAB]: deferred (stop or live chat active)")
            return {"status": "deferred", "minted": 0, "uploaded": 0, "scheduled": 0}

        upload_enabled = _env_truthy("YT_VIDEO_LAB_UPLOAD_TO_STUDIO", "true")
        acquire_enabled = _env_truthy("YT_VIDEO_LAB_ACQUIRE_PC_VIDEO", "true")
        phase_timeout = max(1.0, float(os.getenv("YT_VIDEO_LAB_PHASE_TIMEOUT", "2700")))
        started = time.time()
        stop_event = threading.Event()

        def _worker_should_stop() -> bool:
            return stop_event.is_set() or _should_defer(in_worker=True)

        logger.info(
            f"[{tag}-LOOP] PHASE 2.5: VIDEO CREATION LAB DAILY FEEDER starting "
            f"(upload={upload_enabled}, acquire_pc={acquire_enabled})..."
        )

        # Do NOT bind _active_studio here: studio_dom_uploader / studio_dom_scheduler
        # acquire and release their own sanctioned OperatorCommandQueue Studio lease.
        # Hold browser_lock until the worker thread fully settles on timeout/cancel.
        lock_ctx = browser_lock if browser_lock is not None else asyncio.Lock()
        async with lock_ctx:
            worker_task = asyncio.create_task(
                asyncio.to_thread(
                    run_daily_feeder_cycle,
                    browser=browser_name,
                    upload_to_studio=upload_enabled,
                    acquire_missing_pc_video=acquire_enabled,
                    should_stop=_worker_should_stop,
                )
            )

            async def _settle_worker() -> None:
                while not worker_task.done():
                    try:
                        await asyncio.shield(worker_task)
                    except asyncio.CancelledError:
                        await asyncio.sleep(0.02)
                    except Exception:
                        break

            try:
                cycle_res = await asyncio.wait_for(asyncio.shield(worker_task), timeout=phase_timeout)
            except asyncio.TimeoutError:
                stop_event.set()
                logger.error(f"[{tag}-LOOP] PHASE 2.5 [VIDEO-LAB] TIMEOUT after {phase_timeout}s; settling worker under browser_lock")
                await _settle_worker()
                return {"status": "timeout", "minted": 0, "uploaded": 0, "scheduled": 0}
            except asyncio.CancelledError:
                stop_event.set()
                logger.info(f"[{tag}-LOOP] PHASE 2.5 [VIDEO-LAB] cancelled; settling worker under browser_lock")
                await _settle_worker()
                raise
            except Exception as exc:
                stop_event.set()
                await _settle_worker()
                logger.error(f"[{tag}-LOOP] PHASE 2.5 [VIDEO-LAB] error: {exc}", exc_info=True)
                return {"status": "error", "minted": 0, "uploaded": 0, "scheduled": 0, "error": str(exc)}

        ch_results = (cycle_res or {}).get("channels") if isinstance(cycle_res, dict) else {}
        minted = uploaded = scheduled = 0
        for ch_key, row in (ch_results or {}).items():
            if not isinstance(row, dict):
                continue
            st = str(row.get("status") or "")
            if st in {"staged_local", "uploaded_unlisted", "scheduled_studio"}:
                minted += 1
            if st in {"uploaded_unlisted", "scheduled_studio"}:
                uploaded += 1
            if st == "scheduled_studio":
                scheduled += 1
            if st not in {"skipped_not_eligible", "daily_quota_reached"}:
                logger.info(
                    "[%s-LOOP] [VIDEO-LAB] channel=%s status=%s video_id=%s job_id=%s",
                    tag,
                    ch_key,
                    st,
                    row.get("youtube_video_id"),
                    row.get("job_id"),
                )

        elapsed = time.time() - started
        logger.info(
            f"[{tag}-LOOP] PHASE 2.5: VIDEO CREATION LAB complete ({elapsed:.1f}s) | "
            f"minted={minted} uploaded={uploaded} scheduled={scheduled}"
        )
        if minted > 0:
            try:
                from modules.communication.livechat.src.breadcrumb_telemetry import (
                    get_breadcrumb_telemetry,
                )

                get_breadcrumb_telemetry().store_breadcrumb(
                    source_dae="video_lab_daily_feeder",
                    event_type="video_lab_daily_mint_complete",
                    message=f"{tag} Video Lab minted={minted} uploaded={uploaded} scheduled={scheduled}",
                    phase="VIDEO-LAB",
                    metadata={
                        "browser": browser_name,
                        "cycle": cycle_count,
                        "minted": minted,
                        "uploaded": uploaded,
                        "scheduled": scheduled,
                    },
                )
            except Exception:
                pass
        return {
            "status": "complete",
            "minted": minted,
            "uploaded": uploaded,
            "scheduled": scheduled,
            "channels": ch_results,
        }

    async def _run_multi_channel_engagement(
        self,
        runner,
        max_comments: int,
        mode: str
    ):
        """
        Run comment engagement across ALL channels with account switching.
        Delegates to MultiChannelCoordinator (WSP 62: Large File Refactoring).

        NOTE (2026-01-30): This legacy method runs ALL browsers sequentially.
        The new per-browser architecture uses _browser_engagement_loop() instead,
        which calls coordinator.run_browser_engagement(browser=...) per browser.
        This method is kept for backward compatibility (e.g., COMMENT_ONLY mode
        or any code path that still calls it directly).

        Architecture (2025-12-28 Refactor):
        - Chrome (port 9222): Registry-driven channels (same Google account)
        - Edge (port 9223): Registry-driven channels (same Edge session)
        """
        await self._ensure_multi_channel_coordinator(runner, mode)

        await self.multi_channel_coordinator.run_multi_channel_engagement(
            runner=runner,
            max_comments=max_comments,
            mode=mode
        )
    async def run(self):
        """Hold host runtime ownership through the DAE and its owned shutdown."""
        from .automation_gates import youtube_runtime_owner

        if getattr(self, "_operator_manifest_run_active", False):
            raise RuntimeError("AutoModeratorDAE.run is already active")
        self._operator_manifest_run_active = True
        watcher = None
        try:
            with youtube_runtime_owner():
                try:
                    # Independent of optional AI-overseer monitoring, but owned by run.
                    from .operator_command_queue import OperatorCommandQueue
                    self.operator_manifest_queue = OperatorCommandQueue(self)
                    watcher = asyncio.create_task(self.operator_manifest_queue.watch_forever())
                    self.operator_manifest_task = watcher
                    logger.info("[012-MANIFEST] Independent operator-manifest watcher started")
                    return await self._run_dae()
                finally:
                    tasks = ((getattr(self, "_studio_watch", None), "[DAE] Studio supervisor failed"),
                             (getattr(self, "_pulse_task", None), "[HEARTBEAT] Telemetry writer failed"),
                             (watcher, "[012-MANIFEST] Operator watcher failed"),
                             (getattr(self, '_comment_engagement_task', None), "[COMMUNITY] Owned engagement failed"))
                    for task, _ in tasks:
                        if task is not None and not task.done():
                            task.cancel()
                    cancelled = False
                    for task, message in tasks:
                        if task is None:
                            continue
                        cancelled = await _await_owned_completion(task) or cancelled
                        if not task.cancelled() and task.exception() is not None:
                            logger.error(message, exc_info=task.exception())
                    if cancelled:
                        raise asyncio.CancelledError()
        finally:
            self.operator_manifest_task = None
            self._pulse_task = self._studio_watch = None
            self._operator_manifest_run_active = False

    async def _run_dae(self):
        """Existing startup, comment-only, and stream-monitoring lifecycle."""

        logger.info("=" * 60)
        logger.info("[AI] AUTO MODERATOR DAE STARTING")
        logger.info("WSP-Compliant: Using livechat_core architecture")
        if self.enable_ai_monitoring:
            logger.info("[AI] AI Overseer (Qwen/Gemma) monitoring: ENABLED")
        logger.info("=" * 60)

        # Central automation audit run id (propagates to subprocesses via env inheritance)
        run_id = os.getenv("YT_AUTOMATION_RUN_ID", "").strip()
        if not run_id:
            run_id = f"yt_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            os.environ["YT_AUTOMATION_RUN_ID"] = run_id

        logger.info(
            "[AUTOMATION-AUDIT] run_id=%s yt_automation=%s comment_engagement=%s livechat_send=%s stream_scraping=%s stream_resolver=%s",
            run_id,
            _env_truthy("YT_AUTOMATION_ENABLED", "true"),
            _env_truthy("YT_COMMENT_ENGAGEMENT_ENABLED", "true"),
            _env_truthy("YT_LIVECHAT_SEND_ENABLED", "true"),
            _env_truthy("YT_STREAM_SCRAPING_ENABLED", "true"),
            _env_truthy("YT_STREAM_RESOLVER_ENABLED", "true"),
        )
        logger.info(
            "[AUTOMATION-AUDIT] run_id=%s livechat_ui_actions=%s party_reactions=%s announcements=%s comment_only=%s stream_vision_disabled=%s",
            run_id,
            _env_truthy("YT_LIVECHAT_UI_ACTIONS_ENABLED", "true"),
            _env_truthy("YT_PARTY_REACTIONS_ENABLED", "true"),
            _env_truthy("YT_LIVECHAT_ANNOUNCEMENTS_ENABLED", "true"),
            _env_truthy("YT_COMMENT_ONLY_MODE", "false"),
            os.getenv("STREAM_VISION_DISABLED", "true"),
        )
        logger.info(
            "[AUTOMATION-AUDIT] run_id=%s comment_reactions=%s comment_like=%s comment_heart=%s comment_reply=%s",
            run_id,
            _env_truthy("YT_COMMENT_REACTIONS_ENABLED", "true"),
            _env_truthy("YT_COMMENT_LIKE_ENABLED", "true"),
            _env_truthy("YT_COMMENT_HEART_ENABLED", "true"),
            _env_truthy("YT_COMMENT_REPLY_ENABLED", "true"),
        )
        logger.info(
            "[AUTOMATION-AUDIT] run_id=%s reply_basic_only=%s reply_no_classification=%s reply_no_semantic_state=%s",
            run_id,
            _env_truthy("YT_REPLY_BASIC_ONLY", "false"),
            _env_truthy("YT_NO_CLASSIFICATION", "false"),
            _env_truthy("YT_NO_SEMANTIC_STATE", "false"),
        )
        logger.info(
            "[AUTOMATION-AUDIT] run_id=%s engagement_tempo=%s",
            run_id,
            os.getenv("YT_ENGAGEMENT_TEMPO", "012").upper(),
        )
        logger.info(
            "[AUTOMATION-AUDIT] run_id=%s shorts_scheduling=%s shorts_module=%s shorts_per_cycle=%s comment_only=%s",
            run_id,
            _env_truthy("YT_SHORTS_SCHEDULING_ENABLED", "true"),
            self._shorts_scheduler_available,
            os.getenv("YT_SHORTS_PER_CYCLE", "9999"),
            _env_truthy("YT_COMMENT_ONLY_MODE", "false"),
        )

        # Phase -2: Launch dependencies (Chrome + LM Studio for comment engagement)
        if _env_truthy("YT_DEPS_AUTO_LAUNCH", "true"):
            try:
                from modules.infrastructure.dependency_launcher.src.dae_dependencies import QWEN_MODEL_ID, ensure_dependencies
                # Language/DOM startup selects General; vision is a separate role.
                dep_status = await ensure_dependencies(require_lm_studio=True, model_key=os.getenv("LM_STUDIO_NATIVE_MODEL_KEY") or QWEN_MODEL_ID)
                if not dep_status.get('chrome'):
                    logger.warning("[DEPS] Chrome not ready - comment engagement may fail")
                    logger.warning("[DEPS] Manual launch: chrome --remote-debugging-port=9222")
                if dep_status.get('lm_studio'):
                    logger.info("[DEPS] LM Studio selected General model ready")
                else:
                    logger.warning("[DEPS] LM Studio General model not ready; DOM actions remain available")
            except ImportError:
                logger.debug("[DEPS] Dependency launcher not available")
            except Exception as e:
                logger.warning(f"[DEPS] Dependency check failed: {e}")
        else:
            logger.info("[DEPS] Auto-launch disabled (YT_DEPS_AUTO_LAUNCH=false)")

        # Phase -2.1: Startup comment engagement (runs even when no live stream)
        # First-principles: comments are a persistent backlog; do not gate on live chat.
        #
        # Sprint 1+2: Pluggable execution modes (subprocess=safest, thread=fast, inproc=debug)
        if os.getenv("COMMUNITY_STARTUP_ENGAGE", "true").lower() in ("1", "true", "yes"):
            try:
                from .engagement_runner import get_runner
                from pathlib import Path

                default_channel_id = os.getenv("COMMUNITY_CHANNEL_ID") or os.getenv('UNDAODU_CHANNEL_ID', 'UCfHM9Fw9HD-NwiS0seD_oIA')
                startup_max = int(os.getenv("COMMUNITY_STARTUP_MAX_COMMENTS", "0"))

                # Get execution mode (default: subprocess for safety)
                exec_mode = os.getenv("COMMUNITY_EXEC_MODE", "subprocess")
                # Repo root (auto_moderator_dae.py is at modules/communication/livechat/src/)
                repo_root = Path(__file__).resolve().parents[4]

                self.studio_repo_root = repo_root
                self.studio_runner = get_runner(mode=exec_mode, repo_root=repo_root)

                # 2025-12-30: INDEPENDENT comment engagement loop
                # This runs SEPARATELY from stream detection - no coupling!
                # Interval configurable via COMMUNITY_ENGAGEMENT_INTERVAL_MINUTES (default: 10)
                interval_minutes = int(os.getenv("COMMUNITY_ENGAGEMENT_INTERVAL_MINUTES", "10"))

                self._comment_engagement_task = asyncio.create_task(
                    self._comment_engagement_loop(
                        self.studio_runner,
                        max_comments=startup_max,
                        mode=exec_mode,
                        interval_minutes=interval_minutes
                    )
                )
                # CRITICAL: Give subprocess 3 seconds to launch before stream detection starts
                # This ensures Chrome opens Studio inbox before stream resolver hijacks the browser
                logger.info(f"[COMMUNITY] INDEPENDENT comment engagement loop started (every {interval_minutes} min)")
                logger.info(f"[COMMUNITY] Mode: {exec_mode} | Max per channel: {startup_max if startup_max > 0 else 'UNLIMITED'}")
                await asyncio.sleep(3)

            except Exception as e:
                logger.warning(f"[COMMUNITY] Startup engagement failed to launch: {e}")

        # Telemetry remains active during discovery and Studio work. AI monitoring is optional.
        from .youtube_dae_heartbeat import YouTubeDAEHeartbeat
        from .studio_stall import supervise_studio
        self.heartbeat_service = YouTubeDAEHeartbeat(dae_instance=self, enable_ai_overseer=self.enable_ai_monitoring)
        self._pulse_task = asyncio.create_task(self.heartbeat_service.start_heartbeat())
        self._studio_watch = asyncio.create_task(supervise_studio(self))

        # Phase -1/0: Connect and authenticate
        if not self.connect():
            logger.error("Failed to connect to YouTube")
            return

        # COMMENT-ONLY MODE: Skip stream detection, only run comment engagement loop
        comment_only_mode = os.getenv("YT_COMMENT_ONLY_MODE", "false").lower() in ("1", "true", "yes")
        if comment_only_mode:
            interval_minutes = int(os.getenv("COMMUNITY_ENGAGEMENT_INTERVAL_MINUTES", "10"))
            logger.info("=" * 60)
            logger.info("[COMMENT-ONLY] Running in COMMENT-ONLY mode")
            logger.info("[COMMENT-ONLY] Stream detection DISABLED - comments loop only")
            logger.info(f"[COMMENT-ONLY] Comment engagement runs every {interval_minutes} minutes")
            logger.info("[COMMENT-ONLY] Press Ctrl+C to stop")
            logger.info("=" * 60)
            # Wait for comment engagement loop (runs independently in background)
            try:
                if self._comment_engagement_task:
                    await self._comment_engagement_task  # Wait for loop (never ends)
                else:
                    while True:
                        await asyncio.sleep(60)
            except KeyboardInterrupt:
                logger.info("[COMMENT-ONLY] Shutting down...")
            except asyncio.CancelledError:
                logger.info("[COMMENT-ONLY] Comment loop cancelled")
            return

        # Phase 2: Monitor autonomously - loop forever looking for streams
        consecutive_failures = 0
        stream_ended_normally = False

        while True:
            try:
                await self.monitor_chat()
                # If monitor_chat returns normally, stream ended - look for new one
                stream_ended_normally = True
                logger.info("[REFRESH] Stream ended or became inactive - seamless switching engaged")
                logger.info("[LIGHTNING] Immediately searching for new stream (agentic mode)...")

                # IMPORTANT: Release API credentials to go back to NO-QUOTA mode
                # This prevents wasting tokens while searching for new streams
                if self.service:
                    logger.info("[LOCK] Releasing API credentials - switching back to NO-QUOTA mode")
                    self.service = None
                    self.credential_set = "NO-QUOTA"

                # WRE Monitor: Mark transition start
                if hasattr(self, 'wre_monitor') and self.wre_monitor:
                    self.transition_start = time.time()

                # Reset the LiveChat instance for fresh connection
                if self.livechat:
                    self.livechat.stop_listening()
                    self.livechat = None

                # Reset current_video_id for heartbeat tracking
                self.current_video_id = None

                # Clear cached stream info to force fresh search
                if self.stream_resolver:
                    # Force stream resolver to use NO-QUOTA mode
                    self.stream_resolver.youtube = None
                    # Use the proper clear_cache method
                    self.stream_resolver.clear_cache()
                    logger.info("[REFRESH] Stream ended - cleared all caches for fresh NO-QUOTA search")
                
                # Execute idle automation tasks before waiting
                # WSP 35: Module Execution Automation during idle periods
                _idle_emit_start = None
                try:
                    from modules.infrastructure.dae_daemon.src.runtime_emitter import (
                        emit_start as _re_start, emit_success as _re_ok, emit_failure as _re_fail,
                    )
                    _idle_emit_start = _re_start(
                        "auto_moderator", "idle_handoff",
                        details={"triggering_session": self._last_stream_id or ""},
                    )
                except Exception:
                    _re_ok = _re_fail = None
                # Write a breadcrumb anchoring this stream session in AgentDB
                # so idle recovery can find it via resolve_origin_continuity_from_session()
                if self._last_stream_id:
                    try:
                        from modules.infrastructure.database.src.agent_db import AgentDB
                        from modules.communication.moltbot_bridge.src.continuity_context import (
                            ContinuityManager, RuntimeSurface,
                            _derive_continuity_from_session,
                        )
                        _stream_continuity_id = _derive_continuity_from_session(self._last_stream_id)
                        AgentDB().add_breadcrumb(
                            session_id=self._last_stream_id,
                            action="stream_ended_idle_handoff",
                            agent_id="auto_moderator_dae",
                            continuity_id=_stream_continuity_id,
                            runtime_surface=RuntimeSurface.OPENCLAW.value,
                            sender_normalized="livechat",
                            data={"video_id": self._last_stream_id},
                        )
                        logger.debug("[CONTINUITY] Breadcrumb written for stream %s", self._last_stream_id)
                    except Exception as bc_exc:
                        logger.debug("[CONTINUITY] Breadcrumb write failed: %s", bc_exc)

                try:
                    from modules.infrastructure.idle_automation.src.idle_automation_dae import run_idle_automation
                    logger.info("[BOT] Executing idle automation tasks...")
                    # Pass last stream ID so idle work can be correlated to
                    # the originating livechat session (Gateway Continuity)
                    idle_result = await run_idle_automation(
                        triggering_session=self._last_stream_id,
                    )
                    if idle_result.get("overall_success"):
                        logger.info(f"[OK] Idle automation completed successfully ({idle_result.get('duration', 0):.1f}s)")
                        if _idle_emit_start is not None and _re_ok:
                            _re_ok("auto_moderator", "idle_handoff", _idle_emit_start,
                                   details={"duration_s": idle_result.get("duration", 0)})
                    else:
                        logger.info(f"[WARN] Idle automation completed with issues ({idle_result.get('duration', 0):.1f}s)")
                        if _idle_emit_start is not None and _re_fail:
                            _re_fail("auto_moderator", "idle_handoff", _idle_emit_start,
                                     "completed_with_issues",
                                     details={"duration_s": idle_result.get("duration", 0)})
                except ImportError:
                    logger.debug("Idle automation module not available - skipping")
                except Exception as e:
                    logger.warning(f"Idle automation failed: {e}")
                    if _idle_emit_start is not None and _re_fail:
                        try:
                            _re_fail("auto_moderator", "idle_handoff", _idle_emit_start, str(e)[:200])
                        except Exception:
                            pass

                # Quick transition - only wait 5 seconds before looking for new stream
                await asyncio.sleep(5)
                consecutive_failures = 0  # Reset failure counter on clean exit

                # Set quick check mode for the next monitor_chat call
                # This will make it check more frequently after a stream ends
                logger.info("[TARGET] Entering quick-check mode for seamless stream detection")
                
            except KeyboardInterrupt:
                logger.info("[STOP] Stopped by user")
                break
            except Exception as e:
                consecutive_failures += 1
                logger.error(f"Error in monitoring loop (attempt #{consecutive_failures}): {e}")
                
                # Exponential backoff for retries
                wait_time = min(30 * (2 ** consecutive_failures), 600)  # Max 10 minutes
                logger.info(f"[REFRESH] Restarting in {wait_time} seconds...")
                await asyncio.sleep(wait_time)
                
                # After too many failures, do a full reconnect
                if consecutive_failures >= 5:
                    logger.warning("[REFRESH] Too many failures - attempting full reconnection")
                    self.service = None  # Force re-authentication
                    consecutive_failures = 0
                    # Also reset stream resolver cache
                    if self.stream_resolver:
                        self.stream_resolver.clear_cache()
    
    async def _heartbeat_loop(self):
        """
        Background cardiovascular heartbeat loop (WSP 91: DAEMON Observability).

        Writes dual telemetry:
        - SQLite: Structured data for queries (youtube_heartbeats table)
        - JSONL: Streaming append-only data for tailing (logs/youtube_dae_heartbeat.jsonl)
        """
        import json
        from pathlib import Path

        heartbeat_count = 0
        # Track transitions so we can emit "state change" pulses for AI Overseer
        last_edge_comments_cleared = False

        try:
            while True:
                await asyncio.sleep(30)  # 30-second heartbeat interval
                heartbeat_count += 1

                try:
                    # Calculate uptime
                    uptime_seconds = time.time() - self.start_time

                    # Determine stream active status
                    stream_active = bool(self.livechat and self.livechat.is_running)

                    # Get moderation stats if available
                    chat_messages_per_min = 0.0
                    moderation_actions = 0
                    banter_responses = 0

                    if self.livechat:
                        try:
                            stats = self.livechat.get_moderation_stats()
                            # Calculate messages per minute (estimate from total / uptime)
                            total_messages = stats.get('total_messages', 0)
                            if uptime_seconds > 0:
                                chat_messages_per_min = (total_messages / uptime_seconds) * 60

                            moderation_actions = stats.get('spam_blocks', 0) + stats.get('toxic_blocks', 0)
                            banter_responses = stats.get('responses_sent', 0)
                        except Exception as e:
                            logger.debug(f"Stats collection failed: {e}")

                    # Get system resource usage (optional)
                    memory_mb = None
                    cpu_percent = None
                    try:
                        import psutil
                        process = psutil.Process()
                        memory_mb = process.memory_info().rss / 1024 / 1024
                        cpu_percent = process.cpu_percent()
                    except (ImportError, Exception):
                        pass

                    # Determine health status
                    status = "healthy"
                    loop_states = getattr(self, "_browser_loop_states", {}) or {}
                    any_loop_held = any(
                        isinstance(v, dict) and v.get("state") in {"operator_handoff_required", "held"}
                        for v in loop_states.values()
                    )
                    if any_loop_held:
                        status = "warning"
                    elif not stream_active:
                        status = "idle"
                    elif moderation_actions > 100:
                        status = "warning"  # High moderation activity

                    # === SQLite Write (structured data) ===
                    if self.telemetry:
                        self.telemetry.record_heartbeat(
                            status=status,
                            stream_active=stream_active,
                            chat_messages_per_min=chat_messages_per_min,
                            moderation_actions=moderation_actions,
                            banter_responses=banter_responses,
                            uptime_seconds=uptime_seconds,
                            memory_mb=memory_mb,
                            cpu_percent=cpu_percent
                        )

                    # === JSONL Write (streaming telemetry) ===
                    jsonl_path = Path("logs/youtube_dae_heartbeat.jsonl")
                    jsonl_path.parent.mkdir(parents=True, exist_ok=True)

                    # Comment engagement summary (critical for "what next?" orchestration)
                    edge_comment_channels = [
                        channel
                        for channel in group_channels_by_browser(role="comments").get("edge", [])
                        if channel.get("id")
                    ]
                    comment_status = getattr(self, "_comment_engagement_status", {}) or {}
                    def _channel_summary(cid: str) -> dict:
                        if not cid:
                            return {"channel_id": "", "known": False}
                        s = comment_status.get(cid, {}) or {}
                        stats = s.get("stats", {}) or {}
                        return {
                            "channel_id": cid,
                            "known": True,
                            "all_processed": bool(s.get("all_processed", False)),
                            "comments_processed": int(stats.get("comments_processed", 0) or 0),
                            "errors": int(stats.get("errors", 0) or 0),
                            "updated_at": float(s.get("updated_at", 0.0) or 0.0),
                            "error": s.get("error"),
                        }

                    edge_summaries = {
                        str(channel.get("key", channel.get("id"))): _channel_summary(str(channel.get("id", "")).strip())
                        for channel in edge_comment_channels
                    }
                    edge_comments_cleared = bool(edge_summaries) and all(
                        summary.get("known")
                        and summary.get("all_processed")
                        and not summary.get("error")
                        for summary in edge_summaries.values()
                    )

                    heartbeat_data = {
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        "status": status,
                        "stream_active": stream_active,
                        "chat_messages_per_min": round(chat_messages_per_min, 2),
                        "moderation_actions": moderation_actions,
                        "banter_responses": banter_responses,
                        "uptime_seconds": round(uptime_seconds, 1),
                        "memory_mb": round(memory_mb, 2) if memory_mb else None,
                        "cpu_percent": round(cpu_percent, 2) if cpu_percent else None,
                        "heartbeat_count": heartbeat_count,
                        "comment_engagement": {
                            "live_stream_pending": bool(getattr(self, "_live_stream_pending", False)),
                            "live_chat_active": bool(getattr(self, "_live_chat_active", False)),
                            "active_channel_id": getattr(self, "_comment_engagement_active_channel", None),
                            "edge_comments_cleared": edge_comments_cleared,
                            "edge_channels": edge_summaries,
                        },
                        "shorts_scheduling": {
                            "module_available": getattr(self, "_shorts_scheduler_available", False),
                            "enabled": os.getenv("YT_SHORTS_SCHEDULING_ENABLED", "true").lower() in ("1", "true", "yes"),
                            "total_cycles": getattr(self, "_shorts_total_cycles", 0),
                            "total_scheduled": getattr(self, "_shorts_total_scheduled", 0),
                            "last_cycle": getattr(self, "_shorts_last_cycle_result", None),
                        },
                    }
                    with open(jsonl_path, 'a', encoding='utf-8') as f:
                        json.dump(heartbeat_data, f)
                        f.write('\n')

                    # Emit a one-time event when Edge comments become fully cleared.
                    if edge_comments_cleared and not last_edge_comments_cleared:
                        last_edge_comments_cleared = True
                        event = {
                            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                            "event": "edge_comments_cleared",
                            "channels": [str(channel.get("id", "")).strip() for channel in edge_comment_channels if channel.get("id")],
                            "channel_keys": [str(channel.get("key", "")).strip() for channel in edge_comment_channels if channel.get("key")],
                            "note": "All Edge comment channels reached all_processed=True; awaiting next action orchestration",
                        }
                        with open(jsonl_path, "a", encoding="utf-8") as f:
                            json.dump(event, f)
                            f.write("\n")
                    if not edge_comments_cleared:
                        last_edge_comments_cleared = False

                    # Log heartbeat every 10 pulses (every 5 minutes)
                    if heartbeat_count % 10 == 0:
                        logger.info(f"[HEART] Heartbeat #{heartbeat_count} - Status: {status}, Stream: {'ACTIVE' if stream_active else 'IDLE'}")

                    # === OODA LOOP: Activity Router Decision Check (every 4 pulses = 2 minutes) ===
                    # Layer 4: Transform heartbeat from passive logger to active decision maker
                    # Layer 5: UI-TARS vision for page state observation
                    # WSP 77: Agent Coordination - Observe-Orient-Decide-Act pattern
                    if heartbeat_count % 4 == 0:
                        try:
                            # === LAYER 5: Page State Observation via CDP ===
                            # Observe what's on Chrome/Edge browsers without blocking
                            page_state = {"chrome": None, "edge": None}
                            try:
                                import requests as obs_requests

                                # Check Chrome (port 9222)
                                try:
                                    chrome_resp = obs_requests.get("http://127.0.0.1:9222/json", timeout=1)
                                    if chrome_resp.status_code == 200:
                                        chrome_tabs = chrome_resp.json()
                                        if chrome_tabs:
                                            chrome_url = chrome_tabs[0].get("url", "")
                                            chrome_title = chrome_tabs[0].get("title", "")
                                            # Infer page type from URL
                                            if "studio.youtube.com" in chrome_url and "/comments" in chrome_url:
                                                chrome_page_type = "youtube_studio_comments"
                                            elif "studio.youtube.com" in chrome_url:
                                                chrome_page_type = "youtube_studio"
                                            elif "youtube.com/watch" in chrome_url and "live" in chrome_url.lower():
                                                chrome_page_type = "youtube_live"
                                            elif "youtube.com/watch" in chrome_url:
                                                chrome_page_type = "youtube_video"
                                            elif "youtube.com" in chrome_url:
                                                chrome_page_type = "youtube_other"
                                            elif "accounts.google.com" in chrome_url or "oops" in chrome_title.lower():
                                                chrome_page_type = "google_auth"
                                            else:
                                                chrome_page_type = "other"
                                            page_state["chrome"] = {
                                                "url": chrome_url[:100],
                                                "title": chrome_title[:50],
                                                "page_type": chrome_page_type
                                            }
                                except Exception:
                                    pass  # Chrome not available

                                # Check Edge (port 9223)
                                try:
                                    edge_resp = obs_requests.get("http://127.0.0.1:9223/json", timeout=1)
                                    if edge_resp.status_code == 200:
                                        edge_tabs = edge_resp.json()
                                        if edge_tabs:
                                            edge_url = edge_tabs[0].get("url", "")
                                            edge_title = edge_tabs[0].get("title", "")
                                            # Infer page type from URL
                                            if "studio.youtube.com" in edge_url and "/comments" in edge_url:
                                                edge_page_type = "youtube_studio_comments"
                                            elif "studio.youtube.com" in edge_url:
                                                edge_page_type = "youtube_studio"
                                            elif "youtube.com/watch" in edge_url and "live" in edge_url.lower():
                                                edge_page_type = "youtube_live"
                                            elif "youtube.com/watch" in edge_url:
                                                edge_page_type = "youtube_video"
                                            elif "youtube.com" in edge_url:
                                                edge_page_type = "youtube_other"
                                            elif "accounts.google.com" in edge_url or "oops" in edge_title.lower():
                                                edge_page_type = "google_auth"
                                            else:
                                                edge_page_type = "other"
                                            page_state["edge"] = {
                                                "url": edge_url[:100],
                                                "title": edge_title[:50],
                                                "page_type": edge_page_type
                                            }
                                except Exception:
                                    pass  # Edge not available

                                # Log page state observation
                                chrome_type = page_state["chrome"]["page_type"] if page_state["chrome"] else "N/A"
                                edge_type = page_state["edge"]["page_type"] if page_state["edge"] else "N/A"
                                logger.info(f"[OODA-L5] Page State: Chrome={chrome_type}, Edge={edge_type}")

                            except Exception as l5_e:
                                logger.debug(f"[OODA-L5] Page observation failed: {l5_e}")

                            # OBSERVE: Get current activity router state
                            activity_router = get_activity_router()

                            # ORIENT: Query for next activity decision
                            decision = activity_router.get_next_activity()

                            # DECIDE: channel-scope the activity signal across BOTH browser
                            # groups (RC3) instead of the Chrome page alone. Chrome 9222 =
                            # M2J/UnDaoDu, Edge 9223 = FoundUps/antifaFM; a Chrome comments tab
                            # says nothing about whether the Edge-bound channels are processed.
                            # The rollup current_activity precedence is UNCHANGED (FIX 2026-02-21:
                            # Chrome page wins -> live -> default) so should_pivot is identical.
                            from .ooda_activity_signal import derive_activity_signal
                            activity_signal = derive_activity_signal(page_state, self._live_chat_active)
                            current_activity = activity_signal.current_activity

                            # PRESERVED: when Chrome is on comments AND edge comments cleared,
                            # signal completion to the router (router-state side effect, unchanged).
                            if activity_signal.chrome_on_comments and edge_comments_cleared:
                                router_channel_id = activity_router.current_channel_id
                                if router_channel_id:
                                    logger.info(f"[OODA-PIVOT] Comments cleared for {router_channel_id} - signaling completion")
                                    activity_router.signal_comments_complete(router_channel_id)
                                    # After signaling, get updated decision
                                    decision = activity_router.get_next_activity()

                            should_pivot = decision.next_activity != current_activity and decision.next_activity != ActivityType.IDLE

                            # Log OODA decision -- lead with the channel-scoped truth so a stale
                            # Chrome comments tab during live cannot read as a real outage.
                            logger.info(
                                f"[OODA] Pulse #{heartbeat_count}: "
                                f"Current={current_activity.name}, "
                                f"{activity_signal.log_summary()}, "
                                f"Suggested={decision.next_activity.name}, "
                                f"Pivot={'YES' if should_pivot else 'NO'}, "
                                f"Reason={decision.reason[:50] if decision.reason else 'none'}"
                            )
                            if activity_signal.is_misleading_comment_signal:
                                logger.warning(
                                    "[OODA] RC3: Current=COMMENT_ENGAGEMENT is a STALE comments tab during live "
                                    f"(chrome_stale={activity_signal.chrome_stale_during_live}, "
                                    f"edge_stale={activity_signal.edge_stale_during_live}); the Edge-bound "
                                    "channels (FoundUps/antifaFM) are NOT being processed this pulse."
                                )

                            # ACT: Signal pivot opportunity (actual pivot handled by higher orchestration)
                            if should_pivot and decision.next_activity != ActivityType.IDLE:
                                # Emit breadcrumb for activity routing opportunity
                                if self.telemetry:
                                    try:
                                        # Import breadcrumb telemetry for OODA signals
                                        from .breadcrumb_telemetry import get_breadcrumb_telemetry
                                        breadcrumb = get_breadcrumb_telemetry()
                                        breadcrumb.store_breadcrumb(
                                            source_dae="auto_moderator_dae",
                                            event_type="ooda_pivot_opportunity",
                                            message=f"OODA suggests pivot: {current_activity.name} -> {decision.next_activity.name}",
                                            phase="OODA-DECISION",
                                            metadata={
                                                "current_activity": current_activity.name,
                                                "suggested_activity": decision.next_activity.name,
                                                "suggested_browser": decision.browser,
                                                "reason": decision.reason,
                                                "heartbeat_count": heartbeat_count,
                                                "live_chat_active": self._live_chat_active,
                                                "edge_comments_cleared": edge_comments_cleared,
                                                # Layer 5: Page state observation
                                                "page_state_chrome": page_state.get("chrome", {}).get("page_type") if page_state else None,
                                                "page_state_edge": page_state.get("edge", {}).get("page_type") if page_state else None,
                                                # RC3: channel-scoped activity signal (Chrome 9222 = M2J/UnDaoDu,
                                                # Edge 9223 = FoundUps/antifaFM) so a stale Chrome tab can't read
                                                # as Edge-channel comment processing.
                                                "chrome_activity": activity_signal.chrome_activity.name if activity_signal.chrome_activity else None,
                                                "edge_activity": activity_signal.edge_activity.name if activity_signal.edge_activity else None,
                                                "chrome_stale_during_live": activity_signal.chrome_stale_during_live,
                                                "edge_stale_during_live": activity_signal.edge_stale_during_live,
                                                "is_misleading_comment_signal": activity_signal.is_misleading_comment_signal,
                                            }
                                        )
                                    except Exception as bc_e:
                                        logger.debug(f"[OODA] Breadcrumb emit failed: {bc_e}")

                                # LEARN: Store decision pattern for PatternMemory
                                try:
                                    from modules.infrastructure.wre_core.src.pattern_memory import PatternMemory
                                    pattern_memory = PatternMemory()
                                    from modules.infrastructure.wre_core.src.pattern_memory import SkillOutcome
                                    import json
                                    from datetime import datetime as dt

                                    outcome = SkillOutcome(
                                        execution_id=f"ooda_{dt.now().isoformat()}",
                                        skill_name="ooda_activity_decision",
                                        agent="heartbeat",
                                        timestamp=dt.now().isoformat(),
                                        input_context=json.dumps({
                                            "current_activity": current_activity.name,
                                            "live_chat_active": self._live_chat_active,
                                            "edge_comments_cleared": edge_comments_cleared,
                                            # Layer 5: Page state observation
                                            "page_state_chrome": page_state.get("chrome", {}).get("page_type") if page_state else None,
                                            "page_state_edge": page_state.get("edge", {}).get("page_type") if page_state else None,
                                        }),
                                        output_result=json.dumps({
                                            "suggested_activity": decision.next_activity.name,
                                            "reason": decision.reason,
                                            "browser": decision.browser,
                                        }),
                                        success=should_pivot,  # Success = we identified a pivot opportunity
                                        pattern_fidelity=0.8,
                                        outcome_quality=0.7,
                                        execution_time_ms=0,
                                        step_count=1,
                                        notes=f"OODA L4+L5: {current_activity.name}->{decision.next_activity.name}"
                                    )
                                    pattern_memory.store_outcome(outcome)
                                except Exception as pm_e:
                                    logger.debug(f"[OODA] PatternMemory store failed: {pm_e}")

                        except Exception as ooda_e:
                            logger.debug(f"[OODA] Decision check failed: {ooda_e}")

                        # === AI OVERSEER: Autonomous monitoring (every 5 minutes) ===
                        try:
                            from modules.ai_intelligence.ai_overseer.src.ai_overseer import AIIntelligenceOverseer
                            from pathlib import Path as OverseerPath

                            # Initialize AI Overseer ONCE, reuse forever (saves 490-505ms per heartbeat)
                            # Repo root (auto_moderator_dae.py is at modules/communication/livechat/src/)
                            if self.ai_overseer is None:
                                repo_root = OverseerPath(__file__).resolve().parents[4]
                                self.ai_overseer = AIIntelligenceOverseer(repo_root)
                                logger.info("[AI-OVERSEER] Initialized singleton (first use)")

                            overseer = self.ai_overseer  # Reuse existing instance

                            # Read recent JSONL telemetry for error detection
                            recent_log_lines = []
                            with open(jsonl_path, 'r', encoding='utf-8') as f:
                                all_lines = f.readlines()
                                recent_log_lines = all_lines[-50:] if len(all_lines) > 50 else all_lines

                            if recent_log_lines:
                                # Convert JSONL to text for AI Overseer
                                bash_output = "".join(recent_log_lines)

                                # Monitor daemon with autonomous fixing enabled
                                skill_path = repo_root / "modules" / "communication" / "livechat" / "skillz" / "youtube_daemon_monitor.json"

                                # Run in executor to avoid blocking async loop
                                loop = asyncio.get_event_loop()
                                result = await loop.run_in_executor(
                                    None,
                                    lambda: overseer.monitor_daemon(
                                        bash_output=bash_output,
                                        skill_path=skill_path,
                                        auto_fix=True,
                                        chat_sender=None,
                                        announce_to_chat=False
                                    )
                                )

                                # Log AI Overseer results
                                if result.get("bugs_detected", 0) > 0:
                                    logger.warning(f"[AI-OVERSEER] Detected {result['bugs_detected']} errors in daemon")

                                if result.get("bugs_fixed", 0) > 0:
                                    logger.info(f"[AI-OVERSEER] Applied {result['bugs_fixed']} autonomous fixes")
                                    for fix in result.get("fixes_applied", []):
                                        if fix.get("needs_restart"):
                                            logger.warning("[AI-OVERSEER] Fix requires restart - daemon will restart on next cycle")

                        except Exception as e:
                            logger.debug(f"[AI-OVERSEER] Monitoring check failed: {e}")

                    # === COMMUNITY MONITOR: Autonomous comment engagement (every 20 pulses = 10 minutes) ===
                    # FIX (2026-02-21): Use activity router decision instead of just _live_chat_active
                    # When Chrome is on comments page AND comments are done -> take break -> return to comments
                    if heartbeat_count % 20 == 0 and self.community_monitor:
                        # Get activity router decision to determine if we should engage
                        try:
                            engage_router = get_activity_router()
                            engage_decision = engage_router.get_next_activity()
                            should_engage_per_router = engage_decision.next_activity == ActivityType.COMMENT_ENGAGEMENT
                        except Exception:
                            should_engage_per_router = not self._live_chat_active

                        # Allow comment engagement if:
                        # 1. Activity router says COMMENT_ENGAGEMENT is next, OR
                        # 2. Chrome is on comments page (regardless of _live_chat_active)
                        chrome_on_comments = (page_state.get("chrome", {}).get("page_type") == "youtube_studio_comments") if page_state else False

                        if self._live_chat_active and not chrome_on_comments and not should_engage_per_router:
                            logger.debug(f"[LOCK] Pulse {heartbeat_count}: Comment engagement DISABLED (live chat active, not on comments page)")
                        else:
                            try:
                                logger.info(f"[COMMUNITY] Pulse {heartbeat_count}: Checking for comment engagement (router_ok={should_engage_per_router}, chrome_comments={chrome_on_comments})...")

                                # Check if we should engage now (verifies stream is active, no engagement in progress)
                                should_engage = await self.community_monitor.should_check_now(heartbeat_count)

                                if should_engage:
                                    # Launch autonomous engagement as subprocess (fire-and-forget)
                                    # This runs isolated from main.py's process, no browser hijacking!
                                    # max_comments=0 = UNLIMITED - process ALL comments until tab is clear!
                                    asyncio.create_task(self.community_monitor.check_and_engage(max_comments=0))
                                    logger.info("[COMMUNITY] Autonomous engagement launched (UNLIMITED mode - clearing all comments)")
                                else:
                                    logger.debug("[COMMUNITY] Skipping (stream not active or engagement in progress)")

                            except Exception as e:
                                logger.error(f"[COMMUNITY] Comment check failed: {e}")

                except Exception as e:
                    logger.error(f"[HEART] Heartbeat pulse failed: {e}")

        except asyncio.CancelledError:
            logger.info(f"[HEART] Heartbeat loop cancelled after {heartbeat_count} pulses")
            raise

    def get_status(self) -> dict:
        """Get current DAE status including shorts scheduling diagnostics."""
        status = {
            'connected': bool(self.service),
            'monitoring': bool(self.livechat and self.livechat.is_running),
            'credential_set': self.credential_set,
            'architecture': 'livechat_core (WSP-compliant)',
            'modules': {
                'message_processor': True,
                'chat_sender': True,
                'chat_poller': True,
                'session_manager': True,
                'moderation_stats': True,
                'consciousness': True,
                'grok': True,
                'throttle': True
            },
            'shorts_scheduling': {
                'module_available': self._shorts_scheduler_available,
                'enabled': os.getenv("YT_SHORTS_SCHEDULING_ENABLED", "true").lower() in ("1", "true", "yes"),
                'total_cycles': self._shorts_total_cycles,
                'total_scheduled': self._shorts_total_scheduled,
                'last_cycle': self._shorts_last_cycle_result,
            },
            'comment_engagement': {
                'task_active': bool(self._comment_engagement_task and not self._comment_engagement_task.done()),
                'active_channel': self._comment_engagement_active_channel,
                'channels_status': dict(self._comment_engagement_status),
            },
        }

        if self.livechat:
            status['stats'] = self.livechat.get_moderation_stats()

        return status


def main():
    """Main entry point for the Auto Moderator DAE."""
    class _LogRateLimiter(logging.Filter):
        """Rate-limit repetitive INFO logs to prevent chat spam."""

        def __init__(self) -> None:
            super().__init__()
            self._last_emit = {}
            self._interval = float(os.getenv("LIVECHAT_LOG_THROTTLE_SEC", "10") or 10)

        def filter(self, record: logging.LogRecord) -> bool:
            if record.levelno >= logging.WARNING:
                return True
            message = record.getMessage()
            key = f"{record.name}:{message}"
            now = time.time()
            last = self._last_emit.get(key, 0.0)
            if now - last >= self._interval:
                self._last_emit[key] = now
                return True
            return False

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logging.getLogger().addFilter(_LogRateLimiter())
    
    # Create and run DAE
    dae = AutoModeratorDAE()
    asyncio.run(dae.run())


if __name__ == "__main__":
    main()
