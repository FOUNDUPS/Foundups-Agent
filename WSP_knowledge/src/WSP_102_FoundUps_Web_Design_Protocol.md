# WSP_102: FoundUps Web Design Protocol

**Version**: 1.3.0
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

### 2.4 Physical interaction cost (provisional)

Count the completed task from the same starting view to the same observable
outcome. Keep the §2.1 action grade. A one-action button can still be hard to
reach. For one-handed touch, report a separate provisional cost in weighted
action units:

`C = n + 2d + 2z + r`

| Term | Measurement |
|------|-------------|
| `n` | Number of discrete user actions. A tap, a continuous scroll/drag, or a key activation counts once. A necessary reopen counts again. A passive load or redraw costs no action. |
| `d` | Sum the Euclidean distances between the fixed grip anchor and first target center and between each successive pair of target centers. Divide each distance in CSS pixels by that layout's visual viewport height in CSS pixels. Retain full precision until reporting. |
| `z` | Count transitions from inside the calibrated reachable zone to outside it, starting at the anchor inside the zone. Staying outside for successive targets adds no further departure. Include boundary points in the zone. |
| `r` | For each reach vector, ignore lengths below `0.02 × viewport height` for reversal counting. Count a reversal when successive remaining vectors have a negative dot product (a turn greater than 90°). Do not count the first vector or an exactly perpendicular turn. Count small moves in `d`. |

For a repeatable **modeled** run, freeze the UI build, synthetic start state,
orientation, hand, grip, viewport width/height and safe area, keyboard state,
text and control scale. Specify an anchor and a closed reachable zone in
viewport-relative coordinates (origin at the visible top left). Calibrate that
preset against an expressly declared one-handed reach assumption or voluntary
pass/fail target choices; record the preset, never a person's thumb position or
touch trajectory. Use layout measurements of target centers, including the
endpoints specified by an owned scroll fixture. Mirror the preset for the
opposite hand and remeasure the actual layout. Restart a segment on viewport,
zoom, grip, keyboard or orientation change. Sum segment costs only if the
start of each segment is known. Do not add an action for the anchor.

For example, on a synthetic 400 × 800 viewport use a right-hand anchor
`(300, 700)` and a reachable rectangle `[200, 400] × [500, 800]`.
A two-tap trip to `(300, 400)` and back to `(300, 700)` has
`n=2, d=0.75, z=1, r=1, C=6.5` and click grade B. Mirroring the layout
and preset produces the same result for the left hand. These are fixture
coordinates. A physical-device observation can establish action count and
whether controls were reachable; a distance derived from target geometry
remains modeled. When a gesture has no defined target, a keyboard is the only
input, a preset is missing, or a required target cannot be measured, report
the available components and mark the others and the total **unknown**.
Never substitute zero. Compare like tasks and report evidence as modeled,
browser-emulated, or physical. The provisional score has no pass threshold.

### 2.5 Active voice and recovery checks

- On each active voice surface, microphone mute/unmute must be reachable in
  one tap within the calibrated zone, including when an overlay or the keyboard
  is open. Controls reflect one shared microphone state. End is a separately
  labeled, visually distinct action. Each target is at least 44 × 44 CSS px.
  Verify focus order and keyboard activation, both hands and orientations,
  enlarged text and enlarged controls. Record unavailable cases explicitly.
- Reproduce return through the user's actual entry point. Check selected
  resource, caller, scroll position, and deliberate Back. Under WSP_48,
  repeated actions, backtracking, apparent abandonment, and hesitation are
  leads for a bounded usability review. They do not identify a cause. Require
  fresh independent evidence before attributing or repairing a defect.
