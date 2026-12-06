# Signal Atlas geographic map demo

Status: **local geographic observation component**, 2026-11-02 JST.
The fixed-grid prototype is superseded by geographic-map-demo-2. The map uses
country outlines, a seeded regional footprint and freely positioned fictional
pieces. There is no rectangular movement lattice, tile count or grid fallback.

## Run

From the repository root:

    python -B -m http.server 8768 --bind 127.0.0.1 --directory modules/foundups/layer_command

Open http://127.0.0.1:8768/frontend/ . Serve the module root, not only frontend,
because the app imports its model from src. Use localhost HTTP rather than
opening the HTML as a file. No installation, credentials, paid service,
external font, CDN or build step is required. Stop the server with Ctrl+C.

## World and regional view

The pinned [Natural Earth dataset](../frontend/data/README.md) supplies 177
coarse country features. The SVG overview renders their actual outlines,
including Polygon/MultiPolygon parts and holes. It is a simple equirectangular
overview, not detailed terrain, elevation or metric simulation.

A seed chooses one eligible anchor nation from a stable ID-sorted catalog,
uniformly by candidate rather than by Earth surface area. Eligibility excludes
degenerate, excessively wide/dateline-spanning and Antarctic extents: longitude
span over 0.2 and under 160 degrees, latitude span over 0.2 and under 100,
and southern extent above -80. These are explicit preview limitations, not a
claim of exhaustive world sampling.

The nation bounds are padded by a factor of 1.35 with minimum extent of eight
longitude degrees and six latitude degrees, clipped to accepted world bounds.
That geographic footprint defines the scenario; it is independent of pixel
resolution or zoom. A large nation and a small nation need not cover equal area.
The current selection is not a full antimeridian-aware geographic engine.

The source follows FoundUps Earth's upstream Natural Earth lineage. Direct
Cesium/platform rendering is a future adapter, not already running in this app.
[Earth integration](EARTH_MAP_INTEGRATION.md) records exact source evidence.

## Controls

- **New region:** reset from the entered effective seed; a different seed can
  select another nation, while the same seed and data reproduce the scenario.
- **World / Fit region:** switch camera extent without changing model positions.
- **Zoom / drag / arrow keys:** navigate the geographic viewport.
- **Play / Pause / Step +1:** advance scripted observation turns; cap is 60.
- **Faction view:** inspect A or B's own status and delivered information.
- **Footprints / report age / geography:** separate geography and sensing.
- **Select a nation:** mouse selection inspects the selected point; keyboard
  selection uses its bounding-box centre. The report applies only at that
  point, not throughout the nation. Country paths remain keyboard-focusable.

Country borders/names are static cartographic context, not current control or
a real allocation of military resources. Faction ownership/campaign politics
remain future work. Current markers and all sensing/loss behavior are fictional.
Ground markers are contextual placeholders; this component does not validate
land movement, coast crossing, obstacles or combat.

## Free-position observation model

Each faction has one scripted scout and one contextual ground token. Coordinates
are normalized real values within the selected footprint. Scouts move toward
waypoints with a Euclidean displacement limit of 0.045 per observation turn,
including diagonal movement. No coordinate snapping or province-only travel
is applied. These values have no physical range/speed interpretation.

Local observation uses circular footprints. A toy orbital-style event captures
the whole selected rectangle every six turns and delivers that frozen payload
two turns later. This deliberately simple event is not a satellite capability
model. Age uses the original observation turn, never the delivery time.

New absence evidence retires an old position only where the footprint actually
observed it. Province membership alone is insufficient. Retained evidence and
per-identity tombstones reject stale resurrection elsewhere. Equal-time local
reports outrank orbital; exact time/source ties keep the first evidence. Pending
payloads, source seed and enemy private state do not enter a policy projection.

Seeded scripted link losses stop scout coverage. Two finite replacement tokens
can restore a scout after an illustrative delay. Exhaustion prevents replacement,
while the observation run continues to turn 60. No interceptor or real
communications system is simulated.

## Offline and security limits

A scoped versioned service worker caches an explicit allowlist including the
GeoJSON asset and model. After first successful loading, offline reload can
redraw the map and run the model. Missing/empty/unusable geography shows a clear
source error with no old-grid substitution.

Reload starts a fresh scenario; offline shell is not persistent save/replay.
When upgrading an existing cached preview, reload after the new worker activates
to replace the superseded interface. The current cache version is geographic-v4.

OS installation UX and other browsers require their own tests. The app is
client-local: developer tools can inspect the full in-memory scenario. It is
not a secure multiplayer referee or remote policy sandbox.

## Tests and next step

[Tests](../tests/README.md) and [validation](VALIDATION.md) record executed
checks for source selection, fractional motion, footprints, delayed history,
privacy, resource conservation, viewport independence and offline geography.

Next is the continuous spatial contract before implementing a complete
encounter. This component has no combat, campaign, capture, victory or trained
AI, and does not pass the full-game PoC.
