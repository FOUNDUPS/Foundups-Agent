# WSP Module ModLog: Shared Utilities

## 2027-01-03 — Optional `YT_012_COMMENT_MAX_BREAK_SEC` Comment Cooldown Cap

- Updated `O12DigitalTwinPacer.get_active_cooldown(..., surface="comments")` in `delay_utils.py` to support optional `YT_012_COMMENT_MAX_BREAK_SEC` capping from `on_break_started_at` so Always-On `YT_WSP15_COMMENTS_FIRST=true` loops re-check YouTube Studio comment inboxes on a bounded cadence without mutating default offline break distributions. WSP 15, 22, 50, 62, 91, 97.

## 2027-01-02 — `Antifa FM` 8/Day Default Cadence & Per-Channel `shorts.pipe_target` Normalization

- Updated `DEFAULT_CHANNELS` and `_normalize_channel` in `youtube_channel_registry.py` so `antifafm` defaults to `8/day` (`max_per_day: 8`, `pipe_target: 48`, 2h US-ET slots) and registry `shorts.pipe_target` values propagate cleanly to scheduler horizon checks. WSP 15, 22, 50, 84, 97.

## 2027-01-02 — 3-Minute Daytime Live-Stream Discovery Break Cap (`on_break_started_at`)

- Updated `O12DigitalTwinPacer._discovery_cap_sec` and `get_active_cooldown(..., surface="discovery")` in `delay_utils.py` (`615` LOC, `-9` net lines) to track `on_break_started_at` and cap `surface="discovery"` inheritance from multi-hour Studio comment breaks at `180s` (`3m`) during daytime JST (`600s` `10m` during `01:00–05:59 JST`, configurable via `YT_012_DISCOVERY_MAX_BREAK_SEC`) so new live broadcasts on `Move2Japan` / `UnDaoDu` are detected within `<= 3 minutes` while Studio commenting retains full `15m..4h` human breaks. WSP 15, 22, 50, 62, 91, 97.

## 2026-12-31 — Unified `012` Digital Twin Random Cooldown & Right-Skewed Cadence Engine (`YT-BLOOD-S04`)

- Extended `delay_utils.py` (`624` LOC, `<800` WSP 62 threshold, reusing the canonical delay owner per WSP 84) with OS-entropy (`SystemRandom`) right-skewed Beta reaction/inter-channel/scrape delays (`sample_012_bounded_delay`, `sample_012_reaction_delay`, `sample_012_inter_channel_delay`, `sample_012_scrape_backoff`) and the thread-safe `O12DigitalTwinPacer` singleton separating `comments` vs `discovery` break surfaces (so comment cooldowns never starve `PHASE 3` Scheduling, `PHASE 2` Indexing, or `PHASE 2.5` Video Creation Lab, and `clear_active_cooldown` wakes immediately on `StreamTrigger`) via `Blood v0.0.26` (`yt_dae_012_cooldown_packed`) with unit-test isolation when `YT_012_BREAK_STATE_FILE` is unset. WSP 15, 22, 50, 62, 71, 77, 84, 91, 97.

## 2026-12-27 — Declarative COPPA / `made_for_kids` Channel Policy & Read-Only Browser Grouping (`YT-DAE-S15`)

- Added declarative `is_coppa_kids_channel`, `coppa_feature_policy`, and EffectGuard-safe `group_channels_by_browser_readonly` in `youtube_channel_registry.py`, and defaulted `_normalize_channel` `roles.comments` and `roles.live_check` to `False` (`coppa_made_for_kids: True`) whenever `shorts.made_for_kids is True` unless explicitly overridden. WSP 15, 22, 50, 84, 97.

## Opt-in Shorts cadence — 2026-12-24

Preserve interval and start-window configuration by registry identity for the existing scheduler.

## 2026-12-13 — WSP 62 decomposition of runtime_artifact_safety.py

- Extracted bounded text/value redaction into `runtime_text_redaction.py` (162 lines) and path confinement validation into `runtime_path_confinement.py` (149 lines).
- Consolidated duplicated locked-descriptor write boilerplate in `runtime_artifact_safety.py` (reduced from 703 to 443 lines, all functions <= 50 lines) while preserving 100% public and test-monkeypatch symbol re-exports (`__all__` unchanged).
- Cleared the expired `runtime_artifact_safety.py` entry from `wsp_62_exemptions.yaml` (`exemptions: []`). WSP 22/50/62/97.

