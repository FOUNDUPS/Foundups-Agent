---
name: defensive_publication
status: PROPOSED_NOT_INSTALLED
wsp_lifecycle: WSP_95
wsp_verification: WSP_97
parent_foundup: openip
ticket_id: OPENIP-MONITOR-DAE-20261213
---

# `defensive_publication` — OpenIP Red Dog Skill Proposal

## Purpose
Reusable Red Dog skill for the OpenIP Monitoring DAE that ingests authorized public patent feeds (USPTO weekly drops, WIPO PCT, J-PlatPat), evaluates overlap against active FoundUp schemas, isolates strictly pre-priority-date public prior art, and stages bilingual (EN/JP) examiner-searchable dossiers and non-retroactive forward defensive publications for human/`012`/counsel review.

## Hard Governance Boundaries (Fail-Closed)
1. **No Autonomous Legal Filings**: Never submit JPO third-party observations (情報提供), USPTO third-party preissuance submissions, or legal correspondence autonomously (`autonomous_filing_allowed = False`).
2. **No Autonomous Public Disclosure**: All dossiers and forward defensive publications terminate in `PENDING_HUMAN_AND_COUNSEL_REVIEW`.
3. **Strict Priority-Date Separation**:
   - `publication_date < target_priority_date` -> `RETROACTIVE_PRIOR_ART`
   - `publication_date >= target_priority_date` -> `REJECTED_POST_PRIORITY` (cannot be cited as retroactive prior art; may only inform forward defensive publications blocking future follow-on claims).
4. **Zero Private Projection Leakage**: Block Google Drive URLs/IDs, internal Mosh Pit docs, private research ledgers, and personal emails from all public-facing outputs (`PrivateLeakageError`).
5. **Satire Separation**: Keep 18+ or satirical cultural commentary (e.g., Hentai Toys satire layer) strictly separated from factual claim charts (`satire_separated = True`).
6. **ClassAction Reuse**: Reuse ClassAction's approved public evidence reader, proposal quarantine, moderation, and counsel gates; do not create a duplicate legal backend.

## Inputs
- Authorized public patent feed records (`publication_number`, `jurisdiction`, `status`, `filing_date`, `priority_date`, `publication_date`, `cpc_codes`, `claims`, `family_id`)
- Active `FoundUpSchemaProfile` manifests (domain keywords, CPC prefixes, technical primitives)
- Candidate dated public `PriorArtReference` records

## Outputs
- Deduplicated `TriageDecision` with `WSP15Score` (`MPS = C + I + D + Im`) and 30-month Japan PCT entry deadline
- `BilingualDossier` (EN + JP Markdown, SHA-256 content receipt, claim-element mapping, rejected-reference audit lists)
- Optional `DefensivePublicationRecord` (timestamped forward disclosure with SHA-256 digest and `retroactive_prior_art_claim = False`)
