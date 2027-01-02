"""Independent contract tests for the RedDog backend manifest generator."""

from __future__ import annotations

import importlib.util
import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
GENERATOR_PATH = REPO_ROOT / "scripts" / "generate_reddog_backend_manifest.py"
SPEC = importlib.util.spec_from_file_location(
    "reddog_backend_manifest_generator", GENERATOR_PATH
)
assert SPEC and SPEC.loader
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


@pytest.fixture(scope="module")
def generated_manifest() -> dict[str, object]:
    """Build the immutable worktree closure once for read-only assertions."""

    return generator.build_manifest()


def test_package_initializers_resolve_relative_imports_from_their_package() -> None:
    initializer = (
        REPO_ROOT
        / "modules"
        / "communication"
        / "moltbot_bridge"
        / "src"
        / "__init__.py"
    )
    module = initializer.with_name("openclaw_dae.py")

    expected = ["modules", "communication", "moltbot_bridge", "src"]
    assert generator._package_parts(initializer) == expected
    assert generator._package_parts(module) == expected


def test_generated_closure_binds_executable_and_dynamic_load_sentinels(
    generated_manifest: dict[str, object],
) -> None:
    manifest = generated_manifest
    runtime = set(manifest["required_runtime_files"])
    tracked = set(generator._tracked_files())

    assert runtime.issubset(tracked)
    assert set(generator.EXECUTABLE_FILES).issubset(runtime)
    required = (
        "holo_index.py",
        "holo_index/docs/HOLO_INDEX_MACHINE_LANGUAGE_SPEC_0102.json",
        "holo_index/query_result_contract_schema.py",
        "scripts/reddog_authoritative_work_state_query_once.py",
        "scripts/reddog_holoindex_incident_repair_once.py",
        "scripts/reddog_holoindex_postmerge_runtime_once.py",
        "scripts/reddog_start_operations_control_once.py",
        "modules/communication/moltbot_bridge/src/reddog_start_operations_control.py",
        "modules/communication/moltbot_bridge/src/"
        "reddog_start_operations_resident_client.py",
        "modules/communication/moltbot_bridge/skillz/reddog_operations/SKILLz.md",
        "modules/communication/moltbot_bridge/src/reddog_authoritative_work_state_query.py",
        "modules/communication/moltbot_bridge/src/openclaw_dae.py",
        "modules/foundups/src/foundup_registry_loader.py",
        "modules/platform_integration/linkedin_agent/src/linkedin_agent.py",
        "holo_index/maintenance_lock.py",
        "holo_index/query_admission.py",
        "holo_index/vector_segment_durability.py",
        "modules/communication/moltbot_bridge/scripts/run_task.py",
        "modules/communication/moltbot_bridge/src/openclaw_supervisor.py",
        "modules/communication/moltbot_bridge/scripts/launch.py",
        "modules/communication/moltbot_bridge/src/"
        "holoindex_postmerge_runtime_controller.py",
        "modules/communication/moltbot_bridge/src/"
        "holoindex_postmerge_runtime_liveness.py",
        "holo_index/owner_acquisition_contract.py",
        "modules/infrastructure/database/src/agent_db.py",
        "modules/infrastructure/database/src/"
        "holoindex_postmerge_claim_contract.py",
        "modules/infrastructure/idle_automation/src/holoindex_postmerge_coordinator.py",
        "modules/infrastructure/database/src/database.py",
        "modules/infrastructure/wsp_core/src/wsp_domain_policy.py",
        "modules/infrastructure/dependency_launcher/src/wsl_agent_runtime.py",
    )
    assert set(required).issubset(runtime)
    assert "modules/infrastructure/database/src/Database.py" not in runtime


def test_generated_closure_binds_isolated_acceptance_entrypoint(
    generated_manifest: dict[str, object],
) -> None:
    manifest = generated_manifest
    entrypoint = "scripts/reddog_holoindex_candidate_acceptance.py"
    acceptance_runtime = {
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_acceptance_guards.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_acceptance_model_copy.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_acceptance_model_descriptors.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_acceptance_windows.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_candidate_acceptance.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_candidate_acceptance_types.py",
        entrypoint,
    }

    assert entrypoint in manifest["required_executable_files"]
    assert entrypoint in manifest["required_bridge_files"]
    assert acceptance_runtime <= set(manifest["required_runtime_files"])
    assert entrypoint in manifest["required_bridge_sha256"]


