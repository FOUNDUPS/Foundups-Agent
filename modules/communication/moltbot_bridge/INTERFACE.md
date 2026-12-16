## WAVE dual-run pilot

`src/kitchen_wave_dual_run.py:run_first_operational_pilot(tmp_dir, *,
attachment_scanner, ticket_id="WAVE-PILOT-001", storage_backend="sqlite")`
requires a caller-supplied scanner with a callable `scan`. Missing arguments
raise `TypeError`; `None` or invalid scanners raise
`ValueError("pilot_attachment_scanner_required")` before creating local state.
The harness passes the scanner to `create_wave_app`; it supplies no fallback.
Synthetic scanners belong in tests. This signature does not change the host's
default503 upload admission or grant live scanner/deployment authority.

## Adaptive relay watcher

Entry points: `src/reddog_relay_watcher.py`, `src/reddog_relay_poll_store.py`
and `src/reddog_relay_google_docs.py`. This is an unregistered library for the
existing resident owner, not a daemon, delivery authority or new transport.

| Contract | Requirement |
| --- | --- |
| `RelaySource(provider, account, container, receiver, destination)` | Immutable binding per account/container; changing receiver or destination rejects the existing checkpoint. |
| `RelayPollStore(db, repo_root=..., allowed_root=...)` | Explicit existing DatabaseManager using an outside-repository private SQLite file. One fixed local disk/host; no network shares, hard links, symlink aliases or replaced DB identity. Backend, canonical path and file identity are rechecked around transactions. |
| `RelayBindings(read, admit, perform, reconcile, timeout_seconds)` | All four callables required; positive timeout at most 60 seconds. No fallback credentials or connector. |
| `read(source, watermark, timeout_seconds=...)` | Complete normalized `RelaySnapshot(source_key, watermark, messages, complete=True)` with at most 1000 messages; provider failures must remain errors, not empty snapshots. |
| `admit(source, message)` | Literal boolean from host authentication/scope/current-authority checks; messages and their claimed sender are data, not authority. |
| `perform(source, message, phase, operation_id, attempt, timeout_seconds=...)` | Existing host ACK or forward capability, including use-time authority. Called only after durable INFLIGHT; returns bound `EffectProof`. |
| `reconcile(...)` | Same arguments; returns authenticated provider proof for the exact operation and attempt. A lookup miss or eventual-consistency gap is UNKNOWN. |
| `EffectProof(operation_id, attempt, outcome, proof_id)` | APPLIED, TERMINAL_NOT_APPLIED or UNKNOWN. Applied/terminal-negative evidence requires a bounded opaque proof ID. Only final authoritative non-application allows another numbered attempt. |
| `RelayWatcher.tick()` | One due read under the existing machine-wide lock; first invocation persists a 60-second deadline. Missing bindings returns BLOCKED_CONNECTOR_BINDINGS. |
| `RelayWatcher.run(stop_event, max_checks=...)` | Runs on the caller's existing thread for 1–10000 checks; interruptible waits at most 60 seconds. No background thread or service creation. |

`RelayMessage(message_id, sender, recipient, kind, payload)` is ephemeral; payload
is at most 16 KiB. Operation IDs bind the full source/destination binding, message
identity/content digest and phase. ACK must be confirmed before that message's
forward. There is no guarantee of cross-message delivery order while an earlier
operation is blocked. The 10000-message ledger cap blocks ingestion without
evicting prior identities. Replaying an applied operation does not resend it.

Message/operation insertion, source revision and next deadline share one SQLite
transaction. `observed_at` changes only after a valid successful read. Provider
errors update `last_attempt_at` and retry scheduling without changing observation
time, revision or idle interval. Backwards clocks before/during a read block
observation and effects. Pending bodies absent or changed on refetch remain
blocked; metadata persistence is not a complete source archive.

