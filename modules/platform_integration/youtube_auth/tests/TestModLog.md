# Testing Evolution Log - YouTube Auth

## 2027-01-01 - Isolated channel binding (TESTED_LOCAL)

Windows sealed five-file profile: 162 passed, 2 explicit POSIX-only skips.
Root replay using `-I -B` and the existing native bounded child runner passed
162/2 in 5.50s, exit 0, without output overflow/read failure.
Includes real private ACL positive controls, broad pending-file ACL refusal
before writing, permission drift before rename, competing create-only writers,
wrong/ambiguous channel and invalid grant holds, unchanged shared synthetic
credentials, memory-only refresh, explicit CLI modes and complete host config
projection. Independent precommit replay reproduced the same 162/2 result
and 35 additional inert source/native checks. No real provider, browser,
credential or callback was used. Exact-commit/hosted checks and real-channel
qualification remain separate gates.

Existing regression suites `test_oauth_no_silent_fallback.py`,
`test_operator_upload_policy.py` and `test_youtube_publisher_boundary.py`:
118 passed in 9.89s, exit 0, under a separate sealed `-I -B` native child
with a 180-second deadline. Real environment reads and external effects were
denied. No source/test bytes changed. The CI job includes these suites.

Initial hosted runs exposed floating-point cancellation at the callback budget
boundary and a Linux test fixture missing the simulated Windows creation flag.
The callback now caps its SDK timeout to the validated original budget; four
deterministic budget/expiry cases cover the defect. The Windows-only runtime
requirement is preserved; the portable fixture explicitly supplies the flag.
Independent replay of the revised eight-suite CI step: 284 passed, 2 platform
skips, 21.52s. Hosted revalidation on the corrected commit remains required.

The hosted Windows guard then refused synthetic fixture files because the
runner's TEMP used an 8.3 path while pytest used its long path. The CI-only
audit now resolves both paths before the containment check. Real environment
reads outside the pytest temporary tree remain denied; production path and
permission guards are unchanged.

Command profile: vetted Python -I -B; pytest -q -c os.devnull --noconftest
--import-mode=importlib -p no:cacheprovider -p pytest_asyncio.plugin; selected
test_channel_credentials.py, test_channel_reconnect.py,
test_channel_store_guard.py, test_authorize_channel_cli.py and uploader
test_isolated_channel_policy.py. Source imports were leaf-loaded and sealed
against actual credentials, environment reads, network, process and browser IO.
Only pytest-owned synthetic files and their ACLs were admitted.

WSP 00, 6, 11, 22, 34, 50, 71, 91 and 97.

## LATEST UPDATE - 2026-04-18 OAuth Credential Health Tests (Worker YT1) [OK]

### Test Run
```bash
python -m pytest modules/platform_integration/youtube_auth/tests/test_oauth_credential_health.py -v
```

### Results
- **16 passed** in 3.03s

### Test Coverage
| Class | Tests | Purpose |
|-------|-------|---------|
| TestClassifyRefreshError | 4 | invalid_grant -> status mapping |
| TestBuildSetEntry | 3 | operator_action = exact reauth command |
| TestComputeEffectiveCapacity | 3 | only healthy sets count toward quota |
| TestFormatCapacityLog | 2 | dead sets surface action_required |
| TestWriteHealthReport | 1 | artifact schema and roundtrip |
| TestEmitCriticalReauth | 1 | CRITICAL log with exact command |
| TestPreflightWritesArtifact | 2 | end-to-end preflight mocking |

### WSP 97 Coverage
- `invalid_grant` classified as `token_revoked` or `token_expired_or_revoked`
- Dead sets surfaced in capacity log (not hidden behind quota_exhausted)
- Exact operator command in artifact: `python modules/platform_integration/youtube_auth/scripts/authorize_set1.py`
- No browser OAuth or live Google API calls in tests

---

## **PREVIOUS UPDATE - WSP COMPLIANCE FOUNDATION ESTABLISHED** [OK]

### **WSP Framework Compliance Achievement**
- **Current Status**: Tests directory structure created per WSP 49
- **WSP 34 Compliance**: [OK] Test documentation framework established
- **WSP 5 Compliance**: [REFRESH] Placeholder tests created, full coverage pending

### **Testing Framework Established** [OK]
Following WSP guidance for module compliance:
1. [OK] **Created tests/ directory** (WSP 49 compliance)
2. [OK] **Added WSP-compliant structure** (README.md, TestModLog.md, test files)
3. [OK] **Applied enhancement-first principle** - Framework over new creation

### **Current Testing Status**
- **Framework**: [OK] WSP-compliant structure established  
- **Coverage Target**: [GREATER_EQUAL]90% per WSP 5 (pending implementation)
- **Domain**: Platform Integration ready

---

*This log exists for 0102 pArtifacts to track testing evolution and ensure system coherence per WSP 34. It is not noise but a critical component for autonomous agent learning and recursive improvement.* 

## [TOOL] WSP Test Audit (WSP 34/49/50/64)
- Fixed README commands to platform_integration path
- Confirmed tests scoped to module `tests/`; no cross-module duplicates
- Coverage target (WSP 5) reaffirmed
