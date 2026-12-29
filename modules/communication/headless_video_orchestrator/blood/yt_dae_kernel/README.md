# YouTube DAE `Blood` Kernel (`yt_dae_kernel`, `v0.0.26`)

Zero-capability (`caps: []`, `test_caps: []`) `Blood` systems-language package compiling to the freestanding `wasm32-unknown-unknown` artifact [`../../wasm/yt_dae_kernel.wasm`](../../wasm/yt_dae_kernel.wasm) (`5,702` bytes, `0` host imports).

## Pinned Provenance (`WSP_71` §5.6)

- **Upstream Language / License**: `anomalyco/blood` (**MIT License**)
- **Pinned Compiler Release**: `v0.0.26` @ commit `5e39bf1df33b6f948a10ad29dc8060682bf0233d`
- **Linux x86_64 Toolchain Archive SHA-256**: `48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6`
- **Compiled `.wasm` SHA-256**: `4fb01f325d59a28de892db9b14e9322b35ca20b5009e74dcadb84fef2952c008` (`5,702` bytes)
- **Capability Isolation**: `caps: []` in `package.blood` and `WebAssembly.Module.imports(mod).length === 0` enforced fail-closed at load time in both `src/blood_wasm_kernel.py` and `src/blood_wasm_runner.mjs`. This kernel never accesses `.env`, OAuth credentials, filesystem, clocks, processes, or TLS/network sockets.

## Exported Kernels

1. `yt_dae_rectify_packed` — 3-strike `[DAEMON-RECTIFY]` supervisor stall circuit breaker (`YT-DAE-S22`), formally model-checked via `pkg/verify` (`Verdict.Proved`) + fail-first Dec 28 55-restart mutation gate (`verify.breaks`).
2. `yt_dae_scrape_gate_packed` — `012` digital-twin human break, CAPTCHA cooldown, per-channel rate-limit, `900s` false-live suppression, and `180s` jittered scrape floor state machine.
3. `yt_dae_spool_packed` — `WSP_15` MPS channel spool scorer (`P0..P4`) and `6h..12h` exponential complete-channel timeout calculator.
4. `yt_dae_pcm16_scan` — Bounds-checked (`0 unsafe`) 16kHz 16-bit signed PCM speech-window & clipping DSP scanner for Video Creation Lab livestream jump-cutting (`68.7x` Windows WASM / `88.4x` native `ctypes` speedup over pure Python).

## Reproducible Verification & Build Commands

```bash
# Inside Linux x86_64 / WSL2 Ubuntu 24.04 with blood 0.0.26 + clang-18 + lld-18:
blood lint
blood test --engine vm
blood check
blood build yt_dae_kernel.root --target wasm32-unknown-unknown --emit cdylib -o ../../wasm/yt_dae_kernel.wasm
blood build yt_dae_kernel.root --emit cdylib --emit-header yt_dae_kernel.h -o libyt_dae_kernel.so
```

