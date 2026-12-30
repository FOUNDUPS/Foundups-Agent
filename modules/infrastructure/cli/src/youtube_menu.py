"""
YouTube Menu - YouTube DAEs submenu handlers for FoundUps Agent CLI.

Extracted from main.py per WSP 62 (file size enforcement).
Contains: Live Chat Monitor, Comment Engagement, Shorts Scheduler/Generator,
Stats, Full Production Mode, AI Overseer modes.
"""

import os
import sys
import time
import asyncio
import logging
from typing import Optional, Dict, Any

from modules.infrastructure.cli.src.utilities import env_truthy, select_channel
from modules.infrastructure.cli.src.youtube_controls import (
    yt_switch_summary,
    yt_controls_menu,
)
from modules.infrastructure.shared_utilities.youtube_channel_registry import (
    get_channels,
    get_channel_keys,
    get_channel_by_key,
    get_channel_by_id,
    get_rotation_order,
    group_channels_by_browser,
    add_channel,
)
from modules.communication.youtube_shorts.src.clip_exporter import export_clip, ClipExportError
from modules.communication.youtube_shorts.src.video_editor import VideoEditor, VideoEditorError
from modules.communication.headless_video_orchestrator.src.oss_adapters import (
    run_ai_shorts_generator,
    ExternalToolError,
)

# antifaFM preflight (ANTIFAFM_PREFLIGHT_RELOCATION_AUDIT_20260516)
try:
    from modules.platform_integration.antifafm_broadcaster.src.preflight import (
        preflight_check_for_menu,
        run_preflight,
        format_preflight_status,
    )
    PREFLIGHT_AVAILABLE = True
except ImportError:
    PREFLIGHT_AVAILABLE = False

logger = logging.getLogger(__name__)


def _run_shorts_flow(
    engine_label: str,
    system_label: str,
    mode_label: str,
    duration_label: str,
    engine_key: str,
    args,
    enable_key_hygiene: bool,
) -> None:
    """Run YouTube Shorts generation flow for specified engine."""
    print(f"\n[MENU] YouTube Shorts Generator [{engine_label}]")
    print("=" * 60)
    print("Channel: Move2Japan (9,020 subscribers)")
    print(f"System: {system_label}")
    print("=" * 60)

    topic = input("\n[TIP] Enter topic (e.g., 'Cherry blossoms in Tokyo'): ").strip()

    if not topic:
        print("[WARN] No topic entered - returning to menu")
        return

    try:
        from modules.communication.youtube_shorts.src.shorts_orchestrator import ShortsOrchestrator
        from modules.communication.youtube_shorts.src.veo3_generator import Veo3ApiKeyCompromisedError

        print(f"\n[MENU] Generating YouTube Short ({engine_label}): {topic}")
        print(f"  Mode: {mode_label}")
        print(f"  Duration: {duration_label}")
        print("  Privacy: PUBLIC")

        orchestrator = ShortsOrchestrator(channel="move2japan", default_engine="auto")

        youtube_url = orchestrator.create_and_upload(
            topic=topic,
            duration=15,
            enhance_prompt=True,
            fast_mode=True,
            privacy="public",
            use_3act=True,
            engine=engine_key
        )

        print(f"\n[INFO]SHORT PUBLISHED!")
        print(f"   URL: {youtube_url}")
        print(f"   Channel: Move2Japan")

    except Exception as e:
        # Check for Veo3 API key compromised error
        error_class_name = type(e).__name__
        if error_class_name == "Veo3ApiKeyCompromisedError":
            print(f"\n[ERROR]YouTube Shorts generation failed: {e}")
            if enable_key_hygiene:
                try:
                    from modules.infrastructure.shared_utilities.key_hygiene import KeyHygiene

                    KeyHygiene(service="veo3", urls=KeyHygiene.default_genai_urls()).maybe_prompt_rotation(
                        key_source=getattr(e, "key_source", "unknown"),
                        fingerprint=getattr(e, "fingerprint", None) or "sha256:unknown",
                        reason_hint="compromised",
                        interactive=True,
                    )
                except Exception:
                    pass
        else:
            print(f"\n[ERROR]YouTube Shorts generation failed: {e}")

        # Avoid dumping stack traces in normal runs (too noisy for DAEmon logs).
        if getattr(args, 'verbose', False) or env_truthy("FOUNDUPS_DEBUG_SHORTS", "false"):
            import traceback
            traceback.print_exc()