The process lock is the active **same-host** exclusion mechanism. Persisted
owner/generation fields record history, not a distributed lease or authority.
The host must use one designated private database for this mailbox and must
prevent independently copied databases or other hosts from becoming writers.
Path checks do not provide OS isolation against an actor mutating storage.
Identity validation is per store lifetime. A fresh constructor after DB loss or
replacement cannot establish continuity with the old ledger. Restart acceptance
requires retaining the same database and its WAL, not provisioning an empty file.
No provider-level exactly-once or managed-host restart guarantee is claimed.

`GoogleDocsRelayReader(read_document, decode_messages)` invokes the supplied
`read_document(document_id=..., timeout_seconds=...)` capability and checks the
exact document ID, nonempty opaque revision and returned tab/body structure.
It accepts the native normalized document mapping or its `structuredContent`
wrapper. The host must authenticate the selected account and fetch **all tabs**
without a partial-fields projection. Returned shape alone cannot prove those
obligations. The reviewed decoder must return a tuple of `RelayMessage` objects.
Even an unchanged revision is decoded again to recover unresolved bodies.

Timeout arguments are contractual: the host bindings must enforce deadlines;
`run()` does not interrupt a hanging callback. No live host bindings or registered
caller are supplied here. Native read access in a chat does not establish an
unattended local invoker, write permission, forward eligibility or receiver ACK.
Admitted host invocation, provider receipt verification and managed runtime
restart acceptance remain separate activation gates.

## Langfuse diagnostic lookup — 2026-11-01

`src/reddog_langfuse_telemetry.py` exposes `read_review(public_key=...,
secret_key=..., from_time=..., to_time=..., base_url=..., trace_id=None,
max_pages=5, timeout=10) -> dict`. It performs GET requests only to official
JP/EU/US Langfuse origins, using v2 observations with selective field groups.
Windows credential custody and browser provisioning are outside this reader.
No daemon package imports are required by the standalone
`scripts/reddog_langfuse_review.py` entrypoint. CLI credentials prefer a complete
`LANGFUSE_VIEWER_PUBLIC_KEY`/`LANGFUSE_VIEWER_SECRET_KEY` pair. Any incomplete
Viewer pair rejects; absent Viewer names permit the complete legacy
`LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY` pair. Optional `--env-file` selects
one authoritative file (up to 65,536 characters) with `python-dotenv`, without
discovery, interpolation, process-environment updates or file/environment mixing.
Without the flag, only process variables are used. Static JSON failures exit 2.

Bounds: UTC `[from_time,to_time)` at most seven days, 1–5 pages, 100 rows/page,
1 MiB/page, finite positive socket timeout up to fifteen seconds. No redirects
or retries. `complete` requires exhausted pagination and no dropped rows;
`pagination_exhausted` separately describes the backend cursor. Duplicate
observations do not inflate sums. Unknown usage, cost, level and completion
remain explicit. `verified_task_success_count` is always null: provider telemetry
cannot supply independent task acceptance or effect authority.

