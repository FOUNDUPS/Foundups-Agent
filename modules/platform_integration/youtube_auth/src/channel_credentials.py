"""Pinned YouTube channel credentials. No shared token updates or UI fallback."""

from __future__ import annotations

from contextlib import ExitStack, contextmanager
import json
import logging
import os
from pathlib import Path
import re
import secrets
import stat
import threading

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_httplib2 import AuthorizedHttp
from googleapiclient.discovery import build

from modules.infrastructure.foundups_mcp_bridge.src import (
    reddog_holoindex_acceptance_windows as win,
)

from .channel_store_guard import require_private_store_path

_SETS = {"move2japan": 1, "undaodu": 1, "antifafm": 10}
_MAX_BYTES = 128 * 1024
_TOKEN_URI = "https://oauth2.googleapis.com/token"
_FILE_KEYS = ("OAUTH_TOKEN_FILE", "GOOGLE_CLIENT_SECRETS_FILE", "YT_UPLOAD_ISOLATED_TOKEN_FILE_")


class ChannelReconnectBlocked(RuntimeError):
    """Public failure boundary. Never carry SDK errors, URLs or private paths."""

    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def _require(condition, reason):
    if not condition:
        raise ChannelReconnectBlocked(reason)


def _admit(check):
    try:
        approved = callable(check) and check() is True
    except Exception:
        approved = False
    _require(approved, "admission_denied")


def _host_guard(env, check):
    """Pin routing inputs across consent, including other configured token names."""
    def settings():
        return {k: v for k, v in env.items()
                if k.upper().startswith(_FILE_KEYS + ("OAUTH_PORT_SET", "YOUTUBE_SCOPES"))}

    original = settings()

    def admit():
        _admit(check)
        _require(settings() == original, "configuration_changed")

    return admit


@contextmanager
def _quiet_sdk():
    """Suppress callback and HTTP diagnostics for just this calling thread."""
    tid = threading.get_ident()

    def other_thread(_record):
        return threading.get_ident() != tid

    with ExitStack() as stack:
        for name in (
            "google_auth_oauthlib.flow", "requests_oauthlib.oauth2_session",
            "oauthlib.oauth2.rfc6749.clients.base", "oauthlib.oauth2.rfc6749.parameters",
            "google.auth.transport.requests", "google.oauth2.credentials",
            "googleapiclient.discovery", "googleapiclient.http", "google_auth_httplib2",
            "urllib3.connectionpool", "urllib3.util.retry",
        ):
            logger = logging.getLogger(name)
            logger.addFilter(other_thread)
            stack.callback(logger.removeFilter, other_thread)
        yield


def _unique(pairs):
    obj = dict(pairs)
    _require(len(obj) == len(pairs), "duplicate_field")
    return obj


def _document(data):
    result = json.loads(data, object_pairs_hook=_unique)
    _require(type(result) is dict, "invalid_document")
    return result


def _text(value):
    return type(value) is str and value and value == value.strip()


def _same_scopes(value, scopes):
    return (type(value) in (list, tuple) and len(value) == len(scopes)
            and all(_text(v) for v in value) and set(value) == set(scopes))


def _validate_record(info, client, scopes):
    _require(info.get("type", "authorized_user") == "authorized_user"
             and info.get("client_id") == client["client_id"]
             and info.get("client_secret") == client["client_secret"]
             and info.get("token_uri") == _TOKEN_URI
             and info.get("universe_domain", "googleapis.com") == "googleapis.com",
             "client_mismatch")
    _require(_same_scopes(info.get("scopes"), scopes), "scope_mismatch")
    if "granted_scopes" in info:
        _require(_same_scopes(info["granted_scopes"], scopes), "grant_mismatch")


