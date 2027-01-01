# YouTube Auth Module Test Suite

This directory contains tests for the YouTube Auth module, which handles OAuth2 authentication and channel info retrieval for YouTube.

## Test Files
| Test File | Description |
|-----------|-------------|
| `test_youtube_auth.py` | OAuth2 flow, token storage/refresh, service creation |
| `test_channel.py` | Channel info retrieval/validation |
| `test_youtube_auth_coverage.py` | Coverage-focused scenarios |
| `test_oauth_browser.py` | Per-set browser executable resolution (#811 resolve_browser_for_set) |
| `test_oauth_credential_health.py` | OAuth health classification + truthful capacity reporting (WSP 97) |
| `test_dual_set_preflight.py` | Dual-set supervised preflight: Set 1 before Set 10 order, FIXED ports (8080/8090, not port=0), Set-1 failure does not stop Set 10, menu 1->1 calls `credential_sets=[1, 10]` (no network; mocks `run_local_server` + `resolve_browser_for_set`) |
| `test_channel_credentials.py` | Exact identity/client/scope, memory-only refresh, shared-file preservation and native create-only binding |
| `test_channel_reconnect.py` | Ordinary consent qualification, wrong-account refusal, no persistence before identity, prompt exclusion |
| `test_channel_store_guard.py` | STOP/deadline, local paths and real Windows private/public ACL cases |
| `test_authorize_channel_cli.py` | Explicit modes, pinned host configuration and bounded-child command projection; synthetic files only |

The isolated-channel tests load leaf owners without the eager legacy package.
They refuse real environment/credential reads and provider/browser calls.
Windows cases use only pytest-owned synthetic files. Platform skips are explicit;
there is no claim of real authentication or release from these unit tests.

## Running Tests
```bash
# Module-only
pytest modules/platform_integration/youtube_auth/tests/ -v

# With coverage
pytest modules/platform_integration/youtube_auth/tests/ \
  --cov=modules.platform_integration.youtube_auth.src --cov-report=term-missing
```

## WSP Compliance
- WSP 3: Platform integration domain
- WSP 34: Test docs and runnable commands present
- WSP 5: Target [GREATER_EQUAL]90% coverage
- WSP 49: Tests under module `tests/`
- WSP 50/64: No stray tests; suite audited
