# YouTube SEO Optimizer (`modules/ai_intelligence/seo_optimizer`)

Canonical `WSP 3` / `WSP 49` AI-Intelligence module combining:
1. **`Blood v0.0.26` WASM SEO & Lift Kernel (`wasm/seo_kernel.wasm`)**:
   - Zero-capability (`caps: []`, `0` host imports), `pkg/verify` `Verdict.Proved` deterministic metadata scorer (`seo_score_metadata_packed`), 24h/72h/7d view-velocity lift evaluator (`seo_autoresearch_lift_packed`), and WSP 15 zero-unlisted reschedule candidate ranker (`seo_reschedule_priority`).
2. **Pre-Schedule Unlisted Ask Studio Upgrade (`ensure_unlisted_ask_seo_before_schedule`)**:
   - Acquires fast-typed, context-implicit Ask Studio (Gemini) SEO metadata directly on the open `/video/<id>/edit` editor before scheduling when unlisted videos have missing or weak SEO (`< 7500 bp`).
3. **Zero-Unlisted Low-View Re-SEO & Rescheduler (`run_zero_unlisted_seo_reschedule_pass`)**:
   - When a channel has `0` unlisted videos left to schedule, audits observed public view cohorts, evaluates 24h/72h/7d post-intervention lift, and re-SEOs + reschedules (or saves in-place) lowest-view mature candidates while respecting owner-locked video IDs (`t75gG4gMgVE`) and a 7-day (`168h`) measurement cooldown.
4. **Auto-Research Measure Accounting Ledger (`SEOAutoResearchLedger`)**:
   - Persists append-only JSONL events and structured experiment checkpoints (`_seo_autoresearch_ledger.json` + `_seo_autoresearch_events.jsonl`), feeding `LIFT_CONFIRMED` hashtags back into `_rsi_view_cohort.json` and WRE `PatternMemory`.

## Pinned `Blood` Provenance (`WSP 71` §5.6)

- **Compiler**: `anomalyco/blood` `v0.0.26` (`5e39bf1df33b6f948a10ad29dc8060682bf0233d`, MIT)
- **Artifact**: `wasm/seo_kernel.wasm` (`3,859` bytes, `0` host imports)
- **SHA-256**: `99c2fc790c6f13d0d3735bc90f951cc5f90843a566f33a4bb482887e16e7748a`