def handle_youtube_menu(
    args,
    should_skip,
    pm,
    monitor_youtube,
    enable_key_hygiene: bool,
) -> bool:
    """
    Handle YouTube DAEs submenu.
    
    Returns True if menu should exit back to main menu, False to continue in YouTube menu.
    """
    print("\n[MENU] YouTube DAEs")
    print("=" * 60)
    print(f"Active switches: {yt_switch_summary()} (00=Controls)")
    print("")
    print("== LIVE OPERATIONS ==")
    print("1. [DAE] Live Chat Monitor (AutoModeratorDAE)")
    print("2. [DAE] Comment Engagement (Broadcast Controls)")
    print("6. [ALL] Full Production Mode (Live+Comments+Scheduler)")
    print("7. [AI] AI Overseer Mode (Qwen/Gemma Monitoring)")
    print("")
    print("== CONTENT AUTOMATION ==")
    print("3. [DAE] Shorts Scheduler (Enhance + Schedule)")
    print("4. [DAE] Shorts Generator (Veo3/Sora2)")
    print("")
    print("== KNOWLEDGE INDEXING ==")
    print("8. [INDEX] YouTube Indexing (Digital Twin Learning)")
    print("5. [INFO] YouTube Stats")
    print("9. [LAB] Video Lab (Clip/Repurpose)")
    print("")
    print("== STREAMING ==")
    print("10. [DAE] antifaFM Broadcaster (Radio -> YouTube Live)")
    print("")
    print("== OPERATIONS ==")
    print("R. [OPS] Rotation Controls (Account Swap/Test)")
    print("C. [OPS] Channel Registry (Add/Manage)")
    print("00. Controls (Local Switches)")
    print("0. Back to Main Menu")
    print("=" * 60)

    yt_choice = input("\nSelect YouTube DAE: ").strip().upper()

    if yt_choice == "R":
        # Rotation Controls (Account Swap/Test)
        _handle_rotation_controls_menu()
        return False
    elif yt_choice == "C":
        _handle_channel_registry_menu()
        return False

    elif yt_choice == "00":
        yt_controls_menu()
        return False
    
    elif yt_choice == "1":
        # 1.1 Live Chat Monitor DAE - Direct launch with 012 profile (ADR-013)
        print("\n[DAE] Live Chat Monitor - 012 Operational Profile")
        print("=" * 60)

        # === PREFLIGHT CHECK (ANTIFAFM_PREFLIGHT_RELOCATION_AUDIT_20260516) ===
        # Informational: shows antifaFM/OBS status before starting monitor
        if PREFLIGHT_AVAILABLE:
            ready, status_msg = preflight_check_for_menu(
                require_obs=False,  # Non-strict: OBS is optional for monitor
                require_youtube=False,
            )
            print("\n" + status_msg)
            print("=" * 60)
            if not ready:
                print("[INFO] Monitor will start. For antifaFM streaming, use option 10.")
            print()

        env_overrides = {
            "YT_ENGAGEMENT_TEMPO": "012",
            "YT_REPLY_BASIC_ONLY": "false",
            "YT_COMMENT_ONLY_MODE": "false"
        }

        # Auto-kill existing instances
        try:
            from modules.infrastructure.instance_lock.src.instance_manager import get_instance_lock
            lock = get_instance_lock("youtube_monitor")
            duplicates = lock.check_duplicates(quiet=True)
            if duplicates:
                print(f"[MENU] Killing {len(duplicates)} existing instance(s)...")
                lock.kill_pids(duplicates)
                time.sleep(1)
        except Exception as e:
            logger.debug(f"Cleanup failed: {e}")

        asyncio.run(monitor_youtube(disable_lock=False, enable_ai_monitoring=False, env_overrides=env_overrides))
        return False

    elif yt_choice == "2":
        # 1.2 Comment Engagement - 012 Control Plane (broadcast settings)
        _handle_comment_engagement_menu()
        return False

    elif yt_choice == "3":
        # 1.3 Shorts Scheduler DAE + Selenium Tests
        _handle_shorts_scheduler_menu()
        return False

    elif yt_choice == "4":
        # 1.4 Shorts Generator DAE (submenu for Veo3/Sora2)
        print("\n[DAE] Shorts Generator")
        print("=" * 60)
        print("1. Veo3 (Gemini - 3-Act Story)")
        print("2. Sora2 (Live Action Cinematic)")
        print("0. Back")
        print("=" * 60)

        engine_choice = input("Select engine: ").strip()

        if engine_choice == "1":
            _run_shorts_flow(
                engine_label="Gemini/Veo 3",
                system_label="3-Act Story (Setup -> Shock -> 0102 Reveal)",
                mode_label="Emergence Journal POC",
                duration_label="~16s (2.5s clips merged)",
                engine_key="veo3",
                args=args,
                enable_key_hygiene=enable_key_hygiene,
            )
        elif engine_choice == "2":
            _run_shorts_flow(
                engine_label="Sora2 Live Action",
                system_label="3-Act Story (Cinematic Reveal)",
                mode_label="Cinematic Sora2 (live-action focus)",
                duration_label="15s cinematic (single clip)",
                engine_key="sora2",
                args=args,
                enable_key_hygiene=enable_key_hygiene,
            )
        return False

    elif yt_choice == "5":
        # 1.5 YouTube Stats
        print("\n[INFO] YouTube Stats")
        try:
            from modules.communication.youtube_shorts.src.shorts_orchestrator import ShortsOrchestrator
            orch = ShortsOrchestrator(channel="move2japan", default_engine="auto")
            stats = orch.get_stats()

            print(f"\n  Total Shorts: {stats['total_shorts']}")
            print(f"  Uploaded: {stats['uploaded']}")
            print(f"  Total Cost: ${stats['total_cost_usd']}")
            print(f"  Avg Cost: ${stats['average_cost_per_short']}")
            if stats.get('engine_usage'):
                print(f"  Engine Usage: {stats['engine_usage']}")

            recent = stats.get('recent_shorts') or []
            if recent:
                print(f"\n  Recent Shorts:")
                for s in recent[-3:]:
                    print(f"    - {s.get('topic', 'N/A')[:40]}...")
                    print(f"      {s.get('youtube_url', 'N/A')}")
        except Exception as e:
            print(f"[ERROR] Failed to get stats: {e}")
        return False

    elif yt_choice == "6":
        # 1.6 Full Production Mode (runs Live Chat + Comments)
        print("\n[ALL] Full YouTube Production Mode")
        print("=" * 60)
        print("This will start:")
        print("  - Live Chat Monitor (AutoModeratorDAE)")
        print("  - Comment Engagement DAE (Like/Heart/Reply)")
        print("=" * 60)
        print("[INFO] Starting Full Production Mode with 012 profile...")

        env_overrides = {
            "YT_ENGAGEMENT_TEMPO": "012",
            "YT_REPLY_BASIC_ONLY": "false",
            "YT_COMMENT_ONLY_MODE": "false"
        }

        # Auto-kill any existing instances
        try:
            from modules.infrastructure.instance_lock.src.instance_manager import get_instance_lock
            lock = get_instance_lock("youtube_monitor")
            duplicates = lock.check_duplicates(quiet=True)
            if duplicates:
                print(f"[MENU] Killing {len(duplicates)} existing instance(s)...")
                lock.kill_pids(duplicates)
                time.sleep(1)
        except Exception as e:
            logger.debug(f"Pre-launch cleanup failed: {e}")

        asyncio.run(monitor_youtube(disable_lock=False, enable_ai_monitoring=False, env_overrides=env_overrides))
        return False

    elif yt_choice == "7":
        # 1.7 AI Overseer Mode
        print("\n[AI] AI Overseer Mode (Qwen/Gemma Monitoring)")
        print("=" * 60)
        print("Profiles: 1=012  2=FAST  3=MEDIUM  4=Minimal  5=Occam  6=Comment-Only")
        print("=" * 60)

        ai_profile = input("Select profile [1-6, default=1]: ").strip() or "1"

        env_overrides = {"YT_COMMENT_ONLY_MODE": "false"}
        if ai_profile == "2":
            env_overrides.update({"YT_ENGAGEMENT_TEMPO": "FAST", "COMMUNITY_DEBUG_SUBPROCESS": "true"})
        elif ai_profile == "3":
            env_overrides.update({"YT_ENGAGEMENT_TEMPO": "MEDIUM", "COMMUNITY_DEBUG_SUBPROCESS": "true"})
        elif ai_profile == "4":
            env_overrides.update({"YT_ENGAGEMENT_TEMPO": "012", "YT_REPLY_BASIC_ONLY": "true"})
        elif ai_profile == "5":
            env_overrides.update({"YT_ENGAGEMENT_TEMPO": "012", "YT_REPLY_BASIC_ONLY": "true", "YT_OCCAM_MODE": "true"})
        elif ai_profile == "6":
            env_overrides.update({"YT_ENGAGEMENT_TEMPO": "012", "YT_REPLY_BASIC_ONLY": "false", "YT_COMMENT_ONLY_MODE": "true"})
        else:
            env_overrides.update({"YT_ENGAGEMENT_TEMPO": "012", "YT_REPLY_BASIC_ONLY": "false"})

        print("[AI] Starting with AI Overseer monitoring...")
        try:
            asyncio.run(monitor_youtube(disable_lock=False, enable_ai_monitoring=True, env_overrides=env_overrides))
        except KeyboardInterrupt:
            print("\n[STOP] Stopped by user")
        except Exception as e:
            print(f"\n[ERROR] Failed: {e}")
        return False

    elif yt_choice == "8":
        # 1.8 YouTube Indexing (Digital Twin Learning)
        from modules.infrastructure.cli.src.indexing_menu import handle_indexing_menu
        handle_indexing_menu()
        return False

    elif yt_choice == "9":
        # Video Lab (clip/export/format)
        _handle_video_lab_menu()
        return False

    elif yt_choice == "10":
        # antifaFM Broadcaster (Radio -> YouTube Live)
        _handle_antifafm_broadcaster_menu()
        return False

    elif yt_choice == "0":
        print("[BACK] Returning to main menu...")
        return True
    else:
        print("[ERROR] Invalid choice")
        return False