## 2026-11-14 — Exact activity polling policy; shared route blocked

WSP00/10/11/15/22/34/50/84/97/99. Owner: 0102/Codex bounded worker,
adaptive-checker handoff `6af7b1ac-3064-8191-a316-5fad69ebe035`.
Source: `14ae40ae204b447a2ea0cce5264568c62d39dbb4`; isolated branch
`codex/m2m-adaptive-checker-20261114`. Intended destination: STANDALONE local
review checkpoint under the explicit no-publication/no-activation scope.
C2/I4/D2/Impact3=11/P2: small deterministic policy, useful continuity primitive,
but transport/runtime qualification remains independently blocked.

Extended the existing YouTube-extracted DelayUtils owner with a pure opt-in
activity policy: 1,2,4,8,16,32,60 minutes, capped60, reset1 on accepted new
activity. Unknown observations preserve the interval. Strict input validation
prevents silently treating malformed checkpoint state or truthy values as valid.
Legacy delay/smoothing/jitter methods and all operational callers are unchanged.
No provider calls, background loop, message store, cursor or checkpoint added.
Manual implementation uses deterministic arithmetic and offline tests; invoking
Qwen/Gemma/model services adds no validation value for this bounded change.
WRE execution-plane admission is not applicable to this pure local utility;
it remains required for a future autonomous routed caller.

Retrieval: source-bound lexical bundle was OK with freshness UNKNOWN and index
gap true, on the exact clean base above. Initial broad results were noisy and
omitted useful delay owners; narrowed lexical search and direct source/docs
reads resolved ownership. NAVIGATION had no matching delay entry. Module README,
INTERFACE, embedded roadmap, tests README/TestModLog and closest utility tests
were inspected. No existing delay test was found. These are local observations,
not semantic freshness or current GitHub equality.

32 focused tests passed locally with two pytest configuration warnings for
asyncio options while plugin autoload was disabled. `git diff --check` passed.
Independent verifier `poll_policy_verifier` inspected the final source/docs and
independently ran the same32 tests successfully; no blocking findings. Accepted
source SHA256: `4f680646cb64ce01bbe8d23506957fc362a3b7982f04240b9ed03f8bf8f31800`;
test SHA256: `60e29f14339927e3e9ccd10da06893ae152821846b439dd48fa5b459b1a98460`.
The final local checkpoint is reported at closeout. No broader CI, deployment
or runtime acceptance is claimed.

### Retained work and next gate

Status: ACTIVE_OWNED_WORK / BLOCKED_SHARED_CONTAINER_ADMISSION.
Recent app task listing and collaboration inventory showed no competing active
worker in the returned scope; this is not an exhaustive ownership/lease proof.

The existing cross-platform AgentCoordination uses process-local asyncio queues;
it does not establish shared access or restart durability. The resident RedDog
chain-results store atomically records admitted queue stages; the live enqueue
seam requires signed work-order/receipt-chain and execution-valve admission.
Neither is evidence of a shared voice-to-local-Codex message container. WSP99
supplies message schema/compiler rules, not transport admission. No Moshpit may
be used as transport. Prior native ACK/logical replay is not exactly-once or
managed-process restart evidence.

Next owner action: establish an exact authorized container and provider route
accessible to both hosts, bind it through the existing admitted intake/resident
owner, then persist source/cursor/dedup/interval/deadline under that owner's
atomic recovery contract. Verify duplicate/replay handling and a real process
restart before enabling a scheduled caller. Do not repurpose the stage store or
create a parallel transport to conceal the missing route. Until then durable
checkpoint/cursor recovery, shared access and activation remain unimplemented
or unverified. Retain this isolated lane for review; primary checkout untouched.

## 2026-11-10 — Preserve explicit YouTube audience policy

Registry normalization now retains `shorts.made_for_kids` through save/load.
Absent values remain None and malformed values remain distinguishable so the
scheduling owner can refuse them; no truthiness conversion or channel default.
The scheduler's offline audit controls cover true/false/absent/string round trips.
No channel IDs, operational roles or existing registry files changed in source.
WSP11/22/50/84/97; live qualification remains separate.

## 2026-11-05 — Role-owned native keys and truthful initialization status

