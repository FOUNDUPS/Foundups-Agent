"""
012 Behavior Simulation (Anti-Automation Detection)
====================================================

Simulates 012-like browser interaction patterns to evade automation detection.
012 = Principal 012's natural interaction cadence (randomized timing, realistic movements).

This is a reusable "lego block" for any Social Media DAE.

WSP References: WSP 77 (AI Coordination), WSP 91 (Observability)

NOTE: Class/function names use "Human" for backward compatibility.
      Future refactor: Rename to O12Behavior, o12_delay, etc.
"""

import os
import random
import time
import math
from typing import Tuple, List
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys


def get_0102_behavior_interface(default: str = "0102") -> str:
    """
    Resolve the 0102 behavior interface mode.

    We keep backward compatibility with earlier env var names and values.
    (Some older labels were STT noise; they are treated as aliases.)
    """
    raw = (
        os.getenv("YT_0102_BEHAVIOR_INTERFACE")
        or os.getenv("YT_BEHAVIOR_INTERFACE")
        or os.getenv("YT_BEHAVIOR_PROFILE")          # legacy
        or os.getenv("WSP_BEHAVIOR_PROFILE")         # legacy
        or default
    )
    mode = (raw or "").strip().upper()
    if mode == "0102":
        return "0102"
    # Anything else collapses to the single supported interface.
    return "0102"


