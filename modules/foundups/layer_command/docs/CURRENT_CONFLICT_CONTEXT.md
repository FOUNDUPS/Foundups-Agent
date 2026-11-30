# Current conflict context for fictional game design

Research/check date: **2026-11-02 JST**. Status: **RESEARCH_CONTEXT / NO_RUNTIME**.
This is a bounded review of public reporting and research concerning Russia's
war against Ukraine, for broad fictional game-design themes. It is not a live
battlefield assessment, an exhaustive review, or a calibrated conflict model.
Publication dates below are distinct from the date the sources were checked.

The evidence supports the importance of observation, changing coverage,
communications dependence, adaptation and resource constraints. It **does not
establish a universal requirement to clear all hostile observers before ground
action**, battlefield omniscience, or a universal assault-success model. A
source describing extensive surveillance does not establish complete coverage,
instant transmission, correct interpretation or uniform conditions everywhere.

No real equipment specification, military inventory, performance statistic,
targeting procedure, force-employment sequence or tactical optimization is
included. Design implications are fictional choices, separate from empirical
findings; they are not rules inferred to govern every real engagement.

## Six-source evidence register

### C01 — IISS: observation is consequential and contested

Source: [The Uninhabited War in Ukraine, chapter three](https://www.iiss.org/globalassets/media-library---content--migration/files/publications---free-files/strategic-dossier/uavs-2026/iiss_ch-3-uavs-isr-deterrence-and-war_032026.pdf).
Publication: **2026-03-25**, confirmed by the
[official publication index](https://www.iiss.org/ja-JP/publications/strategic-dossiers/);
the [launch event](https://www.iiss.org/events/2026/03/uavsisr-deterrence-and-war/)
also took place that day. Checked 2026-11-02. PDF directly readable.

**Evidence:** The chapter describes observation's growing importance,
communications contestation and continuing adaptation. It explicitly cautions
that public evidence is partial and selective and that widely circulated footage
can distort assessments. **Limit:** a theatre-specific research account, not
complete contemporaneous observation of the conflict. **Design inference:**
coverage should be variable and uncertain, with no globally authoritative player
view. Its findings do not supply game probabilities, prove permanent observation
of every location, or establish a prerequisite of eliminating every observer.

### C02 — IISS: collecting data differs from receiving usable information

Source: [Dossier introduction, chapter one](https://www.iiss.org/globalassets/media-library---content--migration/files/publications---free-files/strategic-dossier/uavs-2026/iiss_ch-1-uavs-isr-deterrence-and-war_032026.pdf),
especially printed page 9. Publication: **2026-03-25**, same dossier and date
evidence as C01. Checked 2026-11-02. PDF directly readable.

**Evidence:** The introduction distinguishes collection, processing,
interpretation and dissemination. These are stages rather than one instantaneous
event. **Limit:** this is conceptual research, not a measurement of Ukrainian or
Russian report delays. It provides no defensible numerical report-age settings
for this game. **Design inference:** distinguish an observation's original time
from its delivery time and present both to the commander. A report may arrive
after its contents have become stale without being incorrectly recorded.

### C03 — IISS: resources and production have constraints

Source: [Attrition and adaptation: Ukraine's evolving war effort](https://www.iiss.org/ar-BH/online-analysis/military-balance/2026/04/attrition-and-adaptation-ukraines-evolving-war-effort/).
Public-page date: **2026-04-07**; the page identifies first publication on
Military Balance+ as **2026-04-02**. Checked 2026-11-02. Substantive indexed text
and date metadata were available; direct HTML extraction was script-only.

**Evidence:** The analysis describes recruitment, material support, delivery
interruptions and difficulty scaling production as constraints. Innovation and
equipment availability are separate issues. **Limit:** this is a dated analytical
snapshot, not an independently verified present inventory or a forecast of
support. **Design inference:** finite match reserves, repair materials and
separately defined replacement opportunities can make support consequential.
Their quantities and rules must be invented and playtested rather than
represented as a reconstruction of either side's resources.

### C04 — Associated Press: adaptation and maintenance coexist

Source: [How Ukraine's front line became a laboratory for drone innovation](https://apnews.com/article/e9de7db6437d3cbb428a6bacac326fb3),
also [syndicated by WTOP](https://wtop.com/russia-ukraine-war-news/2026/03/how-ukraines-front-line-became-a-laboratory-for-drone-innovation/).
Publication: **2026-03-22**. Checked 2026-11-02. Substantive indexed AP/WTOP text
was available; direct page opens were unavailable/restricted.

**Evidence:** AP describes feedback between users and makers, continuing
adaptation by both sides, limited resources and efforts to preserve and repair
equipment. **Limit:** reporting from selected people and locations is not a
representative sample, comprehensive inventory or independent performance test.
**Design inference:** maintenance and finite repair opportunity can have value
alongside replacement and invention. Scenario assumptions may change between
versioned experiments; a dated success story should not become an invariant
that one game role always defeats another.

### C05 — Associated Press: communications availability has dependencies

Source: [Presidential adviser says Ukraine is in talks to lift speed limit on military satellite network](https://apnews.com/article/385eb944f6c34990bdf21f624416b820),
also [syndicated by ABC News](https://abcnews.com/International/wireStory/presidential-adviser-ukraine-talks-lift-speed-limit-military-137331428).
Publication: **2026-10-16**. Checked 2026-11-02. Substantive indexed article text
was available; direct opens failed, including a 404 from the syndicated URL.

**Evidence:** AP reports a Ukrainian official's account of restrictions and
outages affecting a communications service managed by external providers.
Responsibility and the official's interpretation remain attributed rather than
independently established. **Limit:** an interview-based report is not an
instrumented network audit; the restrictions' continuing status was not
established by this review. **Design inference:** communications availability can
vary independently of whether a sensor exists. Use an abstract service state,
without reproducing technical settings or predicting real effects.

### C06 — NATO: extensive observation does not remove uncertainty

Source: [Drones - Lessons from Ukraine, official transcript](https://www.nato.int/en/multimedia/multimedia/videos/2025/10/03/drones-lessons-from-ukraine).
Displayed publication date: **2025-11-03**. The URL contains an October date;
that is not the displayed publication date. Checked 2026-11-02. Transcript and
publication metadata directly readable.

**Evidence:** A former Ukrainian operator describes pervasive observation and
uncertainty, while NATO describes continuing lessons-learning work. **Limit:**
this is official communications featuring individual testimony, not a
statistical survey of coverage. Broad language about constant observation must
not be treated as proof that every location is continuously visible or every
participant has the same knowledge. **Design inference:** the command view can
communicate persistent uncertainty even when many observations exist; more
sensors should not silently grant perfect knowledge.

## Fictional design implications

Treat realism here as friction and uncertainty, not a claim that the game can
reproduce or predict the conflict. These are separate design dimensions:

| Dimension | Proposed game distinction | Truth boundary |
|---|---|---|
| World state | Referee-owned current positions and conditions | Hidden from the commander except through permitted observations |
| Observation | What a source observed at an identified game turn | A past observation is not automatically current truth |
| Report arrival | When the command view receives that observation | Collection and receipt may be different turns |
| Coverage | Which sources can currently produce permitted observations | Unknown areas are neither automatically empty nor confirmed occupied |
| Communications | Whether a report/order channel is available | Availability is distinct from sensor presence and report quality |
| Inventory | Finite match reserves and explicit repair/replacement rules | Game quantities are fictional and do not represent real stocks |

A candidate report record can carry `observed_turn`, `received_turn`, `source_id`
and a deliberately simple information-quality category. Display its age and
origin. Never refresh a stale contact using hidden movement or destruction.
Missing reports must remain missing information rather than proof that a region
has become safe. Delayed orders likewise need explicit game semantics.

A formation-oriented command view can display intentions and received reports
over a belief map while the referee retains exact internal state. This is a
presentation hypothesis, not an evidence-backed prediction of player enjoyment.
It must be tested separately from whether an AI policy wins matches.

Ground movement remains legal under contested observation. Information
advantage changes what a player knows; it does not grant automatic victory or
create an all-observers-cleared permission switch. No universal assault-success
formula follows from this review. Existing rules and any proposed expansions
must retain explicit versioning and independent gameplay tests.

## Freshness, retrieval and remaining limits

The most recent selected report was published on 2026-10-16. The review does not
claim uninterrupted monitoring through 2026-11-02, uniform conditions across the
front, or complete access to either side's information. Official statements,
interviews, research interpretation and independent reporting are different
evidence types. Selected footage and public statements can overrepresent visible
successes; apparent detail should not be mistaken for representative data.

Directly readable PDFs/transcripts and substantive search-index extracts are
identified above rather than being presented as identical retrieval. Indexed
text can lag a live article; inaccessible pages were not treated as freshly
re-read full pages. Publication date is not a guarantee that every observation
described occurred on that day. No private, live sensor or classified source was
consulted, and no numerical game calibration was derived from these sources.

Repository grounding used the existing source-bound lexical bundle after the
recorded semantic-authority mismatch, with the exact `layer_command` module hint
and current contracts. It reported `bundle_ok=true`, `freshness=UNKNOWN`,
`index_gap_detected=true`, `workspace_head` at
`5bdb85da0116302b2f05d9d4e9dfa786cd32b582`. Current README, interface, roadmap,
game design, architecture and validation receipt were read directly. Narrowing
to these exact artifacts reduced unrelated economic-simulator search noise;
this local evidence is not accepted semantic-generation freshness.

This context note changes no runtime, ruleset, dependency, API access, model
configuration or deployment. [Game design](GAME_DESIGN.md) and
[architecture](ARCHITECTURE.md) remain separately versioned design artifacts.