- Use the [Mobile Thumb-Zone refinement](../../public/member/ModLog.md#2026-04-02-mobile-thumb-zone-refinement-phase-2-worker-b)
  and [Mall dock roadmap](../../modules/foundups/pfmall/ROADMAP.md#single-floating-bottom-dock--012-clarification-2026-11-18)
  for the existing layout and acceptance scope. Use synthetic or explicitly
  approved local fixtures. A review does not authorize telemetry collection.

### 2.6 Desktop pointer economy (provisional)

Compare the existing path with a proposed shortcut from the same selection,
focus, permissions and pointer anchor to the same observable result. Freeze
the build, CSS viewport (W × H), zoom, layout and controller position. Record
the ordered controls and their rendered centers relative to the visible top
left. Treat the starting point as position zero, never as an activation.

- **Actions.** Count each deliberate activation or continuous drag once.
  Record repositioning separately if the fixture assumes a preplaced pad.
  Compare both paths with the fewest actions on the permitted navigation
  graph (one edge per action). Name any excluded alternatives. The fewest
  actions need not give the shortest pointer path.
- **Travel.** For consecutive points, sum `hypot(Δx, Δy)` in CSS pixels.
  Record normalized centers `(x/W, y/H)` and report travel divided by
  `hypot(W, H)` alongside pixels. Measure targets in the state where each
  is available. Include defined drag endpoints. Restart on layout changes.
  Missing geometry, an unknown graph minimum or an unspecified drag path
  stays **unknown**. Keep any independently known counts.
- **Evidence.** Keep §2.1 grades and §2.4 one-handed touch costs unchanged.
  Report keyboard access separately. Neither modeled travel nor action
  count measures elapsed time, comfort or individual pointer trajectories.

Worked comparison for the [desktop pad](#8b-fractal-mall-template-checklist):
1440 × 900 CSS px, pointer at Home center, pad already placed, straight
segments between rounded target centers, excluding scroll distance.
Each destination differs from the start, so each single permitted shortcut
reaches the one-action lower bound.

| Same destination | Existing path | Controller shortcut | Minimum actions |
|---|---:|---:|---:|
| Reading in lesson 1 to its counterpart in lesson 2 | Back, Back, lesson 2, reading (4 actions) · 2,659 px | Jump + (1 action) · 68 px | 1 |
| Oral objective 1 to 2 within lesson 2 | Back, objective 2 (2 actions) · 2,402 px | Right (1 action) · 48 px | 1 |

These are modeled prototype estimates. Recompute from the target layout
before comparing another template. No human study or runtime acceptance
is implied.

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
- `WSP_102` remains the governing web design protocol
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

The [Fractal Mall build guide](../../WSP_knowledge/docs/Papers/Fractal_Mall.md#build) connects this boundary to the routing contracts and return tests.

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

## 8B. Fractal Mall template checklist

Use this design checklist with the existing Fractal Mall Engine owner.
The square pad is a desktop prototype candidate. Test its benefit against
the existing controls before adopting it. This guidance installs no skill
and grants no runtime access.

### Place the controls

Keep one mounted stage and one persistent Search Dock under
[FMA-04](../../modules/foundups/docs/FOUNDUPS_MASTER_ARCHITECTURE.md#fma-04--shared-hud-and-search-dock).
Keep Search visible on mobile. Use one shared tile schema and fixed footprint
per layout across content types. Reserve the top right for a passive child
count of permitted items and the bottom right for Info. Open a centered
viewer on desktop or a full-screen viewer on mobile with Close near the
bottom. Avoid inline flips and hidden hit areas. Use one Plus endcap for
eligible actions without duplicating Add.

| Left column | Center column | Right column |
|---|---|---|
| Back (candidate) | Up · parent | Forward (candidate) |
| Left · previous sibling | Home · Mall root | Right · next sibling |
| Jump − · previous module | Down · enter selection | Jump + · next module |

Provide a visible drag handle and a keyboard alternative for placement.
Keep targets on screen and clear of the Dock. Test chronological Back and
Forward separately before reserving those corners. The pad labels apply
only to its buttons. Preserve field keys, anchor zones, touch gestures,
Search and Red Dog bindings in the [navigation contract](../../modules/foundups/docs/PFMALL_MALL_NAVIGATION_CONTRACT.md)
§§4 and 13–15. Keep mobile thumb tests independent of the desktop pad.

### Jump across equivalent content

1. Filter the collection for the current viewer **before** ordering,
   counting or matching (FMA-05). Use the permitted ordered children,
   stable IDs and typed relations from FMA-02. Never expose restricted
   names, positions, counts or gaps.
2. The adapter declares the ancestor axis, semantic role, ordinal within
   that role and nested role path. For example, from lesson A's second
   reading, Jump + seeks lesson B's second reading. For an exercise,
   specify whether to traverse objectives or lessons. Left and Right
   stay among local siblings. Never infer a match from titles or grid cells.
3. Advance one permitted module in the chosen direction, wrapping at both
   ends without adding containment edges. Accept only a unique permitted
   match. For a visible module with no unique visible match, show “No
   equivalent item” and allow continuation or label the skip explicitly.
   Scan at most one circuit. Disable both Jumps for empty, singleton or
   no-other-match sets and explain using only visible state.
4. Recheck access on open and history restore. Preserve independent workspace
   and media state (FMA-03). On return restore caller, selection, focus
   and per-object scroll only where still permitted.

### Reuse the template

Extend the existing owner's [WSP 95](WSP_95_WRE_SKILLz_Wardrobe_Protocol.md)
source at `modules/<domain>/<module>/skillz/<skill_name>/SKILLz.md`.
Use the [skill builder](../../modules/foundups/docs/WSP_SKILL_BUILDER.md)
for role, inputs, steps, output, examples and stop conditions.
Keep the canonical WRE filename. Apply WSP 00
for role and authority, WSP 97 for evidence and WSP 102 for interaction.

- [ ] Pin source and asset revisions. Preserve originals, attribution and
      audience. Supply the adapter axis, ordered IDs, role keys, geometry,
      entry routes and expected return state. Keep domain records outside
      the shared engine.
- [ ] Example: from reading 2 in A, Jump + to reading 2 in B. If C
      is visible but lacks that role, label the gap before wrapping to A.
      Stop on unresolved access or an undeclared axis. Never guess a target.
- [ ] Run the same fixture from Mall root and scoped entry. Check both wrap
      directions, visible gaps, duplicate matches, restricted siblings,
      empty and singleton sets, revoked access, media return and focus.
- [ ] Compare paths under [§2.6](#26-desktop-pointer-economy-provisional)
      and test both hands under §2.4. Record assumptions, observed results
      and unknowns separately for modeled, browser-emulated and physical
      runs. Keep release review separate from template design.

## 9. Testing Checklist

- [ ] Click count audit (target Grade B or better)
- [ ] Mobile touch target verification (44px minimum)
- [ ] Disclaimer visible before auth
- [ ] Legal links functional
- [ ] Auth flow completes in 2 clicks
- [ ] Responsive on mobile/tablet/desktop

---

*WSP_102: Every click costs trust. Spend wisely.*