WSP11/22/50/62/84/97. Extended the existing role selector with scoped code/triage
native keys, preserving declared defaults and refusing basename guesses for
custom paths. One shared resolver handles both legacy entry points. Singleton
factories resolve current file/native settings once and make one backend attempt;
they no longer perform pathless-then-config retries or import-time advisor-path
selection. Existing cache/force-reinit and explicit GGUF fallback remain.

LMStudioBackend retains its actual native initialization state for diagnostics.
Reachable nonresident, SDK failure and authentication are distinguished from an
unreachable server. Native inference/authentication/instance/retry controls,
General selection and signed Gateway paths are unchanged. No service/model
launch, native load/unload, download or arbitrary resident selection was added.
The new24 offline controls recorded21 RED failures then24 GREEN. The combined75
selection (including the24) passed with native/SDK/file collaborators and zero denied effects,
processes, SQLite or dotenv calls. No real model/service was exercised.
Final existing startup owner adapter passed176 with final source bytes, preserving
the original94 names/digest and adding scoped role/preflight/sentinel controls.
Canonical admission, full conftests and unchanged effect guards were active.

## 2026-11-01 — Shared YouTube language-role and bounded dispatch

Expose the existing general-language model role guard for Gateway consumers,
excluding visual/coder/audio/triage/xAI routes. LMStudioBackend accepts optional
`max_retries` and `pre_dispatch_check`; absent values preserve generic behavior.
YouTube sets zero SDK retries and checks cancellation/deadline after the native
instance probe and immediately before dispatch. Support its explicit reasoning-off
control. Scoped diagnostics now report exception classes rather than raw messages.
Exact residency checks, loopback policy and model lifecycle owners are preserved.
WSP11/22/50/62/77/84/97; no model/server/public action during qualification.

## 2026-10-29 — Export the existing LM Studio node-lock identity

- Added `lm_studio_node_lock_identity` within the existing lifecycle owner;
  transactions and explicit dependency startup reuse the same prior lock name.
  No new lock/lease/service manager, journal format or model action was added.
- Three alias controls compare the prior canonical-JSON hash protocol and the
  actual borrow-only transaction lock/journal digest. These are included in the
  dependency launcher's49 startup cases within94 actual-source offline checks,
  not a separate additive total. No real server/model/process call was made.
- Existing General/code role selection and defaults remain unchanged. WSP11/22/84/97.

**WSP Compliance**: WSP 22 (Module ModLog and Roadmap Protocol)

## 2026-10-19 - Preserve path semantics while removing POSIX containment exceptions

WSP5/6/15/22/50/62/84/97. Existing runtime guard profiling identified repeated
lexical containment exceptions. Reuse the same normalization; compare POSIX
anchors and component prefixes directly, and retain Windows `pathlib`
comparison through `is_relative_to`. Surrounding filesystem, link, descriptor,
authority and expiry checks remain in place. No validation cache or new owner.

Independent review rejected an initial raw-parts variant for six Windows
Unicode mismatches. Revised production bytes match the original in12,717 cases
on each Windows3.12.10/Linux3.12.3. Focused Windows tests49pass/1skip (symlink
creation unavailable). Pure predicate timings do not establish guard latency,
native admission or retained RSI gain. Connected Linux safety/lock/runtime-guard/
isolation tests111pass/8Windows skips, manifest8pass and three Node entrypoints
pass. Installed process observations in unit tests remain synthetic. Existing
Windows/Linux CI jobs now run the related path tests. No native qualification
or publication of this production candidate is claimed by those results.


## 2026-10-13 - Close optional SDK assumption exposed by remote CI

WSP6/22/50/97: remote CI failed three offline residency tests because their mock
decorators imported an uninstalled optional SDK. Replace only the test boundary
with an explicit restored module fixture; preserve all behavior assertions.
Reproducer: 3 failed/5 passed. Connected suites: 61 passed with SDK absent and
61 passed normally. No production code changes or dependency expansion.

The next CI run exposed the same import-before-mock issue in the llama_cpp
initialization test: loading the real native library terminated Python with an
illegal instruction. Replace that test's import boundary with a restored module
double and assert the returned instance and constructor arguments. An unavailable
import reproduces 1 failure/2 passes; all 61 connected cases pass with both SDK
imports unavailable. This validates offline adapter contracts, not native inference.

