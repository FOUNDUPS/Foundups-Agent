# OpenIP Monitoring DAE & `defensive_publication` Prototype

- **Ticket**: `OPENIP-MONITOR-DAE-20261213` (child of `OPENIP-20261209`)
- **Status**: `TESTED_LOCAL` / `PROPOSED` (absorbed from verified Drive prototype bundle, SHA-256 `a11c138fdf997705f496a6393da5488ed16f9201d98c386149d4747d82d2b3d6`)
- **Target Repo Path**: `modules/foundups/openip/monitoring_dae/`
- **WSP Alignment**: `WSP_00`, `WSP_15` (`P1 / MPS 15`), `WSP_49`, `WSP_58`, `WSP_95`, `WSP_97`, `WSP_104`, `WSP_109`

## Architecture Overview
1. **Feed Normalization & Deduplication (`triage_engine.PatentFeedNormalizer`)**: Normalizes authorized public patent feeds (USPTO / WIPO PCT / J-PlatPat), explicitly distinguishes `published_application`, `pending_application`, `granted_patent`, and `pct_published`, and deduplicates by canonical `(jurisdiction, publication_number, family_id)`.
2. **FoundUp Schema Matching & WSP 15 Triage (`triage_engine.FoundUpSchemaMatcher`)**: Evaluates each filing against active FoundUp technical schemas (keywords, CPC prefixes, technical primitives), computes the 30-month Japan PCT national-phase entry deadline, and assigns a deterministic `WSP 15` `MPS` score (`C + I + D + Im`).
3. **Pre-Priority-Date & Fail-Closed Privacy Gate (`prior_art_guard.classify_evidence`)**:
   - Rejects any non-public or private-marker reference (`REJECTED_PRIVATE_LEAK`, plus `PrivateLeakageError` on public projection scrub).
   - Strictly enforces `publication_date < target_priority_date` for retroactive prior art; routes same-day or post-priority references to `REJECTED_POST_PRIORITY` so they are never misrepresented as retroactive prior art.
4. **Bilingual Examiner Dossier & Forward Defensive Publication (`dossier_builder`)**: Produces structured EN + JP Markdown dossiers and timestamped forward defensive publications with deterministic `SHA-256` receipts, enforcing `human_review_required = True`, `autonomous_filing_allowed = False`, and `satire_separated = True`.

## ClassAction Reuse Boundary
OpenIP links to ClassAction via a typed cross-FoundUp relationship and reuses ClassAction's public evidence reader, proposal quarantine, moderation, and counsel gates. This module contains zero duplicate legal-backend or registry code.

## Running Local Verification
Zero external dependencies (Python 3.11+ standard library only; compatible with both `unittest` and `pytest`):

```bash
python -B -m pytest modules/foundups/openip/monitoring_dae/tests/test_openip_monitoring_dae.py -v
python -B -m unittest modules/foundups/openip/monitoring_dae/tests/test_openip_monitoring_dae.py -v
```
