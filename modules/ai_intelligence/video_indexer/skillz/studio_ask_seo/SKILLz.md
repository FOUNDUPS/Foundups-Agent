---
name: studio_ask_seo
description: Audit YouTube Shorts and Long-Form Video titles and descriptions for discovery/SEO quality, generate channel- and RSI-cohort-aware Ask Studio prompts, compose above-the-fold search copy, 0:00 chapters, winning hashtags, and select topic-matched Long-Form Related Videos for Shorts.
version: 1.0.0_prototype
author: 0102
agents: [gemini, qwen, gemma]
primary_agent: qwen
dependencies: [studio_ask_indexer, ask_answer, copy_review, index_weave]
domain: video_indexing
intent_type: GENERATION
promotion_state: prototype
category: capability-uplift
evals: []
action_ids:
  - video_index.studio_ask_seo.audit
  - video_index.studio_ask_seo.build_prompt
  - video_index.studio_ask_seo.compose_copy
  - video_index.studio_ask_seo.select_related
  - video_index.studio_ask_seo.ask_title_desc_question
  - video_index.studio_ask_seo.build_channel_public_prompt
  - video_index.studio_ask_seo.stage_hashtag_append_draft
  - video_index.studio_ask_seo.normalize_studio_insights
  - video_index.studio_ask_seo.validate_ask_clip_proposals
  - video_index.studio_ask_seo.run_uitars_8step_workflow
---
# Studio Ask SEO Audit & Copy Enhancement SKILLz

Separates factual video indexing (`transcript_ask`) from editorial/discovery SEO
auditing, Title + Description + Chapter enhancement, and Shorts Related-Video
cross-linking across Shorts (`short`) and Long-Form Videos (`upload`).

## Two-Mode Execution Contract (WSP 77 / WSP 84 / WSP 97)

1. **Unified First-Pass Mode (Unindexed Video)**:
   - When Ask Studio is opened on `/video/<id>/edit` to index a clip,
     `StudioAskIndexer._build_video_prompt` requests factual `topics` and
     `0:00`-anchored `segments` **plus** an SEO-audited `suggested_title`
     (`<= 100` chars, search + curiosity hook, no raw date/filename) and
     above-the-fold `viewer_description` (natural search keywords in the first
     160 characters). Zero extra browser turn required.
2. **Dedicated SEO Audit, Copy Enhancement & Related-Video Mode**:
   - `audit_video_seo` evaluates current `title` and `description` against the
     bound Ask Studio index and format (`short` vs `upload`):
     - `seo_title_filename_or_stub`: raw camera/export filename (`IMG_`, `VID_`,
       `clip_`, `stream_`, bare tags, or `< 18` non-hashtag chars).
     - `seo_title_weak_topic_alignment`: non-music video sharing zero content
       tokens with Ask Studio `topics`.
     - `seo_description_thin`: human body above `[Ask Studio video index ...]`
       has `< 60` non-hashtag, non-URL characters.
     - `seo_chapters_missing`: Long-Form Video (`upload`) has `>= 2` verified
       `0:00`-anchored `segments` in its Ask index but no `0:00` chapter block
       in the human description.
     - `seo_creation_fields_missing`: legacy index artifact lacks
       `suggested_title` or `viewer_description`, preparing one fresh Ask
       Studio SEO prompt (`build_seo_ask_prompt`) enriched with channel voice
       and `_rsi_view_cohort.json` winning topics.
   - `compose_seo_copy` upgrades weak/RSI titles, enriches thin descriptions,
     synthesizes `0:00` YouTube chapters for Long-Form `upload` videos, and
     preserves all authored links (`https://...`).
   - `select_related_longform_video` matches Shorts (`short`) to same-channel
     Long-Form Videos (`upload` / `>= 180s` highlights) by verified topic/title
     overlap (fail-closed: never links to self, other Shorts, or zero-overlap
     videos).
