# YouTube DAE `Blood` Kernel (`yt_dae_kernel`, `v0.0.26`)

Zero-capability (`caps: []`, `test_caps: []`) `Blood` systems-language package compiling to the freestanding `wasm32-unknown-unknown` artifact [`../../wasm/yt_dae_kernel.wasm`](../../wasm/yt_dae_kernel.wasm) (`24,265` bytes, `0` host imports).

## Pinned Provenance (`WSP_71` §5.6)

- **Upstream Language / License**: `anomalyco/blood` (**MIT License**)
- **Pinned Compiler Release**: `v0.0.26` @ commit `5e39bf1df33b6f948a10ad29dc8060682bf0233d`
- **Linux x86_64 Toolchain Archive SHA-256**: `48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6`
- **Compiled `.wasm` SHA-256**: `9804dbca71331daae23e60691d450e352a11facdbd33ac5a32b87fc43a259845` (`24,265` bytes)
- **Capability Isolation**: `caps: []` in `package.blood` and `WebAssembly.Module.imports(mod).length === 0` enforced fail-closed at load time in both `src/blood_wasm_kernel.py` and `src/blood_wasm_runner.mjs`. This kernel never accesses `.env`, OAuth credentials, filesystem, clocks, processes, or TLS/network sockets.

## Exported Kernels (`Pilots #1–#4`)

1. `yt_dae_rectify_packed` (`kernel.blood`) — 3-strike `[DAEMON-RECTIFY]` supervisor stall circuit breaker (`YT-DAE-S22`), formally model-checked via `pkg/verify` (`Verdict.Proved`) + fail-first Dec 28 55-restart mutation gate (`verify.breaks`). Wired into `auto_moderator_dae.py`.
2. `yt_dae_scrape_gate_packed` (`kernel.blood`) — `012` digital-twin human break, CAPTCHA cooldown, per-channel rate-limit, `900s` false-live suppression, and `180s` jittered scrape floor state machine. Wired into `no_quota_antibot_pacing.py`.
3. `yt_dae_spool_packed` (`kernel.blood`) — `WSP_15` MPS channel spool scorer (`P0..P4`) and `6h..12h` exponential complete-channel timeout calculator. Wired into `dae_wsp15_spool.py`.
4. `yt_dae_pcm16_scan` (`kernel.blood`) — Bounds-checked (`0 unsafe`) 16kHz 16-bit signed PCM speech-window & clipping DSP scanner for Video Creation Lab livestream jump-cutting (`68.7x` Windows WASM / `88.4x` native `ctypes` speedup over pure Python). Wired into `media_signal_audit.py`.
5. `yt_dae_slot_solver` (`slot_policy.blood`) — Multi-day calendar slot constraint solver enforcing `:15`-minute Studio grid alignment, strictly future slots, `daily_cap`, `min_spacing_min`, and `spread_days` anti-clumping (`pkg/verify` `CalendarModel` `Verdict.Proved` + 120m clustering mutation gate).
6. `yt_dae_presave_policy_gate` (`slot_policy.blood`) — Fail-closed pre-save policy gate enforcing public automation gate, `no_ad` earnings appeal hold, Studio `"Highlight"` placeholder hold, and COPPA `made_for_kids` audience parity (`Us_Story_Time`).
7. `yt_dae_reply_publishable` (`reply_verifier.blood`) — Strict UTF-8 codepoint decoder (`1..1500` Unicode scalar values, rejecting overlong/surrogate bytes & ASCII control chars) and case-insensitive 13-marker prompt-leak blocker (`pkg/verify` `ReplyGateModel` `Verdict.Proved` + 180-trial randomized casing property suite). Wired into `reply_context.py`.
8. `yt_dae_quote_grounded` (`reply_verifier.blood`) — UTF-8 smart curly-quote/dash normalizer, repeated-punctuation folder, and ordered multi-span `...`/`…` ellipsis evidence-quote grounding matcher. Wired into `reply_context.py`.
9. `yt_dae_review_gate` (`reply_verifier.blood`) — 4-boolean + `>= 0.80` (`8000 bp`) relevance/coherence reply review gate. Wired into `reply_context.py`.

## Reproducible Verification & Build Commands

```bash
# Inside Linux x86_64 / WSL2 Ubuntu 24.04 with blood 0.0.26 + clang-18 + lld-18:
blood lint
blood test --engine vm
blood check
blood build yt_dae_kernel.root --target wasm32-unknown-unknown --emit cdylib -o ../../wasm/yt_dae_kernel.wasm
blood build yt_dae_kernel.root --emit cdylib --emit-header yt_dae_kernel.h -o libyt_dae_kernel.so
```
