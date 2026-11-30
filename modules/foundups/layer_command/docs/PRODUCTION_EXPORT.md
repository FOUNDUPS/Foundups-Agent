# Public production-trace projection

Status: read-only projector/exporter QUALIFIED locally, with no endpoint or
default-app change. [Receipt](PRODUCTION_EXPORT_RECEIPT_20261105.json).
The portable format is layer-command-production-view-1; the current regional
renderer does not yet consume it. This is a production-lab view, not combat
evaluation, policy improvement or auxiliary queue activation.

production_export.project(record, perspective=...) and export(input_path,
new_output_path, perspective=...) require an explicit A, B or spectator choice.
A/B contain only that team's balance, base level, unit queue, sites/placements
and ready slots/events. spectator explicitly contains both teams for the human
viewer. No default silently grants both-team information.

The existing shared-account owner verifies the complete source trace before
projection. Only string seeds in the shared-public- namespace are accepted;
numeric legacy inputs, regional-sealed IDs and other namespaces fail before
owner replay. This context label is not a signature or automatic declassification
authority. Trusted callers must keep held-out research out of public inputs.
Canonical private packets remain unused and are never read by this exporter.

Frames are constructed from an explicit owner-observation allowlist. Portable
data contains no seed, orders, full state hashes, final referee state, scores,
winner, private ledger/allocation metadata or observation identity. Software
source fingerprints remain; raw input hash is null. Identical own observations
produce identical entire A/B bundles despite changed hidden opponent orders or
seed. This is a local projection boundary, not protection from the PC owner.

The trace may be partial:0..72 completed phases yield1..73 sequential frames.
terminal is true only at the72-phase horizon. A site completing at tick6 has a
ready event available_from7; the event does not repeat. Ready slots remain
separate from base level/queue, with auxiliary_capacity=HANDOFF_ONLY. Projection
does not create units, raise tiers, spend credits or consume a handoff.

Input reads are bounded at8MiB, strict UTF-8/duplicate-free finite JSON; portable
views are capped at2MiB. Source hashes are checked around replay/projection.
Invalid source/contract/namespace/perspective, oversized content or source drift
leaves no output. New outputs stay outside the repository. Existing/partial
outputs are preserved and cannot be overwritten or retried. Completion is last.

Only replay.json is portable. contract.json, source-snapshot/input.json,
algorithm snapshots, receipt.json and isolated WRE memory are host evidence and
must not be served with the view. Host contract/receipt joins bind the exact raw
input, software sources and projected-content digest. WRE receives perspective,
frame count and opaque view digest, without raw inputs, seeds or scores.

Qualification:20 new exporter cases plus18 shared-account regressions pass with
two existing config warnings. Cases cover explicit perspectives, whole-bundle
noninterference, detachment, public-only admission, completion/handoff timing,
0/72-phase bounds, JSON/size/source tampering, immutable input and partial-output
preservation. Independent audit reconstructs8 saved public sources,24 views/
1,752 frames and46 projected ready events; three perspective exports have exact
host source/input/content/WRE joins. All eight original trace files remain
unchanged. No new policy comparison, model request or private execution occurred.

The [Production lab client](PRODUCTION_CLIENT.md) is now component-tested, with
browser visual verification still open. Qualify its new schema, offline
handling and visible timing before endpoint/default-game integration. Preserve
the existing regional parser and fixed evaluation/private histories.
