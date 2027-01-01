"""Repository CLI contracts with synthetic configuration and no auth/provider IO."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import pytest


@pytest.fixture
def cli():
    path = Path(__file__).parents[1] / "scripts/authorize_channel.py"
    spec = importlib.util.spec_from_file_location("_isolated_channel_cli_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def request(cli, host):
    return cli.parse(["--check", "--channel", "move2japan", "--expected-channel-id",
        "UC" + "a" * 22, "--token-output", str(host / "bound.json"), "--host-root", str(host),
        "--source-head", "a" * 40, "--stop-file", str(host / "STOP")])


def test_no_implicit_live_mode(cli):
    with pytest.raises(SystemExit):
        cli.parse([])
    with pytest.raises(SystemExit):
        cli.parse(["--check", "--execute"])


@pytest.mark.parametrize("value", ["0", "-1", "181", "true"])
def test_unbounded_or_malformed_deadline_refused(cli, tmp_path, value):
    args = ["--check", "--channel", "move2japan", "--expected-channel-id", "UC" + "a" * 22,
        "--token-output", str(tmp_path / "bound.json"), "--host-root", str(tmp_path),
        "--source-head", "a" * 40, "--stop-file", str(tmp_path / "STOP"), "--timeout-seconds", value]
    with pytest.raises(SystemExit):
        cli.parse(args)


def test_host_configuration_drops_unrelated_and_preserves_absence(cli, tmp_path, monkeypatch):
    monkeypatch.setenv("CHROME_PATH", "AMBIENT_NOT_APPROVED")
    (tmp_path / ".env").write_text("YOUTUBE_SCOPES=existing\nOAUTH_TOKEN_FILE_1=credentials/old.json\n"
                                  "UNRELATED_PRIVATE_VALUE=not-exported\n", encoding="utf-8")
    config = cli.host_configuration(tmp_path)
    assert "CHROME_PATH" not in config and "UNRELATED_PRIVATE_VALUE" not in config
    assert config["OAUTH_TOKEN_FILE_1"] == str(tmp_path / "credentials/old.json")
    assert config["YT_AUTOMATION_STOP_FILE"] == str(tmp_path / "memory/STOP_YT_AUTOMATION")
    assert os.environ["CHROME_PATH"] == "AMBIENT_NOT_APPROVED"


def test_host_configuration_removal_changes_full_snapshot(cli, tmp_path):
    file = tmp_path / ".env"
    file.write_text("YOUTUBE_SCOPES=existing\nCHROME_PATH=browser.exe\n", encoding="utf-8")
    before = cli.host_configuration(tmp_path)
    file.write_text("YOUTUBE_SCOPES=existing\n", encoding="utf-8")
    assert cli.host_configuration(tmp_path) != before


@pytest.mark.parametrize("content", ["OAUTH_TOKEN_FILE_1=../other.json\n",
    "OAUTH_TOKEN_FILE_1=${AMBIENT_TOKEN}\n"])
def test_host_config_does_not_resolve_ambient_or_parent_paths(cli, tmp_path, content):
    (tmp_path / ".env").write_text(content, encoding="utf-8")
    with pytest.raises(RuntimeError):
        cli.host_configuration(tmp_path)


def test_unqualified_source_stops_before_host_read(cli, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "qualified_runtime", lambda *a: (_ for _ in ()).throw(RuntimeError("held")))
    monkeypatch.setattr(cli, "host_configuration", lambda *a: pytest.fail("private configuration read"))
    with pytest.raises(RuntimeError, match="held"):
        cli.run(request(cli, tmp_path))


def test_parent_projects_only_pinned_configuration_and_existing_broker(cli, tmp_path, monkeypatch, capsys):
    args = request(cli, tmp_path)
    original = ["--check", "--channel", args.channel, "--expected-channel-id", args.expected_channel_id,
        "--token-output", args.token_output, "--host-root", args.host_root, "--source-head", args.source_head,
        "--stop-file", args.stop_file]
    monkeypatch.setattr(cli.sys, "argv", ["authorize_channel.py", *original])
    monkeypatch.setattr(cli, "qualified_runtime", lambda *a: Path(sys.executable))
    # This fixture simulates a qualified Windows runtime on either CI host.
    monkeypatch.setattr(cli.subprocess, "CREATE_NO_WINDOW", 0x08000000, raising=False)
    (tmp_path / ".env").write_text("YOUTUBE_SCOPES=existing\n", encoding="utf-8")
    monkeypatch.setenv("CHROME_PATH", "AMBIENT_NOT_APPROVED")
    monkeypatch.setenv("UNRELATED_PRIVATE_VALUE", "not-exported")
    modules = {
        "modules.platform_integration.youtube_auth": [],
        "modules.platform_integration.youtube_auth.src": [],
        "modules.platform_integration.youtube_auth.src.channel_store_guard": None,
    }
    for name, package in modules.items():
        fake = ModuleType(name)
        if package is not None:
            fake.__path__ = package
        monkeypatch.setitem(sys.modules, name, fake)
    guard = sys.modules["modules.platform_integration.youtube_auth.src.channel_store_guard"]
    guard.absolute_auth_environment = lambda **kw: dict(os.environ)
    guard.make_store_admission = lambda *a, **kw: lambda: True
    calls = []

    def runner(argv, **kwargs):
        calls.append((argv, kwargs))
        body = {"owner": "youtube-channel-reconnect", "status": "configuration_ready_provider_unverified",
                "channel_key": args.channel, "channel_id": args.expected_channel_id, "source_head": args.source_head}
        return SimpleNamespace(stdout=json.dumps(body).encode(), returncode=0,
                               output_oversized=False, output_read_failed=False)

    broker_name = "modules.infrastructure.foundups_mcp_bridge.src.reddog_bounded_child_process"
    broker = ModuleType(broker_name)
    broker.bounded_child_runner = runner
    monkeypatch.setitem(sys.modules, broker_name, broker)
    assert cli.run(args) == 0
    argv, options = calls[0]
    assert argv[1:3] == ["-I", "-B"] and argv[-1] == "--child"
    assert options["timeout"] == 185 and options["shell"] is False
    assert options["creationflags"] == 0x08000000
    projected = options["env"]
    assert "CHROME_PATH" not in projected and "UNRELATED_PRIVATE_VALUE" not in projected
    assert projected["PYTHON_DOTENV_DISABLED"] == "1"
    assert "YT_CHANNEL_CONFIG" in projected and "YT_CHANNEL_CONTEXT" in projected
    assert "AMBIENT_NOT_APPROVED" not in capsys.readouterr().out
