"""Deterministic, read-only Control Center read models built from canonical sources."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
import json
import re
from typing import Any

from skillforge.control_center.action_contract import ActionCapability, all_action_specs
from skillforge.control_center.query_contract import (
    QueryName,
    QueryResult,
    QueryState,
    make_query_result,
    query_spec,
)
from skillforge.jsonl import JsonlError, read_records
from skillforge.schemas.validator import SchemaValidationError, validate_record


class ReadModelError(ValueError):
    """Raised when canonical read-model input cannot be represented safely."""


_GAP_STATES = {QueryState.UNAVAILABLE, QueryState.NOT_IMPLEMENTED}
_INCONCLUSIVE_JUDGE_STATES = {"INSUFFICIENT_EVIDENCE", "OUT_OF_SCOPE"}
_STATUS_FIELDS = {
    "active_phase": "Active Phase",
    "core_status": "Status",
    "next_task": "Next Task",
    "next_task_file": "Next Task File",
    "next_judge_task": "Next Judge Task",
    "next_judge_task_file": "Next Judge Task File",
}


def _bullet_value(text: str, label: str) -> str | None:
    match = re.search(rf"^- {re.escape(label)}:\s*(.+?)\s*$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def _metadata_value(text: str, label: str) -> str | None:
    match = re.search(rf"^\*\*{re.escape(label)}:\*\*\s*`?([^`\n]+?)`?\s*$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def _parse_current_state(text: str) -> tuple[dict[str, Any], tuple[str, ...]]:
    data: dict[str, Any] = {
        "document_id": _metadata_value(text, "Document ID"),
        "version": _metadata_value(text, "Version"),
        "updated": _metadata_value(text, "อัปเดต"),
    }
    for key, label in _STATUS_FIELDS.items():
        value = _bullet_value(text, label)
        if value is not None:
            data[key] = value
    warning_facts = tuple(
        line[2:].strip()
        for line in text.splitlines()
        if line.startswith("- ")
        and any(
            marker in line
            for marker in (
                "WAITING_PROVIDER",
                "BLOCKED_",
                "NOT READY",
                "NOT_READY",
                "NOT_IMPLEMENTED",
                "UNAVAILABLE",
            )
        )
    )
    data["warning_facts"] = warning_facts
    missing = tuple(
        field for field in ("document_id", "version", "updated", "core_status", "next_task")
        if not data.get(field)
    )
    return data, missing


def _unavailable(query: QueryName, limitation: str, *, warning: str | None = None) -> QueryResult:
    warnings = (warning,) if warning else ()
    return make_query_result(
        query,
        QueryState.UNAVAILABLE,
        warnings=warnings,
        limitations=(limitation,),
    )


def _not_implemented(query: QueryName, limitation: str) -> QueryResult:
    return make_query_result(
        query,
        QueryState.NOT_IMPLEMENTED,
        limitations=(limitation,),
    )


def _load_status(project_root: Path) -> QueryResult:
    query = QueryName.STATUS
    source_ref = query_spec(query).canonical_source
    assert source_ref is not None
    path = project_root / source_ref
    if not path.is_file():
        return _unavailable(query, "canonical current_state.md is unavailable")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return _unavailable(query, f"canonical current_state.md is unreadable: {type(exc).__name__}")
    data, missing = _parse_current_state(text)
    if missing:
        return make_query_result(
            query,
            QueryState.PARTIAL,
            source_ref=source_ref,
            data=data,
            limitations=("current_state fields unavailable: " + ", ".join(missing),),
        )
    return make_query_result(
        query,
        QueryState.AVAILABLE,
        source_ref=source_ref,
        source_complete=True,
        data=data,
    )


def _load_registry(project_root: Path, query: QueryName) -> QueryResult:
    spec = query_spec(query)
    source_ref = spec.canonical_source
    if source_ref is None or spec.item_schema is None or spec.identifier_family is None:
        raise ReadModelError(f"{query.value} is not a registry-backed query")
    path = project_root / source_ref
    if not path.is_file():
        return _unavailable(query, f"canonical {query.value} registry is unavailable")
    try:
        rows = read_records(path)
        for row in rows:
            validate_record(spec.item_schema, row)
    except (OSError, UnicodeError, JsonlError, SchemaValidationError) as exc:
        return _unavailable(
            query,
            f"canonical {query.value} registry failed validation",
            warning=type(exc).__name__,
        )
    if not rows:
        return make_query_result(
            query,
            QueryState.EMPTY,
            source_ref=source_ref,
            source_complete=True,
            data=(),
        )
    key = spec.identifier_family
    if len({row[key] for row in rows}) != len(rows):
        return _unavailable(query, f"canonical {query.value} registry contains duplicate identities")
    ordered = tuple(sorted((dict(row) for row in rows), key=lambda row: str(row[key])))
    return make_query_result(
        query,
        QueryState.AVAILABLE,
        source_ref=source_ref,
        source_complete=True,
        data=ordered,
    )


def _load_seasons(project_root: Path) -> QueryResult:
    query = QueryName.SEASONS
    spec = query_spec(query)
    source_ref = spec.canonical_source
    if source_ref is None or spec.item_schema is None or spec.identifier_family is None:
        raise ReadModelError("seasons query lacks canonical manifest-store metadata")
    store = project_root / source_ref
    if not store.is_dir():
        return _unavailable(query, "canonical seasons manifest store is unavailable")
    manifest_paths = tuple(sorted(path for path in store.rglob("*.json") if path.is_file()))
    if not manifest_paths:
        return make_query_result(
            query,
            QueryState.EMPTY,
            source_ref=source_ref,
            source_complete=True,
            data=(),
        )
    rows: list[dict[str, Any]] = []
    try:
        for path in manifest_paths:
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict):
                raise ReadModelError(f"season manifest must be a mapping: {path.name}")
            validate_record(spec.item_schema, record)
            rows.append(record)
    except (OSError, UnicodeError, json.JSONDecodeError, SchemaValidationError, ReadModelError) as exc:
        return _unavailable(
            query,
            "canonical seasons manifest store failed validation",
            warning=type(exc).__name__,
        )
    key = spec.identifier_family
    if len({row[key] for row in rows}) != len(rows):
        return _unavailable(query, "canonical seasons manifest store contains duplicate identities")
    ordered = tuple(sorted((dict(row) for row in rows), key=lambda row: str(row[key])))
    return make_query_result(
        query,
        QueryState.AVAILABLE,
        source_ref=source_ref,
        source_complete=True,
        data=ordered,
    )


def load_canonical_query_results(project_root: str | Path) -> dict[QueryName, QueryResult]:
    """Read every C0 query source without mutating or inventing domain state."""

    root = Path(project_root)
    return {
        QueryName.STATUS: _load_status(root),
        QueryName.PACKS: _load_registry(root, QueryName.PACKS),
        QueryName.JUDGES: _load_registry(root, QueryName.JUDGES),
        QueryName.CHAMPIONS: _load_registry(root, QueryName.CHAMPIONS),
        QueryName.SEASONS: _load_seasons(root),
        QueryName.BOSS_QUEUE: _not_implemented(
            QueryName.BOSS_QUEUE,
            "BossFeedbackInbox exists but no canonical Control Center inbox binding/persistence is declared",
        ),
        QueryName.AUDIT: _not_implemented(
            QueryName.AUDIT,
            "J5 audit/metrics mechanics exist but no canonical Control Center audit summary backend is declared",
        ),
    }


def _project_fields(record: Mapping[str, Any], names: tuple[str, ...]) -> dict[str, Any]:
    return {name: record[name] for name in names if name in record}


def _arena_pack(record: Mapping[str, Any]) -> dict[str, Any]:
    view = _project_fields(
        record,
        (
            "arena_pack_id", "station_id", "status", "sealed", "balanced_categories",
            "dataset_sha256", "split_manifest_sha256", "created_at", "warnings", "limitations",
        ),
    )
    view["capsule_count"] = len(record.get("capsule_ids", ()))
    view["case_count"] = len(record.get("case_ids", ()))
    return view


def _judge_release(record: Mapping[str, Any]) -> dict[str, Any]:
    return _project_fields(
        record,
        (
            "judge_release_id", "constitution_id", "calibration_release_id", "runner_version",
            "aggregator_version", "certification_status", "activation_status", "source_compatibility",
            "effective_at", "status", "warnings", "limitations",
        ),
    )


def _champion(record: Mapping[str, Any]) -> dict[str, Any]:
    return _project_fields(
        record,
        (
            "champion_id", "candidate_id", "station_id", "role", "overlay_sha256", "lifecycle_state",
            "previous_champion_id", "manual_activation_required", "rollback_supported",
            "permanent_skill_rewrite", "status", "warnings", "limitations",
        ),
    )


def _season(record: Mapping[str, Any]) -> dict[str, Any]:
    return _project_fields(
        record,
        (
            "season_id", "station_id", "role", "incumbent_champion_id", "candidate_ids", "arena_pack_ids",
            "judge_release_ids", "runtime_profile_sha256", "dataset_sha256", "random_seed", "status",
            "incumbent_in_title_match", "producer_and_judge_coevolve", "hidden_labels_exposed",
            "warnings", "limitations",
        ),
    )


def _boss_review(record: Mapping[str, Any]) -> dict[str, Any]:
    """Project queue metadata only; never expose AI suggestion/rationale or review content."""

    return _project_fields(
        record,
        (
            "boss_review_id", "case_id", "feedback_version", "scope", "verdict", "confirmation_status",
            "created_at", "first_pass_abstained", "feedback_origin", "explicit_owner_confirmation",
        ),
    )


def _list_view(result: QueryResult, projector) -> dict[str, Any]:
    view: dict[str, Any] = {
        "query": result.query.value,
        "state": result.state.value,
        "source_ref": result.source_ref,
        "source_complete": result.source_complete,
        "warnings": list(result.warnings),
        "limitations": list(result.limitations),
    }
    if result.state not in _GAP_STATES:
        if not isinstance(result.data, (tuple, list)):
            raise ReadModelError(f"{result.query.value} list result must contain a list/tuple")
        view["items"] = [projector(row) for row in result.data]
    return view


def _status_view(result: QueryResult) -> dict[str, Any]:
    view: dict[str, Any] = {
        "query": result.query.value,
        "state": result.state.value,
        "source_ref": result.source_ref,
        "source_complete": result.source_complete,
        "warnings": list(result.warnings),
        "limitations": list(result.limitations),
    }
    if result.state not in _GAP_STATES:
        if not isinstance(result.data, Mapping):
            raise ReadModelError("status query must contain a mapping")
        view["data"] = _project_fields(
            result.data,
            (
                "document_id", "version", "updated", "active_phase", "core_status", "next_task",
                "next_task_file", "next_judge_task", "next_judge_task_file", "warning_facts",
            ),
        )
    return view


def project_judge_presentation(record: Mapping[str, Any]) -> dict[str, Any]:
    """Keep Judge dimensions distinct and preserve inconclusive states without manufacturing FAIL."""

    execution_status = record.get("aggregation_status", record.get("status"))
    view = {
        "execution_status": execution_status,
        "raw_score": record.get("raw_score"),
        "final_score": record.get("final_score"),
        "score_cap": record.get("score_cap"),
        "publication_blocker": record.get("publication_blocker", record.get("publication_blocked")),
        "relative_regression": record.get("relative_regression"),
        "execution_error": record.get("execution_error"),
        "match_outcome": record.get("match_outcome"),
    }
    if execution_status in _INCONCLUSIVE_JUDGE_STATES:
        view["candidate_result"] = "INCONCLUSIVE"
    elif "candidate_result" in record:
        view["candidate_result"] = record["candidate_result"]
    return view


def _audit_health(result: QueryResult) -> dict[str, Any]:
    view: dict[str, Any] = {
        "query": result.query.value,
        "state": result.state.value,
        "source_ref": result.source_ref,
        "source_complete": result.source_complete,
        "warnings": list(result.warnings),
        "limitations": list(result.limitations),
    }
    if result.state in _GAP_STATES:
        return view
    if not isinstance(result.data, Mapping):
        raise ReadModelError("audit query must contain a mapping")
    data = result.data
    random_audit = data.get("random_audit_estimate")
    risk = data.get("risk_queue_metrics")
    workload = data.get("human_review_workload")
    health: dict[str, Any] = {
        "renewal_status": data.get("renewal_status"),
        "evidence_claim": data.get("evidence_claim"),
        "verified_random_audit": (
            _project_fields(random_audit, ("status", "population_error_rate", "uncertainty", "coverage"))
            if isinstance(random_audit, Mapping) else {"status": "UNAVAILABLE"}
        ),
        "risk_queue": (
            _project_fields(
                risk,
                (
                    "status", "selected_count", "completed_real_human_decisive",
                    "completed_synthetic_fixture_decisive", "risk_queue_mismatch_rate",
                    "risk_queue_mismatch_count", "population_error_rate_claim_allowed",
                ),
            )
            if isinstance(risk, Mapping) else {"status": "UNAVAILABLE"}
        ),
        "workload": (
            _project_fields(
                workload,
                (
                    "human_review_minutes", "real_human_completed_review_units",
                    "synthetic_fixture_completed_review_units", "selected_unique_decision_count",
                    "queue_backlog_count", "queue_backlog_status", "missing_workload_is_zero",
                ),
            )
            if isinstance(workload, Mapping) else {"status": "UNAVAILABLE"}
        ),
    }
    if "certificate_scope" in data or "certificate_expiry" in data:
        health["certificate"] = {
            "scope": data.get("certificate_scope"),
            "expiry": data.get("certificate_expiry"),
        }
    else:
        health["certificate"] = {"status": "UNAVAILABLE"}
    view["data"] = health
    return view


def _boss_queue(result: QueryResult) -> dict[str, Any]:
    view = _list_view(result, _boss_review)
    if "items" in view:
        view["pending_review_count"] = sum(
            item.get("confirmation_status") == "pending_confirmation" for item in view["items"]
        )
    return view


def _query_count(view: Mapping[str, Any]) -> int | None:
    items = view.get("items")
    return len(items) if isinstance(items, list) else None


def _action_health() -> dict[str, Any]:
    specs = all_action_specs()
    counts = {capability.value: 0 for capability in ActionCapability}
    actions: list[dict[str, Any]] = []
    for spec in specs:
        counts[spec.capability.value] += 1
        actions.append(
            {
                "action": spec.name.value,
                "capability": spec.capability.value,
                "limitations": list(spec.limitations),
                "auto_promote": spec.auto_promote,
            }
        )
    return {"counts": counts, "actions": actions}


def _warnings(results: Mapping[QueryName, QueryResult]) -> list[dict[str, Any]]:
    warnings: list[dict[str, Any]] = []
    for query in QueryName:
        result = results[query]
        if result.state in _GAP_STATES or result.state is QueryState.PARTIAL:
            warnings.append(
                {
                    "query": query.value,
                    "state": result.state.value,
                    "source_ref": result.source_ref,
                    "warnings": list(result.warnings),
                    "limitations": list(result.limitations),
                }
            )
    return warnings


def project_query_result(result: QueryResult) -> dict[str, Any]:
    """Project one validated C0 query result with the same semantics used by C1 read models."""

    if not isinstance(result, QueryResult):
        raise ReadModelError("query projection requires a QueryResult")
    if result.query is QueryName.STATUS:
        return _status_view(result)
    if result.query is QueryName.PACKS:
        return _list_view(result, _arena_pack)
    if result.query is QueryName.JUDGES:
        return _list_view(result, _judge_release)
    if result.query is QueryName.CHAMPIONS:
        return _list_view(result, _champion)
    if result.query is QueryName.SEASONS:
        return _list_view(result, _season)
    if result.query is QueryName.BOSS_QUEUE:
        return _boss_queue(result)
    if result.query is QueryName.AUDIT:
        return _audit_health(result)
    raise ReadModelError(f"unsupported query projection: {result.query!r}")


def build_read_models(results: Mapping[Any, QueryResult]) -> dict[str, Any]:
    """Build deterministic read models; this function performs no writes or domain mutation."""

    normalized: dict[QueryName, QueryResult] = {}
    for key, result in results.items():
        try:
            query = key if isinstance(key, QueryName) else QueryName(key)
        except ValueError as exc:
            raise ReadModelError(f"unknown query result key: {key!r}") from exc
        if not isinstance(result, QueryResult) or result.query is not query:
            raise ReadModelError(f"query result mismatch for {query.value}")
        normalized[query] = result
    missing = [query.value for query in QueryName if query not in normalized]
    if missing:
        raise ReadModelError("missing query results: " + ", ".join(missing))

    status = project_query_result(normalized[QueryName.STATUS])
    packs = project_query_result(normalized[QueryName.PACKS])
    judges = project_query_result(normalized[QueryName.JUDGES])
    champions = project_query_result(normalized[QueryName.CHAMPIONS])
    seasons = project_query_result(normalized[QueryName.SEASONS])
    boss_queue = project_query_result(normalized[QueryName.BOSS_QUEUE])
    audit = project_query_result(normalized[QueryName.AUDIT])

    status_data = status.get("data") if isinstance(status.get("data"), Mapping) else {}
    overview = {
        "status": status_data,
        "subsystem_health": {query.value: normalized[query].state.value for query in QueryName},
        "counts": {
            "arena_packs": _query_count(packs),
            "judges": _query_count(judges),
            "champions": _query_count(champions),
            "seasons": _query_count(seasons),
            "open_boss_reviews": boss_queue.get("pending_review_count"),
        },
        "audit": {
            "state": audit["state"],
            "renewal_status": audit.get("data", {}).get("renewal_status") if isinstance(audit.get("data"), Mapping) else None,
            "evidence_claim": audit.get("data", {}).get("evidence_claim") if isinstance(audit.get("data"), Mapping) else None,
        },
        "mutation_capabilities": _action_health(),
    }
    return {
        "schema_version": "control-center-read-models.v1",
        "overview": overview,
        "judge_registry": judges,
        "champion_board": champions,
        "arena_packs": packs,
        "seasons": seasons,
        "boss_queue": boss_queue,
        "audit_health": audit,
        "warnings": _warnings(normalized),
    }


def build_from_canonical_sources(project_root: str | Path) -> dict[str, Any]:
    """Convenience rebuild from the C0 canonical sources; no filesystem writes occur."""

    return build_read_models(load_canonical_query_results(project_root))
