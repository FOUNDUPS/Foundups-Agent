# ClassAction FoundUp Interface (`modules/foundups/classaction`)

## Public Python Contracts (`modules.foundups.classaction.src`)

### 1. Graph Contract (`graph_contract.py`)
- `build_classaction_graph() -> dict`: Builds canonical `classaction_graph.v1` reconciling `sector.classaction.foundups` (`tile:foundup:classaction`), `CUBE-CA-001`, `CUBE-CA-002`, `TILE-DOC-00..05`, `TILE-PLUS-PROPOSE`, and 4 skill summary tiles.
- `project_public_graph(graph) -> dict`: Strips `restricted_body`, `counsel_notes`, `private_source_url`, `submitter_identity`, and `raw_quarantine_payload`, marking non-public tiles as `public_preview_only=True`.
- `validate_classaction_graph(graph) -> list[str]`: Validates unique IDs, acyclic primary containment, valid `A_rel` targets, `wsp80_orchestration_authority == False`, and zero leak of restricted fields in `public_mall` scope.

### 2. Gate Adapter (`gate_adapter.py`)
- `ClassActionGateAdapter(mode, environment, clerk_policy=None, counsel_entitlements=None, revocation_store=None)`:
  - Reuses `ClerkIntakePolicy` and `_verify_session` from `modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake`.
  - Rejects `POC_TRANSPARENT` in `production`.
  - Denies `RESTRICTED_COUNSEL` in `POC_TRANSPARENT` (no restricted asset bypass).
  - Enforces RS256 Bearer + allowed `Origin`, revocation check, and per-case scope (`CUBE-CA-001` vs `CUBE-CA-002`) in `ZERO_TRUST_ENFORCED`, failing closed when `clerk_policy` is missing.
- `validate_allowlisted_return_route(candidate) -> str | None`: Permits only same-origin relative paths under `/member/`, `/f/classaction`, or `/classaction/` without credentials or token/PII query parameters.

### 3. Intake Adapters (`intake_adapters.py`)
- Distinct versioned adapters: `ClaimantIntakeAdapter`, `AttorneyEntryAdapter`, `ProposalIntakeAdapter`, `FeedbackIntakeAdapter`.
- `submit_stage1_synthetic(...)`: Accepts only registered synthetic fixture IDs; rejects arbitrary user-entered text and attachments with `Stage1SyntheticError`; supports deterministic idempotency keys and simulated retryable provider failure.
- Google Forms endpoints and field entry IDs are unverified (`forms_endpoint_verified=False`) and disabled in Stage 1.

### 4. Proposal Quarantine (`proposal_quarantine.py`)
- `ProposalQuarantineStore`: Bounded `CA-v1` intake (`16 KiB` cap, per-submitter rate limit, SHA-256 content deduplication, private quarantine isolation).
- `promote(proposal_id)` requires 2 distinct `EVIDENCED_PASS` assessments + designated counsel approval matching the current `content_sha256`.
- `revise_proposal(...)` recomputes `content_sha256` and clears prior assessments and approvals.

### 5. Attorney Vetting (`attorney_vetting.py`)
- `evaluate_vetting_packet(packet) -> VettingDecision`: Requires active Bar record, non-free firm domain, verified identity (`domain_heuristic_only`/`unverified` rejected), conflict screening without unresolved findings or outage (`SCREENING_OUTAGE`/`UNAVAILABLE`/`NO_MATCH_FOUND` never auto-approve), designated counsel admission, and explicit `revalidate_after_utc`.

### 6. Crypto, Watermark & OPSEC (`crypto_watermark_opsec.py`)
- `sha256_digest`, `sign_ed25519`, `verify_ed25519`: Separated integrity hashing and key-possession checks (neither grants access or proves licensure; zero embedded private keys).
- `create_watermark_record`: Non-destructive deterrence metadata (`prevents_copying=False`, `proves_leaker_identity=False`, `survives_screenshots=False`, rejects claimant identifiers).
- `screen_sensitive_patterns`: Supplemental OPSEC screening (`classification_certified=False`, `halt_flow=True` on match, `storage_model="logical_segregation"`).
