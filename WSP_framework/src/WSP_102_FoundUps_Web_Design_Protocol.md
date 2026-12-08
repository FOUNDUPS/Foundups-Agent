# WSP 102: FoundUps Web Design Protocol

**Version**: 1.1.0
**Status**: Active
**Created**: 2026-02-18
**Author**: 012 (canonical insight)

## 1. Purpose

Define standards for designing FoundUps web interfaces including landing pages, member areas, and authentication flows. Prioritizes user efficiency, mobile-first design, and regulatory compliance.

## 2. Click Economy (012 Principle)

> "You can rate a system by how many clicks it takes you to do something"

### 2.1 Grading Scale

| Grade | Clicks | Rating | Example |
|-------|--------|--------|---------|
| A | 1 | Excellent | Dashboard access when authenticated |
| B | 2 | Good | ENTER → Sign in → Member area |
| C | 3 | Acceptable | Requires justification |
| D/F | 4+ | Fail | Redesign required |

### 2.2 Target Grades by Action

| Action | Target | Max Clicks |
|--------|--------|------------|
| Sign up/Sign in | B | 2 |
| View dashboard | A | 1 |
| Launch FoundUP | B | 2 |
| Send invite | B | 2 |
| View wallet | B | 2 |

### 2.3 Implementation Pattern

Combine related actions into single screens:
- Disclaimer + Auth buttons on same modal
- Clicking sign-in = implicit confirmation of terms

## 3. Authentication Flow

### 3.1 The Curtain Pattern

Legal disclaimer (the "curtain") must appear BEFORE authentication:

```
Landing → ENTER → Disclaimer Modal (with embedded auth) → Sign in → Member Area
```

**Grade: B** (2 clicks to member area)

### 3.2 Embedded Auth Buttons

Auth buttons appear directly on disclaimer modal:
- "I Confirm — Sign in with Google"
- "I Confirm — Sign in with LinkedIn"
- Escape hatch: "I am an accredited investor"

Clicking sign-in button implicitly confirms:
- User is NOT accredited investor
- User is NOT company representative
- User agrees to Terms of Access and NDA

### 3.3 Mobile Touch Targets

- Minimum button size: 44x44px (Apple HIG)
- Minimum spacing: 8px between targets
- Full-width buttons on mobile for easy thumb reach

## 4. Visual Design Standards

### 4.1 Color Palette

```css
--bg-primary: #08080f;      /* Dark background */
--accent: #7c5cfc;          /* Purple accent */
--accent-hover: #6b4ce0;    /* Purple hover */
--text-primary: #ffffff;    /* White text */
--text-dim: #9ca3af;        /* Gray text */
--border: rgba(255,255,255,0.1);
--card-bg: rgba(255,255,255,0.05);
```

### 4.2 Typography

- Font: Geist Sans (primary), Geist Mono (code)
- Headings: Bold, high contrast
- Body: Regular weight, sufficient line height

### 4.3 Components

**Stat Cards**: Icon + Value + Label + Action Button
```html
<div class="stat-card">
  <span class="icon">💰</span>
  <div class="content">
    <div class="value">--</div>
    <div class="label">UPS Balance</div>
  </div>
  <button class="action">Wallet</button>
</div>
```

**Action Buttons**: Full-width on mobile, icon + label
```html
<button class="action-button">
  <span class="icon">🚀</span>
  <span class="label">Launch a FoundUP</span>
</button>
```

## 5. Regulatory Compliance

### 5.1 Required Disclaimers

Every auth flow must verify:
- User is NOT accredited investor (SEC definition)
- User is NOT company representative
- User agrees to Terms of Access
- User agrees to NDA

### 5.2 Legal Links

Required links on disclaimer:
- Terms of Access: `/legal/terms-of-access.html`
- NDA: `/legal/alpha-nda.html`

Links must be visible, clickable, and open in new tab.

## 6. Responsive Design

### 6.1 Breakpoints

```css
/* Mobile first */
@media (min-width: 768px) { /* Tablet */ }
@media (min-width: 1024px) { /* Desktop */ }
```

### 6.2 Grid Patterns

