"""Configure ClassAction's private SQLite services from operator-owned files at ASGI startup."""

from contextlib import ExitStack, contextmanager
import json
from pathlib import Path

from modules.foundups.classaction.src.reaction_provider import YouTubeReactionVerifier
from modules.foundups.classaction.src.reaction_service import ClassActionReactionService
from modules.foundups.classaction.src.public_editions import VALID_CASE_IDS
from modules.foundups.classaction.src.workflows_service import ClassActionWorkflowsService
from modules.foundups.pfmall.tile_graph_store import TileGraphAuthPolicy

_PUBLIC_ROOT = (Path(__file__).resolve().parents[4] / "public").resolve()


def _nonpublic_path(value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        raise ValueError
    resolved = path.resolve()
    if resolved == _PUBLIC_ROOT or _PUBLIC_ROOT in resolved.parents:
        raise ValueError
    return resolved


def _read_private_setting(path: str, max_bytes: int) -> str:
    with _nonpublic_path(path).open("rb") as handle:
        raw = handle.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError
    return raw.decode("utf-8").strip()


@contextmanager
def configured_reactions(application, config_file: str):
    from modules.foundups.pfmall.intake_host import read_clerk_policy
    from modules.foundups.pfmall.http_api import _unique_json_pairs

    try:
        config = json.loads(_read_private_setting(config_file, 65536), object_pairs_hook=_unique_json_pairs)
        required = {"data_directory", "admitted_member_actors", "operator_actors"}
        if type(config) is not dict or not required <= config.keys() <= required | {"youtube_api_key_file", "endorsement_electorates"}:
            raise ValueError
        if any(type(config[key]) is not list for key in ("admitted_member_actors", "operator_actors")):
            raise ValueError
        policy = TileGraphAuthPolicy(architect_actors=(), admitted_member_actors=tuple(config["admitted_member_actors"]))
        operators = frozenset(config["operator_actors"])
        if not operators.issubset(policy.admitted_member_actors):
            raise ValueError
        electorates = config.get("endorsement_electorates", {})
        if type(electorates) is not dict or any(
            case not in VALID_CASE_IDS or type(actors) is not list or not set(actors).issubset(policy.admitted_member_actors)
            for case, actors in electorates.items()
        ):
            raise ValueError
        clerk = read_clerk_policy()
        verifier = None
        if "youtube_api_key_file" in config:
            key = _read_private_setting(config["youtube_api_key_file"], 4096)
            if not key or not key.isascii() or any(c.isspace() for c in key):
                raise ValueError
            verifier = YouTubeReactionVerifier(key)
        data = _nonpublic_path(config["data_directory"])
        db = _nonpublic_path(str(data / "reactions.sqlite3"))
        workflow_db = _nonpublic_path(str(data / "workflows.sqlite3"))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        raise RuntimeError("classaction_reaction_configuration_invalid") from None

    bindings = {
        "classaction_clerk_policy": clerk,
        "classaction_admission_policy": policy,
        "classaction_operator_handles": operators,
        "classaction_provider_verifier": verifier,
    }
    with ExitStack() as resources:
        service = ClassActionReactionService(db)
        resources.callback(service.close)
        workflows = ClassActionWorkflowsService(workflow_db, electorates=electorates,
                                               owners=getattr(application.state, "classaction_workflow_owners", None))
        resources.callback(workflows.close)
        bindings.update(classaction_reaction_service=service, classaction_workflows_service=workflows)
        absent = object()
        previous = {key: getattr(application.state, key, absent) for key in bindings}
        try:
            for key, value in bindings.items():
                setattr(application.state, key, value)
            yield
        finally:
            for key, value in previous.items():
                if value is absent:
                    delattr(application.state, key)
                else:
                    setattr(application.state, key, value)
