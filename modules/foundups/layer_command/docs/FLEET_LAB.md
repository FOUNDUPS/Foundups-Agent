# Fleet Lab

2026-11-10 JST. Open [Fleet Lab](http://localhost:8770/frontend/fleet/) for
a local two-player match. Select **Replay demo** to compare the scripted
dispatch plans. **Layer Command** opens the regional coach game.
The regional header and the Fleet Lab header both link to
[Enter lab](http://localhost:8770/frontend/fleet/#design).

## Two players and the workshop

Blue and Orange share the browser and take one action each. **Turn-based
board** shows the common map and the active player's own fleet, credits
and last action. The map and workshop disappear at handoff until the next
player selects **Show my board**. This is local screen privacy. Both teams'
state lives in the same browser. Shared tasks and the score are public.
Click a vehicle you control and then a highlighted connected destination.
The buttons below the map show available tasks.
Completing two of the shared relief jobs wins. At turn 24, the higher score
wins and equal scores draw.

Each side starts with 24 credits and earns 3 for each completed relief job.
The left industry yard opens a workshop for 4 credits. Choose **Enter lab**
on your turn to fit a blueprint, then return to the board to build it.
Drag equipment by its grip onto the silhouette or use the adjacent form
controls. The workbench shows filled slots and preserves the previous fit
when a module exceeds capacity. Each team keeps a separate draft per frame.
Fitting equipment is free. A purchase debits the wallet, places the drone
at the depot and passes the turn.

| Frame | Base credits | Optional slots | Game energy | Civilian reference |
| --- | ---: | ---: | ---: | --- |
| FPV-style quad | 4 | 2 | 4 | [DJI Avata 2](https://www.dji.com/avata-2) |
| Utility multirotor | 7 | 4 | 6 | [DJI Agras](https://ag.dji.com/t50) |
| Heavy hover | 10 | 4 | 8 | [DJI FlyCart](https://www.dji.com/flycart-30) |
| Survey wing | 8 | 2 | 9 | [WingtraRAY](https://wingtra.com/ray/) |
| Cargo wing | 11 | 5 | 8 | Fictional relief carrier |

Base quotes include a survey camera on a dedicated mount. Removing it saves
one credit and gives up field surveys. An extra energy cell adds two game
energy for two credits and one slot. The endurance pack adds four game
energy for three credits and one slot. The supply bin carries one relief
pack for two credits and one slot. Each scout bay costs six credits,
occupies two slots and includes one stowed survey drone. A utility frame
fits one bay. The heavy hover and cargo wing fit up to two. Each scout
releases separately. The survey wing accepts energy upgrades and its
camera. Credits, slots and energy are gameplay values. The references
inform the shape and role of each frame.

## Simulation model

The attachment distinguishes mission, vehicle, equipment and control. Fleet
Lab carries that separation into a fictional relief exercise. A chassis
defines eligible routes and an energy budget. Installed modules define
which tasks a vehicle can perform and consume chassis slots. Dispatch
priority selects the order of jobs. All values are game units.

| Element | Implemented experiment |
| --- | --- |
| Tracked rover | Carries one pack along the authored ground route |
| Wheeled chassis | Alternative fitting with a different route and slot rule |
| Aerial carrier | Moves a stowed vehicle with its bay and releases it once |
| Survey drone | Runs the field survey with a survey kit after release |
| Surface vehicle | Delivers the second supply pack along the island route |

The [simulation module](../frontend/fleet/sim.mjs) accepts orders in
`step(state, order)` and returns a new state. `fitVehicle` validates
equipment slots. `runPlan` and `verify` replay an authored fixture.
The browser and Node import the same source. The regional coach game
continues to use its existing referee. Fleet Lab has one scenario, a local
two-player mode, and two scripted dispatch policies for replay.

## Research extensions

Use a component card for each new vehicle. Record the permitted terrain,
equipment slots, mission, task completion, budget and observable failure
state. Compare a specific behavior on a fixed scenario before adding the
next component. Gazebo's SDFormat separates environments, models, sensors
and actuators. JPL's CoSTAR work is a research example of different ground
and aerial platforms working in one exploration team. These sources inform
the component boundaries. Fleet Lab uses abstract routes and game budgets.
[Gazebo SDFormat](https://gazebosim.org/libs/sdformat/) ·
[NASA JPL multi-robot exploration](https://www.jpl.nasa.gov/news/nasa-robots-compete-in-darpas-subterranean-challenge-final/)

Useful extensions include a legged inspection vehicle, a buoy that relays
environmental reports, and an underwater survey vehicle. Each can enter a
fixed civilian mission with a measured delivery, survey or recovery
objective. A later policy worker can propose one typed change against the
same scenario and evaluator.

## WRE comparison

Run the existing WRE research observation path through the Fleet Lab entry
point from the repository root. Use a fresh output directory outside the
repository.

```powershell
& O:/Foundups-Agent/.venv/Scripts/python.exe -B -m modules.foundups.layer_command.src.fleet_experiment --output O:/AgentData/RSI/scratch/fleet-experiment-new
```

The fixed objective is earlier clinic delivery with all three jobs complete
and no additional energy. Survey-first delivered to the clinic on turn 7
and finished the survey on turn 3. Clinic-first delivered on turn 4 and
finished the survey on turn 7. Both ended on turn 10 with 10 energy used.
The result prefers clinic-first for this objective and records the slower
survey as a tradeoff.

The run verified both order traces and wrote one research observation
through the existing PatternMemory owner in an isolated database. Source
hashes, replay files and metrics are saved with the report. This is a
scripted comparison, with zero model calls and no policy promotion.
