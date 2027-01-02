# SEO Optimizer — Public Interface (`WSP 11`)

## `modules.ai_intelligence.seo_optimizer.src`

- `verify_seo_wasm_artifact(wasm_path=None) -> dict`
  - Fail-closed SHA-256 and zero-host-import verification of `wasm/seo_kernel.wasm`.
- `score_video_seo_copy(title, description, *, content_type="short", has_ask_grounding=False, topic_aligned=True, backend="auto") -> dict`
  - Returns `{tier, issue_mask, score_bp, score_pct, title_hashtags, desc_hashtags, chapters}`.
- `evaluate_autoresearch_lift(elapsed_sec, views_before, age_days_x100_before, views_now, *, backend="auto") -> tuple[int, int, int, int]`
  - Returns `(verdict_code, window_mask, velocity_ratio_bp, positive_delta)`.
- `compute_reschedule_priority(views, cutoff_views, age_days_x100, seo_score_bp, blocked_flag, *, backend="auto") -> int`
  - Deterministic WSP 15 reschedule urgency score (`0` = ineligible/protected/cooldown).
- `channel_effective_pipe_target(channel_key, base_target, channel_config=None) -> int`
  - Resolves per-channel scheduling horizon floor (e.g. `antifafm` -> `48`).
- `SEOAutoResearchLedger(channel_key, *, base_dir=None)`
  - `record_intervention(...) -> dict`
  - `evaluate_checkpoints(rows, *, now_ts=None) -> dict`
  - `is_in_cooldown(video_id, *, now_ts=None, cooldown_hours=None) -> bool`
- `await ensure_unlisted_ask_seo_before_schedule(scheduler, *, video_id, original_title, original_description, content_type="short", base_dir=None) -> bool`
- `await run_zero_unlisted_seo_reschedule_pass(scheduler, *, max_candidates=2, base_dir=None, stop_event=None) -> dict`
