# pfMALL discovery change log

## 2026-12-26 — Indexing-to-Fractal-Mall Video & Cutaway Clip Projection (`S10-CUTAWAY-FRACTAL-MALL`)

Added `src/fractal_video_facets.py` (`fractal_mall_video_facets.v1`), `src/fractal_video_index_projector.py` (`project_indexed_videos_into_fractal_graph`), and `match_indexed_video_to_foundups` in `src/foundup_matcher.py` (all `< 500` lines per WSP 62):
- Concatenates `memory/video_index/<channel>/<video_id>.json` and `memory/video_lab/cutaway_clips_inventory.json` into the FoundUps Fractal Mall Engine (`fractal_tile_graph.v1`).
- Extracts visual/scene/character-gaze/training facets (`character_looking`, `pov_walking`, `water_motion`, `rain_atmosphere`, `cutaway_broll`, `reaction_insert`, `twin_lora_training`) and `T_decompose` timestamp intervals (`&t=<sec>s`).
- Projects `Unlisted` `"clips"` cutaways strictly under `tile:clips:root` (`visibility_scope="principal_only"` in `012_architect` with `reusable_candidates` -> `tile:mod:communication.headless_video_orchestrator`), guaranteeing `0` leaks into `public_mall` via `project_public_tile_graph`. WSP 00, 11, 15, 22, 49, 50, 62, 71, 84, 97, 102.

## 2026-11-25 — Strict HPC discovery calls

Added optional `raise_on_error` for scheduled HPC proposal generation and sanitized provider exception logging. Existing callers retain their default proposal behavior; no source is auto-admitted by exploratory search. Existing discovery tests passed within the 135-test focused run. WSP 22/50/71/97.
