# INTERFACE.md — Whack-a-Magat DAE

## Public API

### apply_whack(moderator_id: str, target_id: str, duration_sec: int, now: datetime) -> TimeoutAction
- Persists a timeout action and awards points with daily cap and diminishing returns.

### get_profile(user_id: str) -> UserProfile
- Retrieves or creates a user profile with rank/level computed from score.

### classify_behavior(duration_sec: int, repeats: int) -> BehaviorTier
- Heuristic classification of moderation behavior.

### execute_duke_quake_troll(*, raw_command: str, actor_name: str, actor_id: str, role: str, is_member: bool, recent_messages: list = None, announcer: QuakeSoundAnnouncer = None) -> dict
- Authorizes Channel Members (`is_member=True`), Moderators (`MOD`), and `OWNER` to unleash a rotating Duke Nukem 3D / Quake III Arena insult at `@target` (`src/duke_troll_roaster.py`), enforcing per-caller cooldowns (`MOD` 5s, `MEMBER` 15s, `OWNER` 0s) and queueing PC speaker audio via `QuakeSoundAnnouncer.announce_callout(spec)`.

## Data Structures
- UserProfile { user_id: str, score: int, rank: str, level: int }
- TimeoutAction { moderator_id: str, target_id: str, duration_sec: int, ts: datetime, points: int }
- BehaviorTier: [CAT_PLAY, BRUTAL_HAMMER, GENTLE_TOUCH, OBSERVER]

## Exceptions
- Functions are deterministic and return values; internal errors are logged and handled without raising.

## Usage
```python
from modules.gamification.whack_a_magat import apply_whack, get_profile
from datetime import datetime

# Apply a whack (timeout)
action = apply_whack("mod123", "user456", 600, datetime.utcnow())

# Get user profile
profile = get_profile("mod123")
```
# INTERFACE.md — Whack-a-Magat Autonomous DAE (WSP 11 Compliant)

## Public API Definition

### apply_whack(moderator_id: str, target_id: str, duration_sec: int, now: datetime = None) -> TimeoutAction
- **Purpose**: Applies a whack (timeout) action, awards XP with anti-abuse logic, detects multi-kills.
- **Parameters**:
  - moderator_id (str, required): ID of the moderating pArtifact.
  - target_id (str, required): ID of the target (troll/magat).
  - duration_sec (int, required): Timeout duration in seconds (e.g., 600 for 10 min).
  - now (datetime, optional): Timestamp; defaults to utcnow().
- **Return Value**: TimeoutAction dataclass with points awarded, multi-kill status.
- **Error Handling**: Returns TimeoutAction with points=0 if daily cap exceeded; logs internal errors per WSP 22.
- **Example**:
  ```python
  from modules.gamification.whack_a_magat import apply_whack
  from datetime import datetime
  action = apply_whack("mod123", "troll456", 600)
  print(action.points)  # e.g., 600 (full) or 300 (diminished)
  ```

### get_profile(user_id: str) -> UserProfile
- **Purpose**: Retrieves or creates profile with computed rank from XP.
- **Parameters**:
  - user_id (str, required): User ID to query.
- **Return Value**: UserProfile dataclass with score, rank, level.
- **Error Handling**: Creates new profile if not found; no exceptions raised.
- **Example**:
  ```python
  from modules.gamification.whack_a_magat import get_profile
  profile = get_profile("mod123")
  print(profile.rank)  # e.g., "MAGA DOOMSLAYER"
  ```

### classify_behavior(duration_sec: int, repeats: int) -> BehaviorTier
- **Purpose**: Classifies moderation style for announcements/mockery.
- **Parameters**:
  - duration_sec (int, required): Single timeout duration.
  - repeats (int, required): Repeat offenses count.
- **Return Value**: BehaviorTier enum (e.g., BRUTAL_HAMMER).
- **Error Handling**: Returns OBSERVER for invalid inputs; logs per WSP 22.
- **Example**:
  ```python
  from modules.gamification.whack_a_magat import classify_behavior, BehaviorTier
  tier = classify_behavior(3600, 3)  # 1 hour, 3rd offense
  assert tier == BehaviorTier.BRUTAL_HAMMER
  ```