def test_newly_tracked_imported_runtime_dependency_cannot_be_omitted(
    generated_manifest: dict[str, object],
) -> None:
    importer_relative = "holo_index/core/search_engine.py"
    dependency_relative = "holo_index/core/collection_injections.py"
    importer = REPO_ROOT / importer_relative
    dependency = REPO_ROOT / dependency_relative

    tree = generator._parse_source(importer, importer_relative)
    import_names, _ = generator._imports(tree, importer)
    resolved = generator._resolve_local_module("holo_index.core.collection_injections")
    generated = generated_manifest

    assert "holo_index.core.collection_injections" in import_names
    assert dependency_relative in generator._tracked_file_set()
    assert resolved == dependency
    assert dependency_relative in generated["required_runtime_files"]
    assert generated["required_runtime_sha256"][
        dependency_relative
    ] == generator._digest(dependency)
    assert "holo_index.core.collection_search" in import_names
    assert (
        "holo_index/core/collection_search.py" in generated["required_runtime_sha256"]
    )


def test_untracked_local_import_fails_closed(tmp_path, monkeypatch) -> None:
    importer = tmp_path / "pkg" / "importer.py"
    dependency = tmp_path / "pkg" / "untracked_dependency.py"
    importer.parent.mkdir(parents=True)
    importer.write_text("import pkg.untracked_dependency\n", encoding="utf-8")
    dependency.write_text("VALUE = 1\n", encoding="utf-8")

    monkeypatch.setattr(generator, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(generator, "EXECUTABLE_FILES", ("pkg/importer.py",))
    monkeypatch.setattr(generator, "STATIC_RUNTIME_FILES", ())
    monkeypatch.setattr(generator, "_TRACKED_FILE_CACHE", ("pkg/importer.py",))
    monkeypatch.setattr(
        generator, "_TRACKED_FILE_SET_CACHE", frozenset({"pkg/importer.py"})
    )

    with pytest.raises(
        ValueError, match=r"untracked_runtime_dependency:pkg/untracked_dependency\.py"
    ):
        generator.build_manifest()


def _assert_signer_and_memex_runtime_files(generated: dict) -> None:
    required = generated["required_runtime_sha256"]
    expected = (
        "modules/communication/moltbot_bridge/src/"
        "reddog_signer_mutual_peer_handshake.py",
        "modules/communication/moltbot_bridge/src/reddog_signer_socket_schema.py",
        "modules/communication/moltbot_bridge/src/"
        "reddog_signer_system_service_entrypoint.py",
        "modules/communication/moltbot_bridge/src/"
        "foundup_memex_verified_outcome_validation.py",
        "modules/communication/moltbot_bridge/src/"
        "foundup_verified_outcome_root_authority.py",
        "modules/communication/moltbot_bridge/src/"
        "reddog_signer_current_generation_runtime_binding.py",
        "modules/communication/moltbot_bridge/src/"
        "reddog_signer_current_generation_use_time_gate.py",
        "modules/communication/moltbot_bridge/src/reddog_authoritative_use_lease.py",
        "modules/ai_intelligence/digital_twin/src/principal_memex_contract.py",
        "modules/ai_intelligence/digital_twin/src/principal_memex_projection.py",
        "modules/communication/moltbot_bridge/src/reddog_principal_memex_disclosure.py",
        "modules/communication/moltbot_bridge/src/"
        "reddog_principal_memex_resident_admission.py",
        "modules/communication/moltbot_bridge/src/"
        "reddog_principal_memex_live_resident_source_supply.py",
    )
    assert all(path in required for path in expected)
    for filename in (
        "reddog_grant_authority_service.py",
        "reddog_grant_authority_high_service.py",
        "reddog_grant_authority_runtime_dependencies.py",
        "reddog_grant_authority_wsp71_permission_rehydration.py",
        "foundup_verified_outcome_root_authority_client.py",
        "foundup_verified_outcome_root_authority_protocol.py",
        "foundup_verified_outcome_root_authority_service.py",
        "foundup_verified_outcome_root_authority_service_entrypoint.py",
        "foundup_verified_outcome_root_authority_socket_service.py",
        "foundup_verified_outcome_root_authority_state.py",
    ):
        assert "modules/communication/moltbot_bridge/src/" + filename in required


def _assert_registry_and_builder_runtime_files(generated: dict[str, object]) -> None:
    required = generated["required_runtime_sha256"]
    assert (
        "modules/infrastructure/wre_core/skillz/skills_registry_v2.json"
        in generated["required_runtime_files"]
    )
    for relative in (
        "modules/infrastructure/wre_core/skillz/skills_registry_v2.json",
        "modules/infrastructure/wre_core/skillz/auto_test_registry_audit/SKILLz.md",
        "modules/infrastructure/wre_core/src/wre_pytest_exact_id_collector.py",
        "modules/infrastructure/wre_core/src/wre_test_registry_differential_plan_runtime.py",
        "modules/infrastructure/wre_core/src/wre_git_bounded_io.py",
        "modules/infrastructure/wre_core/src/wre_git_process_io.py",
        "modules/infrastructure/wre_core/src/wre_git_tree_manifest.py",
        "modules/infrastructure/wre_core/src/wre_test_registry_git_binding.py",
        "modules/infrastructure/wre_core/src/wre_test_registry_impact_binding.py",
        "modules/infrastructure/wre_core/src/wre_test_registry_scope_plan.py",
        "modules/infrastructure/wre_core/src/wre_recognized_dependency_binding.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_query_runtime_builder_dependency_composition_contract.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_query_runtime_builder_dependency_composition.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_query_runtime_builder_runtime_composition_contract.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_query_runtime_builder_runtime_composition.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_query_runtime_builder_child_contract.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_query_runtime_builder_child.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_bounded_child_process.py",
    ):
        assert relative in required
    for relative in (
        "extensions/reddog/start_operations_python_bootstrap.py",
        "scripts/reddog_holoindex_owner_service_once.py",
        "modules/communication/moltbot_bridge/src/reddog_holoindex_task_dispatch.py",
        "holo_index/module_intent_snapshot.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_query_replica_manifest.py",
        "modules/infrastructure/foundups_mcp_bridge/src/"
        "reddog_holoindex_owner_acquisition.py",
    ):
        assert relative in required


def test_checked_in_manifest_matches_independent_generation(
    generated_manifest: dict[str, object],
) -> None:
    checked_in = json.loads(generator.MANIFEST_PATH.read_text(encoding="utf-8"))
    generated = generated_manifest

    assert checked_in == generated
    assert generator.MANIFEST_PATH.stat().st_size <= 360 * 1024
    lf_bytes = generator.MANIFEST_PATH.read_bytes().replace(b"\r\n", b"\n")
    assert len(lf_bytes.replace(b"\n", b"\r\n")) <= 360 * 1024
    assert "modules/platform_integration/social_media_orchestrator/src/petition_campaign.py" in generated["required_runtime_files"]
    _assert_registry_and_builder_runtime_files(generated)
    _assert_signer_and_memex_runtime_files(generated)
    result_module = (
        "modules/communication/moltbot_bridge/src/"
        "reddog_main_readonly_operational_bootstrap_result.py"
    )
    assert generated["required_runtime_files"].count(result_module) == 1
    assert result_module in generated["required_runtime_sha256"]
    _assert_manifest_digest_pin(generated)


def _assert_manifest_digest_pin(generated: dict[str, object]) -> None:
    for member in (
        'modules/communication/livechat/src/operator_stream_schedule_owner.py',
        'modules/communication/livechat/src/operator_video_policy_owner.py',
        'modules/communication/livechat/src/video_policy.py',
        'modules/platform_integration/youtube_shorts_scheduler/src/video_policy.py',
        'modules/ai_intelligence/ai_gateway/src/model_autoresearch_canonical_prompt_guard.py',
        'modules/ai_intelligence/ai_gateway/src/model_autoresearch_configured_gateway_atomic_create.py',
        'modules/ai_intelligence/ai_gateway/src/model_autoresearch_configured_gateway_durability.py',
        'modules/ai_intelligence/ai_gateway/src/model_autoresearch_configured_gateway_evidence.py',
        'modules/ai_intelligence/ai_gateway/src/model_autoresearch_configured_gateway_posix_recovery.py',
        'modules/ai_intelligence/ai_gateway/src/youtube_model_routing.py',
    ):
        assert member in generated["required_runtime_files"]
    digest = generator.canonical_manifest_digest(generated)
    for isolated_owner in ('channel_credentials.py', 'channel_store_guard.py'):
        assert ('modules/platform_integration/youtube_auth/src/' + isolated_owner
                in generated['required_runtime_files'])
    assert 'modules/platform_integration/social_media_orchestrator/src/content/publication_reconciliation.py' in generated['required_runtime_files']
    for resident_member in (
        'modules/communication/moltbot_bridge/src/reddog_resident_foundup_memex_config.py',
        'modules/communication/moltbot_bridge/src/reddog_resident_memory_context.py',
        'modules/communication/moltbot_bridge/src/reddog_scheduled_resident_reconcile.py',
        'modules/infrastructure/idle_automation/src/resident_reconcile_schedule_adapter.py',
        'modules/gamification/whack_a_magat/src/quake_sound_announcer.py',
        'modules/gamification/whack_a_magat/src/quake_pattern_vocalizer.py',
        'modules/gamification/whack_a_magat/src/duke_troll_roaster.py',
        'modules/gamification/games/src/mind_game_announcer.py',
        'modules/gamification/games/src/obs_detector.py',
        'modules/gamification/games/src/geoze_mud_db.py',
        'modules/gamification/games/src/geoze_mud_formatter.py',
        'modules/gamification/games/src/geoze_mud_kernel.py',
        'modules/gamification/games/geoze/src/combat_companion.py',
        'modules/gamification/games/geoze/src/npc_agents.py',
        'modules/gamification/games/geoze/src/npc_autoresearch.py',
        'modules/gamification/games/geoze/src/world_lore.py',
        'modules/gamification/games/geoze/src/sfx_audio_io.py',
        'modules/gamification/games/geoze/src/sfx_resolver.py',
        'modules/gamification/games/geoze/src/sfx_router.py',
        'modules/communication/video_comments/skillz/tars_account_swapper/pre_task_page_guard.py',
        'modules/communication/video_comments/src/foundup_member_dossier.py',
        'modules/communication/video_comments/src/m2j_comment_triage.py',
        'modules/ai_intelligence/seo_optimizer/src/studio_surface_advisor.py',
        'modules/infrastructure/foundups_vision/src/o12_takeover_detector.py',
    ):
        assert resident_member in generated['required_runtime_files']
    assert digest == "517f0adf0494b8e81d9283fd0dd1036d4b65e598dbff3a60dc069852e8b05b75"
    constants = (
        REPO_ROOT / "extensions/reddog/backend_compatibility_constants.js"
    ).read_text(encoding="utf-8")
    match = re.search(r"EXPECTED_MANIFEST_SHA256 = '([a-f0-9]{64})'", constants)
    assert match is not None and match.group(1) == digest


def test_extension_javascript_is_package_bound_not_backend_materialized(
    generated_manifest: dict[str, object],
) -> None:
    generated = generated_manifest
    executable = "extensions/reddog/governed_git_executable.js"
    assert executable not in generated["required_runtime_files"]
    command = [
        "node",
        "-e",
        "const s=require('./extensions/reddog/tests/reddog_package_surface_contract');"
        "process.stdout.write(JSON.stringify(s.deriveRuntimeFiles()))",
    ]
    package_runtime = json.loads(
        subprocess.check_output(command, cwd=REPO_ROOT, text=True, encoding="utf-8")
    )
    assert executable.removeprefix("extensions/reddog/") in package_runtime


def _index_blob(relative: str) -> bytes:
    return subprocess.check_output(["git", "show", f":{relative}"], cwd=REPO_ROOT)


def _index_blobs(relatives: list[str]) -> dict[str, bytes]:
    process = subprocess.Popen(
        ["git", "cat-file", "--batch"],
        cwd=REPO_ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    request = b"".join(f":{relative}\n".encode("utf-8") for relative in relatives)
    output, _ = process.communicate(request)
    assert process.returncode == 0
    blobs = {}
    offset = 0
    for relative in relatives:
        header_end = output.index(b"\n", offset)
        header = output[offset:header_end].decode("ascii").split()
        assert len(header) == 3 and header[1] == "blob"
        size = int(header[2])
        start = header_end + 1
        blobs[relative] = output[start : start + size]
        offset = start + size + 1
    assert offset == len(output)
    return blobs


def test_staged_index_manifest_is_self_consistent() -> None:
    """Prove promotion closure from index blobs, independent of the worktree."""
    manifest_relative = "scripts/reddog_backend_manifest.json"
    manifest = json.loads(_index_blob(manifest_relative).decode("utf-8"))
    staged = (
        subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT)
        .decode("utf-8")
        .split("\0")
    )
    tracked = {path for path in staged if path}
    required = manifest["required_runtime_sha256"]

    assert set(required).issubset(tracked)
    assert "holo_index/core/collection_search.py" in required
    assert "holo_index/module_intent_snapshot.py" in required
    blobs = _index_blobs(list(required))
    for relative, expected in required.items():
        normalized = blobs[relative].replace(b"\r\n", b"\n")
        assert hashlib.sha256(normalized).hexdigest() == expected
    digest = generator.canonical_manifest_digest(manifest)
    constants = _index_blob(
        "extensions/reddog/backend_compatibility_constants.js"
    ).decode("utf-8")
    assert f"EXPECTED_MANIFEST_SHA256 = '{digest}'" in constants