def _handle_comment_engagement_menu() -> None:
    """Handle Comment Engagement submenu (broadcast settings)."""
    print("\n[MENU] Comment Engagement (Broadcast Controls)")
    print("=" * 60)
    try:
        from modules.communication.video_comments.src.commenting_control_plane import (
            load_broadcast,
            set_promo,
            clear_promo,
        )
    except Exception as e:
        print(f"[ERROR] Commenting control plane unavailable: {e}")
        return

    def _summary(cfg) -> str:
        enabled = "ON" if cfg.enabled else "OFF"
        handles = " ".join(cfg.promo_handles) if cfg.promo_handles else "(none)"
        msg = (cfg.promo_message or "").strip() or "(none)"
        return f"enabled={enabled} | handles={handles} | message={msg}"

    while True:
        cfg = load_broadcast()
        print("\n" + "-" * 60)
        print("COMMENTING SUBMENU (012 -> Comment DAE)")
        print("Broadcast controls (promo injection) - use 6 for comment-only")
        print(f"Switches: {yt_switch_summary()} (00=Controls)")
        print(f"Current: {_summary(cfg)}")
        print("-" * 60)
        print("  1) Toggle enabled (promo injection on replies)")
        print("  2) Set promo handles (space-separated, e.g. @NewChannel @Other)")
        print("  3) Set promo message (free text)")
        print("  4) Clear promo + disable")
        print("  5) Back")
        print("  6) Start COMMENT-ONLY (NO live chat agent)")
        print("  00) Controls (local switches)")
        print("")
        print("  TIP: For full DAE (comments+stream+livechat), use main menu 1→1")
        print("  TIP: Or just TYPE your message to inject it into replies")

        choice_raw = input("inject> ").strip()
        choice = choice_raw.lower()
        if choice in {"5", "back", "b", "exit", "quit"}:
            break
        if choice in {"00", "controls", "c"}:
            yt_controls_menu()
            continue
        if choice in {"1", "toggle"}:
            set_promo(enabled=not cfg.enabled, updated_by="012")
            continue
        if choice in {"2", "handles"}:
            raw = input("handles> ").strip()
            handles = [h for h in raw.split() if h.strip()]
            set_promo(promo_handles=handles, updated_by="012")
            continue
        if choice in {"3", "message", "msg"}:
            msg = input("message> ").strip()
            set_promo(promo_message=msg, updated_by="012")
            continue
        if choice in {"4", "clear"}:
            clear_promo()
            continue
        if choice in {"6", "start", "run", "comment-only", "comments-only", "co"}:
            print("\n[DAE] COMMENT-ONLY MODE (NO Live Chat Agent)")
            print("=" * 60)
            print("Auto-rotates through ALL channels:")
            groups = group_channels_by_browser(role="comments")
            chrome_names = [ch.get("name", ch.get("key")) for ch in groups.get("chrome", [])]
            edge_names = [ch.get("name", ch.get("key")) for ch in groups.get("edge", [])]
            print(f"  Chrome (9222): {' + '.join(chrome_names) if chrome_names else '(none)'}")
            print(f"  Edge (9223): {' + '.join(edge_names) if edge_names else '(none)'}")
            print("")
            print("🔒 Stream detection: DISABLED")
            print("🔒 Live chat agent: DISABLED")
            print("✅ Comment engagement: RUNS CONTINUOUSLY")
            print("=" * 60)

            try:
                from modules.communication.livechat.src.auto_moderator_dae import AutoModeratorDAE

                # Set comment-only mode BEFORE launching
                os.environ["YT_COMMENT_ONLY_MODE"] = "true"

                print("[INFO] Starting COMMENT-ONLY DAE...")
                print("[INFO] YT_COMMENT_ONLY_MODE=true (no stream detection, no live chat)")
                print("[INFO] Press Ctrl+C to stop")

                dae = AutoModeratorDAE(enable_ai_monitoring=False)
                asyncio.run(dae.run())
            except KeyboardInterrupt:
                print("\n[STOP] Comment-Only DAE stopped by user")
            except ImportError as e:
                print(f"[ERROR] Could not import: {e}")
                import traceback
                traceback.print_exc()
            except Exception as e:
                print(f"[ERROR] Failed: {e}")
                import traceback
                traceback.print_exc()
            finally:
                # Reset the env var after exit
                os.environ.pop("YT_COMMENT_ONLY_MODE", None)
            continue

        # SMART INPUT: If not a menu option, treat as promo message to inject
        # This makes the UX intuitive - just type content and it gets queued, then DAE launches
        if choice_raw and len(choice_raw) > 2:
            # Looks like content, not a menu option - preserve original case
            print(f"\n[SMART] Setting promo message: \"{choice_raw}\"")
            set_promo(promo_message=choice_raw, enabled=True, updated_by="012")
            print("[SMART] ✅ Promo injection ENABLED - launching comment DAE...")
            print("")

            # Launch comment-only DAE with promo injection
            print("[DAE] COMMENT-ONLY MODE with PROMO INJECTION")
            print("=" * 60)
            groups = group_channels_by_browser(role="comments")
            chrome_names = [ch.get("name", ch.get("key")) for ch in groups.get("chrome", [])]
            edge_names = [ch.get("name", ch.get("key")) for ch in groups.get("edge", [])]
            print(f"  Chrome (9222): {' + '.join(chrome_names) if chrome_names else '(none)'}")
            print(f"  Edge (9223): {' + '.join(edge_names) if edge_names else '(none)'}")
            print(f"  Promo: \"{choice_raw}\"")
            print("=" * 60)

            try:
                from modules.communication.livechat.src.auto_moderator_dae import AutoModeratorDAE

                os.environ["YT_COMMENT_ONLY_MODE"] = "true"
                print("[INFO] Starting COMMENT-ONLY DAE with promo injection...")
                print("[INFO] Press Ctrl+C to stop")

                dae = AutoModeratorDAE(enable_ai_monitoring=False)
                asyncio.run(dae.run())
            except KeyboardInterrupt:
                print("\n[STOP] Comment DAE stopped by user")
            except ImportError as e:
                print(f"[ERROR] Could not import: {e}")
            except Exception as e:
                print(f"[ERROR] Failed: {e}")
                import traceback
                traceback.print_exc()
            finally:
                os.environ.pop("YT_COMMENT_ONLY_MODE", None)
            continue

        print("Unknown option (type a number 1-6, or type your message directly)")