`trace_id_for_provider_call(call_id)` accepts the canonical call-ID grammar and
derives a 32-hex correlation identifier; it alone does not validate a receipt.
`project_provider_evidence(mapping, validator=validate_provider_call_evidence)`
requires the caller's existing canonical receipt validator, then emits only
trace ID, provider outcome and null task success. The compatibility `trace_id`
field is a **candidate**, with `trace_id_source=derived_local_candidate`.
`correlation_status` is `not_applicable` for BLOCKED_PRECALL, otherwise
`unconfirmed`; `external_trace_id` stays null. The projector performs no lookup
and cannot establish that any transport submitted this identifier.
`diagnostic_stage` separates `precall`, `provider_failure`, `output_validation`,
`provider_completion` and `unknown` using validated outcome/reason enums. Missing
reason evidence stays unknown. Local grounding/redaction/subprocess diagnostics
remain in their existing local owners and require no inference trace.
No receipt schema changes,
live request instrumentation, external writes or runtime admissions are added.
See [the pilot usage and evidence limits](README.md#langfuse-diagnostic-pilot).

## Ollama fallback configuration contract — 2026-10-29

`initialize_control_plane_state` assigns `_ollama_model` from
`OPENCLAW_OLLAMA_MODEL` (default `qwen-overseer:latest`; explicit blank disables)
and `_ollama_timeout_sec` from `OPENCLAW_OLLAMA_TIMEOUT_SEC` (default 120).
Malformed/blank/non-finite timeouts fall back to 120; finite values clamp to
15–300 seconds. `execute_conversation` passes that value to the existing
synchronous local `/api/chat` request. Routing, payload, token accounting,
external-provider policy and pre/post-request cancellation checks are unchanged.

This is a Requests connect/read timeout, not a whole-response or turn deadline.
A blocked call can delay cancellation. The default model must be installed;
the repository Modelfile contains a machine-specific GGUF source. No automatic
model creation, daemon startup, storage relocation or live readiness claim.

## Denied WSP preflight

`OpenClawDAE.process()` delegates to `openclaw_process_loop.process_message()`.
If `_wsp_preflight(intent)` returns false, emit `wsp_preflight` with result
`blocked` and return `[SECURITY BLOCK] Execution prevented by WSP preflight: ...`.
Preserve the original intent category/domain. Do not resolve permissions, build
or execute a plan, invoke conversation fallback, or validate/store a result.
This covers actual planner rejection of unauthorized COMMAND/SYSTEM and SCHEDULE
without WRE. An authorized COMMAND without WRE retains its existing advisory
path. Earlier continuity, classification, reporting and skill-safety work is not
rolled back; this is not a claim of zero effects before preflight.

**OpenClaw bridge interface directory.**

The linked pages retain the complete contracts and their dated qualification
boundaries. This split changes navigation only, not API semantics or status.
Existing section headings remain below so previously published section links
continue to resolve. Follow each contract link for its complete text.

- [Grant Authority](docs/interfaces/GRANT_AUTHORITY.md)
- [Effect And Process Lifecycle](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md)
- [Repository And Conversation](docs/interfaces/REPOSITORY_AND_CONVERSATION.md)
- [Public Api](docs/interfaces/PUBLIC_API.md)
- [Auth And Operations](docs/interfaces/AUTH_AND_OPERATIONS.md)

## Installed HIGH source integration — 2026-10-23

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-001).

## Selected-clip adapter receipts — 2026-10-22

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-002).

## Installed HIGH service connection — 2026-10-20

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-003).

## Non-initial installed metadata checkpoint — 2026-10-20

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-004).

## Protected consensus nonce supply — 2026-10-20

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-005).

### Historical nonce-only import/composition status — 2026-10-20

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-006).

## Exact parent-consent connection — 2026-10-19

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-007).

## Issuer-only root LOAD — 2026-10-15

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-008).

## Callable LOW grant service — 2026-10-15

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-009).

## Grant bootstrap binding and LOW RPC — 2026-10-15

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-010).

## Initial handshake configuration — 2026-10-15

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-011).

## Initial runtime manifest enrollment — 2026-10-15

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-012).

## Protected initial writer authority — 2026-10-14

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-013).

## Initial high-water bootstrap v2 — 2026-10-14

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-014).

## Initial generation anchor bootstrap — 2026-10-14

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-015).

## Deferred proposal policy activation (implementation checkpoint)

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-016).

## Current-generation Memex consumption

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-017).

## Retained proposal verification inputs

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-018).

## Current-generation model consumption

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-019).

## Protected model verification inputs (owner v8)

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-020).

## Resident fresh peer use — 2026-10-07

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-021).

## Peer healthcheck prerequisites — 2026-10-07

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-022).

## Principal use-time generation binding — 2026-10-07

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-023).

## Resident final-decision effect join — 2026-10-07

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-024).

## Single-effect approval to grant — 2026-10-07 reviewed candidate

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-025).

## Outer consensus binding at grant signing — 2026-10-07 candidate

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-026).

## Reviewer runtime artifact adapter — 2026-10-07

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-027).

## Effect issuer grant handoff — merged PR2087, 2026-10-07

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-028).

## Provider issuance handoff — 2026-10-06 (historical PR2084)

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-029).

## Leased current-generation binding — 2026-10-06

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-030).

## Deferred startup dependencies (unmerged integration, 2026-10-06)

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-031).

