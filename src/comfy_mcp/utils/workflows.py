"""Loading and patching ComfyUI API-format workflow templates."""

from __future__ import annotations

import copy
import json
import random
from functools import cache
from importlib.resources import files
from typing import Any

from comfy_mcp.config.constants import MAX_SEED

Workflow = dict[str, Any]


@cache
def _load(package: str, name: str) -> Workflow:
    return json.loads(files(package).joinpath(f"{name}.json").read_text())


def load_workflow(package: str, name: str) -> Workflow:
    """A fresh, mutable copy of `<package>/<name>.json`."""
    return copy.deepcopy(_load(package, name))


def random_seed() -> int:
    return random.randint(0, MAX_SEED)


def set_input(wf: Workflow, node_id: str, key: str, value: Any) -> None:
    """Set a node input; None means 'keep the template default'."""
    if value is not None:
        wf[node_id]["inputs"][key] = value


def node_title(wf: Workflow, node_id: str) -> str | None:
    return wf.get(node_id, {}).get("_meta", {}).get("title")
