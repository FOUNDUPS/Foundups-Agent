# ClassAction FoundUp Roadmap (Stage 1 -> Stage 2 -> Stage 3)

## Stage 1 — POC (Implemented Local, Release Gate Pending)
- Canonical Mall registration (`foundup_registry.json`, `foundup_manifest.json`, `mall-catalog.json`, `mall-video-catalog.json`, `public_catalog.json`).
- Mobile-first static surface (`public/classaction/`) covering Landing (`TILE-DOC-00`), `CUBE-CA-001` (SpaceX/Starlink research subject), `CUBE-CA-002` (NVIDIA/Kistenmacher research subject), `TILE-DOC-01..05` readers/restricted previews, `/skills`, synthetic claimant/proposal/feedback flows, and attorney-gate walkthrough.
- **Stage 1 Release Gate Pending**: Authorized push/PR/merge, Firebase Hosting deploy, `classaction.foundups.com` DNS/TLS verification, and physical-phone walkthrough (`PHONE_NOT_VERIFIED`).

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
