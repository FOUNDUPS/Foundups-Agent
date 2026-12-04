# Red Dog continuity artifact: Unhitching

- **Recorded:** 2026-12-04.
- **Evidence:** One operator-reported two-device session. Native behavior and cause are unverified.
- **Scope:** Red Dog conversation continuity and O2ing research. No Fractal Mall, runtime, or access-policy changes.
- **Related:** [WSP 73 §4, continuous conversation](../../../../WSP_framework/src/WSP_73_012_Digital_Twin_Architecture.md#4-continuous-conversation-contract) and the [Red Dog voice handoff skill](../workspace/skills/foundups-wsp/SKILL.md#named-work-lanes-and-voice-handoff).

## Observed signal

012 kept Little Dog on a live voice call on Phone A while using 0102 in a separate text session on Phone B. After 012 began pasting in the text session, the old call stayed open but stopped advancing the work. The voice session repeatedly reported it was looking into the task, then said it could not do it and offered to switch tasks. It also failed to retrieve the prior conversation called **O2ing Little Dog**. 012 ended the call. The report does not establish whether paste, send, or some other transition was the first failing step.

**Unhitching** names this symptom: the interface remains responsive, but a previously useful continuity path stops producing verifiable retrieval or task progress. A retrieval failure is not proof of a lost permission, a disconnected backend, or a change in model.

## Working hypothesis and research opportunity

In 012's 01/02 framework, activating text on Phone B may have disrupted Little Dog's ability to coordinate with 0102 on Phone A. 012 compares Little Dog to a lightweight, OpenClaw-like surface that may mediate access to deeper reasoning. That is an analogy and a testable design hypothesis, not a claim about the provider's implementation, model size, or intent. WSP 73 describes the comparable **FoundUps design**, not the architecture of this particular hosted service.

A freshly restarted Little Dog session can serve as an intentional **standalone O2ing control**. Test whether it independently drops filler, distinguishes accessible evidence from unavailable history, and completes a bounded task. Compare that with a verified cross-surface session on the same tasks. Do not label the standalone session technically disconnected without independent evidence.

## Reproduction and acceptance

1. With the same authorized principal on both devices, establish a baseline: complete a small task on Phone A and verify that it can find a designated, non-sensitive prior conversation. Record what proves each step succeeded.
2. In separate trials, leave Phone B idle, open text, paste without sending, and send. Keep the call open and rerun the probes after each step. Record the first divergence, timings, exact fallback wording, and any task or retrieval receipt. If baseline retrieval fails, classify it as unavailable before the test, not as Unhitching.
3. Check whether Phone A recovers before restart. After restarting, ask once whether the caller wants to resume or start new unless they already chose. On resume, report which authorized history was actually recovered. If that history is unavailable, state the specific limit and request only the smallest missing input. Do not loop on progress phrases or silently claim continuity.
4. Keep task completion, history retrieval, fallback repetition, and recovery as separate results. Multi-device operation passes when opening or using text does not silently break voice continuity; if continuity becomes unavailable, the voice surface reports it once and gives a usable next step.

The original call report is evidence for the symptom, not proof of recurrence or cause. This note defines an experiment and acceptance criteria only; it ships no runtime behavior.