from modules.infrastructure.cli.src.youtube_submenus import (
    _handle_video_lab_menu,
    _handle_antifafm_broadcaster_menu,
    _test_all_schemas,
    _test_karaoke_lookup,
    _show_lyrics_cache_stats,
    _set_schema_signal,
)


def _handle_shorts_scheduler_menu() -> None:
    """Handle Shorts Scheduler submenu."""
    # Hot-reload Shorts Scheduler launcher for long-lived menu sessions (0102-first).
    import importlib
    import modules.platform_integration.youtube_shorts_scheduler.scripts.launch as shorts_launch
    shorts_launch = importlib.reload(shorts_launch)
    show_shorts_scheduler_menu = shorts_launch.show_shorts_scheduler_menu
    run_multi_channel_scheduler = shorts_launch.run_multi_channel_scheduler
    run_continuous_scheduler = shorts_launch.run_continuous_scheduler

    while True:
        sched_choice = show_shorts_scheduler_menu()

        if sched_choice == "1":
            print("\n[CHROME] Scheduling registry channels on Chrome (:9222)...")
            run_multi_channel_scheduler(browser="chrome", mode="schedule", max_per_channel=9999)
            input("\nPress Enter to continue...")
        elif sched_choice == "2":
            print("\n[EDGE] Scheduling registry channels on Edge (:9223)...")
            run_multi_channel_scheduler(browser="edge", mode="schedule", max_per_channel=9999)
            input("\nPress Enter to continue...")
        elif sched_choice == "3":
            # BOTH: Run Chrome AND Edge in parallel
            import concurrent.futures
            print("\n[PARALLEL] Scheduling shorts on Chrome AND Edge simultaneously...")
            print("=" * 60)

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                chrome_future = executor.submit(
                    run_multi_channel_scheduler,
                    browser="chrome", mode="schedule", max_per_channel=9999
                )
                edge_future = executor.submit(
                    run_multi_channel_scheduler,
                    browser="edge", mode="schedule", max_per_channel=9999
                )

                # Wait for both to complete
                chrome_result = chrome_future.result()
                edge_result = edge_future.result()

            print("\n" + "=" * 60)
            print("[COMPLETE] Both browsers finished scheduling")
            print(f"  Chrome: {chrome_result.get('total_scheduled', 0)} scheduled")
            print(f"  Edge: {edge_result.get('total_scheduled', 0)} scheduled")
            input("\nPress Enter to continue...")
        elif sched_choice == "4":
            # CONTINUOUS: Auto-rotate both browsers until Ctrl+C
            print("\n[CONTINUOUS] Starting autonomous rotation mode...")
            print("Press Ctrl+C to stop")
            run_continuous_scheduler(browser="both", mode="schedule", max_per_channel=9999)
            input("\nPress Enter to continue...")
        elif sched_choice == "0":
            break
        else:
            print("[ERROR] Invalid choice")


