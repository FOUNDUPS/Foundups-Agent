# WAVE Hosted Pilot Infrastructure & Cost-Gate Audit (2026-12-15)

**Workstream:** `FME-WAVE-HOSTED-PILOT-20261215` (W5)
**Status:** `IMPLEMENTED_IN_PROCESS_VERIFIED` — Cloud Run deployment, Cloud SQL provisioning, DNS/TLS, production Clerk credentials, physical devices, and Drive/Gmail cutover remain **`HELD_EXTERNAL_GATES`**.

---

## 1. Hosted Architecture Summary

| Plane | Owner / Artifact | Verification & Boundary |
|---|---|---|
| Cloud Run ASGI Host | `modules/foundups/pfmall/wave_host.py`, `wave_host_routes.py` | `create_wave_app()` fail-closed factory over `WAVE_HOST_POLICY_FILE` (`<= 32 KiB`, no duplicate keys, no auto-JWKS, no default policy). |
| Container Image | `modules/foundups/pfmall/Dockerfile.wave`, `requirements-wave-host.txt` | Non-root `python:3.12-slim` (`wavehost`), `0.0.0.0:${PORT:-8080}`, `uvicorn --factory`. `FRACTAL_MALL_ROOT` resolves `engine/wave/` dynamically. |
| Authentication & Delegation | `ClerkWaveAuthPolicy` + `engine/wave/auth_host.py` | Reuses `ClerkIntakePolicy` (`clerk_intake.py`) RS256 verification + allowlist mapping `clerk_<sha256(issuer\0sub)>` to roles; `X-Wave-Agent-Token` bound via `DelegatedAgentTokenAuthority` + `reject_forged_identity_inputs`. |
| Edge Security & Quotas | `engine/wave/edge_guard.py` (`WaveEdgeGuard`, `SlidingWindowQuota`, `StreamConnectionTracker`) | Strict HTTPS/proxy check, explicit Origin allowlist, CSRF guard, `max_body_bytes` (`413`), prototype-key rejection, per-`(principal_id, tenant_id)` quota (`429`), SSE stream cap (`503`), `Cache-Control: private, no-store`, `Vary: Authorization, Origin`, and `redact_audit_event`. |
| Attachment Quarantine | `engine/wave/attachments.py` (`AttachmentQuarantinePipeline`) | Magic-byte MIME + header-only dimension bounds (no pixel decompression), active-markup/executable rejection, fail-closed scanner, authenticated proxy OR distinct non-app asset origin signed token (`nosniff`, `sandbox` CSP, `Content-Disposition: attachment`), immediate revocation check. |
| Persistence & Recovery | `PostgresWaveStore` (`WAVE_POSTGRES_DSN`, `require_tls=True`) / `SQLiteWaveStore` | Reversible V001–V003 DDL (`WaveMigrationRunner`), AES-256-GCM encrypted backup/restore (`WaveBackupManager`) with genesis-to-head SHA-256 chain verification. |
| Kitchen & Dual-Run Shadow | `KitchenWaveAdapter` + `modules/communication/moltbot_bridge/src/kitchen_wave_dual_run.py` | Enforces `denied_prefixes=("gotjunk_",)`, non-self-audit gates, `AgentDB` Moshpit disclosure views, `WorkLedger` projection, and read-only reconciliation (`drive_gmail_mutations == 0`) against `00 — 0102 Moshpit` / `0102 Ticket` snapshot fixtures. |
| Preserved Firebase Hosting Shell | `public/member/js/mall-wave-rooms.js`, `public/member/tests/mall_wave_v1_contract_vm.mjs` | Production `https://play.foundups.com/member/` shell remains **byte-identical** and fail-closed (`unavailable`, zero network calls). Multi-FoundUp, multi-depth, drawer-return, `reference_only`, and phone/desktop checks verified in VM harness. |

---

## 2. Offline Environment & Driver Observations

- **`cloudrun` MCP status:** `cloudrun` MCP reports **`GCP credentials are not available`**. No Cloud Run service creation, revision rollout, or IAM inspection was attempted or executed.
- **PostgreSQL driver status:** `psycopg` (`psycopg[binary]==3.2.6`) is **absent in the current offline `.venv`**; it is pinned in `modules/foundups/pfmall/requirements-wave-host.txt` for isolated Docker/Cloud Run container builds. Host failover/restore integration tests exercise `PostgresWaveStore`, `WaveMigrationRunner`, and `WaveBackupManager` through the ASGI host stack via a DB-API-compatible connection factory without weakening `validate_postgres_dsn(..., require_tls=True)`.

---

## 3. Cost-Gate & Production Cutover Checklist (`HELD_EXTERNAL_GATES`)

All items below remain explicitly **`HELD_EXTERNAL_GATES`** until authorized by `012` outside this pilot branch:

1. **GCP Billing & Budget Alerts:** Project billing link, hard Cloud Run `max-instances` / CPU-throttling / concurrency caps, and Cloud Billing budget alert thresholds.
2. **Cloud SQL PostgreSQL Provisioning:** Managed PostgreSQL instance with private VPC/Cloud SQL Auth Proxy, TLS (`sslmode=verify-full` / `require`), automated backup retention, and KMS-managed AES-256-GCM key custody.
3. **DNS, TLS & Distinct Asset Origin:** DNS records and managed TLS certificates for app API origin (`wave.*`), frontend origin (`foundups.com` / `play.foundups.com`), and isolated attachment asset origin (`assets.*`) with no wildcard CORS.
4. **Production Clerk Keys & Allowlist:** Live Clerk RS256 public key, production issuer, `authorized_parties`, and operator-curated `principal_roles` stored in secret manager / mounted `WAVE_HOST_POLICY_FILE`.
5. **Physical Mobile Device Acceptance:** End-to-end Safari/Chrome PWA qualification on physical iPhone and Android hardware (viewport, keyboard, drawer return, SSE reconnect).
6. **Drive/Gmail Kitchen Cutover:** Live read-only dual-run observation window over real `00 — 0102 Moshpit` / `0102 Ticket` records before any authoritative write cutover.
