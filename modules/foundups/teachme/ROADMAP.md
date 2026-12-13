# Teach Me ROADMAP

Teach Me (`teachme`, ticker `TEACHME`) is a location-first marketplace for independent teachers and learners. Each phase is gated; readiness flags remain `false` until promoted by an evidence-backed slice.

## Phase 1 -- Monorepo PoC bootstrap (THIS slice)

- Hidden registry entry (`stage: incubating`, `public_surface_status: hidden`) + valid `foundup_manifest.json` (`TOKEN_DEFERRED`, readiness `false`).
- Pure stdlib contracts (`src/teachme_contracts.py`) and dry-run/contract tests.
- No live domain deployment, no venue claims, no AutoPost/booking/payment runtime.

## Future gated slices (not built)

- `TEACHME_AUTOPOST_GEOSNAP_ADAPTER_PHASE2` -- consented coarse-location and text-intent draft adapter via AutoPost contract.
- Private shared-Mall preview -- synthetic teacher/learner lenses inside `/f/teachme` behind existing member admission.
- Adult pilot governance -- venue permission verification, teacher verification, safeguarding policy, and settlement review before any public listing.