def _handle_channel_registry_menu() -> None:
    """Add/manage YouTube channels in the shared registry."""
    import re

    def _slugify(value: str) -> str:
        cleaned = re.sub(r"[^a-z0-9]+", "", value.lower())
        return cleaned or value.lower().replace(" ", "")

    while True:
        channels = get_channels()
        print("\n[OPS] Channel Registry")
        print("=" * 60)
        if channels:
            for idx, ch in enumerate(channels, start=1):
                name = ch.get("name", ch.get("key"))
                key = ch.get("key", "")
                cid = ch.get("id", "")
                browser = (ch.get("browser") or {}).get("comment_browser", "chrome")
                roles = ch.get("roles", {})
                role_flags = ",".join([r for r, enabled in roles.items() if enabled])
                print(f"{idx}) {name} ({key}) id={cid} browser={browser} roles={role_flags}")
        else:
            print("[WARN] No channels found in registry.")

        print("-" * 60)
        print("1) Add channel")
        print("0) Back")
        print("=" * 60)

        choice = input("channel-registry> ").strip().lower()
        if choice in {"0", "back", "b", "exit", "quit"}:
            break
        if choice != "1":
            print("[ERROR] Invalid choice")
            continue

        name = input("Channel name (e.g., NewChannel): ").strip()
        if not name:
            print("[ERROR] Channel name is required.")
            continue

        key_default = _slugify(name)
        key = input(f"Channel key [{key_default}]: ").strip().lower() or key_default
        channel_id = input("Channel ID (UC...): ").strip()
        if not channel_id:
            print("[ERROR] Channel ID is required.")
            continue

        handle_default = f"@{name.replace(' ', '')}"
        handle = input(f"Handle [{handle_default}]: ").strip() or handle_default
        studio_label = input(f"Studio switcher label (exact #entity-name) [{name}]: ").strip() or name
        timezone_default = "America/New_York"
        timezone = input(f"Timezone [{timezone_default}]: ").strip() or timezone_default

        browser = input("Comment browser (chrome/edge) [chrome]: ").strip().lower() or "chrome"
        if browser not in {"chrome", "edge"}:
            print("[ERROR] Invalid browser. Use chrome or edge.")
            continue

        section_raw = input("Account section (0/1) [0]: ").strip() or "0"
        try:
            account_section = int(section_raw)
        except ValueError:
            print("[ERROR] Invalid account section. Use 0 or 1.")
            continue

        def _yn(prompt: str, default_yes: bool = True) -> bool:
            default = "Y" if default_yes else "N"
            raw = input(f"{prompt} [{default}]: ").strip().lower()
            if not raw:
                return default_yes
            return raw in {"y", "yes", "true", "1"}

        made_for_kids = _yn("Audience Made for Kids (COPPA)?", False)
        ct_raw = input("Content types (comma-separated: short,upload) [short,upload]: ").strip() or "short,upload"
        content_types = [c.strip().lower() for c in ct_raw.split(",") if c.strip().lower() in {"short", "upload"}] or ["short"]
        desc_tpl = input(f"Description template [{key}]: ").strip().lower() or key
        desc_tag = input("Channel default hashtag (optional, e.g. #StoryTime): ").strip()

        roles = {
            "live_check": _yn("Include in live checks?", True),
            "comments": _yn("Include in comment rotation?", True),
            "shorts": _yn("Include in shorts/videos scheduling?", True),
            "indexing": _yn("Include in indexing rotation?", True),
        }

        shorts_cfg = {
            "description_template": desc_tpl,
            "made_for_kids": made_for_kids,
        }
        if desc_tag:
            shorts_cfg["description_hashtag"] = desc_tag if desc_tag.startswith("#") else f"#{desc_tag}"

        channel_payload = {
            "key": key,
            "id": channel_id,
            "name": name,
            "studio_label": studio_label,
            "handle": handle,
            "timezone": timezone,
            "roles": roles,
            "content_types": content_types,
            "shorts": shorts_cfg,
            "browser": {
                "comment_browser": browser,
                "preferred_port": 9222 if browser == "chrome" else 9223,
                "available_ports": [9222, 9223],
                "account_section": account_section,
            },
        }

        ok, msg = add_channel(channel_payload)
        print(f"[{'OK' if ok else 'ERROR'}] {msg}")


