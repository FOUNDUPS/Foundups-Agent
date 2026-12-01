# HoloIndex External FoundUp Surface

**Type**: INFRA (Infrastructure)
**Tier**: F3_INFRA
**Lifecycle Stage**: incubating
**Launch Readiness**: conditional (Mall catalog metadata only; `entry_url` is empty and public search readiness requires separate evidence)

---

## Purpose

This module represents the **external/public FoundUp surface** of HoloIndex. It is NOT the internal HoloIndex infrastructure.

### Dual Identity Boundary

HoloIndex has a dual identity:

1. **Internal HoloIndex** (protected infrastructure):
   - Foundups retrieval/memory/work-ledger system
   - Used by 0102, WRE, MCP, OpenClaw, Hermes, workers
   - ChromaDB vector collections, semantic search, pattern memory
   - Location: `holo_index/` directory

2. **External HoloIndex FoundUp** (this module):
   - Public connective/trust surface
   - Explains what FoundUps exist and how they connect
   - Discovery surface in p.fMALL catalog
   - Does NOT provide direct access to internal HoloIndex

---

## What This Module Contains

| File | Purpose |
|------|---------|
| `foundup_manifest.json` | Owns p.fMALL discovery metadata (`F3_INFRA`, `conditional`, empty `entry_url`; separate from `holo_index/foundup_manifest.json`, which describes the adapter stub) |
| `README.md` | This documentation |
| `INTERFACE.md` | Declarative discovery and boundary contract |
| `ModLog.md` | Module change history |

---

## What This Module Does NOT Contain

This module intentionally does NOT contain:

- HoloIndex core code (lives in `holo_index/`)
- ChromaDB collections or embeddings
- Semantic search implementation
- MCP server or tools
- Work ledger indexing logic
- Agent memory or pattern storage

---

## Catalog Binding

This FoundUp is registered in `public/member/mall-video-catalog.json` (and derived `public/member/mall-catalog.json`) from the owning [foundup_manifest.json](foundup_manifest.json) with:

```json
{
  "foundup_id": "holoindex_prod_01",
  "tier": "F3_INFRA",
  "routing_prefix": "/f/holoindex_prod_01",
  "launch_readiness": "conditional",
  "entry_url": ""
}
```

In `modules/foundups/foundup_registry.json`, `tier` is `F3_INFRA` and `mall_entry_status` remains `discoverable_only`. `conditional` describes catalog metadata only; public search readiness requires separate runtime and endpoint verification. `holo_index/foundup_manifest.json` separately describes the `holo_index.foundup_adapter.bridge_stub` stub surface.

---

## Trust Surface Contract

The external HoloIndex FoundUp may eventually display:

- What FoundUps exist in the ecosystem
- Lifecycle stage of each FoundUp
- Which have public PoCs
- Which are gated prototypes
- Registry backing status
- Safety/trust evidence (without exploit payloads)

---

## WSP References

- WSP 97: Truth boundaries (dual identity enforcement)
- WSP 104: FoundUp route namespace (`/f/holoindex_prod_01`)
- WSP 3: Domain organization (INFRA type)
- WSP 49: Module structure

---

## Related Documentation

| Document | Path |
|----------|------|
| Dual Identity Contract | `docs/audits/architecture/HOLOINDEX_PUBLIC_FOUNDUP_CONNECTIVE_TRUST_SURFACE_DOCS_PHASE1.md` |
| External Bridge Contract | `holo_index/docs/EXTERNAL_FOUNDUP_BRIDGE_CONTRACT.md` |
| Current State Audit | `docs/audits/holoindex_external_foundup/CURRENT_STATE_AUDIT.md` |
| Internal HoloIndex Docs | `holo_index/README.md` |

---

## Important Boundary Rules

**NEVER** merge internal HoloIndex infrastructure into this module.
**NEVER** expose internal index paths or query mechanics publicly.
**NEVER** provide backend access through this external surface.
**ALWAYS** maintain the dual identity boundary.

---

**Type Classification**: This is an INFRA entity in the typed registry schema, not a full FoundUp. It does not require token assignment or CABR contract (beyond the default stub in manifest).