## 2026-10-11 - Explicit native reasoning omission after local audit trial

WSP00/6/11/15/22/50/84/97. The actual installed non-reasoning Qwen Coder route
returnedHTTP400 when the adapter forced reasoning=off. Preserve the existing
native API and add explicitNone omission; existing defaultoff, instance checks,
request/response bounds and storage/streaming settings remain unchanged. None
means server default; the caller checks model capability, with no automatic retry.

Regression first failed1/passed1; connected backend/lifecycle/topology-proposer
61pass. Independent source review accepted the repair and identified quotation
errors in model output. Real post-repair coder calls completed with lifecycle
load/unload confirmed; both outputs still fail the frozen review contract.
See `docs/operations/RSI_SWARM_DISPATCH.md` for source-bound measurements.
This is a coordinator-authored reusable repair prompted by real model trials,
not autonomous code repair, native author admission or model promotion.

## 2026-08-28 - Windows confined identity and alternate-stream proof

- Corrected confined identity comparison for Windows' suffix-projected execute
  bits without weakening file type, read/write mode, object identity, size,
  timestamps, attributes, link count, or final-path checks.
- Added a bounded `GetFileInformationByHandleEx(FileStreamInfo)` helper that
  admits only the unnamed file data stream and rejects named file or directory
  streams. Existing topology guards remain mandatory at every call site.
- Reused its canonical extended-length Windows spelling for deep runtime tree
  creation, enumeration, metadata, stream, and confined-digest checks after a
  real dependency payload exposed an ordinary-path `WinError 206` boundary.
- Extracted Windows-specific falsifiers to a dedicated WSP_62-bounded test file;
  the inherited runtime-artifact safety host retains its exact baseline content.
- Hardened the POSIX machine-wide lock namespace against symlink, replacement,
  ownership, permission, and hardlink attacks by pinning a private directory
  descriptor and opening the lock relative to it.
  (WSP 22/50/62/83/97)

## 2026-08-23 - Confined streaming digest identity proof

- Added a bounded streaming SHA-256 proof that opens one confined no-follow
  descriptor, requires an expected full file identity, and rechecks descriptor
  plus path identity after hashing. Windows descriptor/path creation-time
  representation is handled without dropping the final path comparison.
- Added replacement, mutation, restored-mtime, link, bound, and stable-success
  coverage. The existing confined byte-read API is unchanged.

## 2026-08-22 - Exact LM Studio Residency and Managed Model Transactions

- Replaced `/v1/models` presence as residency proof with exact native
  `/api/v1/models` `loaded_instances` verification.
- Added a bounded loopback-only managed transaction with one node/port-wide
  cross-process capacity lock, bounded acquisition, native maximum-context
  preflight, zero-additive-residency admission, and a durable outside-repository
  interrupted-load intent. Because native inventory exposes no server
  generation, restart never auto-unloads any resident instance—even a matching
  ID may be reused. Zero residency recovers; all residency is quarantined.
- Re-observation after load requires exactly the one owned node instance;
  concurrent foreign residency causes owned-only cleanup and fails closed.
- Split native transport/inventory, lease ownership, recovery intent, and
  platform locking into WSP-62-bounded sibling modules. Exact instance identity
  is revalidated immediately before and after inference.
- Lifecycle and proposer-call receipts are deterministic, content-free
  structural evidence. They are jointly validated, but authenticated trust is
  explicitly delegated to the existing signed proposer-provenance envelope.
- Added optional API-token forwarding to native and OpenAI-compatible calls;
  tokens never enter lease representation/equality, receipts, journal records,
  logs, or errors. Redirects, implicit/JIT loads,
  ambiguity, oversized/malformed responses, and blind load retry fail closed.
- Governed native transport now disables environment-proxy inheritance so a
  loopback Bearer request cannot be forwarded by `HTTP_PROXY`; legacy
  OpenAI-compatible convenience calls remain outside lifecycle authority.
- Corrected probe state terminology from model-ready to server-reachable. The
  resolver and ordinary `main.py` preflight remain non-launching/non-loading.

## 2026-08-21 - Bounded LM Studio Native Chat

- Added a bounded native LM Studio chat method with explicit reasoning control,
  disabled storage/streaming, exact model identity, timeout and response-byte
  caps, and no launch/fallback behavior. Request construction and bounded read
  validation are decomposed below the ordinary WSP 62 function ceiling.
