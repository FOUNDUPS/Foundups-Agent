# Opt-in last-seen pixel display

2026-11-06 JST. Experimental display lab, separate from the default game flow.
[Receipt](LAST_SEEN_DISPLAY_RECEIPT_20261106.json). The completed
[contact-history query](DATED_CONTACTS.md) is reused without changing its rules.

The explicit existing-server URL is
http://localhost:8768/frontend/region/?contacts=last-seen . Normal /frontend/region/
keeps its current-contact display. The lab shows one unchecked Last seen option,
a display-only replay-phase selector and Go. Its saved recording uses the
separate layer-command.region.v2.contact-lab key. No server restart, endpoint,
model, policy change or new game is required to inspect an existing recording.

## Display contract

When selected in A/B scope, saved prior sightings appear as dashed hollow amber
boxes, labelled LAST SEEN plus age and EXPIRES plus phase. They retain their last
observed coordinates; they are not normal unit sprites, live cohesion bars,
sensors or orders. Current contacts continue through the existing renderer.
The three-phase display lifetime is fictional, explicit and unrelated to real
sensor performance. At age3 the marker disappears. Missing pieces are never
inferred to be destroyed or to have moved somewhere else.

Referee selection disables and clears Last seen, without invoking own-view
history on referee truth. Switching teams rebuilds from the selected team's
admitted view; there is no shared identity/history store. Production and living/
detected counts continue to use current units only. Renderer calls and view data
are unchanged when the option is off. A phase edit cannot be overwritten by
animation while focused; Go validates0..72 and pauses display at that phase.

## Qualification boundaries

Seven selected Node cases cover four existing parser/render/cache regressions
and three new display/app cases. They check marker/expiry labels, absence of
unit/sensor drawing for history, default-off behavior, isolated storage, referee
refusal, phase validation and focused editing. Mocked offline fetch failures
exercise actual app fallback to the saved own-view recording, followed by marker
display and exact expiry. This is component evidence, not a disconnected-browser
claim. The previously completed query qualification is not rerun.

A separate saved-public command-trace check compares five phases0/25/26/27/72
with the frozen prior renderer. All default drawing commands match. The selected
public recording has two last-seen markers at25 and26, zero at27. No source
truth, new simulations or private inputs are used to manufacture that fixture.
Both verifiers share the author; no independent approval or RSI claim follows.

Actual online browser scope/appearance and seek/expiry evidence is recorded in
the linked receipt. True disconnected-browser execution remains OPEN: this
timer cannot stop/restart the existing server or use prohibited raw browser
controls. Keep the option experimental/default-off until that gate is separately
qualified. Production lab browser status and regional game-policy retention
remain unrelated gates.

The Python referee/evaluator/web owners, all60 protected history/budget/staging
bindings and the two immutable prior receipts remain intact. Canonical private
packets remain source-stale, with2 reservations/8 retired IDs/zero executions;
no reset, new allocation, model, payment, deployment or publication occurs.
