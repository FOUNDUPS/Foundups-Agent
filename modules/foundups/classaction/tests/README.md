# ClassAction Tests (`modules/foundups/classaction/tests`)

## Running Tests

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
O:\Foundups-Agent\.venv\Scripts\python.exe -B -m pytest modules/foundups/classaction/tests -v
```

## Coverage Scope
- `test_classaction_contracts.py`: Graph acyclicity, `A_rel` integrity, `wsp80_orchestration_authority=False`, public projection leak checks, Stage 1 synthetic-only fixture enforcement, and `README.md`/manifest compliance.
- `test_classaction_gate_and_quarantine.py`: `ClassActionGateAdapter` (`POC_TRANSPARENT` vs `ZERO_TRUST_ENFORCED` with real RS256 Clerk JWT tokens, cross-case scope isolation, revocation, client-flag tampering denial, allowlisted return routes), `ProposalQuarantineStore` (bounded size, rate limit, dedup, dual independent evidence, counsel approval, revision invalidation), `evaluate_vetting_packet` (outage -> `REVIEW_REQUIRED`, no-match != no-conflict, domain heuristic rejection), and separated SHA-256 / Ed25519 / watermark / supplemental OPSEC guard.
- `test_classaction_ui_contract.py`: Static verification of `public/classaction/` bundle (zero private keys, zero restricted counsel bodies, zero arbitrary-text fetch/localStorage persistence, required disclaimers/notices, Large Print controls, and `CUBE-CA-001` vs `CUBE-CA-002` scope isolation).
- `test_classaction_full_workflows.py`: End-to-end verification of all 6 `PUBLIC_APPROVED`/`PUBLIC_OPEN` editions, supersession checks, SQLite WAL `ClassActionReactionService` (intents, 60s single-segment unlisted/reshare policy, idempotent attach, operator moderation, withdrawal, provider drift, audience-before-pagination), `ClassActionWorkflowsService` + real FAM `InMemoryAgentMarket` reserve/debit/release, Red Dog outage/retry, `CA-v1` promotion SHA binding, revocable case-scoped Attorney vetting, non-binding endorsement ballots, FastAPI RS256 `/pfmall/classaction/*` routes (including 403 operator boundary), and negative discovery isolation.