- Added per-call OpenAI-compatible timeouts and allowlisted structured/sampling
  controls. Arbitrary `extra_body` remains blocked; `enable_thinking` is a strict
  boolean projected to the documented chat-template field.

## 2026-08-14 - Exact Confined Byte Reads

- Extracted the confined byte reader behind its existing public function so the
  no-growth runtime-artifact safety host shrank rather than gained an exemption.
- Removed the silent one-MiB cap: reads now honor the caller's explicit bound
  through one verified descriptor, including tails of bounded service archives.

## 2026-07-31 - RedDog Runtime Artifact Generation Fence

- Added a bounded shared generation fence for canonical RedDog runtime
  artifact producers and signed-manifest publication.
- Kept the inherited runtime-artifact safety host at its exact no-growth
  ceiling; the new primitive reuses its confined lock and root validation.

## 2026-07-28 - Runtime Artifact Safety WSP 62 Remediation

- Recorded the inherited runtime-artifact safety host under an exact temporary
  no-growth ceiling with a bounded decomposition plan.
- Kept the current Windows/POSIX security repair behavior unchanged; a later
  parity slice will split redaction, confined I/O, and platform locking.

## 2026-07-28 - Windows Extended-Length Runtime Artifacts

- Routed confined descriptor opens and cleanup through Windows
  extended-length paths while retaining final-descriptor confinement checks.
- Extended the authority-store create, hard-link, stat, read, replace, rename,
  recovery, and cleanup operations to the same path representation.
- Added a publication regression where the configured target remains below
  260 characters while internal atomic paths exceed it.

## 2026-07-28 - Windows Confined Lock Initialization Race

- Serialized first-byte initialization under the existing machine-global
  runtime mutex before acquiring the Windows byte-range lock.
