# Teach Me (TEACHME)

**Status**: monorepo PoC bootstrap (Phase 1 scaffold). `incubating`, tier `F0_DAE`, `public_surface_status: hidden`.

Teach Me (`teachme`, ticker `TEACHME`) is a location-first marketplace PoC for independent teachers and learners to coordinate lessons at approved public meeting venues.

## What this module IS (Phase 1)

A **declarative PoC contract layer** + valid `foundup_manifest.json` + hidden registry entry in `modules/foundups/foundup_registry.json`, matching `TEACHME-ONBOARD-20261213`.

- `src/teachme_contracts.py` -- pure Python (stdlib only) contract model: `TeacherProfile`, `Venue`, `LessonOffer`, `AvailabilitySlot`, `BookingRequest`, `BookingRegistry`, `BenefitReceipt`, `TeachMeActionGate`, `build_public_offer_projection`, `DeferredLocationCaptureProvider`.
- `foundup_manifest.json` -- passes the canonical manifest validator; readiness flags all `false`; `external_agent_allowed` `false`; `dry_run.default` `true`; `token_status` `TOKEN_DEFERRED`.
- Registry entry -- `teachme`, `incubating`, `SPECIFIED`, `public_surface_status: hidden`, `mall_entry_status: not_listed`, `portfolio_ready: false`.

## What this module is NOT (deferred / out of scope)

- No live domain deployment (`teachme.foundups.com` is an unconfigured target only, not live).
- No venue consent or partner endorsement; unapproved venues fail closed.
- No live bookings, payments, token issuance, AutoPost GeoSnap runtime, translation API, or pfMALL public catalog listing.
- No minor matching (explicit separate safeguarding gate required in future slices).
- Private participant identifiers (`member_id_ref`, `learner_ref`, `terms_evidence_ref`) are omitted from public projections.

## Route Namespace

The manifest reserves `/f/teachme` as the canonical WSP 104 route family (`landing: /f/teachme`, `app: /f/teachme/app`, `deep links: /f/teachme/app/{path...}`). No live route or custom domain is deployed in Phase 1.

## App Mount

Declared tenant mount namespace is `/f/teachme/app` inside the shared Fractal Mall shell (`foundup_id: "teachme"`). Runtime mounting is not enabled in Phase 1 (`runtime_status: NO_RUNTIME`).

## AI Capability Hooks

Planned semantic hook contract (declarative only, not implemented in Phase 1):

- `get_status` -- returns incubating/hidden readiness snapshot.
- `get_context` -- bounded location/language/slot context without PII.
- `navigate` -- scoped route changes within `/f/teachme` bounds.
- `launch_capability` -- deferred `openclaw_query` / AutoPost GeoSnap intent draft adapter (`DeferredLocationCaptureProvider`).
- Shell handoff / return -- delegates return and focus restoration to the shared Mall shell.

## DAEmon Outputs

Planned WSP 91 observability outputs (no resident daemon running in Phase 1):

- Health status (`healthy` / `degraded` / `critical` -- Phase 1 offline contract only)
- Last action (synthetic dry-run contract validation)
- Error state (`none` or fail-closed contract error classification)
- Recommended next action (`TEACHME_MONOREPO_POC_BOOTSTRAP_PHASE1` -> private preview validation)
- Queue / work state (`N/A` -- no live worker queue)
- Telemetry namespace (`teachme` / `idb_teachme`)

## Data / Telemetry Namespace

The manifest reserves `data_namespace: "idb_teachme"` for `foundup_id: "teachme"`. Cache, storage, and telemetry are tenant-isolated under `idb_teachme` per WSP 104, and Phase 1 fixtures contain synthetic identifiers only.

## WSP References

- **WSP 91** (`WSP_knowledge/src/WSP_91_DAEMON_Observability_Protocol.md`) -- DAEMON observability outputs.
- **WSP 104** (`WSP_knowledge/src/WSP_104_FoundUp_Route_Namespace_and_Tenant_Isolation_Protocol.md`) -- `/f/teachme` route namespace and `idb_teachme` tenant isolation.
- [FoundUp AI Hooks and DAEmon Surface Contract](../docs/FOUNDUP_AI_HOOKS_AND_DAEMON_SURFACE_CONTRACT.md) -- tenant README surface contract.
- WSP 3, WSP 11, WSP 15, WSP 22, WSP 49, WSP 50, WSP 97, WSP 102, WSP 109.
