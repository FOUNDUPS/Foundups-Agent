# TestModLog — MAGADOOM Whack-a-Magat DAE

## 2027-01-02 — Higher Killing Spree Register, Psychoacoustic Loudness Maximizer & 20-Line Duke Nukem 3D Arsenal (`v6`)

- Expanded `tests/test_quake_sound_announcer.py` (`11/11` passing) covering `spree_high` (`+5`/`+8` pitch XML + rising `_apply_terminal_pitch_glide`), 20-line `DUKE_NUKEM_ARSENAL` rotation (`"Let God sort 'em out!"` + `(?<!\w)'em\b -> them` phonetic rewrite), `QuakeSoundAnnouncer.set_volume(...)`, and `_psychoacoustic_loudness_maximize` RMS gain and `<=0.985` ceiling limiting. WSP 5, 22, 62, 97.

## 2027-01-02 — Duke Nukem × Quake Pattern Vocalizer, Circuit Breaker & Live-Time Cutoff Suite

**WSP References**: WSP 22, WSP 34, WSP 50, WSP 62, WSP 71, WSP 91, WSP 97

- Expanded `tests/test_quake_sound_announcer.py` (`11/11` passing) covering:
  - `normalize_for_vocalizer_phonetics` (`"Found Ups" -> "Foundupps"`, `"Un Dao Du" -> "Un Dow Doo"`, `"B F G 9000" -> "B.F.G. nine thousand"`, `"24 hours" -> "twenty-four hours"`).
  - `decompose_callout_into_acts` 4-register decomposition (`herald` -> `apocalypse` -> `duke_swagger` + shotgun cock -> `hell_drop` `"See you in hell."` and `duke_finisher` on shorter timeouts / multi-whacks) + `_apply_terminal_hell_glide`.
  - `_DISABLED_API_PROVIDERS` fast HTTP `402` billing/quota circuit breaker.
  - 3-layer live-time-only historical event cutoff across `QuakeSoundAnnouncer` (`historical_event_skipped`), `ChatPoller._is_historical_event`, and `EventHandler.attach_time_utc`.

## 2027-01-02 — Quake III Arena PC Speaker Sound Announcer Suite

**WSP References**: WSP 22, WSP 34, WSP 50, WSP 62, WSP 71, WSP 91, WSP 97

- Added `tests/test_quake_sound_announcer.py` covering:
  - `sanitize_handle_for_speech` ecosystem pronunciations (`UnDaoDu`, `Move2Japan`, `antifaFM`, `Foundups`), URL/command-injection stripping, slur blocking, and 28-char bounding.
  - `build_quake_callout` Rank-Up (`HUNTER` / `Seasoned Warrior` / `Shadow Warrior`), 24h `APOCALYPSE` banishment (`"See you in hell!"`), `BFG 9000`, `DOUBLE WHACK`, `KILLING SPREE`, and `FIRST BLOOD`.
  - Procedural 16-bit PCM arena stinger RIFF generation, FFmpeg DSP transform, and SHA-256 disk cache deduplication (`0` duplicate TTS calls on cache hit).
  - Bounded worker queue, raid cooldown throttling vs. priority-3 Apocalypse bypass, `get_health_status()`, and deterministic `shutdown()`.
  - `PYTEST_CURRENT_TEST` speaker mute guard and `TimeoutManager.record_timeout` end-to-end integration.
