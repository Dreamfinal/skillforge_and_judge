"""Read-only Control Center query API shared by CLI and future UI adapters."""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum
from pathlib import Path
from typing import Any

from skillforge.control_center.query_contract import QueryName, QueryResult
from skillforge.control_center.read_models import (
    build_read_models,
    load_canonical_query_results,
    project_query_result,
)


class ControlQueryError(ValueError):
    """Raised when a Control Center read query cannot be selected safely."""


class ControlQueryTarget(str, Enum):
    OVERVIEW = "overview"
    STATUS = "status"
    PACKS = "packs"
    JUDGES = "judges"
    CHAMPIONS = "champions"
    SEASONS = "seasons"
    BOSS_QUEUE = "boss_queue"
    AUDIT = "audit"
    WARNINGS = "warnings"
    CAPABILITIES = "capabilities"
    ALL = "all"


_DOMAIN_TARGETS = {
    ControlQueryTarget.STATUS: QueryName.STATUS,
    ControlQueryTarget.PACKS: QueryName.PACKS,
    ControlQueryTarget.JUDGES: QueryName.JUDGES,
    ControlQueryTarget.CHAMPIONS: QueryName.CHAMPIONS,
    ControlQueryTarget.SEASONS: QueryName.SEASONS,
    ControlQueryTarget.BOSS_QUEUE: QueryName.BOSS_QUEUE,
    ControlQueryTarget.AUDIT: QueryName.AUDIT,
}

_READ_MODEL_KEYS = {
    ControlQueryTarget.OVERVIEW: "overview",
    ControlQueryTarget.WARNINGS: "warnings",
}


def all_control_query_targets() -> tuple[str, ...]:
    """Return stable CLI/API query names in declaration order."""

    return tuple(target.value for target in ControlQueryTarget)


def _target(value: ControlQueryTarget | str) -> ControlQueryTarget:
    try:
        return value if isinstance(value, ControlQueryTarget) else ControlQueryTarget(value)
    except ValueError as exc:
        raise ControlQueryError(f"unknown Control Center query: {value!r}") from exc


def query_from_results(
    results: Mapping[QueryName, QueryResult],
    query: ControlQueryTarget | str,
) -> dict[str, Any]:
    """Select a serializable CLI/UI view without introducing another source of truth."""

    target = _target(query)
    if target in _DOMAIN_TARGETS:
        domain_query = _DOMAIN_TARGETS[target]
        try:
            result = results[domain_query]
        except KeyError as exc:
            raise ControlQueryError(f"missing canonical query result: {domain_query.value}") from exc
        if not isinstance(result, QueryResult) or result.query is not domain_query:
            raise ControlQueryError(f"query result mismatch for {domain_query.value}")
        data = project_query_result(result)
    else:
        read_models = build_read_models(results)
        if target is ControlQueryTarget.CAPABILITIES:
            data = read_models["overview"]["mutation_capabilities"]
        elif target is ControlQueryTarget.ALL:
            data = read_models
        else:
            data = read_models[_READ_MODEL_KEYS[target]]

    return {
        "schema_version": "control-center-query.v1",
        "query": target.value,
        "data": data,
    }


def query_control_center(
    project_root: str | Path,
    query: ControlQueryTarget | str,
) -> dict[str, Any]:
    """Read canonical sources and return the selected deterministic Control Center view."""

    return query_from_results(load_canonical_query_results(project_root), query)