def _check_mine(service, expected):
    response = service.channels().list(part="id", mine=True).execute(num_retries=0)
    _require(type(response) is dict and "nextPageToken" not in response
             and "prevPageToken" not in response and "error" not in response,
             "channel_ambiguous")
    items = response.get("items")
    page = response.get("pageInfo", {})
    _require(type(items) is list and len(items) == 1 and type(items[0]) is dict
             and items[0].get("id") == expected and type(page) is dict
             and type(page.get("totalResults", 1)) is int and page.get("totalResults", 1) == 1
             and type(page.get("resultsPerPage", 1)) is int and page.get("resultsPerPage", 1) > 0,
             "channel_mismatch")


def _checked_service(creds, client, scopes, expected, admit, *, new=False):
    _require(creds.valid is True and _text(creds.token) and _text(creds.refresh_token),
             "credential_invalid")
    _require(creds.client_id == client["client_id"]
             and creds.client_secret == client["client_secret"]
             and creds.token_uri == _TOKEN_URI, "client_mismatch")
    _require(_same_scopes(creds.scopes, scopes), "scope_mismatch")
    granted = creds.granted_scopes
    if new or granted is not None:
        _require(_same_scopes(granted, scopes), "grant_mismatch")
    with ExitStack() as stack:
        token = creds.token
        service = build("youtube", "v3", http=AuthorizedHttp(creds, max_refresh_attempts=0),
                        cache_discovery=False, static_discovery=True)
        stack.callback(service.close)
        admit()
        _require(creds.valid is True, "credential_invalid")
        _check_mine(service, expected)
        admit()
        _require(creds.valid is True and creds.token == token, "credential_changed")
        stack.pop_all()
        return service


def _path(value):
    path = Path(value)
    _require(path.is_absolute() and re.fullmatch("[A-Za-z]:", path.drive)
             and len(path.parts) > 2 and not path.is_reserved()
             and all(p not in (".", "..") and not p.endswith((".", " ")) and ":" not in p
                     for p in path.parts[1:]), "invalid_path")
    return path


def _file_read(stack, path, parent):
    info = path.lstat()
    identity = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_nlink)
    _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
             and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
             and 0 < info.st_size <= _MAX_BYTES, "file_unsafe")
    fd = win.open_windows_source_file(path, parent, expected_identity=identity)
    stack.callback(os.close, fd)
    win.validate_windows_file_descriptor_exact_path(fd, path)
    with os.fdopen(fd, "rb", closefd=False) as stream:
        raw = stream.read(_MAX_BYTES + 1)
    _require(len(raw) == info.st_size, "read_incomplete")
    win.validate_windows_file_descriptor(fd, path, expected_identity=identity)
    return raw


@contextmanager
def _inputs(key, expected, path, env, admit, *, creating):
    _require(os.name == "nt" and key in _SETS and type(expected) is str
             and re.fullmatch(r"UC[\w-]{22}", expected, re.ASCII), "invalid_target")
    index = _SETS[key]
    target = _path(path)
    _require(target.suffix == ".json", "invalid_path")
    config = _path(env[f"GOOGLE_CLIENT_SECRETS_FILE_{index}"])
    original = _path(env[f"OAUTH_TOKEN_FILE_{index}"])
    scopes = env["YOUTUBE_SCOPES"].split()
    _require(scopes and len(set(scopes)) == len(scopes), "invalid_scopes")
    selector = f"YT_UPLOAD_ISOLATED_TOKEN_FILE_{key.upper()}"
    with ExitStack() as stack:
        parents = {}
        for leaf in (target, config, original):
            for parent in reversed(leaf.parents[:-1]):
                if parent not in parents:
                    lease = win.open_windows_directory_lease(parent, require_delete_authority=False)
                    stack.callback(lease.close)
                    parents[parent] = lease
                _require(parent.parts[1:] == parents[parent].path.parts[1:], "path_alias")
                win.validate_windows_directory_lease_exact_path(parents[parent])
        for name, value in env.items():
            if name == selector:
                _require(str(_path(value)) == str(target), "selector_mismatch")
            elif value and name.upper().startswith(_FILE_KEYS):
                _require(Path(value).resolve() != target, "shared_path")
        if creating:
            _require(not os.path.lexists(target), "target_exists")
        admit()
        data = _document(_file_read(stack, config, parents[config.parent]))
        client = data.get("installed")
        _require(type(client) is dict and "web" not in data and "3pi" not in client
                 and _text(client.get("client_id")) and _text(client.get("client_secret"))
                 and client.get("token_uri") == _TOKEN_URI
                 and client.get("auth_uri") in ("https://accounts.google.com/o/oauth2/auth",
                                                "https://accounts.google.com/o/oauth2/v2/auth"),
                 "client_invalid")
        old = _document(_file_read(stack, original, parents[original.parent]))
        _validate_record(old, client, scopes)
        yield stack, target, parents[target.parent], client, scopes


