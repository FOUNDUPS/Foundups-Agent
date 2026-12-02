# ClassAction FoundUp Roadmap (Stage 1 -> Stage 2 -> Stage 3)

## Stage 1 — POC (Implemented Local, Preview Verification In Progress)
- Canonical Mall registration (`foundup_registry.json` incl. `classaction_ca_001`/`classaction_ca_002`, `foundup_manifest.json`, `mall-catalog.json`, `mall-video-catalog.json`, `public_catalog.json`, `fractal_tile_graph.public.json` with 6 open `TILE-DOC-00..05` editions and separated `principal_only` counsel tile).
- Unified Fractal Mall UX (`public/member/js/mall-tile-field.js`, `public/member/js/mall-video-projection.js` `FOUNDUP_SCOPE_REGISTRY`) + ClassAction surface (`public/classaction/`): Document <-> scoped Video toggle (zero `fractalAllVideos` fallback), 60-second unlisted AutoPost reaction handoff with explicit YouTube unlisted link-reshare & guest viewing consent, superseded-edition warning + `Read source`, anchor-preserving `Back`, and synthetic workflow UI for Add Documentation, Assign Compute, Red Dog Analysis + Proposal, and Attorney Portal.
- Durable SQLite WAL services & `/pfmall/classaction/*` RS256-authenticated FastAPI endpoints (`reaction_service.py`, `workflows_service.py`, `http_api.py`).
- **Open Release Gates**: Live YouTube OAuth upload round-trip (`LIVE_YOUTUBE_OAUTH_ROUNDTRIP`), physical-phone walkthrough (`PHONE_NOT_VERIFIED`), live DNS/TLS cutover (`classaction.foundups.com`), and production merge to `main`.

## Stage 2 — Prototype Contracts (Scaffolded + Fixture-Verified)
- Versioned graph, `foundups.com` Clerk gate adapter, 4 distinct intake/feedback adapters, `CA-v1` proposal quarantine with dual-evidence + counsel promotion bound to content SHA-256, attorney vetting/conflict wall, and separated SHA-256/Ed25519/deterrence-watermark/OPSEC guard.
- Four `.claude/skills` + `.agents/skills` definitions (`classaction-hub-architect`, `attorney-vetting-conflict-wall`, `case-proposal-validator`, `crypto-gate-watermark-and-opsec-guard`).
- **Stage 2 Activation Gate**: Real endpoints remain disabled until destination permissions, data handling, accountable operator, and designated counsel review are verified.

## Stage 3 — MVP Production Specification (Owned Gaps Only)
All production capabilities below remain unimplemented and require explicit authorization and verification before activation:

| Production Gap | Accountable Owner | Required Exit Criteria |
|---|---|---|
| Hosted Mall discovery & TLS (`classaction.foundups.com`) | Platform Ops / 012 | Authorized merge, Firebase deploy/DNS/TLS observed, HTTP route + physical-phone walkthrough pass. |
| Counsel-supervised live claimant intake (Forms / encrypted backend) | Designated Counsel + Platform Ops | Verified destination endpoint, field mapping, server-side validation/rate-limit, encrypted storage, retention/deletion SLA, and ethics review (ABA Model Rules 5.4, 5.5, 7.3). |
| Server-side Clerk session revocation & counsel entitlement store | Auth / Gate Owner (`foundups.com`) | Live JWKS/session revocation check, durable per-case counsel ACL (`CUBE-CA-001` vs `CUBE-CA-002`), and independent pen/access-policy audit. |
| Credential custody, rotation, and recovery | Security / Infrastructure Owner | KMS/HSM key custody for Ed25519/signing keys, documented rotation/revocation runbook, zero keys in repo/bundles. |
| Authenticated Google Drive research ingestion | Research / Counsel Reviewer | Signed-in primary source verification of `TILE-DOC-00..05` source docs before promoting beyond current public-web-anchored summaries. |
