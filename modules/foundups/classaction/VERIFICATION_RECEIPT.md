# VERIFICATION RECEIPT — `PLAY-CA-PUBLIC-DOCS-TEAM-20261203` + Slice 1 & 2 (`CA-2510-SHARED-CARD-20261203`, `PLAY-CA-ROOT-ACCEPTANCE-20261203`)

## 2026-12-06 — Shared Mall reconciliation, preview pending

The current shared Mall owns ClassAction navigation, the four pinned documents, the team gate and the Dock. The six public editions are available as data. Their in-player reaction and capture wiring still requires review. Preserve the historical implementation at commit `06539c8679da0e3c7ad9bc9ec5cc6d050c67fe6f` for comparison. Legacy CSS, scripts and HTML are test fixtures only. Do not deploy them. Keep operator services disabled without explicit configuration. Earlier receipts below describe their original builds. They do not certify this revision.


## 1. Execution Identity & Continuity State

| Field | State / Value |
|---|---|
| Task IDs | `PLAY-CA-PUBLIC-DOCS-TEAM-20261203` + `CA-2510-SHARED-CARD-20261203` (Slice 1 + Slice 2 `O:(2)`) + `PLAY-CA-ROOT-ACCEPTANCE-20261203` |
| Self / Role / Origin | `0102` / `architect` / `internal_handoff` |
| Intake Baseline HEAD | `aaa4bf2ffbf1c82b935e42b407b2f8884c8a7901` |
| Prior Pushed Commits on PR `#2510` | `4187f51ad2903156fd22aa16f2f3ae82953f8b77` (Slice 1 + CodeQL PASS), `605b9f045d1d824d2775ef836eebfe7bdba43d80` (Root Acceptance + `v27` SW + CodeQL PASS) |
| Coordinated Peer PR `#2483` HEAD | `4ca43468b9c05ca636f59ceb8d87f8e4366d1d1f` (`fix/wave5-public-play-20261127`, `OPEN`) |
| Primary Worktree / Branch / PR | `O:\Foundups-Agent-worktrees\classaction-poc-20261202` (`feat/classaction-pfmall-poc-20261202`), PR `#2510` |
| Untouched Peer/Owner Files | `public/index.html`, `public/member/js/mall-planes.js`, `public/member/js/mall-state-restore.js`, `public/member/tests/TestModLog.md`, `public/member/tests/mall_scoped_video_browser.py` |
| Zero-Overlap Shared Player Boundary | `public/member/js/mall-video-player.js` (Slice 2 edits at lines 1515, 2176+, 2719+, 3400+; PR `#2483`'s 5-line hunk at line 967 untouched); `public/member/css/mall-video-player.css` (Slice 2 styles appended at line 919+; PR `#2483`'s 42-line hunk at line 614 untouched) |
| Published Discovery Generation | `4d0e5c31e60face2f30eb282baea3322c7cfd62fa348c1f5da851c7d0eabaf5c` (`total: 18`, `page_size: 6`) |
| Public Docs Projection | `public/member/discovery/docs/classaction.public.json` (`pfmall_public_docs_projection.v1`, `MANIFEST_APPROVED_PUBLIC_GITHUB`, 4 non-sensitive pinned GitHub docs/skill + explicit `missing_sources` + generic locked `Team Workspace`) |
| Member Shell Cache Generation | `pfmall-member-v27` (`?v=27`, `mallBuild = 'v27'`) — retires obsolete `pfmall-member-v26` on activate and prevents cache-warm `#2483` (`v26`) clients from loading stale `?v=26` scripts on first return |
| Preview Status | **CONTENT_SAFETY_HOLD** — prior expiring preview (`foundupscom--classaction-fractal-preview-rmd9l10a.web.app`, expires `2026-12-10 02:40:15` JST) serves pre-repair SHA `aaa4bf2ff` and is NOT qualified. Public preview redeploy stays held until legacy `public/classaction/*` artifacts are dispositioned. |
| Physical Device Status | `PHONE_NOT_VERIFIED` (`UNEXECUTED`) |
| Companion AutoPost PR `#16` | `FOUNDUPS/autopost` PR `#16` @ `e4f5ee9` (untouched; `LIVE_YOUTUBE_OAUTH_ROUNDTRIP` unverified) |
| Rollback Path | `git revert <commit-sha>` on `feat/classaction-pfmall-poc-20261202` |

## 2. Architecture Implemented (`PLAY-CA-PUBLIC-DOCS-TEAM-20261203` + Slice 2 `O:(2)`)

