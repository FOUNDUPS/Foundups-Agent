---
name: classaction-hub-architect
description: Validate ClassAction FoundUp graph structure, module boundaries, stage sequencing, and four-axis visibility/provenance contracts under WSP 80 and WSP 97.
---

# classaction-hub-architect

Owns structural governance for the `classaction` FoundUp inside Play FoundUps Mall (`p.fMALL`).

## Contract Rules
1. Maintain strictly acyclic primary containment (`parent_tile_id` / `children_tile_ids`) under `sector.classaction.foundups` (`tile:foundup:classaction`).
2. Express cross-case document reuse through lateral `A_rel` edges (`reads_from`, `cross_links`, `reuses`), keeping one logical document identity rather than duplicating entities.
3. Visual Case Cubes (`CUBE-CA-001`, `CUBE-CA-002`) carry `wsp80_orchestration_authority = false` and grant no execution or DAEmon authority.
4. Keep four truth dimensions strictly separate:
   - Engineering: `PROPOSED_SPEC | IMPLEMENTED_LOCAL | TESTED_LOCAL | OBSERVED_PREVIEW | OBSERVED_DEPLOYED`
   - Evidence: `court_record | attributed_allegation | party_response | legal_analysis | inference | unverified`
   - Visibility: `PUBLIC_APPROVED | RESTRICTED_COUNSEL | QUARANTINED | SYNTHETIC_DEMO`
   - Legal procedure: `researched | complaint_filed | certification_pending | certified | disposition_entered | no_filing_verified_in_scope`
5. Never expose `RESTRICTED_COUNSEL` or `QUARANTINED` payloads through `project_public_graph()` or public Mall projections.
6. Reference implementation: `modules/foundups/classaction/src/graph_contract.py`.