- Made resolved-path containment comparisons honor Windows case-insensitive
  filesystem semantics and normalize `\\?\` extended-length prefixes,
  including runtime roots created by another process.
- Preserved POSIX descriptor locking and the existing confinement checks.

## 2026-07-27 - Cross-Session Runtime Operation Lock

- Moved the Windows runtime-operation mutex from the session-local namespace
  to the machine-global mutex namespace so signer-side serialization remains
  effective across service and interactive Windows sessions.
- Preserved the existing identity digest and POSIX confined lock-file behavior.
- Added a descriptor-verified confined lock-file primitive for authorities
  that require one canonical runtime-root lock independent of temporary
  directory configuration. Descriptor verification is supported on Windows
  and Linux with procfs; other POSIX environments fail closed.

## 2026-07-25 - Stable Descriptor-Confined Runtime Text Reads

- Added a bounded UTF-8 reader that opens one descriptor, verifies its final
  path, and rejects link, size, identity, timestamp, or content-length changes.
- Kept the helper read-only and rooted in the existing runtime-artifact safety
  boundary.

## 2026-07-18 - Runtime Artifact Safety and Telemetry Redaction

- Added shared fail-closed runtime-root/path validation, descriptor-bound
  locked append/replacement, and bounded secret redaction helpers.
- Runtime artifacts reject repository paths, source ancestors, ambiguous
  Windows names, device/UNC paths, symlinks, junctions, and hardlinks.

## 2026-05-30 - LM Studio Dependency Boundary Doc + Gate (LM_STUDIO_DEPENDENCY_BOUNDARY_DOC_AND_GATE_PHASE1)

- **Problem**: LM Studio is an optional local dependency, but absence produced a
  silent `None` from `resolve_*_backend` / `ai_engine_singletons` and an
  ambiguous, non-actionable warning. Required-LM-Studio callers had no named
  state to branch on.
- **Solution** (probe-only, additive — no existing signature/return type changed):
  - `local_llm_resolver.py`:
    - `LocalLLMAvailability` (Enum): `LM_STUDIO_SERVER_REACHABLE` / `FALLBACK_LLAMA_CPP` / `UNAVAILABLE`; reachability does not prove model residency
    - `probe_backend_availability(model_path=None)`: probe-only classifier (HTTP probe + GGUF filesystem check); never launches LM Studio
    - `operator_action_for(status)`: operator-actionable guidance per state
    - `LMStudioUnavailableError` + `require_lm_studio_backend(model_id, base_url=None)`: named error for paths that strictly require LM Studio
    - `resolve_qwen_backend` / `resolve_gemma_backend`: clearer fallback INFO ("using local GGUF fallback via llama.cpp … resolver does not auto-launch it") and operator-actionable WARNING when no fallback exists
- **Boundary preserved**: LM Studio launch stays solely in
  `dependency_launcher.dae_dependencies.launch_lm_studio` (explicit DAE/menu path).
  Resolver imports no `subprocess`/launch symbols.
- **Non-scope (verified)**: `main.py` never probes/launches LM Studio at boot;
  HoloIndex timeout defaults (#730) and OBS boundaries (#720/#721) untouched.
- **Files**:
  - `local_llm_resolver.py` (UPDATED — additive)
  - `tests/test_lm_studio_dependency_boundary.py` (NEW — 16 tests)
  - `docs/audits/architecture/LM_STUDIO_DEPENDENCY_BOUNDARY_DOC_AND_GATE_PHASE1.md` (NEW)
- **Predecessors**: #720, #721, #728, #730, #732
- **WSP Compliance**: WSP 77 (Agent Coordination), WSP 91 (Observability), WSP 97 (Truthful state distinction)

## 2026-04-13 - Local LLM Backend Adapter Layer (LM Studio API Support)

- **Problem**: Qwen/Gemma model loading fails when LM Studio holds file locks on GGUF files. Startup log shows `PermissionError` or silent failures.
- **Solution**: Added backend adapter layer with LM Studio API fallback.
  - `local_llm_backends.py` (NEW): Abstract `LocalLLMBackend` base + two implementations:
    - `LlamaCppBackend`: Direct GGUF file loading via llama_cpp (original behavior)
    - `LMStudioBackend`: OpenAI-compatible API client for LM Studio (localhost:1234)
    - `is_lm_studio_available()`: Health check for LM Studio API
    - Compatibility methods: `.generate_response()` and `__call__()` for existing callers
  - `local_llm_resolver.py` (NEW): Backend selection logic
    - `resolve_qwen_backend()`: Try LM Studio first, fall back to llama_cpp
    - `resolve_gemma_backend()`: Same pattern
    - Model ID mapping: `{"qwen": "qwen-coder-7b", "gemma": "gemma-270m"}`
  - `ai_engine_singletons.py` (UPDATED): Now uses resolver instead of direct loading
    - `get_qwen_engine()` / `get_gemma_engine()` call resolvers
    - Returns `LocalLLMBackend` with API-compatible methods
    - Singletons remain cache/lifecycle only
- **Caller Compatibility**:
  - Qwen callers: `.generate_response(prompt, max_tokens)` works (returns string)
  - Gemma callers: `engine(prompt, max_tokens, temperature)` callable works (returns dict)
- **Impact**: Qwen/Gemma load succeeds when LM Studio is running (verified). Fallback to direct llama_cpp loading is implemented but not yet verified in production (LM Studio currently always available).
- **Files**:
  - `local_llm_backends.py` (NEW)
  - `local_llm_resolver.py` (NEW)
  - `ai_engine_singletons.py` (UPDATED)
- **WSP Compliance**: WSP 77 (Agent Coordination), WSP 91 (DAEMON Observability)

## 2026-03-30 - Audio Provider Registry and Voice Cloning Policy

- **Context**: News integration pass for Cohere Transcribe, Qwen3-TTS, Mistral Voxtral.
- **Changes**:
  - `local_model_selection.py`: Added `asr` and `tts` roles with Cohere Transcribe 2B and Qwen3-TTS defaults
  - `local_model_selection.py`: Added `TRANSFORMERS_FORMAT_ROLES` for non-GGUF models (ASR uses transformers format)
  - `audio_provider_registry.py` (NEW): Provider registry with production/eval-only flags
    - `cohere_transcribe`: preferred ASR, production_enabled=true
    - `qwen3_tts`: preferred TTS, production_enabled=true
    - `voxtral_tts_eval`: production_enabled=false (eval-only, licensing restrictions)
  - `voice_cloning_policy.py` (NEW): Safety gate for voice cloning operations
    - Consent + whitelist requirements
    - Emergency kill switch
    - Audit logging hook
- **Model Storage**: `E:/LM_studio/models/local/` (zero-config default via LOCAL_MODEL_ROOT)
- **Model Formats**: GGUF (tts/triage/general/code) vs transformers (asr)
- **Research Doc**: `docs/research/2026-03-30-audio-agents.md`
- **WSP Compliance**: WSP 3 (shared utilities), WSP 60 (module memory)

## 2026-03-22 - AI Engine Singletons (Prevent Redundant Model Loading)
- **Problem**: Multiple components (autonomous_refactoring.py, daemon_monitor_mixin.py, fam_adapter.py) each loaded Qwen/Gemma models independently, causing 2-10 second startup lag per component.
- **Solution**: Added `ai_engine_singletons.py` with centralized singleton access to AI engines.
  - `get_qwen_engine()` - Returns singleton QwenInferenceEngine (lazy loaded)
  - `get_gemma_engine()` - Returns singleton Llama/Gemma instance (lazy loaded)
  - `is_qwen_loaded()` / `is_gemma_loaded()` - Check load state without side effects
  - `get_engine_status()` - Get status of all singletons
- **Impact**: First component to request an engine loads it (~3-5s), all subsequent requests return cached instance (~0ms).
- **Files**:
  - `ai_engine_singletons.py` (NEW)
  - `holo_index/qwen_advisor/orchestration/autonomous_refactoring.py` (UPDATED - uses singletons)
- **WSP Compliance**: WSP 77 (Agent Coordination), WSP 91 (DAEMON Observability - load time logging)

## 2026-03-07 - LinkedIn Account Registry (Central Source of Truth)
- **Problem**: LinkedIn company IDs were hardcoded across ~14+ modules, making account management fragile and creating duplication.
- **Solution**: Added `linkedin_account_registry.py` as single source of truth for LinkedIn company accounts.
  - Loads from `LINKEDIN_ACCOUNTS_JSON` env var for flexibility
  - Provides fuzzy matching via `ACCOUNT_ALIASES` (monk→undaodu, m2j→move2japan, 012→undaodu)
  - URL generators: `get_article_url()`, `get_admin_url()`, `get_company_page_url()`
  - Default fallback via `LINKEDIN_DEFAULT_COMPANY` env var
- **Impact**: All LinkedIn modules can import from central registry instead of hardcoding IDs.
- **Files**:
  - `linkedin_account_registry.py` (NEW)
  - `.env.example` (updated with LINKEDIN_* vars)
  - `modules/ai_intelligence/ai_overseer/skillz/linkedin_company_poster/executor.py` (migrated)
- **WSP Compliance**: WSP 60 (Module Memory Architecture), WSP 3 (shared utilities for cross-domain config)
- **Migration Status**: COMPLETE - 13 files migrated across 6 modules:
  - linkedin_agent (2 files)
  - social_media_orchestrator (6 files)
  - foundups_selenium (1 file)
  - browser_actions (1 file)
  - git_push_dae (1 file)
  - wre_core/development_monitor (1 file)
  - git_social_posting (1 file)
- **LinkedInCompany Constants**: Added `LinkedInCompany` class with name constants for type-safety
  - Constants: FOUNDUPS, UNDAODU, MOVE2JAPAN, AUTONOMOUSWALL, ESINGULARITY, etc.
  - Enables IDE autocomplete and reduces string typos
- **CTO Note**: Added fork documentation to INTERFACE.md
  - Documents ~72 hardcoded company name usages across 13 files
  - Instructions for forkers to customize company names
  - Reference to `qwen_bulk_import_migration` skill for automated refactoring
- **YouTube Registry Integration**: Updated `youtube_channel_registry.py` to use linkedin_account_registry
  - Added `linkedin_company` field to channel social config
  - Resolves company names to IDs via `get_company_id()` at normalization time
  - Updated `memory/youtube_channels.json` with linkedin_company values
  - WSP 84 (Code Reuse) - single source of truth for LinkedIn IDs

## 2026-03-07 - Managed Environment Loader (0102 Autopilot)
- **Problem**: `.env` had ordering drift, duplicate keys, and non-parseable lines, causing unclear runtime precedence and operator overhead.
- **Solution**: Added managed env utility: `env_managed.py`.
  - Builds `.env.managed` from `.env` with deterministic policy:
    - last duplicate key wins
    - non-parseable/orphan lines preserved as comments for auditability
  - Exposes stats (`duplicate_keys`, `duplicate_overwrites`, `orphan_lines`) for runtime diagnostics.
- **Main Integration**:
  - `main.py` now uses managed env flow by default (`FOUNDUPS_ENV_MANAGED=1`).
  - Fallback to legacy direct `.env` loading if managed loader fails or is disabled.
- **Operational Outcome**:
  - 0102 can run with stable env precedence without manual `.env` reordering.
  - Operator no longer needs to actively curate duplicate ordering in large env files.
- **Files**:
  - `modules/infrastructure/shared_utilities/env_managed.py`
  - `main.py`
  - `.env.example` (`FOUNDUPS_ENV_MANAGED=1`)

## 2026-03-07 - Env Exposure Hardening (no managed copy on disk)
- **Problem**: Persisting `.env.managed` on disk creates unnecessary secret-copy exposure risk.
- **Solution**:
  - Switched managed env runtime to in-memory normalization/application by default.
  - Added explicit controls:
    - `FOUNDUPS_ENV_MANAGED_DISK_COPY=0` (default)
    - `FOUNDUPS_ENV_MANAGED_PURGE_COPY=1` (default)
  - Auto-purges stale `.env.managed` copy when purge is enabled.
  - Removed existing `.env.managed` from workspace.
- **Operational Result**:
  - Runtime keeps deterministic duplicate resolution without creating extra env files.
  - `.env` remains the single authoritative secret file.

## 2026-02-02 - YouTube Channel Registry (Central Source of Truth)
- **Problem**: Channel rotation lists were duplicated across modules, making new channel onboarding fragile.
- **Solution**: Added `youtube_channel_registry.py` + registry JSON in module memory to centralize channel metadata (roles, browser grouping, shorts config).
- **Impact**: Live checks, comment rotation, and shorts scheduling can pull from a shared registry instead of hard-coded lists.
- **Files**: `youtube_channel_registry.py`, `memory/youtube_channels.json`, README/INTERFACE updates.

## Critical Safety Enhancement System Implementation
- **Problem**: Multiple unauthorized social media posting attempts bypassing safety checks
- **Solution**: Implemented comprehensive 5-layer safety system with global posting lock
- **Files Modified**: 7 posting interfaces across 4 modules
- **Safety Impact**: 100% blocking of unauthorized social media posting
- **WSP Compliance**: WSP 27, WSP 50, WSP 80

### Files Enhanced with Safety Checks:
1. `modules/platform_integration/x_twitter/src/simple_x_poster.py` - SimpleXPoster.post_to_x()
2. `modules/platform_integration/social_media_orchestrator/src/unified_posting_interface.py` - UnifiedLinkedInPoster.post() & UnifiedXPoster.post()
3. `modules/platform_integration/linkedin_agent/src/git_linkedin_bridge.py` - GitLinkedInBridge.post_recent_commits()
4. `modules/platform_integration/linkedin_agent/src/youtube_linkedin_bridge.py` - YouTubeLinkedInBridge.post_to_company_page()
5. `tools/monitors/auto_stream_monitor.py` - AutoStreamMonitor.post_to_x_twitter() & post_to_linkedin()

### Global Safety Lock Features:
- **Master Switch**: `PostingSafetyLock.SAFETY_ENABLED = True` blocks all posting
- **Platform-Specific Blocking**: Individual platform controls (LinkedIn, X/Twitter)
- **Emergency Functions**: `emergency_posting_shutdown()` for immediate lockdown
- **Monitoring**: Real-time safety status checking
- **Graceful Fallbacks**: Handles missing safety module gracefully

### Root Cause Analysis:
- **Issue**: Multiple posting interfaces bypassed existing safety checks
- **Discovery**: Simple posting classes, unified interfaces, and bridge classes lacked safety validation
- **Resolution**: Added global safety lock integration to ALL posting methods
- **Prevention**: Centralized safety system prevents future bypasses

### WSP Protocol Compliance:
- **WSP 27**: Partifact DAE Architecture - Maintained modular safety design
- **WSP 50**: Pre-Action Verification Protocol - Added verification to all posting actions
- **WSP 80**: Cube-Level DAE Orchestration - Enhanced orchestration safety
- **WSP 22**: Module ModLog Protocol - Documented all changes per protocol
