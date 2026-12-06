# Pure priority-change admission

The next queued local task is implemented as
priority_microchange.validate_priority_microchange(prior, candidate). It reuses
the frozen commander grammar, requires one adjacent role_order swap and holds
all other policy fields fixed. It returns detached canonical data without
changing its inputs. It has no model, filesystem, budget or promotion effects.

Resident Qwen3.5-4B generated the initial code and one bounded correction through
the existing LMStudioBackend. Initial code failed the independent oracle:
30 failed, 4 passed. It counted cross-position mismatches incorrectly and failed
to validate the parent. Those source/response/failure records remain intact.
The local worker received measured failures and corrected the implementation.
Only a module docstring and whitespace normalization were added when applying
the repaired implementation. No manual semantic rewrite was used.

The independent oracle was saved before reading the worker implementation.
It exercises the complete 24-by-24 permutation graph: 72 admitted adjacent swaps
and 504 rejected alternatives. It also checks other-field edits, malformed
inputs, input nonmutation and nested return-data independence. All 34 oracle
tests pass. Both sets of model-generated tests remain quarantined: imports and
fixtures were invalid or tested a different transformation. They are not
counted as passing validation.
The full game/FoundUp registry regression reports 376 passed and 179 subtests,
with two existing config warnings. Canonical test registry1837 is current.

Two actual local generations reported 3,469 tokens. No cloud inference or paid
invocation occurred; the existing paid ledger remains 8/12 used, 4 remaining.
No new policy trial games or improvement claims are introduced. Existing game,
source-bound trial history, retired seeds and incumbent lineage are unchanged.
The [receipt](PRIORITY_ADMISSION_RECEIPT_20261103.json) binds model requests,
responses, initial failure, corrected source, independent oracle and final checks.

This completes the isolated adapter layer. Automatic second-skill selection,
immutable priority derivation, its independent verifier branch and numeric
review integration remain the next bounded runner layer. The scout-only CLI
and protected production admission remain unchanged.
