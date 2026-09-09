"""Read-only domain query contract for the Skill Forge Control Center."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Any


class QueryContractError(ValueError):
    """Raised when a read-query result violates the Control Center contract."""


class QueryName(str, Enum):
    STATUS = "status"
    PACKS = "packs"
    JUDGES = "judges"
    CHAMPIONS = "champions"
    SEASONS = "seasons"
    BOSS_QUEUE = "boss_queue"
    AUDIT = "audit"


class QueryState(str, Enum):
    AVAILABLE = "available"
    EMPTY = "empty"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"
    NOT_IMPLEMENTED = "not_implemented"


class QueryCardinality(str, Enum):
    SINGLE = "single"
    LIST = "list"


class QuerySourceKind(str, Enum):
    CURRENT_STATE = "current_state"
    REGISTRY = "registry"
    MANIFEST_STORE = "manifest_store"
    DOMAIN_API = "domain_api"


@dataclass(frozen=True, slots=True)
class QuerySpec:
    name: QueryName
    cardinality: QueryCardinality
    source_kind: QuerySourceKind
    domain_owner: str
    canonical_source: str | None = None
    item_schema: str | None = None
    identifier_family: str | None = None
    read_only: bool = True

    def __post_init__(self) -> None:
        if not self.read_only:
            raise QueryContractError("Control Center query specs must be read-only")
        if self.canonical_source and self.canonical_source.startswith("skillforge/control_center/"):
            raise QueryContractError("Control Center cannot own canonical domain state")


_QUERY_SPECS = MappingProxyType(
    {
        QueryName.STATUS: QuerySpec(
            QueryName.STATUS,
            QueryCardinality.SINGLE,
            QuerySourceKind.CURRENT_STATE,
            domain_owner="skillforge/current_state.md",
            canonical_source="skillforge/current_state.md",
        ),
        QueryName.PACKS: QuerySpec(
            QueryName.PACKS, QueryCardinality.LIST, QuerySourceKind.REGISTRY,
            domain_owner="skillforge/registry", canonical_source="skillforge/registry/arena-registry.jsonl",
            item_schema="arena-pack.v1", identifier_family="arena_pack_id",
        ),
        QueryName.JUDGES: QuerySpec(
            QueryName.JUDGES, QueryCardinality.LIST, QuerySourceKind.REGISTRY,
            domain_owner="skillforge/judges", canonical_source="skillforge/registry/judge-registry.jsonl",
            item_schema="judge-release.v1", identifier_family="judge_release_id",
        ),
        QueryName.CHAMPIONS: QuerySpec(
            QueryName.CHAMPIONS, QueryCardinality.LIST, QuerySourceKind.REGISTRY,
            domain_owner="skillforge/champions", canonical_source="skillforge/registry/champion-registry.jsonl",
            item_schema="champion.v1", identifier_family="champion_id",
        ),
        QueryName.SEASONS: QuerySpec(
            QueryName.SEASONS, QueryCardinality.LIST, QuerySourceKind.MANIFEST_STORE,
            domain_owner="skillforge/seasons", canonical_source="skillforge/seasons",
            item_schema="season-manifest.v1", identifier_family="season_id",
        ),
        QueryName.BOSS_QUEUE: QuerySpec(
            QueryName.BOSS_QUEUE, QueryCardinality.LIST, QuerySourceKind.DOMAIN_API,
            domain_owner="skillforge.judges.feedback.BossFeedbackInbox",
            item_schema="boss-feedback.v1", identifier_family="boss_review_id",
        ),
        QueryName.AUDIT: QuerySpec(
            QueryName.AUDIT, QueryCardinality.SINGLE, QuerySourceKind.DOMAIN_API,
            domain_owner="skillforge.judges.audit",
        ),
    }
)


def query_spec(name: QueryName | str) -> QuerySpec:
    try:
        key = name if isinstance(name, QueryName) else QueryName(name)
    except ValueError as exc:
        raise QueryContractError(f"unknown read query: {name!r}") from exc
    return _QUERY_SPECS[key]


def all_query_specs() -> tuple[QuerySpec, ...]:
    return tuple(_QUERY_SPECS[name] for name in QueryName)


def _source_matches(spec: QuerySpec, source_ref: str) -> bool:
    if source_ref.startswith("skillforge/control_center/"):
        return False
    if spec.canonical_source is not None:
        return source_ref == spec.canonical_source
    return source_ref.startswith(spec.domain_owner)


@dataclass(frozen=True, slots=True)
class QueryResult:
    query: QueryName
    state: QueryState
    source_ref: str | None
    source_complete: bool
    data: Any = None
    warnings: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        spec = query_spec(self.query)
        for label, values in (("warnings", self.warnings), ("limitations", self.limitations)):
            if any(not isinstance(value, str) or not value.strip() for value in values):
                raise QueryContractError(f"{label} must contain non-empty strings")
        if self.state in {QueryState.UNAVAILABLE, QueryState.NOT_IMPLEMENTED}:
            if self.data is not None or self.source_complete:
                raise QueryContractError("unavailable/not-implemented results cannot carry successful data")
            return
        if not self.source_ref or not _source_matches(spec, self.source_ref):
            raise QueryContractError("successful/partial result must bind to the canonical domain source")
        if self.state is QueryState.PARTIAL:
            if self.source_complete or self.data is None or not self.limitations:
                raise QueryContractError("partial result requires data, limitations, and incomplete coverage")
            return
        if not self.source_complete:
            raise QueryContractError("available/empty result requires complete source coverage")
        if self.state is QueryState.EMPTY:
            if spec.cardinality is not QueryCardinality.LIST:
                raise QueryContractError("EMPTY is valid only for list queries")
            if self.data not in ((), []):
                raise QueryContractError("EMPTY must carry an explicitly empty collection")
            return
        if self.state is not QueryState.AVAILABLE:
            raise QueryContractError(f"unsupported query state: {self.state!r}")
        if spec.cardinality is QueryCardinality.LIST:
            if not isinstance(self.data, (tuple, list)) or not self.data:
                raise QueryContractError("available list results must contain at least one item")
        elif not isinstance(self.data, dict) or not self.data:
            raise QueryContractError("available singleton results must contain a non-empty mapping")


def make_query_result(
    query: QueryName | str,
    state: QueryState | str,
    *,
    source_ref: str | None = None,
    source_complete: bool = False,
    data: Any = None,
    warnings: tuple[str, ...] = (),
    limitations: tuple[str, ...] = (),
) -> QueryResult:
    try:
        query_name = query if isinstance(query, QueryName) else QueryName(query)
        query_state = state if isinstance(state, QueryState) else QueryState(state)
    except ValueError as exc:
        raise QueryContractError("unknown query name or query state") from exc
    return QueryResult(
        query=query_name, state=query_state, source_ref=source_ref,
        source_complete=source_complete, data=data,
        warnings=warnings, limitations=limitations,
    )
