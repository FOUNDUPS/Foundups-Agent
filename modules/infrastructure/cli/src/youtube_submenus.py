"""
YouTube Submenus - Video Lab and antifaFM Broadcaster CLI handlers.

Extracted from youtube_menu.py per WSP 62 (< 600 LOC infrastructure limit)
and WSP 3 domain separation.
"""

import asyncio
import logging
import os

from modules.infrastructure.cli.src.utilities import env_truthy
from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_keys
from modules.communication.youtube_shorts.src.clip_exporter import export_clip, ClipExportError
from modules.communication.youtube_shorts.src.video_editor import VideoEditor, VideoEditorError
from modules.communication.headless_video_orchestrator.src.oss_adapters import (
    run_ai_shorts_generator,
    ExternalToolError,
)

try:
    from modules.platform_integration.antifafm_broadcaster.src.preflight import (
        preflight_check_for_menu,
    )
    PREFLIGHT_AVAILABLE = True
except ImportError:
    PREFLIGHT_AVAILABLE = False

logger = logging.getLogger(__name__)


def _handle_video_lab_menu() -> None:
    """Handle Video Lab submenu for clip export/formatting."""
    while True:
        print("\n[LAB] Video Lab - Clip/Repurpose")
        print("=" * 60)
        print("1. Export clip from cached/local video (ffmpeg trim)")
        print("2. Format existing MP4 to Shorts 9:16 (1080x1920)")
        print("3. Show cache locations")
        print("4. Download YouTube video to cache (yt-dlp)")
        print("5. Auto-clip with AI-Youtube-Shorts-Generator (OSS)")
        print("6. Generator health check (Veo3/Sora2)")
        print("7. Build Short from indexed clip candidates")
        print("0. Back")
        print("=" * 60)

        choice = input("video-lab> ").strip()
        if choice in {"0", "back", "b"}:
            break

        if choice == "3":
            print("\nCache locations:")
            print("  - Download cache: memory/video_cache/<video_id>.mp4")
            print("  - Lab outputs:    memory/video_lab/clips/")
            input("\nPress Enter to continue...")
            continue

        if choice == "4":
            video_id = input("video_id (YouTube ID): ").strip()
            quality = input("max quality (360p/480p/720p/1080p) [720p]: ").strip() or "720p"
            try:
                # Lazy import to avoid loading cv2 unless needed
                from modules.ai_intelligence.video_indexer.src.visual_analyzer import VisualAnalyzer

                va = VisualAnalyzer()
                path = va.download_video(video_id=video_id, use_cache=True, max_quality=quality)
                if path:
                    print(f"\n[OK] Cached to: {path}")
                else:
                    print("\n[WARN] Download returned no path (check logs).")
            except Exception as e:
                print(f"[ERROR] Download failed: {e}")
            input("\nPress Enter to continue...")
            continue

        if choice == "5":
            input_ref = input("YouTube URL or local file path: ").strip()
            try:
                out_path = run_ai_shorts_generator(input_ref=input_ref)
                print(f"\n[OK] OSS short created: {out_path}")
            except ExternalToolError as e:
                print(f"[ERROR] {e}")
            input("\nPress Enter to continue...")
            continue

        if choice == "6":
            from modules.communication.youtube_shorts.src.generator_health_check import (
                check_veo3,
                check_sora2,
            )

            run_test = input("Run API generation test? (y/N): ").strip().lower() == "y"
            target = input("Target generator: 1=Veo3 2=Sora2 3=Both [3]: ").strip() or "3"

            results = []
            if target in {"1", "3"}:
                results.append(check_veo3(test_generate=run_test))
            if target in {"2", "3"}:
                results.append(check_sora2(test_generate=run_test))

            print("\n[RESULTS]")
            for r in results:
                status = "OK" if r.ok else "FAIL"
                line = f"- {r.name}: {status} | {r.details}"
                if r.output_path:
                    line += f" | output={r.output_path}"
                print(line)
            input("\nPress Enter to continue...")
            continue

        if choice == "7":
            from modules.communication.youtube_shorts.src.shorts_pipeline import build_short_from_index_auto

            auto_mode = env_truthy("YT_VIDEO_LAB_AUTO_MODE", "false")
            default_channel = (
                os.getenv("YT_VIDEO_LAB_CHANNEL_KEY")
                or os.getenv("YT_SHORTS_SCHEDULER_CHANNEL_KEY")
                or "move2japan"
            ).strip().lower() or "move2japan"
            default_video_id = os.getenv("YT_VIDEO_LAB_VIDEO_ID", "").strip()
            default_min_dur = os.getenv("YT_VIDEO_LAB_MIN_DURATION", "15").strip() or "15"
            default_max_dur = os.getenv("YT_VIDEO_LAB_MAX_DURATION", "60").strip() or "60"
            default_quality = os.getenv("YT_VIDEO_LAB_QUALITY", "720p").strip() or "720p"
            auto_pick = env_truthy("YT_VIDEO_LAB_AUTO_PICK", "true" if auto_mode else "false")

            if auto_mode:
                channel_key = default_channel
                video_id = default_video_id
                min_dur = default_min_dur
                max_dur = default_max_dur
                quality = default_quality
            else:
                available_channels = "/".join(get_channel_keys())
                channel_key = input(
                    f"channel ({available_channels}) [{default_channel}]: "
                ).strip().lower() or default_channel
                video_id = input(f"source video_id [{default_video_id}]: ").strip() or default_video_id
                min_dur = input(f"min duration seconds [{default_min_dur}]: ").strip() or default_min_dur
                max_dur = input(f"max duration seconds [{default_max_dur}]: ").strip() or default_max_dur
                quality = input(
                    f"cache quality (360p/480p/720p/1080p) [{default_quality}]: "
                ).strip() or default_quality

            if not channel_key:
                print("[ERROR] channel is required.")
                if not auto_mode:
                    input("\nPress Enter to continue...")
                continue

            try:
                min_val = float(min_dur)
                max_val = float(max_dur)
            except ValueError:
                print("[ERROR] Invalid duration values.")
                if not auto_mode:
                    input("\nPress Enter to continue...")
                continue

            try:
                result = build_short_from_index_auto(
                    channel_key=channel_key,
                    video_id=video_id or None,
                    min_duration=min_val,
                    max_duration=max_val,
                    format_shorts=True,
                    max_quality=quality,
                    auto_pick=auto_pick,
                    mark_index=True,
                )
                print(f"\n[OK] Short built: {result.output_path}")
                print(f"  source: {result.selection.selection_source} {result.selection.start_time:.1f}-{result.selection.end_time:.1f}s")
            except Exception as e:
                print(f"[ERROR] Build failed: {e}")
                if not auto_mode:
                    input("\nPress Enter to continue...")
                continue

            # Optional upload (API uploader supports multiple channels)
            auto_upload = env_truthy("YT_VIDEO_LAB_AUTO_UPLOAD", "false")
            if auto_mode:
                do_upload = auto_upload
            else:
                default_upload = "y" if auto_upload else "n"
                raw = input(f"Upload via API as unlisted? (y/N) [{default_upload}]: ").strip().lower()
                if not raw:
                    raw = default_upload
                do_upload = raw == "y"
            if do_upload:
                try:
                    from modules.communication.youtube_shorts.src.youtube_uploader import YouTubeShortsUploader

                    uploader = YouTubeShortsUploader(channel=channel_key)
                    resolved_video_id = result.selection.source_video_id or video_id or ""
                    title_default = (
                        os.getenv("YT_VIDEO_LAB_TITLE", "").strip()
                        or result.selection.title_hint
                        or (f"Clip {resolved_video_id}" if resolved_video_id else "Clip")
                    )
                    desc_default = (
                        os.getenv("YT_VIDEO_LAB_DESCRIPTION", "").strip()
                        or result.selection.description_hint
                        or (f"Clip from {resolved_video_id}" if resolved_video_id else "Clip from archive")
                    )
                    privacy = os.getenv("YT_VIDEO_LAB_PRIVACY", "unlisted").strip().lower() or "unlisted"

                    if auto_mode:
                        title = title_default
                        description = desc_default
                    else:
                        title = input(f"Title [{title_default}]: ").strip() or title_default
                        description = input(f"Description [{desc_default}]: ").strip() or desc_default

                    url = uploader.upload_short(
                        video_path=result.output_path,
                        title=title,
                        description=description,
                        privacy=privacy,
                    )
                    print(f"[OK] Uploaded: {url}")
                except Exception as e:
                    print(f"[ERROR] Upload failed: {e}")

            if not auto_mode:
                input("\nPress Enter to continue...")
            continue

        if choice == "1":
            video_id = input("video_id (YouTube ID): ").strip()
            start = input("start time (sec or mm:ss): ").strip()
            end = input("end time (sec or mm:ss): ").strip()
            explicit_path = input("optional source path (leave blank to use cache): ").strip()
            use_shorts = input("format to Shorts 9:16? (y/N): ").strip().lower() == "y"

            try:
                raw_path, shorts_path = export_clip(
                    video_id=video_id,
                    start_time=start,
                    end_time=end,
                    source_path=explicit_path or None,
                    format_shorts=use_shorts,
                )
                print(f"\n[OK] Clip saved: {raw_path}")
                if shorts_path:
                    print(f"[OK] Shorts formatted: {shorts_path}")
            except ClipExportError as e:
                print(f"[ERROR] {e}")
            input("\nPress Enter to continue...")
            continue

        if choice == "2":
            path = input("MP4 path to format: ").strip()
            try:
                editor = VideoEditor()
                formatted = editor.ensure_shorts_format(path)
                print(f"\n[OK] Shorts formatted: {formatted}")
            except VideoEditorError as e:
                print(f"[ERROR] {e}")
            except Exception as e:
                print(f"[ERROR] Failed: {e}")
            input("\nPress Enter to continue...")
            continue

        print("[ERROR] Invalid choice")


