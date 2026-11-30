# Read-only dated regional contacts

2026-11-06 JST. Status: IMPLEMENTED_COMPONENT_VALIDATED, not wired to the app,
referee or controllers. [Receipt](DATED_CONTACTS_RECEIPT_20261106.json).
This follows the [drone audit](DRONE_SYSTEM_AUDIT.md) finding that regional
contacts disappeared immediately with no dated last-seen representation.

The existing atlas map_demo.mjs already owns delivered reports, source priority,
negative footprints and identity tombstones for its geographic demonstration.
Those semantics remain unchanged. Regional recordings currently contain only
instantaneous own-view detections, without delayed reports or negative-footprint
evidence. Reusing atlas truth or orbital reports would disclose a different
model's information. The existing regional view owner therefore adds one pure
query over its already admitted data, without another memory store or runner.

## Contract

Call contactHistory(view, phase, ttl) on the result of parse(packet), with
an explicit A or B perspective. Referee scope is refused. This is not an
alternative replay admission API, authentication or declassification mechanism.
Phase must be an integer0..72 within the recording, and ttl an explicit integer
1..12 fictional phases. No physical detection/tracking lifetime is implied.

Only frames0..phase are consumed. Every current enemy contact is copied through
the existing observable field allowlist. The latest visible sighting for each
identity supplies its saved position and cohesion; own pieces never become
enemy tracks. Outputs are detached and sorted by identity. Nothing mutates the
recording, game, economy, production, policy or sensor capability.

| Output | Meaning |
|---|---|
| observed_at / delivered_at | Saved local detection phase; equal in this instantaneous source |
| age | Query phase minus observed_at |
| expires_at | observed_at plus explicit ttl |
| CURRENT_CONTACT | Seen in the queried frame |
| LAST_SEEN_MARKER | Prior sighting, age below ttl; saved location/cohesion, not current truth |

At age equal to ttl the marker is absent. A later actual re-detection refreshes
the same identity. Absence does not prove destruction or a cleared location;
there is no prediction, extrapolation, negative-evidence inference or access to
future positions. The output is a separate contact-history-1 display object,
not a regional order bundle or controller observation. A stale marker grants no
sensing, occupation, counter-effect or movement authority.

## Evidence and next layer

Five new focused cases plus existing regional, atlas-report and production
client regressions pass:32 Node cases. A separate backward-window oracle checks
876 queries over four saved public own-view recordings, including348 stale
markers and3,828 current contacts. A guarded future-frame array rejects any
read beyond the requested phase. No games, model generations, paid calls,
private allocations or private phases were run. Both checks share the author;
they are not independent reviewer approval or RSI transfer.

The60 protected history/source/budget/staging bindings and live Python referee,
evaluation and web-owner hashes are preserved. No server or model was restarted.
Current parser, renderer calls, endpoints, service-worker version and default
playback behavior are unchanged. The new export is not invoked by those flows.

Next qualify one explicit last-seen display option: visually distinct markers,
phase/age labels, exact expiry, isolated perspective and offline behavior.
Keep CURRENT_CONTACT separate from history, and never feed stale markers into
the current counter-effect controller. That integration requires its own
browser evidence; this receipt does not qualify appearance or delayed messaging.