def _handle_rotation_controls_menu() -> None:
    """Handle Rotation Controls submenu for account swapping and testing."""
    CHANNELS = []
    for key in get_rotation_order(role="comments"):
        ch = get_channel_by_key(key)
        if ch and ch.get("name"):
            CHANNELS.append(ch["name"])
    if not CHANNELS:
        CHANNELS = ["Move2Japan", "UnDaoDu", "FoundUps", "antifaFM"]

    while True:
        # Get current rotation state from env
        rotation_enabled = env_truthy("YT_ROTATION_ENABLED", "true")
        default_order = ",".join(CHANNELS) if CHANNELS else "Move2Japan,UnDaoDu,FoundUps,antifaFM"
        current_order = os.getenv("YT_ROTATION_ORDER", default_order)
        halt_on_error = env_truthy("YT_ROTATION_HALT_ON_ERROR", "false")

        print("\n[OPS] Rotation Controls - Account Swap/Test")
        print("=" * 60)
        print(f"Rotation: {'ENABLED' if rotation_enabled else 'DISABLED'}")
        print(f"Order: {current_order}")
        print(f"Halt on error: {'YES' if halt_on_error else 'NO'}")
        print("-" * 60)
        print("1. Test swap to channel (with UI-TARS verify)")
        print("2. Check rotation status (current channel)")
        print("3. Toggle rotation (enable/disable)")
        print("4. Toggle halt on error")
        print("5. Set rotation order")
        print("6. Quick swap: Move2Japan -> UnDaoDu")
        print("7. Quick swap: UnDaoDu -> Move2Japan")
        print("-" * 40)
        print("8. [SIMPLE] In-Browser Rotation (Edge: FoundUps → antifaFM)")
        print("9. [SIMPLE] In-Browser Rotation (Chrome: Move2Japan → UnDaoDu)")
        print("0. Back")
        print("=" * 60)

        choice = input("rotation> ").strip()

        if choice in {"0", "back", "b"}:
            break

        if choice == "1":
            # Test swap to channel
            print("\nAvailable channels:")
            for i, ch in enumerate(CHANNELS, 1):
                print(f"  {i}. {ch}")
            ch_choice = input(f"Select channel [1-{len(CHANNELS)}]: ").strip()
            try:
                ch_idx = int(ch_choice) - 1
                if 0 <= ch_idx < len(CHANNELS):
                    target = CHANNELS[ch_idx]
                    print(f"\n[TEST] Swapping to {target}...")
                    _test_swap_to_channel(target)
                else:
                    print("[ERROR] Invalid channel")
            except ValueError:
                print(f"[ERROR] Enter a number 1-{len(CHANNELS)}")
            input("\nPress Enter to continue...")
            continue

        if choice == "2":
            # Check rotation status
            print("\n[STATUS] Checking current channel...")
            _check_rotation_status()
            input("\nPress Enter to continue...")
            continue

        if choice == "3":
            # Toggle rotation
            new_val = "false" if rotation_enabled else "true"
            os.environ["YT_ROTATION_ENABLED"] = new_val
            from modules.infrastructure.cli.src.utilities import update_env_file
            update_env_file("YT_ROTATION_ENABLED", new_val)
            print(f"[OK] Rotation {'ENABLED' if new_val == 'true' else 'DISABLED'}")
            continue

        if choice == "4":
            # Toggle halt on error
            new_val = "false" if halt_on_error else "true"
            os.environ["YT_ROTATION_HALT_ON_ERROR"] = new_val
            from modules.infrastructure.cli.src.utilities import update_env_file
            update_env_file("YT_ROTATION_HALT_ON_ERROR", new_val)
            print(f"[OK] Halt on error: {'YES' if new_val == 'true' else 'NO'}")
            continue

        if choice == "5":
            # Set rotation order
            print("\nCurrent order:", current_order)
            print("Enter new order (comma-separated):")
            print(f"  Example: {default_order}")
            new_order = input("Order: ").strip()
            if new_order:
                os.environ["YT_ROTATION_ORDER"] = new_order
                from modules.infrastructure.cli.src.utilities import update_env_file
                update_env_file("YT_ROTATION_ORDER", new_order)
                print(f"[OK] Rotation order: {new_order}")
            continue

        if choice == "6":
            # Quick swap Move2Japan -> UnDaoDu
            print("\n[QUICK] Move2Japan -> UnDaoDu")
            _test_swap_to_channel("UnDaoDu")
            input("\nPress Enter to continue...")
            continue

        if choice == "7":
            # Quick swap UnDaoDu -> Move2Japan
            print("\n[QUICK] UnDaoDu -> Move2Japan")
            _test_swap_to_channel("Move2Japan")
            input("\nPress Enter to continue...")
            continue

        if choice == "8":
            # Simple In-Browser Rotation - Edge (FoundUps → antifaFM)
            # Uses TarsAccountSwapper directly, no subprocess spawning
            _run_agentic_rotation("edge")
            input("\nPress Enter to continue...")
            continue

        if choice == "9":
            # Simple In-Browser Rotation - Chrome (Move2Japan → UnDaoDu)
            # Uses TarsAccountSwapper directly, no subprocess spawning
            _run_agentic_rotation("chrome")
            input("\nPress Enter to continue...")
            continue

        print("[ERROR] Invalid choice")