## Exact permission evidence type — 2026-10-05

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-032).

## Explicit local credential provider — 2026-10-05

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-033).

## Bootstrap grant-admission handoff — 2026-10-05

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-034).

## Authenticated effect consent — 2026-10-04

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-035).

## Supplied effect-sovereign evidence API — 2026-10-04

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-036).

## Current-generation review-set API — 2026-10-04

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-037).

## Bounded effect-review quorum API — 2026-10-04

[Read this contract](docs/interfaces/GRANT_AUTHORITY.md#contract-038).

## Single-effect proof handoff design — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-039).

### Conditional effect-review verification API — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-040).

### Connected current reviewer verification API — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-041).

### Authenticated effect-authority qualification — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-042).

#### Reviewer-key designation contract — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-043).

### Pure effect-context correlation API — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-044).

### Inert effect-approval context API — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-045).

### Decision and evidence

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-046).

### Digest and carrier contract

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-047).

### Existing ownership and lifecycle

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-048).

### Layer gates and acceptance

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-049).

## Effect-lease consensus qualification — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-050).

## Canonical unsigned effect request preparation

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-051).

## Effect-lease admission map — 2026-10-01

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-052).

## Process visibility qualification boundary — 2026-09-27

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-053).

## Connected socket ownership observation — 2026-09-27

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-054).

## Socket characterization boundary — 2026-09-27

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-055).

## External supervision source contract — 2026-09-27

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-056).

### Three roles and the current source constraint

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-057).

### Source and ownership

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-058).

### Authenticated handoff and canonical consumption (specified, not wired)

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-059).

### One-attempt lifetime

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-060).

### Socket ownership prerequisite — source defect, not a live incident

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-061).

## Healthcheck requester selection — 2026-09-27

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-062).

### Resident handoff ownership (specified, not wired)

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-063).

## Lifecycle default-dependency requirement — 2026-09-27

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-064).

# OpenClaw Bridge Interface

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-065).

## Governed use-time supplier admission

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-066).

## YouTube scheduling command repair (2026-09-22)

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-067).

## Public RedDog Lick PoC

[Read this contract](docs/interfaces/EFFECT_AND_PROCESS_LIFECYCLE.md#contract-068).

## HoloIndex runtime interface

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-069).

## Receipt-bound artifact generation models

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-070).

## RedDog advisory bridge support

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-071).

## RedDog architect FIX promotion HoloIndex proof

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-072).

## Governed repository-state intake

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-073).

## Exact-Git grant-authority effect admission

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-074).

## Principal Memex live resident source

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-075).

## Exact-request signer admission

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-076).

## Authenticated RedDog conversation scope

[Read this contract](docs/interfaces/REPOSITORY_AND_CONVERSATION.md#contract-077).

## Public API

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-078).

### Architect proposal validity and execution readiness

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-079).

### Verified-outcome authority, signing and memory

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-080).

### Resident queue exact-SHA commit stage

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-081).

### Independent assurance capacity admission

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-082).

### Generic provider-call evidence

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-083).

### FoundUpJob intake and create_foundup lineage

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-084).

### Durable Resident Architect Cycle

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-085).

### Canonical RedDog execution-valve readiness

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-086).

### RedDog HoloIndex Query Adapter

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-087).

### FusionAdapter (advisory Fusion worker-panel, CONTRACT-ONLY)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-088).

#### WSP_97 Truth Boundary Checklist (HERMES_FUSION_ADAPTER_CONTRACT_PHASE1)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-089).

### Fusion Redaction Gate (CONTRACT-ONLY precondition; does NOT enable live modes)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-090).

#### WSP_97 Truth Boundary Checklist (HERMES_FUSION_REDACTION_GATE_PHASE1)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-091).

### Fusion ALIAS live path (VALVE-GATED OFF by default; first live OpenRouter integration)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-092).

#### WSP_97 Truth Boundary Checklist (HERMES_FUSION_ALIAS_MODE_PHASE2)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-093).

### Fusion receipt ledger (durable append-only persistence + advisory scoring; egress-free)

