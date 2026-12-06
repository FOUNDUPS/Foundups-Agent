# Commander replays in the local viewer

The commander experiment writes policy-independent five-field arena replays.
The earlier exporter accepts six-field experiment records with legacy policy
metadata. The new explicit adapter connects arena replays to the existing
portable viewer format without inventing legacy policies or changing either
input contract.

`arena_replay_export.export(input_path, output_path, perspective='A')` verifies
the exact ARENA5 schema through `arena.replay`, requires a terminal match and
reconstructs all frames. It reuses `replay_export._frame` for projection and
the existing artifact/WRE helpers. The referee, legacy exporter, commander
controller and browser format validator remain unchanged.

```powershell
python -B -m modules.foundups.layer_command.src.arena_replay_export --input C:/Temp/arena-match.json --output C:/Temp/new-arena-view --perspective A
```

Input is limited to 8 MiB, projected output to 2 MiB and recorded turns to the
existing 60-turn horizon. Exact fields, duplicate/nonfinite values, normalized
config, turn bindings and source hashes are checked. Invalid, tampered or
unfinished inputs fail before output creation. Existing output directories
are refused. Four source files and the matching contract are archived.

Each portable file contains exactly A, B or explicitly omniscient referee
frames. A/B source-input fingerprints remain null; private sidecars retain
full input/source bindings. The portable version stays
`layer-command-replay-view-1`, with no new hidden fields. Legality verification
does not authenticate which controller produced a policy-agnostic replay;
that attribution belongs to the upstream experiment contract and audit.

## Choose a recording

Serve the module as described in the [replay guide](REPLAY_VIEWER.md) and open
`/frontend/replay/`. The sample picker offers:

- Original reference: the earlier 27-frame faction A recording.
- Role priorities: a 22-frame faction A commander recording, terminal turn 21.
- Observe scouts: an 18-frame faction A commander recording, terminal turn 17.

The two new recordings use the same already-public development seed, opponent
and side. Faction B wins both; the samples illustrate different behavior rather
than selecting favorable outcomes. These are recorded scripted development
matches, not new native-model generations or live play.

All three bundled files contain A's perspective only. Switching samples stops
playback, clears selection and returns to the first frame. The original default
and local file imports remain available. Static fetches use three constant
paths, enforce the byte bound while reading and share the latest-request token
with file imports so a late response cannot replace a newer selection.

Imported metadata remains unauthenticated data. The browser checks structure
and renders text safely; it does not re-run the referee or certify visibility.
No service-worker, hosted backend or new offline-shell behavior is introduced.

## Evidence and limits

Two existing ARENA5 inputs produced six exports (A/B/referee for each), totaling
**120 projected frames**. Independent verification reconstructed every frame,
checked terminal/HP/event/projection fields and reopened each run-local WRE DB:
one research event, zero skill outcomes and zero variations. All **4,692**
historical artifact files remained byte-identical. No trial match, provider
call, policy selection or promotion was added; cumulative trial games stay
**6,592** and the 24-invocation allocation remains closed.

Final checks passed **240 Python/registry tests**, zero skips and **84 subtests**,
with the two existing unused asyncio configuration warnings. **25 Node tests**
passed. Desktop 1440×1000 and phone 390×844 browser checks passed playback,
sample/reset behavior, terminal winners, imports, bounds, literal event text,
keyboard selection, no horizontal overflow and a deliberately delayed sample
response losing to a newer file import. Both screenshots were inspected, and
the owned preview was stopped afterward.

[The adapter receipt](ARENA_REPLAY_ADAPTER_RECEIPT_20261103.json) binds exact
sources, datasets, exports, browser checks and independent audit. Earlier UI
receipts remain historical snapshots; this receipt owns the updated app/HTML
hashes. Their old source revisions remain recoverable through Git. Prior Python
owners, original sample, CSS, validator and historical run directories were
preserved.

Retrieval retained the authority/head mismatch at workspace
75927ce354d44c5b942654fe00025a82bcbf331a versus
de6917e59c68cc2036622741455737366242bde7. The lexical module bundle was OK with
UNKNOWN freshness/index gap true. Direct reads narrowed noisy prior-lab hits
to the replay/observation/export owners; no required artifacts were missing.
This is a local Codex-authored integration, with no new model acquisition,
production admission, publication or deployment. A later comparison can use
these views to inspect policy changes before any separately allocated model run.