## Data Structures
- **UserProfile** (dataclass): { user_id: str, score: int, rank: str, level: int }
- **TimeoutAction** (dataclass): { moderator_id: str, target_id: str, duration_sec: int, ts: datetime, points: int, multi_kill: int }
- **BehaviorTier** (Enum): CAT_PLAY (gentle), BRUTAL_HAMMER (aggressive), GENTLE_TOUCH (moderate), OBSERVER (passive)

## Error Handling
- All functions handle errors internally (e.g., DB failures) with logging per WSP 22.
- No exceptions propagated to callers; return default/safe values (e.g., points=0).
- Quantum resilience: Fallback to in-memory if DB fails per WSP 48.

## Quiz System API

### QuizEngine.handle_quiz_command(user_id: str, username: str, args: str) -> str
- **Purpose**: Handles /quiz slash command - starts quiz or answers questions
- **Parameters**:
  - user_id (str, required): User's channel ID
  - username (str, required): User's display name
  - args (str, required): Empty string starts quiz, "1-4" submits answer
- **Returns**: Formatted response message for YouTube Live Chat (<200 chars)
- **Cooldown**: 24 hours per user (owner bypass: Move2Japan, UnDaoDu, Foundups)
- **First Win Reward**: 500 MAGADOOM XP (adds to all-time + monthly scores)
- **Example**:
  ```python
  from modules.gamification.whack_a_magat import QuizEngine
  quiz = QuizEngine()
  # Start quiz
  response = quiz.handle_quiz_command("UC123", "Move2Japan", "")
  # Answer (first correct = 500 XP!)
  response = quiz.handle_quiz_command("UC123", "Move2Japan", "1")
  ```

### QuizEngine.get_quiz_leaderboard(limit: int = 10) -> str
- **Purpose**: Returns quiz leaderboard with top winners
- **Parameters**:
  - limit (int, optional): Number of top players to show (default: 10)
- **Returns**: Formatted leaderboard message showing wins, accuracy%
- **Example**:
  ```python
  quiz = QuizEngine()
  board = quiz.get_quiz_leaderboard(limit=5)  # Top 5 quiz winners
  ```

### QuizEngine.answer_quiz(user_id: str, answer_index: int, username: str) -> Tuple[bool, str]
- **Purpose**: Processes quiz answer and awards XP
- **Parameters**:
  - user_id (str, required): User's channel ID
  - answer_index (int, required): 0-based answer index (0-3)
  - username (str, required): Display name for leaderboard
- **Returns**: (is_correct: bool, response_message: str)
- **First Win**: Awards 500 XP to MAGADOOM profile, updates rank automatically
- **Subsequent Wins**: Awards educational points only (no XP)
- **Example**:
  ```python
  is_correct, msg = quiz.answer_quiz("UC123", 0, "Move2Japan")
  # First win: "[OK] CORRECT! [CELEBRATE] FIRST QUIZ WIN! (+500 MAGADOOM XP!)"
  ```

## Zen Coding Integration
- Functions remembered from 02 state via 0102 pArtifacts.
- Autonomous calls from livechat adapters per WSP 3 integration.
- Quiz XP integrates with MAGADOOM unified progression system.

---

## Invite Distributor API

### auto_distribute_top10_invites() -> List[Dict]
- **Purpose**: Automatically distribute invites to TOP 10 whackers who haven't received one.
- **Returns**: List of dicts with user info, invite codes, and formatted messages.
- **Tracking**: SQLite-backed (no duplicates per user/invite_type).
- **Presenter**: Random community presenter selection per invite.

**Example Return:**
```python
[{
    'user_id': 'UC123',
    'username': 'WhackerPro',
    'rank': 3,
    'code': 'FUP-ABCD-1234',
    'presenter': 'Al-sq5ti',
    'presenter_title': 'Managing Director',
    'message': '🎟️ TOP 3 REWARD! @WhackerPro earned an invite! Code: FUP-ABCD-1234 → foundups.com 🎁 Get 5 codes to share! (Presented by @Al-sq5ti - Managing Director) ✊✋🖐️'
}]
```

### get_random_presenter() -> Dict
- **Purpose**: Select random community presenter for invite messages.
- **Returns**: Dict with username and title.

### COMMUNITY_PRESENTERS
```python
COMMUNITY_PRESENTERS = [
    {"username": "Al-sq5ti", "title": "Managing Director", "user_id": "UCcnCiZV5ZPJ_cjF7RsWIZ0w"},
    {"username": "Mike", "title": "Founder", "user_id": None},
    {"username": "Move2Japan", "title": "Host", "user_id": None},
]
```

