"""One supervised OAuth consent for a previously unbound channel on Windows."""

from __future__ import annotations

from contextlib import contextmanager, redirect_stderr, redirect_stdout
import math
import os
from pathlib import Path
import threading
import time

from google_auth_oauthlib.flow import InstalledAppFlow

from modules.infrastructure.shared_utilities.runtime_operation_locking import exclusive_runtime_lock

from .channel_credentials import (
    ChannelReconnectBlocked, _SETS, _checked_service, _document, _host_guard, _inputs,
    _path, _publish, _quiet_sdk, _require, _validate_record,
)
from .oauth_browser import resolve_browser_for_set

# The OS mutex is recursive on the same thread. Block recursive prompts too.
_PROMPTS = {key: threading.Lock() for key in _SETS}


@contextmanager
def _prompt_lease(key, env):
    _require(os.name == "nt" and key in _SETS, "invalid_target")
    source = _path(env[f"GOOGLE_CLIENT_SECRETS_FILE_{_SETS[key]}"])
    name = source.parent / f"youtube-consent-{key}"
    guard = _PROMPTS[key]
    _require(guard.acquire(blocking=False), "prompt_active")
    try:
        with exclusive_runtime_lock(name, timeout_seconds=0.01):
            yield
    finally:
        guard.release()


def _consent(index, client, scopes, env, deadline, admit, *, timeout_seconds):
    # Resolve through the existing Chrome / Edge owner. The installed SDK calls
    # webbrowser.get(browser).open; pass a quoted argv template, never a shell.
    role, executable = resolve_browser_for_set(index)
    path = Path(executable)
    _require(path.is_absolute() and '"' not in executable and "%" not in executable
             and role == {1: "chrome", 10: "edge"}[index], "browser_invalid")
    port = {1: 8080, 10: 8090}[index]
    _require(str(env.get(f"OAUTH_PORT_SET{index}", port)) == str(port), "callback_invalid")
    flow = InstalledAppFlow.from_client_config(
        {"installed": dict(client)}, scopes=list(scopes), autogenerate_code_verifier=True,
    )
    # Only the dedicated, bounded CLI child enters this scope. Keep WSGI
    # fallback diagnostics and callback query parameters out of its pipes.
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        admit()
        # Floating-point cancellation can make the first interval slightly
        # larger than the approved budget. Keep the original hard deadline.
        remaining = min(timeout_seconds, math.ceil(deadline - time.monotonic()))
        _require(remaining > 0, "deadline_elapsed")
        return flow.run_local_server(
            host="localhost", bind_addr="127.0.0.1", port=port,
            open_browser=True, browser=f'"{executable}" %s &',
            authorization_prompt_message=None,
            success_message="Authorization received. Return to the channel check.",
            access_type="offline", prompt="consent", include_granted_scopes="false",
            timeout_seconds=remaining,
        )


def authorize_isolated_channel(channel_key, expected_channel_id, token_path, *,
                               env, check_admission, timeout_seconds=180):
    """Bind one new private .json after the exact receiving account is proven.

    The caller owns the supervised wall deadline and pinned parent ACL/STOP
    proof. Nothing here authorizes an upload or another consent attempt.
    """
    _require(type(timeout_seconds) is int and 1 <= timeout_seconds <= 180, "invalid_timeout")
    deadline = time.monotonic() + timeout_seconds

    try:
        check_host = _host_guard(env, check_admission)

        def admit():
            check_host()
            _require(time.monotonic() < deadline, "deadline_elapsed")

        with _prompt_lease(channel_key, env), _inputs(
            channel_key, expected_channel_id, token_path, env, admit, creating=True,
        ) as inputs, _quiet_sdk():
            _, target, parent, client, scopes = inputs
            index = _SETS[channel_key]

            def before_browser():
                admit()
                _require(not os.path.lexists(target), "target_exists")

            creds = _consent(index, client, scopes, env, deadline, before_browser,
                             timeout_seconds=timeout_seconds)
            admit()
            service = _checked_service(creds, client, scopes, expected_channel_id, admit, new=True)
            service.close()
            info = _document(creds.to_json())
            _validate_record(info, client, scopes)
            _require(info.get("token") == creds.token
                     and info.get("refresh_token") == creds.refresh_token,
                     "serialized_binding_mismatch")
            info.update(_channel_id=expected_channel_id, _channel_key=channel_key)
            _publish(target, parent, info, admit)
            return {"channel_key": channel_key, "channel_id": expected_channel_id,
                    "credential_set": index, "status": "bound"}
    except ChannelReconnectBlocked:
        raise
    except TimeoutError:
        raise ChannelReconnectBlocked("reconnect_timeout") from None
    except Exception:
        raise ChannelReconnectBlocked("reconnect_failed") from None
