# INTERFACE - Public FoundUp Catalog Projector

WSP 11 public interface. The projection path depends ONLY on the canonical
registry; it never reads `public/member/mall-video-catalog.json`.

## Public API (`modules.foundups.public_catalog_projector`)

### Constants
- `PUBLIC_ALLOWLIST: tuple[str, ...]` - the only fields permitted in a
  projection entry.
- `KNOWN_MEMBER_SCOPED_FIELDS: tuple[str, ...]` - the named forbidden set
  (member-scoped keys observed in the runtime catalog).

### `load_registry(repo_root: Path, registry_path: Optional[Path] = None) -> dict`
Loads + structurally validates the canonical registry. Raises `SourceError`
(fail-closed) on missing/malformed input. Does NOT load the runtime catalog.

### `generate_projection(registry: dict) -> dict`
Derives the scope-free public catalog: filters to portfolio-eligible entries,
projects ONLY allowlisted fields, sets `is_dual_identity` for holoindex, sorts
deterministically. Never invents fields/entries. Pure.
Before filtering, validates every explicit `public_discovery_alias` against all
canonical IDs and aliases. Malformed slugs, duplicate target IDs and collisions
raise `SourceError`. Emits the optional alias only when portfolio-eligible and
explicitly discoverable/listed/promoted. No alias preserves prior output.

### `validate_projection(projection: dict, registry: dict) -> ValidationReport`
Runs fail-closed safety rules:
- `rule_alias_projection(projection, registry)` (`B_alias`): exact visible alias presence/value; invalid registry reservations raise `SourceError`.
- `rule_A_allowlist_only(projection)` (`A`): leak guard allowing only `PUBLIC_ALLOWLIST` fields.
- `rule_B_derived_from_registry(projection, registry)` (`B`): rejects invented entries, missing required projected fields, unexpected omitted optional fields, and drifted values, including a change between JSON booleans and numbers.
- `rule_B_filter_completeness(projection, registry)` (`B`, `B_missing`, `B_duplicate`): enforces exact bijection between projection IDs and portfolio-eligible registry entries (rejects omitted eligible entities including populated-to-empty catalogs, duplicate IDs including equal-count substitutions, and leaked ineligible entries; permits empty only when zero eligible entities exist).
- `rule_B_deterministic_equivalence(projection, registry)` (`B_envelope`, `B_order`, `B_drift`): verifies top-level envelope metadata and key order, entity/field ordering, and parsed equality against `generate_projection(registry)` ignoring only serialization whitespace.

Pure - never mutates inputs, never writes. `ValidationReport.is_safe` is `True` only when zero errors.
`generate_projection`, `validate_projection`, and rule helpers also reject duplicate canonical `foundup_id` entries or non-object entities via `SourceError`.

### `write_projection(projection: dict, repo_root: Path, projection_path=None) -> Path`
The ONLY side-effecting function. Writes the derived artifact as stable JSON.

### Errors / data classes
- `SourceError` - fail-closed input error (CLI exit 2).
- `Violation` - `{rule_id, severity, entity, field, expected, actual, message}`.
- `ValidationReport` - `violations`, `stats`, `is_safe`, `error_count`, `to_dict()`.

## CLI (`python -m modules.foundups.public_catalog_projector`)
`--generate` | `--validate` | `--check` (default) | `--json` | `--repo-root PATH`.
Exit: `0` safe, `1` violation, `2` source error. `--generate` refuses to write
an unsafe projection.

## Derived artifact
`public/f/public_catalog.json` - DERIVED, never hand-authored. Shape-compatible
with the public page's `portfolio.entities[]` consumption (same field names:
`foundup_id`, `display_name`, `public_summary`, `poc_url`, `portfolio_priority`,
`portfolio_status`, etc.).

## Public shell consumption

The optional alias is shell-owned discovery input, not a tenant identity.
`window.entryRedDog.getContext().foundupId` is null while catalog resolution is
pending or rejected, and becomes the validated canonical ID before landing
rendering. This intentionally withholds speculative IDs for canonical requests
too; successful legacy canonical context stays unchanged. Alias requests must
replace the URL successfully before exposing identity or rendering.

### Registered shell housing POC

The existing `poc_url` field carries the Move2Japan public discovery entry;
`app_url` remains null. Optional `token_symbol` is omitted by the generator when
the registry value is null. Consumers must not derive a token symbol from the ID.

`public/f/index.html` maps only the pair
`foundup_id=move2japan` and
`poc_url=https://foundups.com/member/?foundup=move2japan` to the fixed same-tab
`/member/?foundup=move2japan` **Browse houses** action. All other public URL fields
retain the existing validated outbound-link behavior. Request queries cannot
change the mapping. This action selects a public discovery projection in the
shared shell; it is not app admission or an arbitrary runtime URL.

Canonical `/f/{id}/app` and app deep links retain the existing `/member/` handoff
before fetching any catalog. The declarative Move2Japan manifest has the same
tenant, `/f/move2japan` routing prefix and `idb_move2japan` namespace, with
`discoverable_only` readiness, no agent routes, no token and no self-authorized
execution. No private member runtime fields are added to this projection.
