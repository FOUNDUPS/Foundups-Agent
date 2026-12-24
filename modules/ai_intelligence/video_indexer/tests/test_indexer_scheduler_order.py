"""Scheduling and its handoff precede routine indexing and comments.

The numbered phase labels are stable for readers of historic logs.
Runtime order and uncertain saves are covered by test_browser_loop_phase2_indexing.
"""

from pathlib import Path


def _dae_source() -> str:
    # Resolve relative to this test file so it works in any worktree.
    repo_root = Path(__file__).resolve().parents[4]
    dae = (
        repo_root
        / "modules"
        / "communication"
        / "livechat"
        / "src"
        / "auto_moderator_dae.py"
    )
    return dae.read_text(encoding="utf-8", errors="ignore")


def test_schedule_then_index_then_comments_order():
    loop = _dae_source().split("async def _browser_engagement_loop", 1)[1]
    scheduling = loop.index("PHASE 3: SHORTS SCHEDULING")
    indexing = loop.index("PHASE 2: VIDEO INDEXING")
    comments = loop.index("PHASE 1: COMMENT ENGAGEMENT")
    assert scheduling < indexing < comments


def test_scheduling_handoff_precedes_routine_indexing():
    loop = _dae_source().split("async def _browser_engagement_loop", 1)[1]
    scheduling = loop.index("run_multi_channel_scheduler, browser=browser_name")
    handoff = loop.index("results.get('operator_handoff_required')", scheduling)
    indexing = loop.index("await run_video_indexing_cycle(browser=browser_name)")
    assert scheduling < handoff < indexing
