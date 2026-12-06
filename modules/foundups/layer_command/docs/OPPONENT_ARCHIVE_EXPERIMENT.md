# Bounded opponent archive across local epochs

Status: SPECIFIED_NOT_IMPLEMENTED, staged after healthy scheduled epoch003.
The fixed game/referee and running policy engine remain unchanged.

Evidence: epoch003 inherited the retained incumbent, but its initial active
opponent archive was empty. All four challengers changed accepted actions and
failed training; no replacement was earned. Parent policy artifacts remain
source-bound evidence, but the next league loses those active opponents at an
epoch boundary. This is a continuity limitation, not evidence that carrying an
archive will improve strategy. [Run evidence](SCHEDULED_LOCAL_EPOCH003_20261103.json).

Propose one contract change in the existing campaign owner: initialize the new
local epoch's archive from its already validated parent's checkpoint archive,
bounded by league_archive. If that archive is empty, seed one entry from the
proven parent incumbent. Validate policy bytes, canonical IDs and unique policy
digests; retain fixed reference opponents and the existing selection thresholds.
The existing history export binds the exact parent checkpoint, so evaluate reuse
of that binding before introducing another history format or storage owner.
Never add losing proposals as accepted policies or mutate an old checkpoint.

The new contract must record inherited archive provenance/digest. A source
change starts a new qualified local lane; all current source snapshots, retired
seeds, paid ledgers and incumbent lineage remain immutable.

Acceptance tests must independently derive the first league; check duplicate
digests/IDs, cap trimming, malformed policies, wrong parent/source bindings,
empty-parent bootstrap and detached copies. Prove completed old lanes stay
unchanged. Compare the changed league only on new declared public development
seeds, with paired sides and zero provider calls for the fixture tests. Do not
compare gains across different opponent mixtures as though the objective stayed
identical. This plan grants no execution, paid, factory or production admission.