- Stats: 1 column mobile → 4 columns desktop
- Content: 1 column mobile → 2 columns desktop
- Full-width cards on mobile

## 7. Folder Structure

```
public/
├── index.html          # Landing page
├── member/
│   └── index.html      # Member dashboard
├── legal/
│   ├── terms-of-access.html
│   └── alpha-nda.html
└── css/
    └── styles.css      # Shared styles
```

## 8. SoftProto Direction

FoundUps interfaces are moving toward a schema-driven UI operating layer.

Direction lock:
- layout should become user-owned, not hard-coded
- gestures should become user-owned, not hard-coded
- future AI edits and direct user edits must mutate the same underlying state

Current implementation note:
- `modules/foundups/docs/SOFTPROTO_FOUNDATION_ARCHITECTURE_2026-04-01.md`
- `modules/foundups/docs/SOFTPROTO_ROLLOUT_PLAN_2026-04-01.md`

Interpretation:
- `WSP 102` remains the governing web design protocol
- `SoftProto` is the active implementation direction for configurable FoundUps surfaces
- `Svelte` may be used as the rendering layer for SoftProto, but the system itself is the schema/registry/store/command model, not the framework alone

Adoption order:
1. architecture contract
2. surface audits
3. isolated spike inside `/member/`
4. phased rollout across gateway, Mall, user panel, and FoundUp views

Nested interaction requirement:
- gesture resolution must eventually support recursive scopes across:
  - app
  - plane
  - module
  - submodule
  - object
- local overrides must be able to fall back to parent defaults

## 8A. Mall / FoundUp Runtime Boundary

**One Fractal Mall player is the required presentation architecture for every
existing and future FoundUp.** Play opens the Mall root. A registered product
hostname opens its FoundUp scope in that same player. A host selects the entry
point. The registry supplies identity and the server determines access.

- **Shell ownership.** p.fMALL owns the recursive tile field, one active
  content stage, dock, gestures, focus, history and return behavior. A container
  selects its children. A leaf resolves to its supported renderer in the stage.
  Fullscreen, docked WikiTube, floating and tucked are presentations of that
  stage. In split view the stage and the scrollable child deck share one canvas.
- **FoundUp ownership.** Each FoundUp supplies its skin, tiles, permitted content
  and actions. Its product logic, data, services and scoped task APIs may live
  in a separate repository. A specialized tool such as the AutoPost camera can
  receive an explicit handoff and return to the originating tile.
- **View switching.** Documents, images, cards and video resolve through the
  same tile graph. A view change retains the FoundUp, caller, stable tile and
  source revision where applicable. Media attached to a document is a related
  tile. Reading position and the selected clip survive a round trip. Each view
  requests only the material permitted for its audience and purpose.
- **Release evidence.** For a composed FoundUp, verify both the Mall entry and
  its registered doorway, one stage and dock, a supported tile-to-view-to-Back
  journey and isolation between two FoundUps. Record the served build, host,
  browser and device evidence. Catalog registration or a matching screenshot
  proves only the part observed.

The canonical route is `/f/{foundup_id}` with tenant app routes under
`/f/{foundup_id}/app`. The design applies to phone and desktop. Shared player
components own their responsive geometry. Sections 4 and 6 continue to govern
ordinary web content and forms. Implementation ownership and entry contracts
are in the [master architecture](../../modules/foundups/docs/FOUNDUPS_MASTER_ARCHITECTURE.md#one-fractal-mall-player)
and [WSP 104](WSP_104_FoundUp_Route_Namespace_and_Tenant_Isolation_Protocol.md).

For design context, see the [Paper 0 build guide](../../WSP_knowledge/docs/Papers/Fractal_Mall.md#build)
for the working manuscript, agent assignments and wireframes. Use the release
evidence above to assess an implementation.

## 9. Testing Checklist

- [ ] Click count audit (target Grade B or better)
- [ ] Mobile touch target verification (44px minimum)
- [ ] Disclaimer visible before auth
- [ ] Legal links functional
- [ ] Auth flow completes in 2 clicks
- [ ] Responsive on mobile/tablet/desktop

---

*WSP 102: Every click costs trust. Spend wisely.*