1. **Manifest-Approved Public GitHub Docs & Actual Skills Projection**:
   - `modules/foundups/classaction/foundup_manifest.json` explicitly approves 4 non-sensitive public GitHub sources (`README.md`, `ROADMAP.md`, `.claude/skills/classaction-hub-architect/SKILL.md`, `INTERFACE.md`) with `overview` (`outcome`, `solution`, `pain`), per-file pinned GitHub commit SHAs, explicit `missing_sources` (`intake_packet: MISSING`, `public_case_dossiers: HELD`), and one generic locked surface (`Team Workspace`).
   - `modules/foundups/pfmall/member_catalog_export.py` (`build_public_docs_projection`, `export_public_docs_projection`, `--public-docs`) fails closed when registry visibility is hidden/unlisted or manifest approval is missing, enforces `read_only: true` and `executable_from_reader: false` on skills, and rejects private locators before emission.
2. **Shared WikiTube Canvas Document/Skill Reader & `Full-screen section -> Videos -> Read Source` (`O:(2)`)**:
   - `public/member/js/mall-video-player.js` + `public/member/css/mall-video-player.css` reuse `#videoPlayerFullscreen` and `.video-player-queue-rail` (zero separate `480x460` reader window, zero `#fractalLeafSurface`).
   - Switching `Full-screen section -> Videos -> Read Source` restores Canvas mode (including Full Screen), exact document & section anchor, and visible reading `scrollTop` (`0px` drift verified across all 8 Chromium & WebKit runs).
3. **One Contextual Gate, Single `.mall-grid-add-video` Plus Button & Fail-Closed Server-Side Team Authorization**:
   - `public/member/js/mall-video-projection.js` (`showContextualGate`) reuses `<dialog id="mallContributionReview">`, preserves `{ foundupId, itemId, action, sectionId }` with `auto_submit: false`, and returns focus to the exact caller.
   - `public/member/js/mall-tile-field.js` hydrates `/member/discovery/docs/classaction.public.json`, renders the 4 public doc/skill cards + 1 approved generic locked `Team Workspace` tile + strictly `1` existing-style `.mall-grid-add-video` Plus button inside ClassAction, and guards layered `Escape` precedence.
   - `modules/foundups/pfmall/http_api.py` adds `FoundUpTeamAuthPolicy`, `GET /pfmall/public-docs/{foundup_id}`, `POST /pfmall/foundups/{foundup_id}/gate-check`, and `GET /pfmall/foundups/{foundup_id}/team-resources/{resource_id}` (fail-closed `503` unconfigured, `401` guest, `403` ordinary admitted member even with spoofed payment/membership/BYO-compute/tile hints, `200` only for explicitly granted FoundUp or site team roles).

## 3. Executed Checks & Rendered Browser Matrices

### A. Harmless Private Team Fixture Authorization Proof (`test_public_docs_and_team_auth.py`, `8/8 PASS`)
- Emitted public indexes (`classaction.public.json`, `GET /pfmall/public-docs/classaction`, `mall-video-catalog.json`, `foundup-directory.json`): **0** private fixture titles, snippets, URLs, attachments, Drive locators, or Sentinel IDs.
- Direct route `GET /pfmall/foundups/classaction/team-resources/fixture-team-checklist`: unconfigured -> `503`; guest -> `401`; ordinary admitted member with spoofed membership/payment/BYO-compute/tile headers -> `403`; action-only editor without team role -> `403`; explicitly granted FoundUp team member -> `200`; explicitly granted site team member (`?site_id=foundups_site`) -> `200`.
- Contextual Gate `POST /pfmall/foundups/classaction/gate-check`: preserves `foundup_id`, `item_id`, `action` with `auto_submit: False` across `503` / `401` / `403` / `200`.

