# Public FoundUp Catalog Projector

Derives a **scope-free public catalog** (`public/f/public_catalog.json`) from the
canonical registry (`modules/foundups/foundup_registry.json`) and validates,
FAIL-CLOSED, that it contains **only** public-allowlisted fields.

## Why this exists

The public `/f/` shell reads this scope-free projection from the canonical
registry. The member runtime catalog remains behind the member surface.
The original Phase 1 work separated those sources; current shell wiring already
uses the projection and sanitizes entries before rendering.

This mirrors the existing `portfolio_validator` + `public/f/portfolio_data.json`
derived-projection pattern. Context:
`docs/audits/architecture/PLAYFOUNDUPS_MALL_PUBLIC_DISCOVERY_AUDIT_PHASE1.md`
(smallest-step #1).

## Safety properties (validator, fail-closed)

- **A. Allowlist-only (leak guard)**: every field in every projection entry must
  be on `PUBLIC_ALLOWLIST`. Any non-allowlisted field - especially a known
  member-scoped key from the runtime catalog (`videos`, `subscriber_count`,
  `creator_id`, `entry_url`, ...) - REJECTS the projection.
- **B. Derived-from-registry & deterministic bijection**: every projection entry corresponds to a
  unique registry entry; no invented entries; required projected fields are present; omitted null optional
  fields stay omitted; field values match the registry projection (drift check); not-portfolio entities never appear;
  every portfolio-eligible registry entity MUST appear exactly once (`B_missing`, `B_duplicate`);
  envelope metadata, deterministic entity order, and parsed equivalence match `generate_projection(registry)`
  (`B_envelope`, `B_order`, `B_drift`). An empty `entities` list passes only when zero eligible entities exist.
- **C. No runtime-catalog dependency**: the projection path never reads
  `public/member/mall-video-catalog.json`. The member catalog's keys are used
  only as the named forbidden set.
- **D. Optional discovery alias**: `public_discovery_alias` must be one explicit
  nonempty lowercase ASCII slug (`a-z`, digits, underscore). Global reservation
  checks include hidden/ineligible canonical IDs and aliases before filtering.
  Invalid input or collisions raise `SourceError`. Only portfolio-eligible
  entries explicitly marked discoverable/listed/promoted emit an alias.
  Missing/hidden visibility omits the alias without changing legacy canonical
  projection eligibility. Validation checks optional field presence and value.

The shell accepts aliases only on landing roots (one optional trailing slash),
replaces the URL with `/f/{foundup_id}` and uses that canonical identity before
rendering or concierge context. App/deep-app paths still hand off to `/member/`
before catalog retrieval. Alias support alone does not register, list or activate
a FoundUp; inclusion requires an explicit canonical registry change.
While discovery is pending or rejected, the public context exposes a null ID
instead of the unvalidated request token, for both aliases and canonical URLs.

## Registered Move2Japan public discovery

The existing `move2japan` record is a discoverable, incubating FoundUp with a
public housing POC. Its `poc_url` is
`https://foundups.com/member/?foundup=move2japan`. The same allowlisted projector
now includes that record in `public/f/public_catalog.json`; no projector schema
or core algorithm change is needed. Its `app_url` stays null and its deferred
token has no projected symbol.

The canonical landing `/f/move2japan` and portfolio card offer **Browse houses**
in the same tab, selecting the product inside the existing member-shell boot.
The shell accepts this internal handoff only for the exact tenant ID and exact
registered public POC URL. Query parameters cannot supply a different destination.
The protected `/f/move2japan/app` and app deep-link gate still run before catalog
retrieval. Public discovery creates no publisher, payment or token authority.

The public renderer also initializes its index filter state before the index
branch returns and renders a token label only when a real symbol is present.
The private review Site is not a registry product URL. Production hosting and
primary-domain forwarding require separate deployment receipts.

## CLI

```bash
# Derive + validate + write the artifact (refuses to write if unsafe)
python -m modules.foundups.public_catalog_projector --generate

# Validate the already-committed artifact against the registry
python -m modules.foundups.public_catalog_projector --validate

# Derive in-memory + validate, no write (default)
python -m modules.foundups.public_catalog_projector --check

# JSON report
python -m modules.foundups.public_catalog_projector --check --json
```

Exit codes: `0` safe, `1` fail-closed violation, `2` source missing/malformed.

## Validation

Reuse `tests/test_projector.py` for synthetic projection/schema controls and
`public/member/tests/test_route_contract_bridge.py` for the actual inline shell
under a mocked browser. Node is required for those route behavior tests; they
do not establish live browser authentication, deployment or runtime readiness.
Schema controls use the existing `jsonschema` dependency declared in
`modules/foundups/requirements.txt`.

CI workflows `.github/workflows/validate-esingularity.yml` and `.github/workflows/ci.yml`
run `pytest` on `modules/foundups/public_catalog_projector/tests` together with
`--check` and `--validate` so omitted, duplicate, or drifted projections fail CI.
