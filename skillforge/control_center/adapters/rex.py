"""Read-only Rex Desktop Bridge adapter contract for Skill Forge Control Center."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from ..query_api import (
    ControlQueryTarget,
    all_control_query_targets,
    query_control_center,
)


@dataclass(frozen=True, slots=True)
class RexFrontendAdapterContract:
    """Serializable contract exposed to the Rex frontend integration."""

    schema_version: str = "skillforge-rex-frontend-adapter.v1"
    mode: str = "read_only"
    source_of_truth: str = "skillforge.control_center.query_api"
    query_targets: tuple[str, ...] = ()
    mutation_actions: tuple[str, ...] = ()
    frontend_owns_domain_state: bool = False

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def rex_frontend_adapter_contract() -> dict[str, Any]:
    """Describe the read-only bridge without inventing a second domain contract."""

    return RexFrontendAdapterContract(
        query_targets=all_control_query_targets(),
    ).as_dict()


def query_rex_frontend(
    project_root: str | Path,
    query: ControlQueryTarget | str,
) -> dict[str, Any]:
    """Forward a Rex read request to the canonical C1 query API unchanged."""

    return query_control_center(project_root, query)
