# WSP 44: Semantic State Engine Protocol

**Status** Active. The [state engine](../../modules/infrastructure/wsp_core/src/semantic_state_engine.py)
validates a three-character code, maps it to a name and emoji, and optionally
records transitions. The caller supplies the digits. The engine does not read
a model or a person's mental state.

## Core principles

A code represents three ordered digits A, B and C in `0..2`, with
**A ≤ B ≤ C**. These are the ten accepted codes and their digit-wise glyphs.

| Code | Glyphs | Code | Glyphs |
| --- | --- | --- | --- |
| `000` | ✊✊✊ | `022` | ✊🖐️🖐️ |
| `001` | ✊✊✋ | `111` | ✋✋✋ |
| `002` | ✊✊🖐️ | `112` | ✋✋🖐️ |
| `011` | ✊✋✋ | `122` | ✋🖐️🖐️ |
| `012` | ✊✋🖐️ | `222` | 🖐️🖐️🖐️ |

Keep codes as strings. `validate_state("012")` succeeds. `"010"`, `"020"`
and `"021"` fail strict validation. A caller that already has a stored code
can validate it or use `get_state_info(code)` for display.

### State transition rules

| Operation | What the engine actually checks or changes |
| --- | --- |
| `validate_state(code)` | Checks the exact code against the table and ordering rule. |
| `state_from_digits(A, B, C)` | Checks the three numeric inputs, raises B to at least A and C to at least the resulting B, and returns the code, name and glyphs. For example, inputs `(0, 1, 0)` produce `011`. This calculation is independent of transition history. |
| `transition(target)` | Requires a valid target. Each position may change by at most one in either direction. Several positions can change in the same step. From `000`, `111` succeeds and `222` fails. |
| `auto_advance()` | Advances one position along a fixed path. Starting at `000`, the path is `001 → 002 → 012 → 022 → 122 → 222`. Advancing again raises `MaxStateError`. |

A successful transition appends the previous code to the instance's history.
Supplying `log_path` also writes a UTC timestamp, the previous code and glyphs,
and the new code and glyphs to that path.

```python
from modules.infrastructure.wsp_core.src.semantic_state_engine import SemanticStateEngine

engine = SemanticStateEngine("000")
engine.transition("111")
assert engine.state_history == ["000"]
assert SemanticStateEngine.state_from_digits(0, 1, 0).code == "011"
assert SemanticStateEngine.visualize_state("012") == "012 = ✊✋🖐️"
```

## What a Studio comment score describes

The [Studio scoring method](../../modules/communication/video_comments/skillz/tars_like_heart_reply/comment_engagement_dae.py)
uses six boolean inputs. These describe a reply path, available history and
action results. This table describes that method. Another caller must document
its own inputs. A recorded row may omit a score. The helper by itself
does not establish that a given engagement ran it.

| Position | Source in the Studio method |
| --- | --- |
| A | Starts at 0. Using the intelligent reply path sets it to 1 without history or 2 with history. It is capped at B. |
| B | 2 for a successful reply, 1 for a successful like or heart alone, 0 when none succeeded. |
| C | The greater of B and the number of available history sources (Studio and live chat, from 0 to 2). |

For example, a like with both histories available and no intelligent reply
scores `012`. A successful intelligent reply with one history source scores
`222`. These are reproducible contextual patterns. Neither score establishes
what a reply meant, its quality, or anyone's subjective experience. A reviewer
can assess the text separately.

The [session rater](../../modules/communication/video_comments/skillz/tars_like_heart_reply/rate_session.py)
reads `semantic_state`, falling back to `semantic_state_intent` for older or
intent-only rows. It accepts a separate human rating. The
[feedback store](../../modules/communication/video_comments/src/engagement_feedback_store.py)
keeps the two codes as text. A planned action can supply an intent code.
Confirm an action's own result before reporting success.

## Compatibility and related protocols

- Existing keywords and nested digit keys are spelled `consciousness`,
  `agency` and `entanglement`. Some returned names also use historical wording.
  Consumers that display them should explain the observed input or event.
  Preserve existing records and the ten code-to-emoji bindings. Any API or
  display migration belongs with WSP core and its consumers.
- [WSP 25](WSP_25_Semantic_WSP_Score_System.md) describes a qualitative
  document rubric. Its background-material axis differs from Studio's action
  axis. Carry the producer and rubric when comparing records.
- [WSP 37](WSP_37_Roadmap_Scoring_System.md) owns module-priority scoring.
  [WSP 26](WSP_26_FoundUPS_DAE_Tokenization.md) uses two digits for participant
  type and activity. Permissions are decided by the relevant authorization
  owner. WSP 44 defines no mapping to Mall guest, member or team access.

## Revision history

| Version | Revision Marker | Changes                     
|---------|------------------|----------------------------
| 1.0.0   | R1               | Initial Protocol Release
| 1.1.0   | R2               | Added harmonic lock requirement for 122 state
| 1.2.0   | R3               | Integrated WSP 38/39 dependency checks
| 2.0.0   | R4               | Emoji-enhanced states added 
| 2.1.0   | R5               | State dashboard integration 
| 2.2.0   | R6               | Emoji validation tests added
| 2.3.0 | R7 | Document the implemented validator, Studio inputs, transition rule and historical field names. |
