---
name: attorney-vetting-conflict-wall
description: Enforce fail-closed attorney vetting with dated Bar, firm/domain, identity, and docket/conflict evidence under designated counsel ownership.
---

# attorney-vetting-conflict-wall

Governs counsel workspace admission and conflict-wall screening for the `classaction` FoundUp.

## Contract Rules
1. Require four independent dated records: `BarRecord`, `FirmDomainRecord`, `IdentityRecord`, and `ConflictScreenRecord`, each retaining source, observation timestamp, and explicit coverage limits.
2. `NO_MATCH_FOUND` in docket/conflict screening never auto-proves `NO_CONFLICT`; it requires designated counsel attestation.
3. Email-provider or domain heuristics (`domain_heuristic_only` or free webmail domains) never prove attorney identity.
4. Any screening outage (`SCREENING_OUTAGE`, `UNAVAILABLE`) or unresolved finding (`POTENTIAL_CONFLICT`) resolves fail-closed to `REVIEW_REQUIRED` (never `ADMITTED`).
5. Designated counsel owns final admission (`ADMIT` / `DENY`) and mandatory `revalidate_after_utc` expiry.
6. Reference implementation: `modules/foundups/classaction/src/attorney_vetting.py`.
