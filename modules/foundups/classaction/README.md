# ClassAction FoundUp (`classaction`)

**Status**: Stage 1 POC implemented locally (`IMPLEMENTED_LOCAL`); Stage 2 contracts scaffolded; Stage 3 live operation specified only.  
**Disclaimer**: Not a law firm. No legal advice. Submission creates no attorney-client relationship. No fee-sharing or referral bounty is offered.

## Route Namespace

- Canonical discovery route (WSP 104): `/f/classaction`
- Mall entry route: `/member/foundup.html?id=classaction`
- Static mobile POC surface: `/classaction/` (plus `/classaction/case/CUBE-CA-001`, `/classaction/case/CUBE-CA-002`, `/classaction/doc/TILE-DOC-00`..`05` with `?mode=videos`, `/classaction/add-documentation`, `/classaction/assign-compute`, `/classaction/propose`, `/classaction/attorney-gate`, `/classaction/skills`, `/classaction/claimant`, `/classaction/feedback`) and unified Fractal Mall discovery (`/member/?foundup=classaction&fractal=1`)
- Durable backend & `/pfmall/classaction/*` FastAPI endpoints (`modules/foundups/classaction/src/{public_editions,reaction_service,workflows_service}.py`): all 6 open editions (`TILE-DOC-00..05`) publicly accessible (`PUBLIC_APPROVED` / `PUBLIC_OPEN`), scoped 60-second single-segment unlisted YouTube reaction handoff to AutoPost, quarantined documentation/proposals, real FAM `ComputeAccessService` credit reserve/debit/release, Red Dog analysis, and revocable case-scoped Attorney vetting + non-binding endorsement ballot.
- Target future hostname (NOT verified deployed until DNS/TLS observed): `classaction.foundups.com`

## App Mount

- Mounted as an `internal_app` static PWA surface at `public/classaction/` and wired in `firebase.json` (`/classaction/** -> /classaction/index.html`).
- Reuses the existing `foundups.com` Member Portal / `ClerkIntakePolicy` gate contracts for `GATE_MODE=ZERO_TRUST_ENFORCED`; Stage 1 static POC permits `PUBLIC_APPROVED` and `SYNTHETIC_DEMO` walkthroughs only without bypassing real `RESTRICTED_COUNSEL` assets.

## AI Capability Hooks

- Public skill summaries exposed at `/classaction/skills` correspond to four separated skill contracts (`classaction-hub-architect`, `attorney-vetting-conflict-wall`, `case-proposal-validator`, `crypto-gate-watermark-and-opsec-guard`).
- Stage 1 performs no live model inference, no autonomous legal advice, and no browser-to-agent mutation.
- Reference surface contract: `FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md`.

## DAEmon Outputs

- Stage 1 produces zero autonomous background DAEmon writes and transmits or persists no arbitrary user-entered text.
- Sanitized test/receipt artifacts reside under `modules/foundups/classaction/VERIFICATION_RECEIPT.md` and `wsp97_execution_receipt.json` per WSP 91 observability boundaries.

## Data / Telemetry Namespace

- Logical browser namespace (WSP 104): `idb_classaction` (unused for arbitrary text persistence in Stage 1; ephemeral memory only).
- Storage segregation boundary: `logical_segregation` (not a physical air gap).

## WSP References

- WSP 15 (MPS Prioritization)
- WSP 22 (ModLog / TestModLog)
- WSP 49 (Module Structure)
- WSP 50 (Pre-Action Verification)
- WSP 71 (Secrets & Leak Prevention)
- WSP 80 (Cube-Level Orchestration — visual Case Cubes carry zero WSP 80 orchestration authority)
- WSP 91 (DAEMON Observability Protocol)
- WSP 97 (System Execution & Truth Boundaries)
- WSP 99 (M2M Prompting)
- WSP 104 (FoundUp Namespace Isolation)
- `FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md`
