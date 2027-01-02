# Tests — Whack-a-Magat DAE

Run unit tests:
```bash
pytest modules/gamification/whack_a_magat/tests/test_quake_sound_announcer.py -q
pytest modules/gamification/tests/test_whack.py -q
```

Coverage target: [GREATER_EQUAL]90% for `whack.py` and `quake_sound_announcer.py`.

## Test Suites & Scripts

- **`test_quake_sound_announcer.py`** - Unit and integration tests for handle speech sanitization, `Foundupps`/`Un Dow Doo` phonetic normalization, 4-act Quake × Duke Nukem × Lower `"See you in hell."` decomposition & downward pitch glide, HTTP `402` API circuit breaker, live-time historical cutoff across `QuakeSoundAnnouncer`/`ChatPoller`/`EventHandler`, SHA-256 WAV caching, priority queue/cooldown worker lifecycle, `PYTEST_CURRENT_TEST` speaker isolation guard, and `TimeoutManager.record_timeout` integration.
- **`check_magadoom_leaders.py`** - Quick utility to check MAGADOOM HGS leaderboard and MOD leaders

Notes:
- Tests are platform-agnostic; adapters are validated separately with mocks.