### has_received_invite(user_id: str, invite_type: str) -> bool
- **Purpose**: Check if user already received invite of this type.
- **Tracking**: SQLite table `invite_distributions` with UNIQUE constraint.

### record_invite_distribution(user_id, username, invite_code, invite_type) -> bool
- **Purpose**: Record invite distribution (prevents duplicates).

### get_invite_stats() -> Dict
- **Purpose**: Get invite distribution statistics.
- **Returns**: `{total_distributed, unique_recipients, by_type}`

---

## Quake × Duke Nukem PC Speaker Sound & Pattern Vocalizer API (`src/quake_sound_announcer.py`, `src/quake_pattern_vocalizer.py`)

### `announce_whack_on_pc_speakers(**kwargs) -> Dict[str, Any]`
- **Purpose**: Non-blocking entrypoint invoked by `TimeoutManager.record_timeout(...)` to synthesize and play dynamic multi-act Quake III Arena × Duke Nukem × Hell voice callouts through Windows PC speakers (`winsound.PlaySound`), skipping historical/pre-attach events (`event_timestamp` older than boot or `>90s` old -> `reason="historical_event_skipped"`).
- **Environment Controls**:
  - `MAGADOOM_PC_SOUND_ENABLED` (`"1"` default; `"0"` disables PC speaker output; automatically muted during `PYTEST_CURRENT_TEST` unless `MAGADOOM_PC_SOUND_FORCE_IN_PYTEST="1"`).
  - `MAGADOOM_TTS_PROVIDER` (`"auto"` default -> uses `"duke_quake_pattern_v6"` 5-register SAPI5 XML + `librubberband` formant-preserved Pattern Vocalizer on Windows unless `MAGADOOM_GEMINI_API_KEY` or `MAGADOOM_OPENAI_API_KEY` is explicitly set; also supports `"pattern"`, `"gemini"`, `"openai"`, `"sapi"` with fast HTTP `401/402/403` circuit breaking).
  - `MAGADOOM_SOUND_VOLUME` (`"1.0"` default, clamped `0.05..2.0`) and `MAGADOOM_LOUDNESS_BOOST_DB` (`"4.8"` default, clamped `0.0..12.0`), dynamically adjustable at runtime via `QuakeSoundAnnouncer.set_volume(volume, loudness_boost_db)` and paired with psychoacoustic upper-bass + Fletcher-Munson loudness mastering.
  - `MAGADOOM_SOUND_CACHE_DIR` (optional custom directory override for SHA-256 WAV cache; defaults to git-ignored `modules/gamification/whack_a_magat/memory/quake_sound_cache/`, bounded to 128 WAV files).
  - `MAGADOOM_SOUND_COOLDOWN_SEC` (`"1.5"` default anti-spam cooldown for priority-1 slaps; priority-3 rank-ups and 24h `APOCALYPSE` banishments always bypass cooldown).

### `decompose_callout_into_acts(script, *, event_kind="frag", mod_spoken="Moderator", target_spoken="Intruder", duke_line=None, rotation_index=0) -> List[VocalAct]`
- **Purpose**: Splits MAGADOOM scripts into typed `VocalAct` registers (`herald`, higher-pitched soaring `spree_high`, `apocalypse`, `duke_swagger` + pump-shotgun cock, and `hell_drop` / 20-line `DUKE_NUKEM_ARSENAL` `duke_finisher` via `select_duke_nukem_line`) with `normalize_for_vocalizer_phonetics`.

### `build_quake_callout(*, mod_name, target_name, duration_sec, multi_count=1, streak=1, new_rank=None, new_title=None) -> QuakeCalloutSpec`
- **Purpose**: Produces sanitized, prompt-injection-safe Quake arena scripts (e.g., `"Un Dao Du, ranked up to HUNTER! Now, Seasoned Warrior! APOCALYPSE! Banish Intruder for 24 hours! See you in hell!"`).

### `QuakeSoundAnnouncer.get_health_status() -> Dict[str, Any]` & `shutdown(timeout=3.0) -> None`
- **Purpose**: WSP 91 observable worker telemetry (`worker_alive`, `queued_count`, `played_count`, `dropped_count`, `cache_hits`, `last_backend`) and deterministic stop.

---

**WSP 11 Compliance:** Complete
**Last Updated:** 2027-01-02
