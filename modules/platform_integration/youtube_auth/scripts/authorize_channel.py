"""Finite ordinary sign-in for one isolated YouTube channel; never uploads."""
from __future__ import annotations

import argparse
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

import psutil


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def emit(status, **fields):
    print(json.dumps({"owner": "youtube-channel-reconnect", "status": status,
                      "observed_at": datetime.now(timezone.utc).isoformat(), **fields}), flush=True)


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Configuration only; no browser or provider request")
    mode.add_argument("--execute", action="store_true", help="One ordinary sign-in, then exact identity qualification")
    mode.add_argument("--verify", action="store_true", help="Read back an existing isolated binding; no sign-in or save")
    parser.add_argument("--channel", required=True, choices=("move2japan", "undaodu", "antifafm"))
    parser.add_argument("--expected-channel-id", required=True)
    parser.add_argument("--token-output", required=True)
    parser.add_argument("--host-root", required=True, help="Authorized host owning the existing environment and clients")
    parser.add_argument("--source-head", required=True, help="Independently qualified exact source commit")
    parser.add_argument("--stop-file", required=True, help="Task-owned STOP path; any file holds this operation")
    parser.add_argument("--timeout-seconds", type=int, default=180, choices=range(1, 181), metavar="1..180")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def git(root, *args):
    return subprocess.check_output(["git", "-c", "core.fsmonitor=false", *args],
        cwd=root, text=True, stderr=subprocess.DEVNULL, timeout=10).strip()


def plain_existing(path):
    import stat
    for item in (path, *path.parents):
        value = item.lstat()
        require(not stat.S_ISLNK(value.st_mode)
                and not (getattr(value, "st_file_attributes", 0) & 0x400), "host_path_unsafe")
    require(path.is_file() and path.stat().st_nlink == 1 and path.stat().st_size <= 1024 * 1024,
            "host_configuration_unsafe")


