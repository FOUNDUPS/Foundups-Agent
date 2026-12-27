# HapticSign (HAPTIC)

**Status**: offline trust-boundary verification + architecture paper PoC (`incubating`, tier `F0_DAE`, `public_surface_status: hidden`).

Harmonic HapticSign v2 (`hapticsign`, ticker `HAPTIC`) couples two strictly separated horizons:

- **Horizon 1 (Implemented Offline Here)**: Fail-closed authenticated inter-agent messaging for a Principal's Digital Twin (`012 <-> RedDog <-> 0102`) paired with an independent, non-bypassable principal action-approval boundary (`hapticsign_trust_boundary.py`, verified across 18 deterministic synthetic cases).
- **Horizon 2-3 (Research Hypothesis Only — Unimplemented)**: Somatic/vibrotactile dyadic neuralese and interspecies porcine-cognition research documented in `WSP_knowledge/docs/Papers/HapticSign_Dyadic_Neuralese_Architecture.md`. No adult tactile learning outcome, clinical/pediatric study, or live animal trial is claimed or authorized.

## What this module IS (PR 1)

- `src/hapticsign_trust_boundary.py` -- pure Python standard library implementation of the 18-case HS-001/HS-002 trust-boundary engine:
  - Strict canonical JSON wire parser (`strict_parse_json_object`) rejecting duplicate keys, `NaN`/`Infinity`, boolean-as-integer confusion, unknown keys, and non-canonical encoding.
  - Per-principal, per-sender HMAC-SHA256 authentication with `kid` key identity, revocation, and symmetric freshness skew bounds (`verify_envelope`).
  - Thread-safe SQLite WAL `BEGIN IMMEDIATE` atomic single-use nonce and approval-receipt persistence (`PersistentReplayStore`).
  - Independent non-bypassable `evaluate_action_gate` requiring a 9-field principal-signed approval receipt (`sign_approval_receipt`) bound to `(principal_id, action, target, params_digest, artifact_digest, expires_at, single_use)`.
  - Inert `DATA_ONLY` isolation for nested forwarded messages and embedded tool directives, plus `reconcile_hapticsign_roster_snapshot`.
- `foundup_manifest.json` -- passes the canonical manifest validator; readiness flags all `false`; `external_agent_allowed` `false`; `dry_run.default` `true`; `token_status` `TOKEN_DEFERRED`.
- Hidden registry & score catalog entries -- `hapticsign` (`HAPTIC`), `incubating`, `SPECIFIED`, `public_surface_status: hidden`, `mall_entry_status: not_listed`, `portfolio_ready: false`, `eligibility: registry_only`.

## What this module is NOT (deferred / out of scope)

The original 18-case suite is offline evidence only. The action gate additionally
binds the exact process-local verified result, unchanged result/policy snapshots,
replay-store identity and integer evaluation time. Copied result data is not
verification authority. Prefer `process_wire_message`; no Python in-process
isolation, production executor or external-effect receipt is claimed. The legacy
`effect_executed` field describes simulated authorization in these fixtures.
The trusted host must serialize every policy update with the full
verification/gate operation. The module supplies no policy-lifecycle lock;
snapshot checks cannot establish atomic revocation against concurrent mutation.
The new host-lock fixture demonstrates the required ordering, not actual
production wiring. SQLite atomicity applies to nonce/approval single-use only.

- No live domain deployment (`hapticsign.foundups.com` is a proposed target only, not live).
- No live biometric/tactile hardware drivers, LLM latent-vector extraction, bookings, payments, token issuance, or pfMALL public catalog listing.
- No clinical, prenatal, pediatric, or live animal experiments (any future animal research requires accredited animal-behaviorist co-investigation, formal IACUC/ethics approval, and explicit separate 012 authorization).

## Route Namespace

The manifest reserves `/f/hapticsign` as the canonical WSP 104 route family (`landing: /f/hapticsign`, `app: /f/hapticsign/app`, `deep links: /f/hapticsign/app/{path...}`). No live route or custom domain is deployed in Phase 1.

## App Mount

Declared tenant mount namespace is `/f/hapticsign/app` inside the shared Fractal Mall shell (`foundup_id: "hapticsign"`). Runtime mounting is not enabled in Phase 1 (`runtime_status: NO_RUNTIME`).

## AI Capability Hooks

Planned semantic hook contract (declarative only, not implemented in Phase 1):

- `get_status` -- returns incubating/hidden readiness snapshot and Horizon 1 vs Horizon 2-3 boundary status.
- `get_context` -- bounded verification metadata without private keys or somatic telemetry.
- `navigate` -- scoped route changes within `/f/hapticsign` bounds.
- `launch_capability` -- gated offline verification harness dry-run only (`openclaw_query` declarative route).
- Shell handoff / return -- delegates return and focus restoration to the shared Mall shell.

## DAEmon Outputs

Planned WSP 91 observability outputs (no resident daemon running in Phase 1):

- Health status (`healthy` / `degraded` / `critical` -- Phase 1 offline contract only)
- Last action (synthetic 18-case trust-boundary verification)
- Error state (`none` or fail-closed denial reason code such as `INVALID_MAC`, `REPLAY_NONCE`, `APPROVAL_BINDING_MISMATCH`)
- Recommended next action (`HAPTICSIGN_OFFLINE_TRUST_BOUNDARY_AND_PAPERS_PR1` -> independent review)
- Queue / work state (`N/A` -- no live worker queue)
- Telemetry namespace (`hapticsign` / `idb_hapticsign`)

## Data / Telemetry Namespace

The manifest reserves `data_namespace: "idb_hapticsign"` for `foundup_id: "hapticsign"`. Replay persistence and telemetry remain tenant-isolated under `idb_hapticsign` per WSP 104, and Phase 1 fixtures use synthetic keys and SQLite temp paths only.

## WSP References

- **WSP 91** (`WSP_knowledge/src/WSP_91_DAEMON_Observability_Protocol.md`) -- DAEMON observability outputs.
- **WSP 104** (`WSP_knowledge/src/WSP_104_FoundUp_Route_Namespace_and_Tenant_Isolation_Protocol.md`) -- `/f/hapticsign` route namespace and `idb_hapticsign` tenant isolation.
- [FoundUp AI Hooks and DAEmon Surface Contract](../docs/FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md) -- tenant README surface contract.
- [HapticSign Architecture Paper](../../../WSP_knowledge/docs/Papers/HapticSign_Dyadic_Neuralese_Architecture.md) -- formal Two-Horizon research & citation paper.
- WSP 3, WSP 11, WSP 15, WSP 22, WSP 49, WSP 50, WSP 97, WSP 99, WSP 102, WSP 109.