def _test_swap_to_channel(target: str) -> None:
    """Test account swapping to a specific channel with UI-TARS verification."""
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        # Connect to existing Chrome instance
        options = Options()
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

        print(f"[INFO] Connecting to Chrome on port 9222...")
        driver = webdriver.Chrome(options=options)
        print(f"[OK] Connected. Current URL: {driver.current_url[:60]}...")

        # Import and run swapper
        from modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill import TarsAccountSwapper

        swapper = TarsAccountSwapper(driver, ui_tars_verify=True)
        result = asyncio.run(swapper.swap_to(target, navigate_to_comments=True))

        if result:
            print(f"[OK] Successfully swapped to {target}")
        else:
            print(f"[FAIL] Swap to {target} failed - check logs for details")

    except Exception as e:
        print(f"[ERROR] Swap test failed: {e}")
        import traceback
        traceback.print_exc()


def _check_rotation_status() -> None:
    """Check current rotation status and active channel."""
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        import re

        # Try Chrome first
        for port, browser in [(9222, "Chrome"), (9223, "Edge")]:
            try:
                options = Options()
                options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
                driver = webdriver.Chrome(options=options)

                url = driver.current_url or ""
                print(f"\n[{browser}] Port {port}")
                print(f"  URL: {url[:80]}...")

                # Extract channel ID from URL
                match = re.search(r"channel/([^/?#]+)", url)
                if match:
                    channel_id = match.group(1)
                    # Map channel ID to name
                    ch = get_channel_by_id(channel_id)
                    channel_name = ch.get("name") if ch else f"Unknown ({channel_id})"
                    print(f"  Active Channel: {channel_name}")
                else:
                    print("  Active Channel: (not on channel page)")

                driver.quit()
            except Exception as e:
                print(f"\n[{browser}] Port {port}: Not connected ({e})")

    except ImportError as e:
        print(f"[ERROR] Selenium not available: {e}")


