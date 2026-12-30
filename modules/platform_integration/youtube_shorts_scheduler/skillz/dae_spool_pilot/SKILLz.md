---
name: dae_spool_pilot
description: WSP 15 MPS goal-pivoting spooler, Memex continuity reader, 6h-12h complete-channel timeout manager, and 6-process YouTube DAE verification schema.
version: 1.0_wsp15_memex_spool
agents: [0102, qwen, gemma]
primary_agent: 0102
intent_type: ORCHESTRATION
promotion_state: production
pattern_fidelity_threshold: 0.90
category: workflow
evals: []
---
# `dae_spool_pilot` — YouTube DAE WSP 15 Spooling & Memex Continuity Skill

## Purpose

Drives the YouTube DAE as a low-complexity, goal-pivoting spool across existing
owners (`ScheduleTracker`, `VideoIndexStore`, `studio_ask_seo`, `studio_stall`,
`automation_gates`) without hardcoding channel rosters or view thresholds.

Once a channel reaches one goal, the spooler pivots to the next question rated
under **WSP 15 MPS** (`Complexity + Importance + Deferability + Impact`, `P0..P4`):

1. **DAEmon Watchdog (`P0`)**: Rectify safe Studio stalls (`Oops` Brand-Account mismatch, clean `/videos/upload` catalog) while preserving any active `012` draft.
2. **Schedule Refill (`P0`, `MPS=17`)**: *"Are `>= 20` posts scheduled? Where are they scheduled to, and where do I pick up from in Memex?"*
3. **Scheduled Indexing (`P1`, `MPS=15`)**: *"Are all currently scheduled videos Ask-Studio indexed?"*
4. **Commenting Probe (`P1`, `MPS=14`)**: *"Are there unanswered comments, and is the comment quality gate open?"*
5. **Title & Description Optimization (`P1`, `MPS=14`)**: *"Are video titles, descriptions, and `0:00` chapters optimized via Ask Studio?"*
6. **Unlisted Pre-Optimization (`P1`, `MPS=13`)**: *"Once `>= 20` scheduled is met, pre-index and pre-optimize still-Unlisted videos for future scheduling."*
7. **Complete-Channel Timeout (`P4`, `MPS=4`)**: *"If a channel (e.g. `Us Story Time`, `HornetHunter.com`) has everything done, place it on a 6h–12h timeout."*

## Supported Actions (`executor.py:execute_skill`)

- `verify_processes`: Runs all 6 process verification schemas (`daemon_watchdog`, `commenting_probe`, `scheduling_memex`, `scheduled_indexing`, `ask_studio_title_desc_seo`, `wsp15_spool_and_timeout`).
- `refresh_memex`: Refreshes and persists `memory/youtube_dae_memex.json` across all registered channels.
- `next_question`: Returns a channel's highest-MPS next spool question, target skill, and Memex pickup slot.
- `scheduled_unindexed`: Lists currently scheduled video IDs lacking an Ask Studio index so Phase 2 indexes scheduled posts first.
- `check_timeout`: Returns whether a completed channel is currently inside its 6h–12h quiet timeout.