def qualified_runtime(source, expected_head):
    require(os.name == "nt" and sys.dont_write_bytecode and sys.flags.isolated, "native_runtime_required")
    require(re.fullmatch(r"[a-f0-9]{40}", expected_head), "source_head_required")
    require(git(source, "rev-parse", "HEAD") == expected_head
            and not git(source, "status", "--porcelain"), "qualified_source_changed")
    common = Path(git(source, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    python = common.parent / ".venv/Scripts/python.exe"
    require(Path(sys.executable).samefile(python), "vetted_interpreter_required")
    return python


AUTH_NAMES = ("YOUTUBE_SCOPES", "YT_AUTOMATION_STOP_FILE", "CHROME_PATH", "EDGE_PATH",
              "OAUTH_PORT_SET1", "OAUTH_PORT_SET10")


def auth_key(key):
    return key in AUTH_NAMES or key.startswith((
        "GOOGLE_CLIENT_SECRETS_FILE_", "OAUTH_TOKEN_FILE_", "YT_UPLOAD_ISOLATED_TOKEN_FILE_"))


def host_configuration(host):
    """Pin the complete selected configuration, including absent entries."""
    from dotenv import dotenv_values
    path = host / ".env"
    plain_existing(path)
    before = path.stat()
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        data = stream.read(1024 * 1024 + 1)
    after = path.stat()
    identity = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    require(identity(before) == identity(opened) == identity(after)
            and len(data) == before.st_size, "host_configuration_changed")
    configured = dotenv_values(stream=io.StringIO(data.decode("utf-8")), interpolate=False)
    result = {}
    for key, value in configured.items():
        if value is not None and auth_key(key):
            require("${" not in value, "host_configuration_not_literal")
            if key.startswith(("GOOGLE_CLIENT_SECRETS_FILE_", "OAUTH_TOKEN_FILE_")) or key == "YT_AUTOMATION_STOP_FILE":
                item = Path(value)
                require(".." not in item.parts, "host_configuration_changed")
                value = str(item if item.is_absolute() else host / item)
            result[key] = value
    result.setdefault("YT_AUTOMATION_STOP_FILE", str(host / "memory/STOP_YT_AUTOMATION"))
    return result


def run(args):
    source = Path(__file__).resolve().parents[4]
    script = source / "modules/platform_integration/youtube_auth/scripts/authorize_channel.py"
    python = qualified_runtime(source, args.source_head)
    host, token, stop = Path(args.host_root), Path(args.token_output), Path(args.stop_file)
    require(all(p.is_absolute() for p in (host, token, stop)), "absolute_paths_required")
    require(re.fullmatch(r"UC[\w-]{22}", args.expected_channel_id, re.ASCII), "exact_channel_required")
    context = vars(args).copy()
    context.pop("child")
    fingerprint = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()

    if args.child:
        owner = psutil.Process(int(os.environ["YT_CHANNEL_PARENT_PID"]))
        require(owner.is_running() and owner.create_time() == float(os.environ["YT_CHANNEL_PARENT_CREATED"]),
                "parent_required")
        require(os.environ.get("YT_CHANNEL_CONTEXT") == fingerprint, "parent_context_required")
        observed = owner.cmdline()
        require(len(observed) > 3 and observed[1:3] == ["-I", "-B"]
                and Path(observed[3]).samefile(script), "parent_script_required")
        parsed = parse(observed[4:])
        require(not parsed.child and vars(parsed) == {**vars(args), "child": False}, "parent_arguments_required")
        direct = psutil.Process(os.getppid())
        if not Path(owner.exe()).samefile(python):
            require(Path(owner.exe()).samefile(sys._base_executable) and direct.pid != owner.pid,
                    "parent_executable_required")
            launcher = owner.parent()
            require(launcher is not None and Path(launcher.exe()).samefile(python)
                    and launcher.create_time() <= owner.create_time()
                    and launcher.cmdline()[1:] == observed[1:], "parent_launcher_required")
        if direct.pid != owner.pid:
            require(direct.ppid() == owner.pid and Path(direct.exe()).samefile(python)
                    and direct.cmdline()[1:] == sys.orig_argv[1:], "child_launcher_required")
        import ctypes
        active = ctypes.c_int()
        require(ctypes.windll.kernel32.IsProcessInJob(ctypes.c_void_p(-1), None, ctypes.byref(active))
                and active.value, "native_job_required")
        remaining = float(os.environ["YT_CHANNEL_DEADLINE"]) - time.time()
        require(0 < remaining <= args.timeout_seconds, "parent_deadline_required")
    else:
        remaining = args.timeout_seconds

    # Populate only the approved host configuration before importing its package.
    selected = host_configuration(host)
    config_hash = hashlib.sha256(json.dumps(selected, sort_keys=True).encode()).hexdigest()
    selector = f"YT_UPLOAD_ISOLATED_TOKEN_FILE_{args.channel.upper()}"
    require(selector not in selected or selected[selector] == str(token), "binding_selector_changed")
    projected = {**selected, selector: str(token)}
    if args.child:
        inherited = {key: value for key, value in os.environ.items() if auth_key(key)}
        require(inherited == projected and os.environ.get("YT_CHANNEL_CONFIG") == config_hash,
                "host_configuration_changed")
    for key in list(os.environ):
        if auth_key(key):
            del os.environ[key]
    os.environ.update(projected)
    # The approved host configuration is explicit. Do not import another checkout's .env.
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    sys.path.insert(0, str(source))
    from modules.platform_integration.youtube_auth.src.channel_store_guard import (
        absolute_auth_environment, make_store_admission,
    )
    environment = absolute_auth_environment(host_root=host)
    environment[selector] = str(token)
    store_guard = make_store_admission(token, timeout_seconds=remaining, stop_path=stop)

    def guard():
        require(host_configuration(host) == selected, "host_configuration_changed")
        return store_guard()

    guard()

    if args.child:
        ended = threading.Event()

        def watch():
            while not ended.wait(1):
                try:
                    guard()
                except BaseException:
                    os._exit(73)

        threading.Thread(target=watch, daemon=True).start()
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                if args.execute:
                    from modules.platform_integration.youtube_auth.src.channel_reconnect import authorize_isolated_channel
                    result = authorize_isolated_channel(args.channel, args.expected_channel_id, token,
                        env=environment, check_admission=guard,
                        timeout_seconds=max(1, int(remaining)))
                elif args.verify:
                    from modules.platform_integration.youtube_auth.src.channel_credentials import get_isolated_authenticated_service
                    service = get_isolated_authenticated_service(args.channel, args.expected_channel_id,
                        token, env=environment, check_admission=guard)
                    service.close()
                    result = {"status": "provider_identity_verified"}
                else:
                    from modules.platform_integration.youtube_auth.src.channel_credentials import _inputs
                    with _inputs(args.channel, args.expected_channel_id, token, environment, guard, creating=True):
                        result = {"status": "configuration_ready_provider_unverified"}
            emit(result["status"], channel_key=args.channel, channel_id=args.expected_channel_id,
                 source_head=args.source_head, browser_authorization_performed=bool(args.execute))
        finally:
            ended.set()
        return 0

    allowed = {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "USERPROFILE", "HOMEDRIVE",
               "HOMEPATH", "LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA"}
    child_env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    for key, value in environment.items():
        if auth_key(key):
            child_env[key] = value
    child_env.update(YT_CHANNEL_PARENT_PID=str(os.getpid()),
        YT_CHANNEL_PARENT_CREATED=repr(psutil.Process().create_time()), YT_CHANNEL_CONTEXT=fingerprint,
        YT_CHANNEL_CONFIG=config_hash,
        YT_CHANNEL_DEADLINE=repr(time.time() + remaining), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
        PYTHON_DOTENV_DISABLED="1")
    from modules.infrastructure.foundups_mcp_bridge.src.reddog_bounded_child_process import bounded_child_runner
    completed = threading.Event()

    def heartbeat():
        while not completed.wait(20):
            emit("bounded_callback_worker_heartbeat", channel_key=args.channel)

    threading.Thread(target=heartbeat, daemon=True).start()
    emit("bounded_callback_worker_start", channel_key=args.channel, timeout_seconds=args.timeout_seconds)
    try:
        argv = [str(python), "-I", "-B", str(script), *sys.argv[1:], "--child"]
        result = bounded_child_runner(argv, cwd=str(host), env=child_env, timeout=remaining + 5,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, shell=False,
            creationflags=subprocess.CREATE_NO_WINDOW)
        require(not result.output_oversized and not result.output_read_failed, "worker_output_unknown")
        body = json.loads(result.stdout)
        fields = {"owner", "status", "observed_at", "channel_key", "channel_id", "source_head",
                  "browser_authorization_performed", "error_class", "reason"}
        require(type(body) is dict and set(body) <= fields
                and body.get("owner") == "youtube-channel-reconnect", "worker_output_unknown")
        if result.returncode == 0:
            expected_status = ("bound" if args.execute else "provider_identity_verified" if args.verify
                               else "configuration_ready_provider_unverified")
            require(body.get("status") == expected_status and body.get("channel_key") == args.channel
                    and body.get("channel_id") == args.expected_channel_id
                    and body.get("source_head") == args.source_head, "worker_output_unknown")
        else:
            require(body.get("status") == "held_or_unknown", "worker_output_unknown")
        print(json.dumps(body), flush=True)
        return result.returncode
    finally:
        completed.set()


def main():
    try:
        return run(parse())
    except BaseException as exc:
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
        reason = getattr(exc, "reason", None)
        safe = {"reason": reason} if (type(exc).__name__ == "ChannelReconnectBlocked"
                and isinstance(reason, str) and re.fullmatch(r"[a-z_]{1,48}", reason)) else {}
        emit("held_or_unknown", error_class=type(exc).__name__, **safe)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