def _run_agentic_rotation(browser: str) -> None:
    """
    Run the Agentic Rotation Supervisor for a browser.

    This uses the simple in-browser rotation pattern:
    - Connects to browser once (Edge 9223 or Chrome 9222)
    - Uses TarsAccountSwapper to swap between accounts
    - Runs engagement on each channel sequentially
    - Per-channel timeout via asyncio.wait_for (5 min default)
    """
    try:
        from modules.communication.livechat.src.simple_rotation import SimpleRotation

        # Get user settings
        timeout = int(input("Per-channel timeout (seconds, default=300): ").strip() or "300")
        max_comments = int(input("Max comments per channel (default=10): ").strip() or "10")

        grouped = group_channels_by_browser(role="comments")
        channels = [
            ch.get("studio_label") or ch.get("name")
            for ch in grouped.get(browser, [])
            if ch.get("name")
        ]
        if not channels:
            channels = ["FoundUps", "antifaFM"] if browser == "edge" else ["Move2Japan", "UnDaoDu"]

        print("")
        print("=" * 60)
        print(f"[ROTATION] Simple In-Browser Rotation - {browser.upper()}")
        print(f"  Timeout: {timeout}s per channel")
        print(f"  Max comments: {max_comments}")
        print(f"  Channels: {' → '.join(channels)}")
        print(f"  Method: TarsAccountSwapper (no subprocess)")
        print("=" * 60)
        print("")

        rotation = SimpleRotation(
            browser=browser,
            channel_timeout=timeout,
        )

        result = asyncio.run(rotation.run_rotation(
            channels=channels,
            max_comments=max_comments,
        ))

        print("")
        print("=" * 60)
        print("[ROTATION] Complete")
        print(f"  Successful: {len(result.successful_channels)}/{len(channels)}")
        print(f"  Total comments: {result.total_comments}")
        print(f"  Time: {result.elapsed_seconds:.1f}s")
        if result.failed_channels:
            print(f"  Failed: {result.failed_channels}")
        print("=" * 60)

    except ImportError as e:
        print(f"[ERROR] Simple rotation not available: {e}")
        import traceback
        traceback.print_exc()
    except Exception as e:
        print(f"[ERROR] Rotation failed: {e}")
        import traceback
        traceback.print_exc()
