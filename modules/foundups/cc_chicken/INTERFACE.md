# Simulation contract

The CLI prints a JSON object containing a demo flag, loose egg count, a care
rotation and the weekly ledger. All counts and costs are nonnegative integers.
Costs use cents. Weekly inventory pools whole eggs and carries remainders.
Host prices round half cents up. Per-carton cost rounds up for display only.
The unrounded route total drives the margin. No orders means no unit cost.
An invalid flock, duplicate coop, empty roster or overbooking raises ValueError.

The manifest identifies the hidden, incubating cc_chicken tenant. Its build
contract is declarative and grants no execution permission. A future Red Dog
adapter may use synthetic inventory and rota summaries only after admission.
AutoPost, WikiTube and proof of benefit are proposed relations, not active hooks.
