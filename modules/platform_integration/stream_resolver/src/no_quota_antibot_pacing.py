#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Anti-bot pacing, challenge detection, and cooldown state machine for NoQuotaStreamChecker.

Extracted under WSP 62 & WSP 97 (`YT-DAE-S22`) so `no_quota_stream_checker.py` stays well below
the 1,500-line hard limit while isolating the pure `012` digital-twin pacing policy verified
against `yt_dae_kernel` (`Blood v0.0.26`).
"""

from __future__ import annotations

import logging
import os
import random
import re
import sys
import time
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

# Deterministic decision codes shared with `yt_dae_kernel` (`Blood v0.0.26`)
SCRAPE_ALLOW = 0
SCRAPE_BLOCK_HUMAN_BREAK = 1
SCRAPE_BLOCK_CAPTCHA = 2
SCRAPE_BLOCK_RATELIMIT = 3
SCRAPE_BLOCK_FALSE_LIVE = 4
SCRAPE_BLOCK_CHANNEL_FLOOR = 5

DEFAULT_WINDOWS_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36 Edg/136.0.0.0",
]

CAPTCHA_CHALLENGE_MARKERS = (
    "google.com/sorry",
    "www.google.com/sorry",
    "consent.youtube.com",
    "sign in to confirm you're not a bot",
    "sign in to confirm you\u2019re not a bot",
    "confirm you're not a bot",
    "confirm you\u2019re not a bot",
    "our systems have detected unusual traffic",
    "unusual traffic from your computer network",
    "g-recaptcha",
)


def _pacer_env_truthy(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "y", "on")


def evaluate_antibot_scrape_gate(
    *,
    in_012_human_break: bool,
    human_break_until_ms: int,
    now_ms: int,
    captcha_cooldown_until_ms: int,
    channel_ratelimit_until_ms: int,
    false_live_until_ms: int,
    last_channel_scrape_ms: int,
    min_channel_interval_ms: int = 180_000,
    jitter_bp: int = 10_000,
) -> Tuple[int, int]:
    """Pure deterministic anti-bot scrape gate (100% parity with `yt_dae_scrape_gate_packed` in Blood)."""
    if os.getenv("PYTHON_DOTENV_DISABLED") != "1" and "PYTEST_CURRENT_TEST" not in os.environ:
        try:
            from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
                evaluate_scrape_gate_live,
            )
            return evaluate_scrape_gate_live(
                in_012_human_break=in_012_human_break,
                human_break_until_ms=human_break_until_ms,
                now_ms=now_ms,
                captcha_cooldown_until_ms=captcha_cooldown_until_ms,
                channel_ratelimit_until_ms=channel_ratelimit_until_ms,
                false_live_until_ms=false_live_until_ms,
                last_channel_scrape_ms=last_channel_scrape_ms,
                min_channel_interval_ms=min_channel_interval_ms,
                jitter_bp=jitter_bp,
            )
        except Exception:
            pass
    if in_012_human_break:
        return (SCRAPE_BLOCK_HUMAN_BREAK, max(0, human_break_until_ms - now_ms))
    if captcha_cooldown_until_ms > now_ms:
        return (SCRAPE_BLOCK_CAPTCHA, captcha_cooldown_until_ms - now_ms)
    if channel_ratelimit_until_ms > now_ms:
        return (SCRAPE_BLOCK_RATELIMIT, channel_ratelimit_until_ms - now_ms)
    if false_live_until_ms > now_ms:
        return (SCRAPE_BLOCK_FALSE_LIVE, false_live_until_ms - now_ms)
    if min_channel_interval_ms > 0 and last_channel_scrape_ms > 0 and now_ms >= last_channel_scrape_ms:
        safe_bp = max(8000, min(12000, int(jitter_bp)))
        eff_floor_ms = (int(min_channel_interval_ms) * safe_bp) // 10_000
        elapsed_ms = now_ms - last_channel_scrape_ms
        if elapsed_ms < eff_floor_ms:
            return (SCRAPE_BLOCK_CHANNEL_FLOOR, eff_floor_ms - elapsed_ms)
    return (SCRAPE_ALLOW, 0)


class NoQuotaAntiBotPacerMixin:
    """Mixin supplying `012` digital-twin pacing, challenge detection, and cooldowns."""

    def _pacer_log(self) -> logging.Logger:
        owner_mod = sys.modules.get(type(self).__module__)
        return getattr(owner_mod, "logger", logger)

    def _get_random_headers(self) -> Dict[str, str]:
        """Generate randomized headers using consistent Windows Chrome/Edge User-Agents."""
        ua_pool = getattr(self, "USER_AGENTS", None) or DEFAULT_WINDOWS_USER_AGENTS
        return {
            "User-Agent": random.choice(ua_pool),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

    @staticmethod
    def _looks_like_captcha(text: str) -> bool:
        if not text or not isinstance(text, str):
            return False
        lowered = text.lower()
        return any(m in lowered for m in CAPTCHA_CHALLENGE_MARKERS)

    def record_false_live_video(
        self,
        video_id: Optional[str],
        channel_id: Optional[str] = None,
        cooldown_sec: Optional[float] = None,
    ) -> float:
        """Suppress repeated false-positive live detections for a video lacking activeLiveChatId."""
        if not video_id:
            return 0.0
        ttl = cooldown_sec
        if ttl is None:
            try:
                ttl = max(0.0, float(os.getenv("YT_FALSE_LIVE_COOLDOWN_SEC", "900")))
            except ValueError:
                ttl = 900.0
        if ttl <= 0:
            return 0.0
        store = getattr(self, "_false_live_cooldowns", None)
        if not isinstance(store, dict):
            store = {}
            self._false_live_cooldowns = store
        store[video_id] = time.time() + ttl
        if channel_id:
            ch_scrapes = getattr(self, "_channel_last_scrape", None)
            if not isinstance(ch_scrapes, dict):
                ch_scrapes = {}
                self._channel_last_scrape = ch_scrapes
            ch_scrapes[channel_id] = time.time()
            ch_fl = getattr(self, "_channel_false_live_until", None)
            if not isinstance(ch_fl, dict):
                ch_fl = {}
                self._channel_false_live_until = ch_fl
            ch_fl[channel_id] = time.time() + min(ttl, 300.0)
        self._pacer_log().info(
            "[NO-QUOTA] Suppressing false-live video %s for %.0fs (no activeLiveChatId)",
            video_id,
            ttl,
        )
        return ttl

    def _is_false_live_suppressed(self, video_id: Optional[str]) -> bool:
        if not video_id:
            return False
        store = getattr(self, "_false_live_cooldowns", None)
        if not isinstance(store, dict):
            return False
        expires_at = store.get(video_id)
        if not expires_at:
            return False
        if time.time() < expires_at:
            return True
        store.pop(video_id, None)
        return False

    def _evaluate_channel_scrape_gate(self, channel_id: str) -> tuple[int, float, Optional[str]]:
        """Evaluate full 5-way Blood WASM anti-bot scrape gate with real 012 cooldown & breaker state."""
        now_ts = time.time()
        now_ms = int(now_ts * 1000)

        in_012_break = False
        break_until_ms = 0
        break_reason: Optional[str] = None
        try:
            from modules.infrastructure.shared_utilities.delay_utils import get_012_pacer
            active_brk, rem_brk, brk_reason = get_012_pacer().get_active_cooldown(
                now_ts=now_ts, surface="discovery"
            )
            if active_brk and rem_brk > 0:
                in_012_break = True
                break_until_ms = int((now_ts + rem_brk) * 1000)
                break_reason = brk_reason
        except Exception:
            pass

        in_cap, cap_rem = self._is_in_captcha_cooldown()
        cap_until_ms = int((now_ts + cap_rem) * 1000) if in_cap and cap_rem > 0 else 0

        in_rl, rl_rem = self._is_channel_rate_limited(channel_id)
        rl_until_ms = int((now_ts + rl_rem) * 1000) if in_rl and rl_rem > 0 else 0

        ch_fl = getattr(self, "_channel_false_live_until", None)
        fl_exp = float(ch_fl.get(channel_id) or 0.0) if isinstance(ch_fl, dict) else 0.0
        if fl_exp > 0 and fl_exp <= now_ts and isinstance(ch_fl, dict):
            ch_fl.pop(channel_id, None)
            fl_exp = 0.0
        fl_until_ms = int(fl_exp * 1000) if fl_exp > now_ts else 0

        try:
            floor = float(os.getenv("YT_NO_QUOTA_MIN_CHANNEL_INTERVAL_SEC", "180"))
        except ValueError:
            floor = 180.0
        store = getattr(self, "_channel_last_scrape", None)
        last_ts = store.get(channel_id) if isinstance(store, dict) else None
        last_ms = int(float(last_ts) * 1000) if last_ts is not None else 0
        jitter_bp = random.SystemRandom().randint(8000, 12000)

        dec, wait_ms = evaluate_antibot_scrape_gate(
            in_012_human_break=in_012_break,
            human_break_until_ms=break_until_ms,
            now_ms=now_ms,
            captcha_cooldown_until_ms=cap_until_ms,
            channel_ratelimit_until_ms=rl_until_ms,
            false_live_until_ms=fl_until_ms,
            last_channel_scrape_ms=last_ms,
            min_channel_interval_ms=max(0, int(floor * 1000)),
            jitter_bp=jitter_bp,
        )
        return dec, wait_ms / 1000.0, break_reason

    def _check_channel_scrape_floor(self, channel_id: str) -> tuple[bool, float]:
        """Enforce per-channel minimum interval between unauthenticated scrapes (YT-DAE-S22)."""
        dec, wait_sec, _ = self._evaluate_channel_scrape_gate(channel_id)
        if dec == SCRAPE_BLOCK_CHANNEL_FLOOR:
            return True, wait_sec
        return False, 0.0

    def _mark_channel_scraped(self, channel_id: str) -> None:
        store = getattr(self, "_channel_last_scrape", None)
        if not isinstance(store, dict):
            store = {}
            self._channel_last_scrape = store
        store[channel_id] = time.time()

    @staticmethod
    def _extract_video_id(text: str) -> Optional[str]:
        """Extract a YouTube video ID from a URL or HTML snippet."""
        if not text:
            return None
        patterns = (
            r"(?:\?|&)v=([a-zA-Z0-9_-]{11})",
            r"/watch\?v=([a-zA-Z0-9_-]{11})",
            r"youtu\.be/([a-zA-Z0-9_-]{11})",
            r"embed/([a-zA-Z0-9_-]{11})",
        )
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return None

    def _anti_detection_delay(
        self, multiplier: float = 1.0, min_delay: float = 10.0, max_delay: float = 18.0
    ) -> None:
        """Add right-skewed 012 Digital Twin backoff with occasional heavy-tail pauses."""
        try:
            from modules.infrastructure.shared_utilities.delay_utils import (
                sample_012_scrape_backoff,
            )
            delay = sample_012_scrape_backoff(
                min_delay=min_delay, max_delay=max_delay, multiplier=multiplier
            )
        except Exception:
            base_delay = random.uniform(min_delay, max_delay)
            delay = min(base_delay * max(multiplier, 1.0), 60.0)
        log = self._pacer_log()
        if _pacer_env_truthy("STREAM_VERBOSE_LOGS", "false") or delay >= 8.0:
            log.info(f"[NO-QUOTA] Scrape backoff delay: {delay:.1f}s")
        else:
            log.debug(f"[NO-QUOTA] Scrape backoff delay: {delay:.1f}s")
        time.sleep(delay)

    def _is_channel_rate_limited(self, channel_id: str) -> tuple[bool, float]:
        """Check if a channel is currently cooling down after a rate limit event."""
        cooldowns = getattr(self, "channel_cooldowns", None)
        if not isinstance(cooldowns, dict):
            return False, 0.0
        expires_at = cooldowns.get(channel_id)
        if not expires_at:
            return False, 0.0
        remaining = expires_at - time.time()
        if remaining > 0:
            return True, remaining
        cooldowns.pop(channel_id, None)
        return False, 0.0

    def _register_rate_limit(self, channel_id: str, channel_name: Optional[str] = None) -> float:
        """Record a rate-limit hit and schedule a cooldown for the channel."""
        cooldown = random.uniform(180.0, 420.0)
        cooldowns = getattr(self, "channel_cooldowns", None)
        if not isinstance(cooldowns, dict):
            cooldowns = {}
            self.channel_cooldowns = cooldowns
        cooldowns[channel_id] = time.time() + cooldown
        self.last_rate_limit = time.time()
        name = channel_name or channel_id
        self._pacer_log().warning(
            f"[RATE-LIMIT] Triggered for {name}; cooling down {cooldown:.0f}s before retry"
        )
        return cooldown

    def _register_captcha_hit(self) -> float:
        """Handle CAPTCHA / bot-challenge detection with human-scale escalating cooldown."""
        self.consecutive_captcha_count = int(getattr(self, "consecutive_captcha_count", 0)) + 1
        try:
            base_cooldown = max(60.0, float(os.getenv("YT_CAPTCHA_COOLDOWN_BASE_SEC", "900")))
        except ValueError:
            base_cooldown = 900.0
        cooldown = min(base_cooldown * (2 ** (self.consecutive_captcha_count - 1)), 3600.0)
        cooldown += random.uniform(30.0, 180.0)
        self.captcha_cooldown_until = time.time() + cooldown
        self.max_videos_to_check = 1

        log = self._pacer_log()
        log.warning("[CAPTCHA] Backoff activated:")
        log.warning(f"  - Global cooldown: {cooldown:.0f}s (no scraping during cooldown)")
        log.warning(f"  - Video candidates reduced: {self.max_videos_to_check}")
        log.warning("  - Session cookies preserved")
        log.warning(f"  - Consecutive CAPTCHAs: {self.consecutive_captcha_count}")
        return cooldown

    def _is_in_captcha_cooldown(self) -> tuple[bool, float]:
        """Check if we're in global CAPTCHA cooldown mode."""
        until = getattr(self, "captcha_cooldown_until", None)
        if not until:
            return False, 0.0
        remaining = until - time.time()
        if remaining > 0:
            return True, remaining
        self.captcha_cooldown_until = None
        self.max_videos_to_check = 3
        return False, 0.0

    def _reset_captcha_state(self) -> None:
        """Reset CAPTCHA state after successful request (no CAPTCHA)."""
        cnt = int(getattr(self, "consecutive_captcha_count", 0))
        if cnt > 0:
            self.consecutive_captcha_count = max(0, cnt - 1)
            if self.consecutive_captcha_count == 0:
                self.max_videos_to_check = 3
                self._pacer_log().info("[CAPTCHA] Backoff state reset after successful requests")
