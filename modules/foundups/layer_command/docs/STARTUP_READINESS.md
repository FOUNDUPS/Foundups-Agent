# Regional startup-readiness guard

2026-11-06 JST. Local correction to the existing app, normal and opt-in lab.
[Receipt](STARTUP_READINESS_RECEIPT_20261106.json). The
[caption review](HISTORY_LABELS.md) observed an early perspective choice being
overwritten by initial Blue installation while no recording was ready.

Initial HTML disables playback, new-match, perspective, speed and lab controls.
The existing app now owns a small readiness flag and one control-state function.
Readiness becomes true only after an accepted recording is installed and its
first paint succeeds. A successful status response alone is insufficient.
Busy/online status still separately controls new-match availability.

Before readiness, synthetic click/change handlers cannot start playback, seek,
request a new match or issue a perspective fetch. A programmatic premature
perspective change returns to the known/default selection. Normal native input
cannot choose a disabled control. Once ready, the requested own/referee view
works normally. Referee selection still clears/disables last-seen history.

The existing bounded first-match bootstrap remains available to initialization
when an online service has no saved match. No new endpoint, retry loop or
inference transport is introduced. A failed/invalid load cannot become ready
through later status polling. An admitted offline saved view unlocks playback
and its own-view controls while New match remains unavailable. Storage keys,
parser, scope and current-contact behavior remain unchanged.

## Evidence boundaries

Ten selected Node cases pass: seven new startup cases and three relevant
cache/lab regressions. Deferred status and recording responses test unavailable
controls, guarded early events and post-ready selection in normal/lab modes.
Other cases check failed startup followed by online status, invalid data with
preserved error/disabled state, and offline saved Orange playback in both modes.
The invalid-load case exercises the existing bootstrap against a mocked failed
new-match request; it creates no real match or model call.

A separate HTML parser verifies all seven initial disabled controls. Source
digests preserve the full view/history/layout owner, three Python owners and
all60 protected history/budget/staging bindings. No completed query/layout or
policy qualification is rerun. Actual existing HTTP browser checks verify the
first enabled Referee selection after reload and Orange selection in the lab
remain selected. Artificial network delays/failures are component tests, not
claims of network fault injection into the live browser.

No server/model launch or restart, provider call, private execution, allocation,
publication or deployment. All checks share the author; independent reviewer,
repository completion, real disconnected-browser history promotion and RSI
transfer remain OPEN. The game referee and controllers are unchanged.
