# Local research-arena replay viewer

This slice makes an existing headless match readable as a continuous 2D replay.
It is separate from the geographic Signal Atlas and from the full-game
prototype. The referee, policy contracts and completed native trials retain
their original sources and results. No new provider call or policy selection
is needed to view a match.

The exporter reads an existing experiment replay, verifies it through the
existing Python owner and emits exactly one perspective: A, B or explicitly
omniscient referee. A/B frames use `arena.observe`; they contain only living
own pieces, currently visible contacts, public scores and own material/events.
They do not contain the original seed, policies, raw orders, audit history,
hidden enemy positions or enemy material. A file contains only its selected
perspective; changing perspective requires a separate export.
The private input digest is also withheld from portable A/B files: it could
distinguish hidden source states with identical observations. Audit sidecars
retain the full source/input bindings outside the browser artifact.

The viewer plays, pauses, steps and scrubs recorded frames. It does not issue
orders or advance the referee. Coordinates and unit values remain fictional,
normalized game data. Unit motion is continuous geometry without a lattice.
The source game is the small research arena, not a battle on real terrain.

## Run locally

From the checkout root, serve the module with the existing vetted Python:

```powershell
python -B -m http.server 8768 --bind 127.0.0.1 --directory modules/foundups/layer_command
```

Open `/frontend/replay/` on that server. The bundled public development sample
loads automatically; a local file chooser accepts another exported replay.
The [commander adapter integration](ARENA_REPLAY_ADAPTER.md) adds a sample picker
for the original reference and two A-only commander recordings. The original
default is preserved. Switching recordings stops play and resets the frame.
Imports stay in the browser. Rendering treats file content as data, with
structural limits and text-only labels. The browser does not independently
re-run the Python referee or authenticate a file's claimed provenance.

The viewer has no new service worker, hosted backend, model integration or
offline-shell claim. Existing Signal Atlas assets and cache rules are preserved.

## Export contract

`src/replay_export.py` consumes the existing `experiment.play` record format.
Its new output folder retains the perspective-specific `replay.json`, source
snapshot, receipt and a run-local WRE research observation. Validation precedes
artifact creation; existing output directories are refused. WRE uses the
existing observation owner, with no shared skill outcome, variation or promotion.

```powershell
python -B -m modules.foundups.layer_command.src.replay_export --input C:/Temp/source-match.json --output C:/Temp/new-replay-export --perspective A
```

The input limit is 8 MiB and output limit 2 MiB. Invalid, duplicate/nonfinite,
tampered, incomplete or non-normalized input is rejected before output creation.
The portable artifact is `replay.json`; `receipt.json`, `contract.json`, source
snapshots and the WRE DB are audit material, not player-view imports.

The portable version is `layer-command-replay-view-1`. Frames include turn,
terminal/winner flags, public scores, projected unit records, material and
bounded event text. Referee exports explicitly include both factions' units
and material; they must not be mistaken for an agent observation.

The exporter does not alter historical replay/checkpoint/budget files. Public
development seed 91001 was already exposed by the diagnostic suite and remains
retired from future fresh held-out evaluation.

## Validation and next step

One existing public-development match was exported separately as A, B and
referee: **27 frames each**, turn 0 through the terminal turn 26. The bundled
sample is the A projection only. This reused recorded play; it added no trial
match, model call or policy selection. All 3,817 protected historical native
and diagnostic files remained byte-identical. Each export DB reopened with one
research event, zero skill outcomes and zero variations.

The final combined suite passed **215 Python/registry tests**, zero skips and
63 subtests; Node passed **25 tests** (eight viewer, seventeen atlas). Browser
checks passed desktop 1440×1000 and phone 390×844 for playback, seeking, keyboard
selection, vanishing-unit cleanup, local imports, oversized/malformed input,
literal HTML event text and no horizontal overflow. Actual B/referee imports
also passed: an empty B terminal view and explicitly omniscient dead-unit view.
Screenshots were inspected. The owned loopback preview was stopped afterward.
The first browser run found a missing favicon; reusing the existing local icon
resolved its HTTP404 before the final passing run.

Exact sources, independent acceptance and retained artifacts are bound by the
[replay receipt](REPLAY_VIEWER_RECEIPT_20261103.json). This read-only research
component does not close the full-game prototype gate.
The independent verifier reconstructed the input match and checked every frame
of all three exports, source/receipt joins, WRE contents and privacy held-outs.
It rechecked 2,400 prior native fingerprints and diagnostic receipt/source
bindings; the broader 3,817-file before/after comparison is coordinator evidence.
The next layer can compare two observed playing patterns or expand policy
choices offline, preserving the closed paid allocation.