class HumanBehavior:
    """Simulates 012-like browser interactions (anti-automation detection)."""

    def __init__(self, driver):
        self.driver = driver
        # Explicit initialization with default values
        self._last_x = None
        self._last_y = None

    @property
    def last_x(self):
        return getattr(self, "_last_x", None)

    @last_x.setter
    def last_x(self, value):
        self._last_x = value

    @property
    def last_y(self):
        return getattr(self, "_last_y", None)

    @last_y.setter
    def last_y(self, value):
        self._last_y = value

    def human_delay(self, base: float, variance: float = 0.5) -> float:
        """
        Generate right-skewed delay simulating 012 reaction time within [base*(1-variance), base*(1+variance)].
        """
        from modules.infrastructure.shared_utilities.delay_utils import (
            sample_012_reaction_delay,
        )
        return sample_012_reaction_delay(base, variance)

    def human_cooldown_delay(self, min_sec: float = 12.0, max_sec: float = 65.0) -> float:
        """Sample a natural 012 micro-cooldown pause (reading, sipping tea, glancing across tabs)."""
        from modules.infrastructure.shared_utilities.delay_utils import (
            sample_012_bounded_delay,
        )
        return sample_012_bounded_delay(min_sec, max_sec, skew_alpha=1.9, skew_beta=3.3)

    def bezier_curve(self, start: Tuple[int, int], end: Tuple[int, int],
                     control_points: int = 2) -> List[Tuple[int, int]]:
        """
        Generate Bezier curve points for natural mouse movement.
        """
        x1, y1 = start
        x2, y2 = end

        # Control points create the "wobble" in mouse movement
        cp1_x = x1 + random.randint(-50, 50)
        cp1_y = y1 + random.randint(-50, 50)
        cp2_x = x2 + random.randint(-50, 50)
        cp2_y = y2 + random.randint(-50, 50)

        # Generate points along Bezier curve
        points = []
        steps = random.randint(15, 25)  # Slower movement

        for i in range(steps + 1):
            t = i / steps

            # Cubic Bezier formula
            x = (
                (1 - t)**3 * x1 +
                3 * (1 - t)**2 * t * cp1_x +
                3 * (1 - t) * t**2 * cp2_x +
                t**3 * x2
            )
            y = (
                (1 - t)**3 * y1 +
                3 * (1 - t)**2 * t * cp1_y +
                3 * (1 - t) * t**2 * cp2_y +
                t**3 * y2
            )

            points.append((int(x), int(y)))

        return points

    def move_to_element_human_like(self, element, pause_before_click: bool = True):
        """
        Move mouse to element with human-like Bezier curve path.
        """
        raw_vw = self.driver.execute_script("return window.innerWidth")
        raw_vh = self.driver.execute_script("return window.innerHeight")
        viewport_width = int(raw_vw) if isinstance(raw_vw, (int, float)) and raw_vw > 0 else 1280
        viewport_height = int(raw_vh) if isinstance(raw_vh, (int, float)) and raw_vh > 0 else 720
        
        if self.last_x is None or self.last_y is None:
            current_x = viewport_width // 2
            current_y = viewport_height // 2
        else:
            current_x = self.last_x
            current_y = self.last_y

        location = getattr(element, "location", None) or {"x": current_x, "y": current_y}
        size = getattr(element, "size", None) or {"width": 24, "height": 24}
        width = max(3, int(size.get("width") or 24))
        height = max(3, int(size.get("height") or 24))

        # Target random point within element
        offset_x = random.randint(-max(1, width // 3), max(1, width // 3))
        offset_y = random.randint(-max(1, height // 3), max(1, height // 3))

        target_x = int(location.get("x", current_x)) + width // 2 + offset_x
        target_y = int(location.get("y", current_y)) + height // 2 + offset_y

        # Generate Bezier curve for mouse movement
        curve_points = self.bezier_curve(
            (current_x, current_y),
            (target_x, target_y)
        )

        # Move mouse along curve with variable speed
        action = ActionChains(self.driver)

        # "Prime" the mouse movement
        try:
            action.move_by_offset(0, 0).pause(0.01)
        except:
            pass

        last_x, last_y = current_x, current_y
        for i, (x, y) in enumerate(curve_points):
            # Slow down movement significantly for stability
            delay = random.uniform(0.02, 0.04) 

            dx = x - last_x
            dy = y - last_y

            if dx != 0 or dy != 0:
                action.move_by_offset(dx, dy)
                action.pause(delay)
                last_x, last_y = x, y

        # Track last position
        self.last_x = last_x
        self.last_y = last_y

        # Hover pause before clicking
        if pause_before_click:
            hover_time = self.human_delay(0.4, 0.5)
            action.pause(hover_time)

        return action

    def human_click(self, element):
        """Click element with human-like mouse movement and timing."""
        action = self.move_to_element_human_like(element, pause_before_click=True)
        action.click()
        action.pause(self.human_delay(0.1, 0.8))
        action.perform()
        time.sleep(self.human_delay(0.3, 0.5))

    def human_type(self, element, text: str):
        """Type text with human-like timing and occasional typos.
        
        Uses YT_012_TYPING_VARIANCE env var for configurable variance (default 0.5 = 50%).
        Contenteditable Polymer surfaces (e.g. YouTube Studio Ask Studio) skip .clear()
        and preserve exact token fidelity while maintaining 012 Bezier click + cadence.
        This is a reusable lego block for any social media DAE.
        """
        self.human_click(element)
        is_contenteditable = False
        try:
            ce_attr = element.get_attribute("contenteditable")
            is_contenteditable = isinstance(ce_attr, str) and ce_attr.strip().lower() == "true"
        except Exception:
            is_contenteditable = False

        if not is_contenteditable:
            element.clear()
        fast_studio = os.getenv("YT_012_STUDIO_TYPING_SPEED", "fast").strip().lower() != "slow"
        time.sleep(self.human_delay(0.08 if fast_studio else 0.2, 0.35))

        # 012 Behavior: Configurable typing variance (default 50%)
        typing_variance = float(os.getenv("YT_012_TYPING_VARIANCE", "0.5"))

        if is_contenteditable and (fast_studio or len(text) > 120):
            # Fast 012 touch-typist word-burst cadence for Studio Ask / Polymer contenteditable boxes:
            # 4-10 char word bursts with micro-pauses (~1.2-2.2s total instead of ~40s), zero typos, zero raw '\n'.
            idx = 0
            words_typed = 0
            n = len(text)
            while idx < n:
                ch = text[idx]
                if ch in "\r\n":
                    if ch == "\n":
                        element.send_keys(" ")
                        words_typed += 1
                    idx += 1
                    continue
                if ch == " ":
                    element.send_keys(ch)
                    idx += 1
                    words_typed += 1
                    pause_base = 0.016 if fast_studio else (0.26 if words_typed % 12 == 0 else 0.075)
                    time.sleep(self.human_delay(pause_base, typing_variance))
                elif not fast_studio and ch in ".,!?:;{}[]\"'":
                    element.send_keys(ch)
                    idx += 1
                    time.sleep(self.human_delay(0.095, typing_variance))
                else:
                    max_burst = random.randint(6, 14) if fast_studio else random.randint(1, 3)
                    burst_len = min(max_burst, n - idx)
                    stop_chars = " \r\n" if fast_studio else " .,!?:;{}[]\"'\r\n"
                    end_idx = idx
                    while end_idx < idx + burst_len and text[end_idx] not in stop_chars:
                        end_idx += 1
                    chunk = text[idx:max(idx + 1, end_idx)]
                    element.send_keys(chunk)
                    idx += len(chunk)
                    per_char = 0.0035 if fast_studio else 0.028
                    time.sleep(self.human_delay(per_char * len(chunk), typing_variance))
            time.sleep(self.human_delay(0.12 if fast_studio else 0.45, 0.4))
            return

        char_scale = 0.35 if (fast_studio and len(text) > 32) else 1.0
        for i, char in enumerate(text):
            if char == ' ':
                delay = self.human_delay(0.12 * char_scale, typing_variance + 0.1)
            elif char in '.,!?':
                delay = self.human_delay(0.16 * char_scale, typing_variance)
            else:
                delay = self.human_delay(0.064 * char_scale, typing_variance)

            if not is_contenteditable and not fast_studio and random.random() < 0.05 and i > 0:
                wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
                element.send_keys(wrong_char)
                time.sleep(self.human_delay(0.15, typing_variance))
                element.send_keys(Keys.BACKSPACE)
                time.sleep(self.human_delay(0.1, typing_variance * 0.8))

            element.send_keys(char)
            time.sleep(delay)

        time.sleep(self.human_delay(0.18 if fast_studio else 0.5, 0.5))

    def scroll_to_element(self, element):
        """Scroll to element with human-like smooth scrolling."""
        y_position = element.location['y']
        current_scroll = self.driver.execute_script("return window.pageYOffset")
        distance = y_position - current_scroll
        steps = random.randint(8, 15)
        step_size = distance / steps

        for i in range(steps):
            self.driver.execute_script(f"window.scrollBy(0, {step_size})")
            time.sleep(self.human_delay(0.02, 0.5))

        time.sleep(self.human_delay(0.3, 0.5))

    def random_micro_movement(self):
        """Add random micro mouse movements."""
        action = ActionChains(self.driver)
        for _ in range(random.randint(2, 5)):
            dx = random.randint(-20, 20)
            dy = random.randint(-20, 20)
            action.move_by_offset(dx, dy)
            action.pause(self.human_delay(0.1, 0.8))
        action.perform()

    def should_perform_action(self, probability: float = 0.85) -> bool:
        """
        Randomly decide whether to perform action.

        NOTE: Legacy API kept for backward compatibility.
        If YT_ACTION_RANDOMNESS_MODE=dynamic (default), we do a "dice-on-dice" draw:
        - roll a probability distribution around the provided bias,
        - then roll the outcome.
        This avoids stable, fixed-percent signatures.
        """
        mode = (os.getenv("YT_ACTION_RANDOMNESS_MODE") or "dynamic").lower()  # dynamic|fixed
        interface = get_0102_behavior_interface(default="0102")

        p = max(0.0, min(1.0, float(probability)))
        if mode == "fixed":
            return random.random() < p

        # Dice-on-dice probability (SystemRandom via random module uses OS entropy)
        rng = random.SystemRandom()

        # 0102 interface: higher variability by design (anti-fingerprint)
        jitter_max = 0.30
        jitter = rng.random() * jitter_max
        p2 = max(0.0, min(1.0, p + rng.uniform(-jitter, jitter)))

        # Stronger heavy-tail (more natural variability)
        k = 0.6 + 9.0 * (rng.random() ** 2.0)
        alpha = max(0.2, p2 * k)
        beta = max(0.2, (1.0 - p2) * k)
        drawn = rng.betavariate(alpha, beta)

        # Rare pattern breakers
        if rng.random() < 0.02:
            drawn = 0.0
        if rng.random() < 0.01:
            drawn = 1.0

        return rng.random() < max(0.0, min(1.0, drawn))

    def random_pause_thinking(self):
        """Random pause simulating 012 reading/thinking cadence with occasional heavier reflection."""
        if "PYTEST_CURRENT_TEST" not in os.environ and random.SystemRandom().random() < 0.14:
            time.sleep(self.human_cooldown_delay(3.5, 11.5))
            return
        time.sleep(self.human_delay(1.6, 0.6))


# Per-driver active instance (rebinds cleanly across dual-browser Chrome :9222 + Edge :9223)
_human_behavior_instance = None

def get_human_behavior(driver):
    """Get or create HumanBehavior bound to the given driver (legacy name)."""
    global _human_behavior_instance
    if _human_behavior_instance is None or (driver is not None and _human_behavior_instance.driver is not driver):
        _human_behavior_instance = HumanBehavior(driver)
    return _human_behavior_instance


def get_012_behavior(driver):
    """Get or create 012 behavior instance bound to the given driver (preferred name)."""
    return get_human_behavior(driver)