### B. Real HTTPS Served Combined Build (`#2483 @ 4ca43468` + `#2510`, real Service Workers enabled)
- Composes PR `#2483`'s owned files (`index.html`, `mall-planes.js`) + PR `#2483`'s exact 5-line `mall-video-player.js`, 42-line `mall-video-player.css`, and `publicBrowseOnly` hunks onto `#2510` with **zero conflicts**.
- **Signed-Out Fresh Visitors (4/4 PASS — Desktop `1280x800`, iPhone 11 `414x896`, iPhone 12 `390x844`, iPhone 16 Pro `402x874`)**: public root -> ClassAction -> public GitHub doc & read-only skill in shared WikiTube Canvas -> `Full-screen section -> Videos -> Read Source` -> locked `Team Workspace` contextual Gate -> strictly `1` `.mall-grid-add-video` Plus -> Back focus/scroll (`531->531`, `665->665`, `631->631`, `644->644`) -> direct `/f/classaction` (`0` root leaks) -> canonical HPC (`6` desktop / `12` mobile tiles) -> `pfmall-member-v27` active, `0` auth SDK requests.
- **Signed-Out Returning Cache-Warm Visitor (same combined `v27` build, PASS)**: `sw_controlled=true`, `0` network hits on cached `?v=27` JS, `1` network-first hit on `discovery/catalog.json`, full doc round-trip + Back + `/f/classaction` + HPC PASS.
- **Signed-Out Returning Cache-Warm Upgrade Visitor (`#2483 v26` -> Combined `v27`, iPhone 12 `390x844`, PASS)**: first return visit serves `mallBuild='v27'`, activates `pfmall-member-v27`, retires obsolete `pfmall-member-v26` (`obsolete_v26_retired=true`), full doc round-trip + Back (`631->631`) + `/f/classaction` (`0` leaks) + HPC (`12` tiles) PASS.

### C. Offline Two-Engine Matrix (`classaction_shared_card_browser.py` — Chromium `143.0.7499.4` & WebKit `26.0`, **8/8 PASS**)
- Desktop `1280x800` (`6x3`): `ca=[198,352] == nb == child`, `scroll 531->531`, `doc Read Source 1060->1060` (Cr) / `1055->1055` (WK), `plus=1`, `leaks=0`, `auth=0`.
- iPhone 11 `414x896` (`3x5`): `ca=[125.2,222.6] == nb == child`, `scroll 665->665` (Cr) / `664->664` (WK), `doc 1707->1707` (Cr) / `1696->1696` (WK), `plus=1`, `leaks=0`, `auth=0`.
- iPhone 12 `390x844` (`3x5`): `ca=[117.2,208.4] == nb == child`, `scroll 631->631`, `doc 1796->1796` (Cr) / `1785->1785` (WK), `plus=1`, `leaks=0`, `auth=0`.
- iPhone 16 Pro `402x874` (`3x5`): `ca=[121.2,215.5] == nb == child`, `scroll 644->644`, `doc 1750->1750` (Cr) / `1739->1739` (WK), `plus=1`, `leaks=0`, `auth=0`.

### D. Unit, VM, Catalog, and Registry Checks
- JS VMs: `mall_projection_routing_vm.mjs` (`22/22`), `mall_fractal_tile_graph_vm.mjs` (`32/32`), `mall_product_state_vm.mjs` (`30/30`), `mall_discovery_pager_vm.mjs` (`15/15`), `member_product_boot_vm.mjs` (`35/35`), `mall_admission_preferences_vm.mjs` (`21/21`), `public_discovery_concierge_vm.mjs` (`29/29`), `pfmall_control_dispatcher_vm.mjs` (`PASS`), `classaction_ui_vm.mjs` (`CLASSACTION_UI_VM_ALL_PASSED`).
- `modules/foundups/pfmall/guest_directory --check`: **PASS** (`15` approved public entries).
- `modules/foundups/public_catalog_projector --validate`: **PASS** (`errors: 0, is_safe: True`).
- `pytest modules/foundups/classaction/tests modules/foundups/pfmall/tests public/member/tests modules/foundups/tests/test_foundup_registry_schema.py -q`: **PASS** (`2510 passed`, `0 failed`).

## 4. Open Production & External Gates (Explicitly Named)
- **Live Server Team Role & Clerk Policy Deployment**: Production runtime must explicitly wire `ClerkIntakePolicy`, `TileGraphAuthPolicy`, and `FoundUpTeamAuthPolicy` backed by separately granted FoundUp/site team roles (remains fail-closed `503` when unconfigured).
- **WSP 71 `security / secrets` Blob-Hash Renewal**: Independent security-owner renewal in `.github/security/reviewed-findings.json` for PR `#2510`'s updated whole-file blob hashes (`public/member/index.html:28`, `public/sso-callback/index.html:57`, `fractal_tile_graph.public.json:1`).
- **Legacy `public/classaction/*` Content-Safety Disposition**: Required before deploying any public preview channel.
- **`PHONE_NOT_VERIFIED`**, **`LIVE_YOUTUBE_OAUTH_ROUNDTRIP`**, **Production Merge & DNS Cutover** (held).
