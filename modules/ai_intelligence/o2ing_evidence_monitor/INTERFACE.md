# INTERFACE — `modules/ai_intelligence/o2ing_evidence_monitor`

## Public Classes & Functions

- `O2ingDefensiveSidecar`: Event-triggered (`DORMANT_SENTINEL` -> `ARMED_ACTIVE_CAPTURE` -> `POST_SESSION_AUDIT_SEAL`) 7-layer evidence recorder (`start_session`, `stop_session`, `advance_exchange`, `ingest_marker_or_command_text`, `record_spoken_input`, `record_stt_output`, `record_generated_text`, `record_tts_output`, `record_history_persistence`, `record_network_telemetry`, `record_device_telemetry`, `record_manual_annotation`).
- `O2ingSidecarStore`: Dual append-only UTF-8 JSONL + SQLite WAL tamper-evident hash-chained store (`append_event`, `list_events`, `verify_integrity`, `close`).
- `O2ingDualBusRingWorker` & `resolve_output_capture_plan`: WASAPI speaker loopback -> system audio monitor -> explicit endpoint -> degraded microphone fallback (`degraded_acoustic_fallback: true`) capture engine + `compute_acoustic_features` & `compute_cross_bus_bleed`.
- `capture_wasapi_endpoint_sync`, `capture_synchronized_dual_wasapi_pair`: Simultaneous active multi-role Windows WASAPI render loopback (`tts_output`) and dedicated microphone (`spoken_input`) capture helpers (`o2ing_dual_wasapi.py`).
- `collect_channel_pipeline_vitals`, `run_dae_auto_research_cycle`: Built-in DAE Auto-Researcher & continuous `WSP 15` (`MPS P0..P3`) `"How could we improve?"` synthesis engine writing `logs/dae_auto_researcher_status.json` and recording WRE `PatternMemory` outcomes (`dae_auto_researcher.py`).
- `UnbiasedLocalSTTWorker` & `detect_glyph_and_layer_artifacts`: Zero-primed (`initial_prompt=None`, `itn_enabled=False`) CPU local STT worker + glyph/phonetic/silence-gate/voice-drift detector.
- `assess_event_across_windows`, `build_session_audit_report`, `reconcile_internal_chat_log`, `write_after_live_audit_files`: `100ms / 500ms / 1s / 5s` Blood WASM causal window correlator (`OBSERVED | CORRELATED | UNRESOLVED | NOT_OBSERVED`), After-Live Audit packager, and Stage-2 internal chat-log reconciler.
- `run_deterministic_o2ing_replay`: Deterministic 7-scenario replay fixture & audit generator.
- `O2ingClaimLedger`, `O2ingClaimRecord`, `actor_id_u32`, `evidence_digest_tag_u32`, `contains_ungrounded_causal_claim`: Narrow `O2ing` claim -> evidence binding -> independent non-author review -> `o2ing_verified_receipt.v1` state-machine ledger backed by `Blood v0.0.26` Pilot #9 (`yt_dae_o2ing_claim_transition_packed`) and host OpenSSL SHA-256.
- `O2ingEvidenceMonitor`, `start_youtube_dae_o2ing_sidecar`, `stop_youtube_dae_o2ing_sidecar`, `try_dispatch_o2ing_cli`: Async YouTube DAE runtime bridge and zero-net-line-growth `main.py` delegation API.
