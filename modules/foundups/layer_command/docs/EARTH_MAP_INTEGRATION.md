# FoundUps Earth geographic consumer boundary

2026-11-10 update. The atlas is the campaign selection layer. The selected
scenario owns its fictional playable board. Reuse coarse geographic context
from the pinned Atlas data and pin a separate authored terrain layout for the
match. [Terrain economy](TERRAIN_ECONOMY.md) implements finite resource stock
on the existing regional polygons as a headless experiment.

Source inspection/check date: **2026-11-02 JST**. FoundUps Earth `main` was pinned
at **`1938cb20c626fdf431c51ea0787f1c262f6d1435`**, committed 2026-08-25. This note
distinguishes existing upstream code, acquired geography and proposed integration;
it does not claim that Layer Command already reuses Earth's Cesium renderer.

## Existing platform evidence

| Pinned primary source | Observed capability and limit |
|---|---|
| [README](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/README.md) | Foundation/extraction-stage derivative of God's Eye View; games are spatial-platform consumers. |
| [Architecture](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/docs/foundups/ARCHITECTURE.md) and [roadmap](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/docs/foundups/ROADMAP.md) | Provider-neutral spatial kernel, GeoSync and game integration remain extraction/planning work; no hosted game-region API is established. |
| [MapStackController](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/src/mapStackController.js) | Actual Cesium stacks for Google 3D, Bing through ion and OSM; keyless Re:Earth terrain path with flat-ellipsoid fallback. |
| [Main entry point](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/src/main.js) | Throws when the Google Maps key is absent before viewer creation. An OSM controller path does not make the complete inherited app keyless-ready. |
| [Natural-region module](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/src/data/naturalEarthRegions.js) | Implemented offline named physical/marine-region lookup; pure data module without Cesium imports. |
| [GeoJSON annotation module](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/src/annotations/annotationGeoJson.js) | Constrained Point/LineString/Polygon annotation conversion, not a general MultiPolygon country importer. |

The complete recursive pinned tree was inspected without truncation. No bundled
admin-0 country dataset was found. Existing country navigation/outline paths in
[locations](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/src/locations.js) and the
[annotation resolver](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/src/annotations/annotationResolver.js)
depend on Google geocoding or Overpass rather than an offline country atlas.

## Acquired geography and provenance

The local [country dataset receipt](../frontend/data/README.md) records the exact
unchanged asset, hashes and public-domain terms. It comes from the **same Natural
Earth upstream commit** that Earth's
[physical-region pack](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/src/data/local_data/natural_earth/README.md)
uses: `ca96624a56bd078437bca8184e78163e5039ad19`. The country file is an additional
upstream asset, **not a country pack previously bundled by Earth**. Current reuse
is shared geographic-data lineage; renderer and provider integration are separate.

Natural Earth permits modification and redistribution, including commercial use,
under its [public-domain terms](https://www.naturalearthdata.com/about/terms-of-use/).
Its [country-layer documentation](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/)
describes a cartographic boundary convention, not a live control feed. Reference
borders and names must remain distinct from fictional campaign ownership.

## Free-position regional game direction

The fixed-grid board assumption is removed. The intended game uses a selected
geographic region, free positions and independent polygon zones; canvas pixels
and rendering resolution are not board cells or gameplay movement units.

The consumer boundary should carry a versioned region identity, WGS84 footprint,
source/content hashes, selection seed and rule, projection metadata and synthetic
scenario identity. [GeoJSON RFC 7946](https://www.rfc-editor.org/rfc/rfc7946)
provides the interchange format: longitude/latitude coordinates and explicit
Polygon/MultiPolygon handling. Preserve holes and disconnected parts; handle the
antimeridian and projection distortion explicitly. Coarse political outlines do
not supply detailed terrain, elevation or gameplay collision rules.

Random selection must be reproducible from a pinned eligible-region catalog.
Country-uniform and area-uniform selection are different distributions; document
the algorithm actually implemented rather than promising either here. Selection
parameters and implementation belong to the game worker's separately verified
artifact. This note invents no board dimensions or sampling parameters.

Earth owns geographic rendering/provider contracts. Layer Command owns its
synthetic game state and submits only audience-permitted projections. A country
backdrop does not import real units, live sensors, installations or operations.

## Provider boundary

Earth's [source license](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/LICENSE)
is MIT; its [data-source inventory](https://github.com/FOUNDUPS/Foundups-Earth/blob/1938cb20c626fdf431c51ea0787f1c262f6d1435/DATA_SOURCES.md)
keeps third-party terms separate. [CesiumJS](https://cesium.com/platform/cesiumjs/)
is Apache-2.0, while imagery/terrain services have independent conditions.
[Google's Map Tiles policy](https://developers.google.com/maps/documentation/tile/policies)
restricts extraction and offline use: do not derive or bundle game geography from
Google tiles. Offline geography must come from its own authorized source; adding
a geographic backdrop does not activate provider credentials or paid services.
