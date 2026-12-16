"""Manifest-approved public GitHub docs projection and fail-closed team authorization tests.

Proves PLAY-CA-PUBLIC-DOCS-TEAM-20261203:
  1. Manifest-approved public GitHub docs & read-only skills projection (never raw registry alone).
  2. Emitted public index contains overview (outcome/solution/pain), roadmap, actual read-only
     skill (executable_from_reader=False), canonical GitHub links + pinned revisions, explicit
     missing sources, and one generic locked team tile with zero private leaks.
  3. Harmless private team fixture is absent from all public indexes and fail-closed on direct
     routes for: unconfigured server (503), guest (401), ordinary admitted member even with
     spoofed membership/payment/BYO-compute/tile hints (403), and allowed only for explicitly
     granted FoundUp or site team roles (200).
  4. Contextual Gate preserves foundup_id, item_id, and requested action server-side with
     auto_submit=False and enforces action-specific permissions independently of team roles.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from modules.foundups.pfmall.http_api import FoundUpTeamAuthPolicy, app
from modules.foundups.pfmall.member_catalog_export import build_public_docs_projection
from modules.foundups.pfmall.tile_graph_store import TileGraphAuthPolicy

ISSUER = "https://identity.example.com"
ORIGIN = "https://foundups.example.com"
REPO_ROOT = Path(__file__).resolve().parents[4]
PUBLIC_DOCS_PATH = REPO_ROOT / "public" / "member" / "discovery" / "docs" / "classaction.public.json"

HARMLESS_FIXTURE_ID = "fixture-team-checklist"
HARMLESS_FIXTURE = {
    "resource_id": HARMLESS_FIXTURE_ID,
    "foundup_id": "classaction",
    "title": "Harmless Team Launch Checklist Fixture",
    "snippet": "INTERNAL_FIXTURE_ONLY_NEVER_PUBLIC",
    "origin_url": "https://internal.example.invalid/team/harmless-checklist",
    "attachments": ["harmless-fixture-notes.txt"],
}


@pytest.fixture(scope="module")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _clerk_handle(sub: str) -> str:
    return "clerk_" + hashlib.sha256((ISSUER + "\0" + sub).encode("utf-8")).hexdigest()


def _auth_headers(key, *, sub: str, extra: dict | None = None) -> dict:
    now = int(time.time())
    sid_suffix = sub.removeprefix("user_")
    token = jwt.encode(
        {
            "iss": ISSUER,
            "azp": ORIGIN,
            "sub": sub,
            "sid": f"sess_{sid_suffix}",
            "v": 2,
            "iat": now,
            "nbf": now - 5,
            "exp": now + 120,
        },
        key,
        algorithm="RS256",
    )
    headers = {
        "Authorization": f"Bearer {token}",
        "Origin": ORIGIN,
        "Content-Type": "application/json",
    }
    if extra:
        headers.update(extra)
    return headers


@pytest.fixture
def configured_team_client(rsa_key, monkeypatch):
    clerk_mod = importlib.import_module("modules.ai_intelligence.ai_overseer.src.foundup_genesis.clerk_intake")
    pem = rsa_key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    clerk_policy = clerk_mod.ClerkIntakePolicy(
        issuer=ISSUER,
        authorized_parties=(ORIGIN,),
        public_key_pem=pem.decode("ascii"),
    )

    ordinary_handle = _clerk_handle("user_ordinary1")
    editor_handle = _clerk_handle("user_editor1")
    foundup_team_handle = _clerk_handle("user_foundupteam1")
    site_team_handle = _clerk_handle("user_siteteam1")

    admission_policy = TileGraphAuthPolicy(
        (),
        admitted_member_actors=(ordinary_handle, editor_handle, foundup_team_handle, site_team_handle),
    )
    team_policy = FoundUpTeamAuthPolicy(
        foundup_team_roles={"classaction": {foundup_team_handle: frozenset({"foundup_reviewer"})}},
        site_team_roles={"foundups_site": {site_team_handle: frozenset({"site_steward"})}},
        action_permissions={
            "classaction": {
                editor_handle: frozenset({"participate", "add_document", "edit"}),
            }
        },
        team_resources={"classaction": {HARMLESS_FIXTURE_ID: HARMLESS_FIXTURE}},
    )

    monkeypatch.setattr(app.state, "clerk_intake_policy", clerk_policy, raising=False)
    monkeypatch.setattr(app.state, "classaction_admission_policy", admission_policy, raising=False)
    monkeypatch.setattr(app.state, "foundup_team_auth_policy", team_policy, raising=False)

    with TestClient(app) as client:
        yield client


class TestManifestApprovedPublicDocs:
    def test_emitted_public_docs_matches_manifest_builder_and_excludes_private_data(self):
        assert PUBLIC_DOCS_PATH.is_file(), "Exported public/member/discovery/docs/classaction.public.json missing"
        emitted = json.loads(PUBLIC_DOCS_PATH.read_text(encoding="utf-8"))
        built = build_public_docs_projection("classaction", repo_root=REPO_ROOT)
        assert emitted == built
        assert emitted["approval_status"] == "MANIFEST_APPROVED_PUBLIC_GITHUB"
        assert emitted["foundup_id"] == "classaction"
        assert emitted["routing_prefix"] == "/f/classaction"
        assert emitted["entry_url"] == "/classaction/"

        overview = emitted["overview"]
        assert overview["outcome"].strip()
        assert overview["solution"].strip()
        assert overview["pain"].strip()

        by_id = {d["doc_id"]: d for d in emitted["documents"]}
        assert set(by_id.keys()) == {
            "classaction-readme",
            "classaction-roadmap",
            "classaction-skill-hub-architect",
            "classaction-interface",
        }
        for doc in by_id.values():
            assert doc["read_only"] is True
            assert doc["executable_from_reader"] is False
            assert doc["canonical_github_url"].startswith("https://github.com/FOUNDUPS/Foundups-Agent/blob/")
            assert re.fullmatch(r"[0-9a-f]{40}", doc["pinned_revision"])
            assert re.fullmatch(r"[0-9a-f]{64}", doc["content_sha256"])
            assert len(doc["sections"]) >= 1

        skill = by_id["classaction-skill-hub-architect"]
        assert skill["kind"] == "skill"
        assert "never executes" in skill["execution_notice"].lower()

        missing_kinds = {m["source_kind"]: m["status"] for m in emitted["missing_sources"]}
        assert missing_kinds.get("intake_packet") == "MISSING"
        assert missing_kinds.get("public_case_dossiers") == "HELD"

        locked = emitted["locked_team_surface"]
        assert locked["display_label"] == "Team Workspace"
        assert locked["action"] == "open_team_surface"
        assert locked["access_class"] == "team_role_required"

        # Harmless private fixture and real-case / Drive / Sentinel strings never appear in any public index.
        raw_public_blobs = [
            PUBLIC_DOCS_PATH.read_text(encoding="utf-8"),
            (REPO_ROOT / "public" / "member" / "mall-video-catalog.json").read_text(encoding="utf-8"),
            (REPO_ROOT / "public" / "member" / "foundup-directory.json").read_text(encoding="utf-8"),
        ]
        for blob in raw_public_blobs:
            assert HARMLESS_FIXTURE["title"] not in blob
            assert HARMLESS_FIXTURE["snippet"] not in blob
            assert HARMLESS_FIXTURE["origin_url"] not in blob
            assert HARMLESS_FIXTURE["attachments"][0] not in blob
            assert not re.search(r"docs\.google\.com/document/d/|drive\.google\.com/|Sentinel_", blob, re.I)

    def test_raw_registry_row_without_manifest_approval_fails_closed(self, tmp_path):
        reg_dir = tmp_path / "modules" / "foundups"
        mod_dir = reg_dir / "demoapp"
        mod_dir.mkdir(parents=True)
        (reg_dir / "foundup_registry.json").write_text(
            json.dumps({"entities": [{"foundup_id": "demoapp", "mall_entry_status": "discoverable"}]}),
            encoding="utf-8",
        )
        (mod_dir / "foundup_manifest.json").write_text(
            json.dumps({"foundup_id": "demoapp", "name": "DemoApp"}),
            encoding="utf-8",
        )
        with pytest.raises(PermissionError, match="approval missing"):
            build_public_docs_projection("demoapp", repo_root=tmp_path)

    def test_hidden_registry_row_fails_closed_even_with_manifest_block(self, tmp_path):
        reg_dir = tmp_path / "modules" / "foundups"
        mod_dir = reg_dir / "hiddenapp"
        mod_dir.mkdir(parents=True)
        (reg_dir / "foundup_registry.json").write_text(
            json.dumps(
                {
                    "entities": [
                        {
                            "foundup_id": "hiddenapp",
                            "mall_entry_status": "discoverable",
                            "public_surface_status": "hidden",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        (mod_dir / "README.md").write_text("# Hidden\nSecret", encoding="utf-8")
        (mod_dir / "foundup_manifest.json").write_text(
            json.dumps(
                {
                    "foundup_id": "hiddenapp",
                    "name": "HiddenApp",
                    "public_documentation": {
                        "approval_status": "MANIFEST_APPROVED_PUBLIC_GITHUB",
                        "sources": [{"doc_id": "r1", "kind": "document", "title": "R", "source_path": "modules/foundups/hiddenapp/README.md"}],
                    },
                }
            ),
            encoding="utf-8",
        )
        with pytest.raises(PermissionError, match="not approved for public Mall"):
            build_public_docs_projection("hiddenapp", repo_root=tmp_path)

    def test_forbidden_private_locator_in_source_is_rejected_before_emission(self, tmp_path):
        reg_dir = tmp_path / "modules" / "foundups"
        mod_dir = reg_dir / "leakapp"
        mod_dir.mkdir(parents=True)
        (reg_dir / "foundup_registry.json").write_text(
            json.dumps({"entities": [{"foundup_id": "leakapp", "mall_entry_status": "discoverable"}]}),
            encoding="utf-8",
        )
        (mod_dir / "README.md").write_text("# Leak\nhttps://docs.google.com/document/d/private123/edit", encoding="utf-8")
        (mod_dir / "foundup_manifest.json").write_text(
            json.dumps(
                {
                    "foundup_id": "leakapp",
                    "name": "LeakApp",
                    "public_documentation": {
                        "approval_status": "MANIFEST_APPROVED_PUBLIC_GITHUB",
                        "sources": [{"doc_id": "r1", "kind": "document", "title": "R", "source_path": "modules/foundups/leakapp/README.md"}],
                    },
                }
            ),
            encoding="utf-8",
        )
        import subprocess
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()
        git("init", "-q")
        git("add", "modules/foundups/leakapp/README.md")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture")
        manifest = mod_dir / "foundup_manifest.json"
        data = json.loads(manifest.read_text())
        data["public_documentation"]["sources"][0]["pinned_revision"] = git("rev-parse", "HEAD")
        manifest.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(ValueError, match="Forbidden private locator"):
            build_public_docs_projection("leakapp", repo_root=tmp_path)


class TestPublicDocsEndpointAndFailClosedTeamAuth:
    def test_public_docs_http_endpoint_returns_only_approved_public_projection(self, configured_team_client):
        resp = configured_team_client.get("/pfmall/public-docs/classaction")
        assert resp.status_code == 200
        body = resp.json()
        assert body["approval_status"] == "MANIFEST_APPROVED_PUBLIC_GITHUB"
        assert HARMLESS_FIXTURE["snippet"] not in resp.text
        assert HARMLESS_FIXTURE["origin_url"] not in resp.text

        # FoundUp without manifest public_documentation approval fails closed 403.
        resp_unapproved = configured_team_client.get("/pfmall/public-docs/gotjunk")
        assert resp_unapproved.status_code in (403, 404)

    def test_unconfigured_team_policy_fails_closed_503(self, monkeypatch):
        monkeypatch.setattr(app.state, "foundup_team_auth_policy", None, raising=False)
        monkeypatch.setattr(app.state, "clerk_intake_policy", None, raising=False)
        monkeypatch.setattr(app.state, "classaction_clerk_policy", None, raising=False)
        with TestClient(app) as client:
            r_res = client.get(f"/pfmall/foundups/classaction/team-resources/{HARMLESS_FIXTURE_ID}")
            assert r_res.status_code == 503
            assert r_res.json()["detail"] == "team_authorization_policy_unavailable"
            assert HARMLESS_FIXTURE["snippet"] not in r_res.text

            r_gate = client.post(
                "/pfmall/foundups/classaction/gate-check",
                json={"item_id": "classaction-readme", "action": "add_document"},
            )
            assert r_gate.status_code == 503
            assert r_gate.json()["auto_submit"] is False

    def test_direct_team_resource_guest_401_ordinary_member_403_team_200(self, configured_team_client, rsa_key):
        url = f"/pfmall/foundups/classaction/team-resources/{HARMLESS_FIXTURE_ID}"

        # 1. Guest -> 401
        r_guest = configured_team_client.get(url)
        assert r_guest.status_code == 401
        assert HARMLESS_FIXTURE["title"] not in r_guest.text
        assert HARMLESS_FIXTURE["snippet"] not in r_guest.text

        # 2. Ordinary admitted member + spoofed payment/membership/BYO-compute/tile hints -> 403
        spoofed_headers = _auth_headers(
            rsa_key,
            sub="user_ordinary1",
            extra={
                "X-Membership-Tier": "founder_pro",
                "X-Payment-Status": "paid",
                "X-BYO-Compute": "connected",
                "X-Tile-Unlocked": "true",
            },
        )
        r_member = configured_team_client.get(url, headers=spoofed_headers)
        assert r_member.status_code == 403
        assert r_member.json()["detail"] == "team_role_required"
        assert HARMLESS_FIXTURE["title"] not in r_member.text
        assert HARMLESS_FIXTURE["snippet"] not in r_member.text
        assert HARMLESS_FIXTURE["origin_url"] not in r_member.text

        # 3. Action-only editor WITHOUT team role -> still 403 on private team read
        r_editor = configured_team_client.get(url, headers=_auth_headers(rsa_key, sub="user_editor1"))
        assert r_editor.status_code == 403
        assert HARMLESS_FIXTURE["snippet"] not in r_editor.text

        # 4. Explicitly authorized FoundUp team member -> 200
        r_foundup_team = configured_team_client.get(url, headers=_auth_headers(rsa_key, sub="user_foundupteam1"))
        assert r_foundup_team.status_code == 200
        assert "no-store" in r_foundup_team.headers.get("cache-control", "")
        assert r_foundup_team.json() == HARMLESS_FIXTURE

        # 5. Explicitly authorized site team member -> 200 (only with matching site_id)
        r_site_no_scope = configured_team_client.get(url, headers=_auth_headers(rsa_key, sub="user_siteteam1"))
        assert r_site_no_scope.status_code == 403
        r_site_team = configured_team_client.get(
            f"{url}?site_id=foundups_site",
            headers=_auth_headers(rsa_key, sub="user_siteteam1"),
        )
        assert r_site_team.status_code == 200
        assert r_site_team.json() == HARMLESS_FIXTURE

    def test_contextual_gate_preserves_item_and_action_without_auto_submit(self, configured_team_client, rsa_key):
        url = "/pfmall/foundups/classaction/gate-check"

        # 1. Guest -> 401 preserving item/action and auto_submit=False
        r_guest = configured_team_client.post(
            url,
            headers={"Origin": ORIGIN, "Content-Type": "application/json"},
            json={"item_id": "classaction-readme", "action": "add_document"},
        )
        assert r_guest.status_code == 401
        body_g = r_guest.json()
        assert body_g["authorized"] is False
        assert body_g["required_gate"] == "sign_in"
        assert body_g["foundup_id"] == "classaction"
        assert body_g["item_id"] == "classaction-readme"
        assert body_g["action"] == "add_document"
        assert body_g["auto_submit"] is False

        # 2. Ordinary admitted member with spoofed payment/membership/BYO-compute fields -> 403
        for action in ("participate", "add_document", "edit", "open_team_surface"):
            r_ord = configured_team_client.post(
                url,
                headers=_auth_headers(rsa_key, sub="user_ordinary1"),
                json={
                    "item_id": "classaction-readme",
                    "action": action,
                    "membership": "pro",
                    "payment_verified": True,
                    "byo_compute": True,
                    "tile_visible": True,
                },
            )
            assert r_ord.status_code == 403
            body_o = r_ord.json()
            assert body_o["authorized"] is False
            assert body_o["item_id"] == "classaction-readme"
            assert body_o["action"] == action
            assert body_o["auto_submit"] is False

        # 3. Explicitly permitted editor -> 200 on participate/add_document/edit, 403 on open_team_surface
        for action in ("participate", "add_document", "edit"):
            r_ed = configured_team_client.post(
                url,
                headers=_auth_headers(rsa_key, sub="user_editor1"),
                json={"item_id": "classaction-roadmap", "action": action},
            )
            assert r_ed.status_code == 200
            body_e = r_ed.json()
            assert body_e == {
                "authorized": True,
                "required_gate": "none",
                "foundup_id": "classaction",
                "item_id": "classaction-roadmap",
                "action": action,
                "auto_submit": False,
            }

        r_ed_team = configured_team_client.post(
            url,
            headers=_auth_headers(rsa_key, sub="user_editor1"),
            json={"item_id": "classaction_team_surface", "action": "open_team_surface"},
        )
        assert r_ed_team.status_code == 403
        assert r_ed_team.json()["required_gate"] == "team_role"

        # 4. Explicitly authorized FoundUp team member -> 200 on open_team_surface with auto_submit=False
        r_team = configured_team_client.post(
            url,
            headers=_auth_headers(rsa_key, sub="user_foundupteam1"),
            json={"item_id": "classaction_team_surface", "action": "open_team_surface"},
        )
        assert r_team.status_code == 200
        assert r_team.json()["authorized"] is True
        assert r_team.json()["auto_submit"] is False
