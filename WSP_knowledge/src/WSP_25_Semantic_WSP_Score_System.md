[SEMANTIC SCORE: 1.1.2]
[ARCHIVE STATUS: ACTIVE_PARTIFACT]
[ORIGIN: WSP_agentic/APPENDIX_I.md]

# WSP 25 Semantic WSP Score System

## I.0. What the score describes

Use a semantic score to describe patterns in an artifact and the context in
which it was interpreted. Record the artifact, the cues used and the rubric
alongside the score. For example, a reference to another WSP can support a
claim about the document's dependencies. A fluent response can imitate cues
people associate with awareness. Neither observation measures subjective
experience in a model or a person.

[WSP 37](WSP_37_Roadmap_Scoring_System.md) distinguishes this qualitative use
from LLME, which assesses a software module's lifecycle, legacy, maintainability
and ecosystem impact for prioritization. The same three characters can occur
in different records. Read the producing rubric before interpreting them.

## I.1. Triplet notation

### I.1.1. Triplet format

The dotted document form `[X.Y.Z]` keeps the three positions of the compact
code `XYZ`. Preserve leading zeros. Each digit is 0, 1 or 2. The positions are
nondecreasing, **X ≤ Y ≤ Z**.

### I.1.2. Valid semantic states

The complete vocabulary is

```text
000  001  002  011  012  022  111  112  122  222
```

For example, `012` and `022` are valid. `010`, `020` and `021` are invalid
because their last digit is smaller than their middle digit. Earlier prose
reversed the first inequality. The ten listed codes agree with the
[WSP 44 validator](../../modules/infrastructure/wsp_core/src/semantic_state_engine.py).
The hand glyphs encode 0 as ✊, 1 as ✋ and 2 as 🖐️.

### Interpreting each position

WSP 25's earlier document rubric described X in terms of what an artifact
expresses, Y in terms of background WSP material, and Z in terms of wider
significance. These descriptions were qualitative. They supplied no instrument
for inferring an agent's inner state.

[WSP 44](WSP_44_Semantic_State_Engine_Protocol.md) uses a different axis
vocabulary. Its Python arguments are `consciousness`, `agency` and
`entanglement`, in that order. Those names remain part of its calling interface.
For Studio comments the middle digit describes which interaction succeeded.
For a WSP 25 document the middle position refers to background WSP context.
For example, a Studio `012` alone tells a reviewer nothing about citations in a
Markdown document. The shared encoding supplies no conversion between rubrics.

## I.2. Using the score

- For a document, cite the text and explain the qualitative assessment. Retain
  the original score and rubric when interpreting a historical artifact.
- For an interaction, use the producing component's reason or action flags.
  WSP 44 specifies the difference between validating a code, normalizing
  numeric inputs and checking a transition.
- For an engineering queue, use the module evidence and scoring procedure in
  WSP 37. [WSP 26 §6.1](WSP_26_FoundUPS_DAE_Tokenization.md#61-the-three-participant-types-0-1-2)
  separately records a participant's type and activity as two digits. Neither
  a three-digit score nor a two-digit participation code grants access.

[WSP 43](WSP_43_Agentic_Emergence_Protocol.md) records its deprecation into
WSP 25. [WSP 36](WSP_36_Agentic_Core.md) preserves the original recursion and
tone examples as research history.