```python
from modules.communication.moltbot_bridge.src.fusion_receipt_ledger import (
    persist_receipt,   # (receipt, store_path, *, received_at_iso=None) -> bool  (append-only, fail-closed)
    load_receipts,     # (store_path) -> list[dict]  (skips malformed lines, never raises)
    score_receipt,     # (receipt) -> ReceiptScore  (advisory WSP_97 verdict; mutates nothing)
    ReceiptScore,      # wsp97_status / cabr_status (always NOT_SUBMITTED) / advisory_only / reasons
)
```

Stores `ModelContributionReceipt`s as append-only JSONL (one per line, **digests only** -- the receipt is
already digest-only). `persist_receipt` is **fail-closed**: it refuses a non-advisory receipt, anything
that cannot serialize, or any record whose serialized form trips `scan_forbidden`; `store_path` is a
**required** caller-chosen runtime path (no repo-committed ledger). `load_receipts` skips malformed lines.
`score_receipt` returns an **advisory** WSP_97 verdict (fail-closed to `wsp97_fail` on any doubt); it
**never** mutates CABR/payout/source-authority and `cabr_status` is **always `NOT_SUBMITTED`** (no CABR
engine exists). No network, no key, no new dependency.

#### WSP_97 Truth Boundary Checklist (HERMES_FUSION_RECEIPT_PERSISTENCE_PHASE1)

| # | Truth Boundary Checklist Item | Status | Evidence |
|---|-------------------------------|--------|----------|
| 1 | RECEIPT_PERSISTED_APPEND_ONLY | YES | `persist_receipt` opens `"a"`; `test_append_only` (earlier line untouched) |
| 2 | DIGESTS_ONLY_NO_RAW_PERSISTED | YES | `test_persisted_record_has_no_raw_secret` (digests present, no raw) |
| 3 | NON_ADVISORY_RECEIPT_NOT_PERSISTED | YES | `test_non_advisory_receipt_not_persisted` / `test_dict_non_advisory_not_persisted` |
| 4 | LOAD_FAIL_CLOSED_SKIPS_MALFORMED | YES | `test_load_skips_malformed_lines`, `test_load_missing_file_returns_empty` |
| 5 | SCORING_ADVISORY_NOT_AUTHORITY | YES | `score_receipt` returns `ReceiptScore`; writes nothing |
| 6 | NO_CABR_PAYOUT_MUTATION | YES | module imports no cabr/payout (`test_module_imports_no_egress_no_authority_no_new_dep`) |
| 7 | CABR_STATUS_ALWAYS_NOT_SUBMITTED | YES | `test_score_never_asserts_cabr_readiness` |
| 8 | WSP97_SCORE_FAIL_CLOSED_ON_DOUBT | YES | malformed/bad-digest/bad-status/forbidden -> `wsp97_fail` (5 score-fail tests) |
| 9 | NO_LIVE_EGRESS_NO_KEY | YES | `test_module_makes_no_calls_to_os_or_network`; no requests/os import |
| 10 | NO_NEW_DEPENDENCY | YES | stdlib only (`json`/`dataclasses`/`pathlib`/`typing`) + intra-package |
| 11 | NO_DB_ARTIFACT_COMMITTED | YES | `store_path` required; tests use `tmp_path`; no ledger file in scope |
| 12 | NO_SKIP_XFAIL | YES | none in the test file |
| 13 | FILE_SCOPE_EXACT | YES | ledger module + test + INTERFACE + module ModLog + root ModLog |
| 14 | HOLOINDEX_RESULTS_RATED | YES | Phase 0 reuse evaluated (module ModLog) |
| 15 | INTERNAL_SENTINEL_READY | YES | adversarial SENTINEL ran |
| 16 | ASCII_CLEAN | YES | byte-checked 0 non-ASCII, 0 mojibake |

Declared == Actual == 16 / 16 YES.

### WebhookReceiver

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-094).

### Message Format (Inbound from OpenClaw)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-095).

### Response Format (Outbound to OpenClaw)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-096).

### Standalone Action CLI (Direct Agent Invocation)

