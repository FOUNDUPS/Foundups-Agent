# O2ing Defensive 7-Layer Evidence Sidecar & Transport Monitor

**Domain**: `modules/ai_intelligence/o2ing_evidence_monitor`
**Kitchen Work Order**: `O2ING-SIGNAL-ARTIFACT-20261227#S04-LOCAL-EVIDENCE-SIDECAR` (cross-ref `O2ING-ARCHIVE-20261212`, `O2ING-IDENTITY-20261210`)
**Formal Verification**: `Blood v0.0.26` (`yt_dae_kernel.wasm`, `36,065` bytes, `0` host imports, Z3 `pkg/verify` `Verdict.Proved`)

## Architecture & Dormant-Until-Triggered Sentinel

Integrated directly into `main.py` (via zero-net-line-growth delegation in `o2ing_cli_dispatch.py`) and `AutoModeratorDAE` (`LiveChatCore` + `YouTubeDAEHeartbeat`), keeping every module file strictly `<= 500` lines (`WSP_62`).

1. **`DORMANT_SENTINEL` (Default Idle State)**:
   - Zero audio ring buffers open, zero Whisper model weights resident in RAM, zero `.flac` chunk writes.
   - Watches lightweight triggers: explicit `O2ING_START` / `"We are O2ing"` markers, live `@UnDaoDu` broadcast bearing an `O2ing` / `0102` title, or CLI `--youtube --o2ing` / `--o2ing-start`.
2. **`ARMED_ACTIVE_CAPTURE` (Active O2ing Session)**:
   - Captures channel-separated Dual-Bus Audio in isolated background threads fed into a bounded ring buffer (`dropped_frames` logged on backpressure; zero `asyncio` loop stalls):
     - **Output Bus (`tts_output`)**: `1. wasapi_speaker_loopback` (native Windows Core Audio `IAudioClient` `AUDCLNT_STREAMFLAGS_LOOPBACK`) -> `2. system_audio_monitor` (`VB-Audio CABLE Output` / `Stereo Mix`) -> `3. explicit_session_endpoint` (`YT_O2ING_OUTPUT_DEVICE`) -> `4. microphone_degraded_fallback` (tagged `degraded_acoustic_fallback: true`, blocking digital-waveform claims).
     - **Input Bus (`spoken_input`)**: Dedicated microphone endpoint kept separate from speaker loopback via synchronized multi-role Windows WASAPI capture (`o2ing_dual_wasapi.py`).
   - Runs built-in DAE Auto-Researcher (`dae_auto_researcher.py`) combining 4-channel Scheduling/Indexing/WSP-15-Spool/Video-Lab vitals, WRE skill discovery, and `SelfResearchRefresher` into ranked `WSP 15` (`MPS P0..P3`) `"How could we improve?"` proposals (`logs/dae_auto_researcher_status.json`).
   - Runs unbiased local CPU STT (`openai-whisper` `base.en` on CPU `float32` `numpy` arrays, `initial_prompt=None`, `itn_enabled=False`, zero GPU VRAM consumption on 6 GiB GPUs).
   - Stores strictly separated 7+1 layers (`spoken_input`, `stt_output`, `generated_text`, `tts_output`, `history_persistence`, `network_telemetry`, `device_telemetry`, `manual_annotation`) in both append-only UTF-8 JSONL and SQLite WAL (`BEFORE UPDATE`/`DELETE` immutability triggers + SHA-256 hash chain + automatic PII/credential redaction) under git-ignored `.data/o2ing_sidecar/<session_id>/`.
3. **`POST_SESSION_AUDIT_SEAL` (`O2ING_END` / `"End O2ing"` / Shutdown)**:
   - Stops capture threads, unloads STT buffers, verifies SQLite<->JSONL hash-chain parity, evaluates `100ms / 500ms / 1s / 5s` correlation windows (`OBSERVED | CORRELATED | UNRESOLVED | NOT_OBSERVED`), and seals attachable After-Live Event Audit files (`after_live_audit.json` & `after_live_audit.md`).
   - Supports Stage-2 Internal Chat-Log Alignment (`--o2ing-reconcile-chat`) testing `H1_INPUT_STT_TRANSFORM`, `H2_GENERATION_STREAM_VS_RENDER_TRANSFORM`, `H3_TEXT_TO_TTS_VOCODER_TRANSFORM`, and `H4_HISTORY_PERSISTENCE_MUTATION`.

## CLI Usage (`main.py`)

```powershell
python -B main.py --youtube --o2ing
python -B main.py --o2ing-start --o2ing-note "O2ING_START"
python -B main.py --o2ing-mark o2ing_trial_prompt --o2ing-note "Output 0"
python -B main.py --o2ing-mark o2ing_hold_silence --o2ing-note "hold"
python -B main.py --o2ing-end --o2ing-note "O2ING_END"
python -B main.py --o2ing-summary
python -B main.py --o2ing-replay
python -B main.py --o2ing-reconcile-chat .data/o2ing_sidecar/<session_id> internal_chat.json
```

## Configuration Environment Variables

- `YT_O2ING_MONITOR_ENABLED`: Enable sidecar attach on `monitor_youtube` (default `true`).
- `YT_O2ING_AUDIO_CAPTURE`: Enable live WASAPI loopback audio ring capture when armed (`0` default; `1` enables live WASAPI PCM/FLAC chunk capture).
- `YT_O2ING_SIDECAR_DIR`: Base directory for tamper-evident session stores (default `.data/o2ing_sidecar`).
- `YT_O2ING_WHISPER_MODEL`: Local Whisper model name (default `base.en` on CPU).
- `YT_O2ING_OUTPUT_DEVICE`: Explicit Priority-3 output audio endpoint substring match.
- `YT_O2ING_PACKET_METADATA`: Record permitted OS packet/socket state counters (default `false`; raw packet capture disabled by default).
