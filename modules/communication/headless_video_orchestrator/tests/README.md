# Headless Video Orchestrator Offline Tests

Run from the checkout root using the vetted repository virtualenv:

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
& "O:/Foundups-Agent/.venv/Scripts/python.exe" -B -m pytest modules/communication/headless_video_orchestrator/tests -o addopts=""
```

Tests synthesize small local PNG/audio/MP4/SQLite fixtures via `ffmpeg`/`ffprobe`/`sqlite3` in `tmp_path` (`test_headless_video_orchestrator.py`, `test_video_lab_bridge.py`, `test_r11_short_qa_and_variant_prep.py`, `test_livestream_condenser.py`, `test_antifafm_song_catalog_and_mv.py`, `test_blood_wasm_kernel.py`) with zero network, browser, OAuth, or paid provider calls. Synthetic fixtures prove deterministic pipeline contracts, zero-import `Blood v0.0.26` freestanding `.wasm` SHA-256 & cross-language differential parity (`WSP_71`), 1-frame ROI black-flash detection & mid-GOP continuous Short assembly, non-truncating 4–6 line verbatim caption fitting, source-static slide vs inserted-freeze classification, R11 channel-variant/Short coordination & spoken-CTA public release hold, AntifaFM 300-song non-repeating catalog rotation, LEGO stepped-plate and B-roll clip MV assembly, crop-ratio math, motion-label honesty, decode verification, and dry-run gating — not creative comedy quality.
