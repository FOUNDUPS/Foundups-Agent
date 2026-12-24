# TestModLog

## Opt-in Shorts cadence — 2026-12-24

Scheduler channel-interval tests cover defaults, invalid input, stable replay, day boundaries and independent channel limits.

## 2026-11-14 — Exact activity polling policy, offline only

New `test_delay_utils.py` uses the actual DelayUtils owner. 32 cases passed:
initial/exact empty-read sequence and sustained cap, reset from every interval,
unknown observation preservation, malformed interval and activity rejection,
and legacy YouTube delay compatibility. No pre-existing delay test was found
in the module inventory; this distinct contract is not duplicated from the
session/model/runtime suites. The test has no sleeps, provider calls or storage.

Command from task checkout, using vetted primary-checkout Python with `-B`,
`PYTHONDONTWRITEBYTECODE=1`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`:
`python -B -m pytest -q --import-mode=importlib -p no:cacheprovider modules/infrastructure/shared_utilities/tests/test_delay_utils.py`.
Result: 32 passed, 0 failed, two existing asyncio-option configuration warnings
with plugin autoload disabled; duration0.15s. `git diff --check` passed.
Independent verifier `poll_policy_verifier` also ran32 cases successfully and
accepted the final source/test bytes and documented scope; no blocking findings.
This proves policy behavior only. Shared access, durable dedup/cursor/checkpoint,
process restart, exactly-once delivery and scheduler activation were not tested.

## 2026-11-05 — Exact role/native startup resolution

Added24 test-first actual-callable controls, canonical unit/collectable without
quarantine exceptions. Recorded21 RED assertion failures/3 baseline positives,
then24 GREEN with the same frozen test. A combined75 selection (including those24)
passed after migrating obsolete
resolver preprobe fixtures to actual native inventory and fake SDK collaborators;
all original preference/fallback/nonlaunch assertions and test names remain.
The guard used a fixed explicit environment/private paths and reported zero
network/process/model/SQLite/dotenv effects. These are controlled local results,
not installed model readiness, live inference or authority to start/load services.
Final existing startup adapter passed176/zero failures/errors/skips and bound
current production/test bytes. The original94 case names/digest remain exact;
24 new role controls,30 backend cases,13 preflight controls and15 sentinel cases
complete the selection. The first full attempt exposed an owner-conftest foreign
item skip; its owner scoped that hook with five test-first controls. A later
private output path exceeded Windows limits; shortening only private RUNNER_TEMP
resolved it. Both attempts remain recorded; no guard or assertion was weakened.

## 2026-10-19 - Lexical containment and Windows Unicode regression controls

Added14 lexical containment cases and6 Windows Unicode cases. Independent
differential testing rejected the initial tuple-only implementation:6/12,717
Windows mismatches (`\u0130` versus `i\u0307`); Linux had no mismatch. Preserve
Windows `pathlib` comparison and use the tuple prefix only on POSIX. Revised
candidate matches all12,717 cases on each platform. Windows focused command:
`python -B -m pytest -q -rs --import-mode=importlib --basetemp O:/RedDog-Builder-Artifacts/rsi-containment-win-repair-20261019 modules/infrastructure/shared_utilities/tests/test_runtime_artifact_safety.py modules/infrastructure/shared_utilities/tests/test_runtime_artifact_windows_safety.py`
passes49/skips1 (symlink creation unavailable), with2 existing config warnings
under disabled plugin autoload. Earlier invalid nested basetemp caused23 setup
errors; corrected output directory only. Independent Linux connected run found
a symlink rejection-message mismatch, reproduced with the exact baseline
predicate. Correct only the test name and exact expected existing link rejection;
the no-follow guard and fixture remain unchanged. Linux rerun38pass/8Windows
skips. Connected safety/POSIX-lock/installed-guard/isolation suites111pass/
8Windows skips; installed process observations are synthetic test fixtures.
The external broader harness first lacked an explicit root (collection error),
then a main guard (spawn re-entered pytest); both failures are retained. Fix only
the harness and preserve the production/test assertions. Commands, exact hashes
and XML are in `next-startup/descriptor-path-publication-review/native-handshake-20261019/connected-linux-guarded-binding.json`.
Manifest tests8pass; three Node entrypoints pass with expected negative bootstrap
traces. Independent manifest review verifies1439 unchanged paths, one source
digest change and both consumer pins. CI adds the connected Windows/Linux
path suites to existing jobs; remote execution remains unverified here.

The broader historical WSP62 exemption suite fails5/passes11 on both candidate
and unchanged1e203 baseline because its September30 expiries are past. Retain
those failures; no expiry or ceiling was changed. Current canonical WSP62§5.1.2
classifies unchanged expiry debt as a remediation warning, while candidate
growth remains governed by its exact base/ceiling. This owner shrinks704 to703
physical lines. Do not report the historical suite as passing.


## 2026-10-13 - Reproduce and repair minimal CI host dependency

PR #2115 exposed three `openai.OpenAI` patch decorators that require the optional
SDK to be installed before the offline tests can run. Reproduced with the import
deliberately unavailable: three failures and five passes in the residency class.
Use an explicit per-test module fixture, restored by pytest monkeypatch, while
preserving SDK-construction assertions and native inventory checks. The same
three CI-selected suites pass 61 tests with the SDK unavailable and 61 normally.
No production dependency or runtime behavior changed. Independent source review
found no blocking issue. Logs: `O:/RedDog-Builder-Artifacts/rsi-ci-closure-20261013/`.

Follow-through run `38322453913` passed security but terminated with SIGILL while
the fallback initialization test's mock imported the real llama_cpp library.
Replace that import boundary with a per-test module double, restored by
monkeypatch; retain initialization checks and strengthen constructor/instance
assertions. Import-unavailable reproducer: 1 failed/2 passed. Connected three
suites with both optional SDK imports unavailable: 61 passed in 1.50s. Saved
logs: `llama-import-baseline.txt`, `both-sdk-absent-tests.txt`, and
`updated-head-failure.txt` under the same evidence root. Remote rerun remains
required; this is not hardware/native-model qualification.

## 2026-10-12 - Fresh-main qualification of native reasoning omission

Base `4095ad9ee6042f4e9b5668bf4f6bf50c493c5964`, branch
`agent/rsi-native-reasoning-control-20261012`: documented seven-suite local
LM Studio release gate plus backend manifest tests passed 132 cases, with one
skip, in 71.77s. RedDog extension fast tier passed all 15 members in 10.502s.
The manifest contains 1,426 files and only the adapter digest changed; both
consumer pins match `f8ddc69d77d50e2e282ab4047d2b41f2dfd0c108996281030f3bb8a37a6f68a0`.
Logs: `O:/RedDog-Builder-Artifacts/rsi-review-contract-20261012/exact-source-tests.txt`
and `extension-tests.txt`. Independent source review found no blocking issue;
remote CI and native author admission are not inferred from these local tests.

## 2026-10-11 - Native optional reasoning control (historical checkpoint 144bcebfe)

WSP00/6/11/22/97: old adapter rejected explicitNone (1fail/1pass reproducer).
After repair:61pass,0skip in2.74s across local backend, exact model lifecycle
and AI Gateway topology-proposer suites. Updated request capture asserts None
omission versus unchangedoff, expected instance, authentication, byte bound,
disabled storage and streaming. CI explicitly selects these suites.
Independent review inspected source and saved results; remote CI unverified.
Two real local Coder requests succeeded after the control repair, but their
outputs remain rejected by the frozen content contract. Evidence at
`O:/RedDog-Builder-Artifacts/rsi-local-audit-20261011/adapter-tests.*` and
`qwen-coder-repair/`. No automatic promotion or autonomous repair is implied.

Final integrity validation: 8 manifest tests passed in 66.22s and all 15 RedDog
extension fast-tier members passed in 8.388s. The initial stale compatibility-pin
failure is preserved; both pins now match the regenerated runtime manifest.
Canonical test registry check passed without a registry change.

## 2026-08-28 - Windows Runtime Artifact Safety

- Added focused coverage for executable-suffix mode projection, clean file and
  directory stream admission, named file/directory stream rejection, and
  repeated clean-directory calls without handle growth.
- Kept the inherited runtime-artifact test at its exact no-growth baseline by
  extracting all new Windows cases into a WSP_62-bounded sibling.
- Added POSIX lock-root symlink, broad-permission, and private-root falsifiers
  for the pinned machine-wide runtime-lock namespace.
- Cross-module RedDog coverage now drives a valid deep payload past legacy
  Windows `MAX_PATH` through publish, full re-verification, and exact reuse.

## 2026-08-23 - Confined Streaming Digest Proof

- Added stable success, strict identity/bound, replacement/link, content
  mutation, and same-size restored-mtime coverage for the descriptor-confined
  streaming SHA-256 proof. All artifacts are disposable test files.

## 2026-08-22 - LM Studio Lifecycle Hardening

- Added deterministic native inventory, exact lease ownership, node-wide
  capacity, maximum-context, managed load/unload, restart recovery/quarantine,
  load-stage cancellation, authentication, loopback-alias, use-time
  instance/JIT, structural receipt binding, and real cross-process lock coverage.
- Focused cross-module command passed: 121 tests with one platform-specific skip
  across shared utilities, topology proposal/admission, authenticated proposer
  provenance, and runtime-artifact safety under the documented importlib-mode
  command and a unique outside-repository pytest base directory.
- Moved the real Windows spawned-process lock target into an import-stable test
  support module; this preserves the concurrency proof under the documented
  pytest `--import-mode=importlib` suite command.
- No live LM Studio server, model, network, model subprocess, or secret was
  used; the only real child process was the bounded cross-process lock proof.
- The inherited navigation sub-suite remains a separately named collection/
  registry-drift blocker and is not represented as part of this passing gate.

## 2026-08-21 - LM Studio Native Reasoning Control

- Added mocked coverage for native reasoning-off payloads, disabled storage and
  streaming, exact model ID, bounded reads, and allowlisted OpenAI-compatible
  structured/sampling controls.
- Revalidated the same payload/response boundary after WSP 62 decomposition.

## 2026-07-28 - Runtime Artifact Safety WSP 62 Gate

- Added exact no-growth coverage for the inherited runtime-artifact safety
  module and its oversized functions.
- The remediation record expires on 2026-09-30 and names the parity-preserving
  decomposition boundary.

## 2026-07-18 - Runtime Artifact Safety

- Added adversarial path, symlink, hardlink, device-name, root-ancestry,
  Unicode-obfuscated secret, and bounded-redaction coverage.

====================================================================
## 2026-05-30 - LM Studio Dependency Boundary Gate Coverage
- Command:
  - `python -m pytest modules/infrastructure/shared_utilities/tests/test_lm_studio_dependency_boundary.py modules/infrastructure/shared_utilities/tests/test_local_llm_backends.py -v`
- Status: PASS
- Result: `33 passed in 0.76s` (16 new + 17 existing regression-guard)
- Scope (new file `test_lm_studio_dependency_boundary.py`):
  - TestProbeAvailabilityState: named probe-only states (3 tests)
  - TestFallbackMessageClarity: clear fallback INFO + operator action (3 tests)
  - TestRequiredPathNamedError: `LMStudioUnavailableError` w/ operator action (3 tests)
  - TestHappyPathPreserved: LM Studio + llama.cpp fallback unchanged (2 tests)
  - TestResolverProbesOnly: no subprocess / no launch symbols (3 tests)
  - TestDaeLaunchBoundaryIntact: launch still lives in dependency_launcher (2 tests)
- Constraints proven: NO_AUTO_LAUNCH_LM_STUDIO, LOCAL_LLM_RESOLVER_PROBES_ONLY,
  NO_LIVE_LM_STUDIO_IN_TESTS, NO_NETWORK_CALL_IN_TESTS (all probes mocked)
- WSP References: WSP 77 (Agent Coordination), WSP 91 (Observability), WSP 97 (Truthful state distinction)
====================================================================

====================================================================
## 2026-04-13 - Local LLM Backend Adapter Layer Coverage
- Command:
  - `python -m pytest modules/infrastructure/shared_utilities/tests/test_local_llm_backends.py -v`
- Status: PASS
- Result: `17 passed in 0.44s`
- Scope:
  - TestIsLMStudioAvailable: API detection (3 tests)
  - TestResolverBackendSelection: LM Studio vs llama_cpp fallback (4 tests)
  - TestSingletonCacheReuse: Cache hit, force_reinit (3 tests)
  - TestCompatibilityMethods: generate_response, __call__ (4 tests)
  - TestLlamaCppFallbackPath: Direct llama_cpp backend (3 tests)
- Coverage:
  - `local_llm_backends.py`: LocalLLMBackend, LlamaCppBackend, LMStudioBackend
  - `local_llm_resolver.py`: resolve_qwen_backend, resolve_gemma_backend
  - `ai_engine_singletons.py`: Singleton cache behavior
- WSP References: WSP 77 (Agent Coordination), WSP 91 (Observability)
====================================================================

====================================================================
## TESTMODLOG - [+INIT]
- Summary: Documented shared_utilities test history with an initial TestModLog entry.
- Notes: Placeholder notes current absence of automated coverage while keeping WSP compliance.
- WSP References:
  - WSP 22
  - WSP 34
  - WSP 50
====================================================================

====================================================================
## 2026-03-07 - Managed env loader coverage
- Command:
  - `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; .\.venv\Scripts\python.exe -m pytest modules/infrastructure/shared_utilities/tests/test_env_managed.py -q`
- Status: PASS
- Result: `1 passed, 2 warnings`
- Scope:
  - Validates duplicate resolution policy (last wins)
  - Validates orphan/non-parseable line preservation in generated managed env
- Additional verification:
  - `.\.venv\Scripts\python.exe -m py_compile main.py modules/infrastructure/shared_utilities/env_managed.py`
  - Status: PASS
====================================================================

====================================================================
## 2026-03-07 - Env exposure hardening (no disk copy)
- Command:
  - `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; .\.venv\Scripts\python.exe -m pytest modules/infrastructure/shared_utilities/tests/test_env_managed.py -q`
- Status: PASS
- Result: `2 passed, 2 warnings`
- Scope:
  - Verifies in-memory managed env path.
  - Verifies stale `.env.managed` purge behavior.
- Additional verification:
  - `.\.venv\Scripts\python.exe -c "from pathlib import Path; from modules.infrastructure.shared_utilities.env_managed import load_managed_env; print(load_managed_env(Path('.').resolve(), override=False, regenerate=True)['mode'])"`
  - Result: `in_memory`
====================================================================

====================================================================
## 2026-03-07 - Env hygiene startup preflight verification
- Command:
  - `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; pytest modules/infrastructure/shared_utilities/tests/test_env_managed.py -q`
- Status: PASS
- Result: `2 passed, 2 warnings`
- Additional verification:
  - `python -c "import os; from pathlib import Path; import main; os.environ['FOUNDUPS_ENV_PREFLIGHT']='1'; os.environ['FOUNDUPS_ENV_PREFLIGHT_ENFORCED']='1'; os.environ['FOUNDUPS_ENV_DUPLICATE_KEYS']='2'; os.environ['FOUNDUPS_ENV_ORPHAN_LINES']='1'; print(main.run_env_hygiene_preflight(Path('.')))"`.
  - Result: emits `[ENV-HYGIENE] preflight=WARN ...` and blocks startup (`False`) when enforcement is enabled.
  - `python -c "import os; from pathlib import Path; import main; [os.environ.pop(k,None) for k in ['FOUNDUPS_ENV_DUPLICATE_KEYS','FOUNDUPS_ENV_ORPHAN_LINES','FOUNDUPS_ENV_DUPLICATE_OVERWRITES','FOUNDUPS_ENV_MODE','FOUNDUPS_ENV_ACTIVE_FILE']]; print(main.run_env_hygiene_preflight(Path('.')))"`.
  - Result: fallback `legacy_scan` path works when managed stats are absent.
====================================================================
## 2026-07-25 - Stable Descriptor-Confined Runtime Text Reads

- Proved bounded reads use one descriptor and reject oversized input.
- Proved descriptor metadata changes and final-path escapes fail closed.
## 2026-07-28 - Windows Confined Lock Initialization Race

- Added mixed-case, not-yet-created runtime-root and extended-length prefix
  coverage for Windows containment validation.
- Repeated the spawned-process proposal nonce reservation regression 200
  times to prove one accepted reservation and no initialization-write or
  namespace-normalization race.