def _handle_antifafm_broadcaster_menu() -> None:
    """Handle antifaFM Broadcaster submenu (Radio -> YouTube Live)."""
    print("\n[DAE] antifaFM Broadcaster")
    print("=" * 60)
    print("Streams antifaFM.com radio to YouTube Live via FFmpeg")
    print("Icecast -> FFmpeg -> RTMP -> YouTube Live")
    print("=" * 60)

    # === PREFLIGHT CHECK (ANTIFAFM_PREFLIGHT_RELOCATION_AUDIT_20260516) ===
    # Show OBS/YouTube readiness before broadcaster menu
    if PREFLIGHT_AVAILABLE:
        ready, status_msg = preflight_check_for_menu(
            require_obs=True,  # Strict: OBS required for broadcaster
            require_youtube=True,
        )
        print("\n" + status_msg)
        print("=" * 60)
        if not ready:
            print("[WARN] Not all components ready. Broadcasting may fail.")
            proceed = input("Continue anyway? [Y/n]: ").strip().lower()
            if proceed == 'n':
                return
        print()

    try:
        from modules.platform_integration.antifafm_broadcaster.src import AntifaFMBroadcaster
    except ImportError as e:
        print(f"[ERROR] Broadcaster module not available: {e}")
        input("\nPress Enter to continue...")
        return

    broadcaster = AntifaFMBroadcaster(enable_ai_monitoring=False)
    status = broadcaster.get_status()

    # === PREFLIGHT CHECK ===
    # If stream is running, check health and uptime
    if status['status'] == 'broadcasting':
        uptime_sec = status.get('uptime_seconds', 0) or 0
        uptime_hrs = uptime_sec / 3600
        health = status.get('health', {})
        health_state = health.get('state', 'unknown')
        restart_count = health.get('restart_count', 0)

        print("\n" + "=" * 60)
        print("[PREFLIGHT] Stream is LIVE")
        print("=" * 60)
        print(f"  Uptime:        {status.get('uptime_formatted', 'N/A')} ({uptime_hrs:.1f} hours)")
        print(f"  Health:        {health_state}")
        print(f"  Restarts:      {restart_count}")

        # Check if stream has been running too long (>10 hours)
        if uptime_hrs > 10:
            print()
            print("[WARN] Stream has been running for over 10 hours!")
            print("       Long-running streams can degrade. Restart recommended.")
            print()
            restart = input("Restart stream now? [y/N]: ").strip().lower()
            if restart == 'y':
                print("[RADIO] Restarting broadcast...")
                asyncio.run(broadcaster.stop())
                import time
                time.sleep(3)  # Brief pause before restart
                success = asyncio.run(broadcaster.start())
                if success:
                    print("[OK] Broadcast restarted successfully")
                else:
                    print("[ERROR] Restart failed - check logs")
                status = broadcaster.get_status()
        print("=" * 60)

    while True:
        print("\n" + "-" * 60)
        print(f"Status: {status['status']}")
        print(f"Stream URL: {status['stream_url']}")
        print(f"Visual: {status['visual_path']}")
        print(f"Stream Key: {'configured' if status['stream_key_configured'] else 'NOT SET'}")
        if status['uptime_formatted']:
            print(f"Uptime: {status['uptime_formatted']}")
        print("-" * 60)
        print("1. Start broadcast")
        print("2. Stop broadcast")
        print("3. Refresh status")
        print("4. View telemetry (last 10)")
        print("-" * 60)
        print("== SCHEMA TESTING ==")
        print("5. [TEST] Cycle through all schemas")
        print("6. [TEST] Lookup karaoke lyrics for song")
        print("7. [TEST] View lyrics cache stats")
        print("8. [OPS] Set schema signal (for live switching)")
        print("-" * 60)
        print("== DIAGNOSTICS ==")
        print("9. [HEALTH] View stream health details")
        print("-" * 60)
        print("0. Back")
        print("-" * 60)

        choice = input("antifafm> ").strip()

        if choice == "0":
            break

        if choice == "1":
            if not status['stream_key_configured']:
                print("[ERROR] Set ANTIFAFM_YOUTUBE_STREAM_KEY first")
                input("\nPress Enter to continue...")
                continue
            print("[RADIO] Starting broadcast...")
            success = asyncio.run(broadcaster.start())
            if success:
                print("[OK] Broadcasting to YouTube Live")
            else:
                print("[ERROR] Failed to start broadcast")
            status = broadcaster.get_status()
            continue

        if choice == "2":
            print("[RADIO] Stopping broadcast...")
            asyncio.run(broadcaster.stop())
            print("[OK] Broadcast stopped")
            status = broadcaster.get_status()
            continue

        if choice == "3":
            status = broadcaster.get_status()
            print(f"[OK] Status refreshed: {status['status']}")
            continue

        if choice == "4":
            telemetry_path = broadcaster.telemetry_path
            if telemetry_path.exists():
                import json
                with open(telemetry_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                print(f"\n[TELEMETRY] Last 10 entries from {telemetry_path}:")
                for line in lines[-10:]:
                    try:
                        entry = json.loads(line)
                        print(f"  {entry['timestamp']} | {entry['status']} | uptime={entry['uptime_seconds']:.0f}s")
                    except Exception:
                        print(f"  {line.strip()}")
            else:
                print("[INFO] No telemetry file yet (starts after first broadcast)")
            input("\nPress Enter to continue...")
            continue

        if choice == "5":
            _test_all_schemas()
            continue

        if choice == "6":
            _test_karaoke_lookup()
            continue

        if choice == "7":
            _show_lyrics_cache_stats()
            continue

        if choice == "8":
            _set_schema_signal()
            continue

        if choice == "9":
            # Show detailed health diagnostics
            print("\n[HEALTH] Stream Health Details")
            print("=" * 60)
            status = broadcaster.get_status()
            health = status.get('health', {})
            streamer = status.get('streamer', {})

            print(f"  Status:          {status.get('status', 'unknown')}")
            print(f"  Uptime:          {status.get('uptime_formatted', 'N/A')}")
            uptime_sec = status.get('uptime_seconds', 0) or 0
            print(f"  Uptime (hours):  {uptime_sec / 3600:.2f}")
            print()
            print("  [Health Monitor]")
            print(f"    State:         {health.get('state', 'N/A')}")
            print(f"    Restart count: {health.get('restart_count', 0)}")
            print(f"    Last check:    {health.get('last_check', 'N/A')}")
            print()
            print("  [FFmpeg Streamer]")
            print(f"    Running:       {streamer.get('running', False)}")
            print(f"    Healthy:       {streamer.get('healthy', False)}")
            print(f"    Frame count:   {streamer.get('frame_count', 'N/A')}")

            # Show last 3 telemetry entries
            telemetry_path = broadcaster.telemetry_path
            if telemetry_path.exists():
                import json
                with open(telemetry_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                print()
                print("  [Recent Telemetry]")
                for line in lines[-3:]:
                    try:
                        entry = json.loads(line)
                        print(f"    {entry['timestamp'][:19]} | {entry['status']} | up={entry['uptime_seconds']:.0f}s")
                    except Exception:
                        pass
            print("=" * 60)
            input("\nPress Enter to continue...")
            continue

        print("[ERROR] Invalid choice")


def _test_all_schemas() -> None:
    """Cycle through all schemas and show FFmpeg filters."""
    try:
        from modules.platform_integration.antifafm_broadcaster.src.scheme_manager import (
            SchemeManager, OutputScheme
        )
    except ImportError as e:
        print(f"[ERROR] Could not import scheme_manager: {e}")
        input("\nPress Enter to continue...")
        return

    manager = SchemeManager()
    print("\n[TEST] Cycling through all schemas...")
    print("=" * 60)
    for scheme in OutputScheme:
        manager.set_scheme(scheme)
        filter_str = manager.build_ffmpeg_filter()
        print(f"\n{scheme.value}:")
        print(f"  Filter: {filter_str[:80]}...")
    print("=" * 60)
    input("\nPress Enter to continue...")


def _test_karaoke_lookup() -> None:
    """Test karaoke lyrics lookup for a specific song."""
    try:
        from modules.platform_integration.antifafm_broadcaster.scripts.launch import (
            get_cached_lyrics
        )
    except ImportError as e:
        print(f"[ERROR] Could not import launch: {e}")
        input("\nPress Enter to continue...")
        return

    print("\n[TEST] Karaoke Lyrics Lookup")
    print("=" * 60)
    artist = input("Artist (or Enter for 'UnDaoDu'): ").strip() or "UnDaoDu"
    title = input("Title: ").strip()
    if not title:
        print("[ERROR] Title required")
        input("\nPress Enter to continue...")
        return

    lyrics = get_cached_lyrics(artist, title)
    if lyrics:
        print(f"\n[OK] Found {len(lyrics)} lines:")
        for ts, text in lyrics[:10]:
            mins, secs = ts // 60000, (ts % 60000) // 1000
            print(f"  [{mins:02d}:{secs:02d}] {text[:60]}")
        if len(lyrics) > 10:
            print(f"  ... and {len(lyrics) - 10} more lines")
    else:
        print("[MISS] No lyrics found in cache")
    input("\nPress Enter to continue...")


def _show_lyrics_cache_stats() -> None:
    """Show lyrics cache statistics with source breakdown."""
    try:
        from modules.platform_integration.antifafm_broadcaster.scripts.launch import (
            _get_lyrics_db
        )
    except ImportError as e:
        print(f"[ERROR] Could not import launch: {e}")
        input("\nPress Enter to continue...")
        return

    print("\n[LYRICS CACHE] Statistics")
    print("=" * 60)
    try:
        conn = _get_lyrics_db()
        # Get total
        cursor = conn.execute("SELECT COUNT(*) FROM modules_lyrics_cache")
        total = cursor.fetchone()[0]
        print(f"  Total songs: {total}")

        # Get breakdown by source
        cursor = conn.execute(
            "SELECT source, COUNT(*) FROM modules_lyrics_cache GROUP BY source ORDER BY COUNT(*) DESC"
        )
        print(f"  By source:")
        for source, count in cursor.fetchall():
            print(f"    {source}: {count}")
    except Exception as e:
        print(f"[ERROR] Database error: {e}")
    print("=" * 60)
    input("\nPress Enter to continue...")


def _set_schema_signal() -> None:
    """Set schema signal for live switching."""
    try:
        from modules.platform_integration.antifafm_broadcaster.src.scheme_manager import (
            OutputScheme, write_scheme_signal, read_scheme_signal
        )
    except ImportError as e:
        print(f"[ERROR] Could not import scheme_manager: {e}")
        input("\nPress Enter to continue...")
        return

    print("\n[OPS] Schema Signal Control")
    print("=" * 60)
    print("Available schemas:")
    for i, scheme in enumerate(OutputScheme, 1):
        print(f"  {i}. {scheme.value}")
    print("=" * 60)
    choice = input("\nSelect schema (or Enter to read current): ").strip()
    if not choice:
        current, ts = read_scheme_signal()
        if current:
            print(f"[INFO] Current signal: {current} (set at {ts})")
        else:
            print("[INFO] No signal currently set")
    else:
        try:
            scheme = list(OutputScheme)[int(choice) - 1]
            write_scheme_signal(scheme.value)
            print(f"[OK] Signal set to: {scheme.value}")
        except (ValueError, IndexError):
            print("[ERROR] Invalid selection")
    input("\nPress Enter to continue...")