def _publish(target, parent, payload, admit):
    import msvcrt

    raw = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode()
    _require(0 < len(raw) <= _MAX_BYTES, "binding_size")
    temporary = target.with_name(f".channel-{secrets.token_hex(16)}.pending")
    admit()
    _require(not os.path.lexists(target), "target_exists")
    fd = win.create_windows_destination_file(temporary, parent)
    publishing = published = False
    try:
        # A private parent alone does not prove the new file's inherited ACL.
        win.validate_windows_file_descriptor_exact_path(fd, temporary)
        _require(require_private_store_path(temporary) is True, "pending_permissions")
        view = memoryview(raw)
        while view:
            written = os.write(fd, view)
            _require(0 < written <= len(view), "write_incomplete")
            view = view[written:]
        os.fsync(fd)
        identity = win.validate_windows_file_descriptor(fd, temporary)[:3]

        def verify(path):
            win.validate_windows_directory_lease_exact_path(parent)
            win.validate_windows_file_descriptor_exact_path(fd, path)
            _require(win.validate_windows_file_descriptor(fd, path)[:3] == identity
                     and identity[2] == len(raw), "binding_changed")
            os.lseek(fd, 0, os.SEEK_SET)
            _require(os.read(fd, len(raw) + 1) == raw, "binding_content_changed")

        verify(temporary)
        admit()
        _require(require_private_store_path(temporary) is True, "pending_permissions")
        verify(temporary)
        # Same no-replace primitive as publish_windows_temp_no_replace. Closing
        # and reopening by size and file ID would allow same-size tampering.
        publishing = True
        win._rename_no_replace(msvcrt.get_osfhandle(fd), target)
        published = True
        admit()
        verify(target)
    except BaseException:
        # Once publication may have happened, preserve both names for review.
        if published:
            raise ChannelReconnectBlocked("commit_unverified") from None
        if not publishing:
            os.ftruncate(fd, 0)
        raise
    finally:
        os.close(fd)


def get_isolated_authenticated_service(channel_key, expected_channel_id, token_path, *,
                                       env=None, check_admission=None):
    """Load only the bound identity. Never rewrite a file or start authorization."""
    try:
        env = os.environ if env is None else env
        admit = _host_guard(env, check_admission)
        with _inputs(channel_key, expected_channel_id, token_path, env, admit, creating=False) as inputs:
            stack, target, parent, client, scopes = inputs
            info = _document(_file_read(stack, target, parent))
            _require(info.get("_channel_id") == expected_channel_id
                     and info.get("_channel_key") == channel_key, "marker_mismatch")
            _validate_record(info, client, scopes)
            _require(_text(info.get("refresh_token")) and _text(info.get("token")),
                     "credential_invalid")
            with _quiet_sdk():
                creds = Credentials.from_authorized_user_info(info, scopes=scopes)
                if not creds.valid:
                    admit()
                    creds.refresh(Request())
                return _checked_service(creds, client, scopes, expected_channel_id, admit)
    except ChannelReconnectBlocked:
        raise
    except Exception:
        raise ChannelReconnectBlocked("isolated_load_failed") from None
