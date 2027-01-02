# `GEOZE` Memory Architecture (`WSP 60`)

- **Transactional Player & Receipt State (`WSP 78`)**: Stored via `ModuleDB("geoze_mud")` (`geoze_mud_players`, `geoze_mud_receipts`) inside the shared `FoundUps` SQLite database (`data/foundups.db` or `FOUNDUPS_DB_PATH`).
- **AutoResearcher Trials & Per-NPC Champions**: Stored outside tracked Git paths under gitignored `data/geoze_autoresearch/` (or explicit non-`C:` `GEOZE_AUTORESEARCH_DIR`), lazily created only during `evaluate_candidates(...)` runs (`npc_champions.json` + append-only `npc_autoresearch_trials.jsonl`).
- **Soundboard OBS Event Queue & Decoded WAV Cache**: Stored outside tracked Git paths under gitignored `data/geoze_sfx/` (or explicit non-`C:` `GEOZE_SFX_DATA_DIR`), lazily created only when `GEOZE_SFX_ENABLED=true` (`obs_events.json` for `geoze_obs_soundboard.html` and `wav_cache/*.wav` for `pc_speaker` PCM16 volume scaling).
- **Invariants**: Zero tracked state files, zero `C:` drive writes, and zero implicit disk writes under sealed CI (`PYTHON_DOTENV_DISABLED=1`).