[Read this contract](docs/interfaces/PUBLIC_API.md#contract-097).

## Environment Variables

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-098).

## Auth Headers

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-099).

### OpenClaw DAE and ExecutionBundle

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-100).

### Intent Categories

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-101).

### Generic DAE Runtime Control

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-102).

### Scheduled read-only FoundUp resident reconcile

`src/reddog_resident_memory_context.py` owns reusable bounded projection of Brain,
Breadcrumb and workspace-memory inputs that were previously trapped behind `main.py`.
`main.py` now delegates those reads to this owner; it retains its existing external
surface.

`src/reddog_resident_foundup_memex_config.py` derives the existing
`OperationalMemexSnapshotSupplyConfig` from the canonical FoundUp registry, registered
manifest and exact module ROADMAP digest. It creates no memory store and does not
synthesize principal Memex.

`src/reddog_scheduled_resident_reconcile.py` consumes an already-claimed daily cadence
window plus authenticated principal/FoundUp scope. It grounds the configured work focus,
loads current model bindings, supplies Brain/Breadcrumb/workspace/FoundUp-Memex context
to `RedDogResidentArchitectClient(transport="api")`, and accepts only the client's
complete read-only/no-effect result. It has no Gmail/LinkedIn mutation, shell, repository,
Holo reindex, Hermes execution, worktree, PR or merge authority.

### OpenClaw Supervisor Contract

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-103).

### PQN Runtime Control

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-104).

### PQN Theory-Archive Simulation Control

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-105).

### FOUNDUP Route Contract (FAM Adapter)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-106).

#### Catalog Commands (p.fMALL Integration)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-107).

#### Launch Commands

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-108).

### Autonomy Tiers (Graduated)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-109).

### WSP 73 Partner-Principal-Associate

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-110).

### Security

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-111).

### Skill Safety Environment

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-112).

### Rate Limiting (Webhook)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-113).

### SOURCE Tier Permission Check

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-114).

### COMMAND Graceful Degradation

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-115).

## WSP Compliance

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-116).

## WSP 97 Internal Module Boundaries

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-117).

## Runtime Supervision Commands

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-118).

## Skill Evolution Loop

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-119).

### Phase 1: Report Surface (Read-Only)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-120).

### Phase 2: Mutation Surface (Bounded, Gated)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-121).

### Supervisor Integration

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-122).

### RedDog Governed Work-Order Policy Gate (no execution)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-123).

### RedDog Signed Receipt Chain (verification only)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-124).

### RedDog OpenClaw Live Enqueue (valve-gated queue-write seam)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-125).

### RedDog Work-Order Receipt (Hermes-compatible audit trail, no execution)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-126).

### RedDog Work-Order Runtime Invocation Dry-Run (no execution)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-127).

### RedDog WRE Executor Dry-Run Planner (no mutation)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-128).

### RedDog WRE Worktree Create (worktree only, no task execution)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-129).

### RedDog WRE Worktree Operational Spine (worktree-create only)

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-130).

### RedDog Recipient Transaction Preflight

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-131).

### RedDog Correspondence Sender Boundary

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-132).

### Moshpit projection layer

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-133).

### RedDog Correspondence Continuity State

[Read this contract](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-134).

## Unresolved-work query coverage

`src/openclaw_memory_queries.py::query_unresolved_work(dae) -> str` retains its
existing local route. It reads two report snapshots, reports each source as
missing/unreadable/invalid/available-empty/available-nonempty, and preserves valid
peer results. Unknown source counts and freshness stay unknown; a parsed
timezone-bearing `generated_on` describes generation only. Ready rows, the first
three audit rows and first three research candidates are bounded previews, not a
complete backlog. Empty projections do not establish completion. Public-facing
text withholds raw errors, malformed display values, arbitrary metadata and
filesystem details. Existing title/priority disclosure is unchanged.

This contract adds no capture, scanner, persistence, authenticated Moshpit route
or runtime admission. See [the separate candidate](docs/interfaces/AUTH_AND_OPERATIONS.md#contract-133).
