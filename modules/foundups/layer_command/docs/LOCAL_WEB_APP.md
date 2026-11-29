# Layer Command local game PWA

2026-11-05 current app: /frontend/region/ (also the root default) is the
[regional RTS prototype](REGIONAL_PROTOTYPE.md): squads, three contested districts,
rear support and timed production. Both local Qwen candidate plans execute from
own observations. Public regional sessions cap at16 matches and have a separate
offline cache. [Regional receipt](REGIONAL_RECEIPT_20261105.json) owns current checks.
The remainder records the earlier /frontend/game/ arena component, now retained
as a legacy fixture rather than the product target.

The earlier arena app is a simple top-down pixel spectator game. Blue and orange
teams are visible together, with pixel tanks, rovers, scout drones, support units,
health bars, damage flashes, scores, pause and speed controls. Matches advance
automatically. Research information sits behind Details.

Run scripts/start_local_game.cmd, or from the checkout root:

    O:/Foundups-Agent/.venv/Scripts/python.exe -B -m modules.foundups.layer_command.src.local_web --port 8768

The legacy arena remains at /frontend/game/. **Pause** stops playback;
**Next match** changes the reference opponent. Hiding the tab pauses playback.
The local service runs until stopped; console launches use Ctrl+C.

The older research dashboard remains at /frontend/replay/?live=1 and retains
its Faction A projection, detailed controls and match export. The Earth atlas
is also available from Details.

## How it runs

The PWA is the display. A loopback Python service reuses the existing referee,
experiment controller and verified replay exporter. It reads the retained policy
from source-bound completed research history, then plays it against the fixed
reference league. Showcase matches have their own public string-seed namespace
and outside-repository traces. Each service session is bounded to64 showcases.
Showcases do not select a new policy, consume fresh research seeds or invoke a
model. They are counted separately from the scientific campaign results.

The existing local research loop uses Qwen through LM Studio to propose and
critique strategies. Its fixed evaluator retains qualified improvements. It
runs separately from browser playback; closing the browser does not cancel an
already running research epoch. Local AI inference needs the PC/model service.
This remains strategy search with fixed model weights.

After one successful load, the service worker retains the app shell and the
browser saves the latest spectator match. With the local server stopped, reload
still opens the PWA and plays that saved match. Status explicitly says offline;
new matches and live research updates require the local service. The browser's
Install action appears where supported. Native OS installation is not a tested
claim. This is the current small normalized arena; factory/campaign/Earth combat
integration remains on the existing roadmap.

## Boundaries and checks

Only127.0.0.1 is bound. The pixel app explicitly requests a public-showcase
referee projection so the human spectator sees both teams, including wrecks.
Agent policies still receive their own limited observations. The legacy API
continues to return only Faction A's view with no hidden-state fingerprint.
No API serves research test games, seeds, prompts, raw orders or source paths.
Match creation requires same-origin bounded JSON. Static serving
uses an asset allowlist. The service worker excludes API requests and preserves
the atlas cache. Research sources, incumbent history and all paid ledgers remain
owned by their existing adapters. There is no cloud fallback or new allocation.

Four Python cases check actual referee/projection/privacy, finite sessions,
unavailable/escaped history, local-origin controls and file-serving boundaries.
Two Node cases check offline asset completeness/API bypass/cache isolation.
Browser verification covered continuous transition across three matches,
pause and genuine offline reload/playback after stopping the service.
[Execution receipt](LOCAL_WEB_RECEIPT_20261105.json) records exact checks and limits.

The later [pixel-game receipt](PIXEL_GAME_RECEIPT_20261105.json) records the new
both-team rendering, default spectator endpoints, automatic match progression
and genuine offline pixel playback. Frozen referee/campaign/model sources stay
unchanged. Motion is animated from verified turn-based games. Empty static tails
fast-forward only when no future unit, score, material or event data changes.
This is the simple demonstration game; factory building and the Earth campaign
remain future layers.
