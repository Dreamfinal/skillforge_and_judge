"""Read-only Overview and audit-health view for the Rex frontend."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .rex import query_rex_frontend


class RexOverviewHealthViewError(ValueError):
    """Raised when a C1 query payload cannot be rendered safely."""


def _unavailable(reason: str, *, backend_state: Any = None) -> dict[str, Any]:
    value: dict[str, Any] = {"state": "unavailable", "reason": reason}
    if backend_state is not None:
        value["backend_state"] = backend_state
    return value


def _field(record: Mapping[str, Any] | None, name: str, reason: str) -> Any:
    if isinstance(record, Mapping) and name in record:
        return record[name]
    return _unavailable(reason)


def _query_data(payload: Mapping[str, Any], expected_query: str) -> Any:
    if payload.get("schema_version") != "control-center-query.v1":
        raise RexOverviewHealthViewError("unsupported C1 query payload schema")
    if payload.get("query") != expected_query:
        raise RexOverviewHealthViewError(f"query payload mismatch for {expected_query}")
    if "data" not in payload:
        raise RexOverviewHealthViewError(f"query payload missing data for {expected_query}")
    return payload["data"]


_DRILL_ITEM_FIELDS: dict[str, tuple[str, ...]] = {
    "judges": (
        "judge_release_id",
        "version",
        "constitution_id",
        "calibration_release_id",
        "runner_version",
        "aggregator_version",
        "certification_status",
        "activation_status",
        "source_compatibility",
        "effective_at",
        "status",
        "warnings",
        "limitations",
    ),
    "champions": (
        "champion_id",
        "version",
        "candidate_id",
        "station_id",
        "role",
        "overlay_sha256",
        "lifecycle_state",
        "previous_champion_id",
        "manual_activation_required",
        "rollback_supported",
        "permanent_skill_rewrite",
        "status",
        "warnings",
        "limitations",
    ),
    "packs": (
        "arena_pack_id",
        "version",
        "station_id",
        "status",
        "sealed",
        "balanced_categories",
        "dataset_sha256",
        "split_manifest_sha256",
        "created_at",
        "capsule_count",
        "case_count",
        "warnings",
        "limitations",
    ),
    "seasons": (
        "season_id",
        "version",
        "station_id",
        "role",
        "incumbent_champion_id",
        "candidate_ids",
        "arena_pack_ids",
        "judge_release_ids",
        "runtime_profile_sha256",
        "dataset_sha256",
        "random_seed",
        "status",
        "incumbent_in_title_match",
        "producer_and_judge_coevolve",
        "warnings",
        "limitations",
    ),
}


def _drill_item_view(record: Any, query: str) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise RexOverviewHealthViewError(f"{query} drill-down entries must be mappings")
    reason = f"{query} field is not supplied by the canonical C1 query view"
    return {name: _field(record, name, reason) for name in _DRILL_ITEM_FIELDS[query]}


def _drill_domain_view(data: Any, expected_query: str) -> dict[str, Any]:
    if not isinstance(data, Mapping):
        raise RexOverviewHealthViewError(f"{expected_query} query data must be a mapping")
    if "query" in data and data["query"] != expected_query:
        raise RexOverviewHealthViewError(f"query data mismatch for {expected_query}")

    backend_state = data.get("state")
    raw_items = data.get("items")
    if raw_items is None:
        items: Any = _unavailable(
            f"{expected_query} items are not supplied by the canonical C1 query view",
            backend_state=backend_state,
        )
    else:
        if not isinstance(raw_items, Sequence) or isinstance(raw_items, (str, bytes, bytearray)):
            raise RexOverviewHealthViewError(f"{expected_query} items must be a sequence")
        items = [_drill_item_view(item, expected_query) for item in raw_items]

    return {
        "backend_state": backend_state if backend_state is not None else _unavailable(
            f"{expected_query} backend state is unavailable"
        ),
        "source_ref": _field(data, "source_ref", f"{expected_query} source is unavailable"),
        "source_complete": _field(
            data, "source_complete", f"{expected_query} source completeness is unavailable"
        ),
        "warnings": _field(data, "warnings", f"{expected_query} warnings are unavailable"),
        "limitations": _field(
            data, "limitations", f"{expected_query} limitations are unavailable"
        ),
        "items": items,
    }


def _overview_view(data: Any) -> dict[str, Any]:
    if not isinstance(data, Mapping):
        raise RexOverviewHealthViewError("overview query data must be a mapping")
    return {
        "status": _field(data, "status", "overview status is not supplied by C1"),
        "subsystem_health": _field(
            data, "subsystem_health", "subsystem health is not supplied by C1"
        ),
        "counts": _field(data, "counts", "overview counts are not supplied by C1"),
        "audit_summary": _field(data, "audit", "overview audit summary is not supplied by C1"),
        "mutation_capabilities": _field(
            data, "mutation_capabilities", "mutation capability status is not supplied by C1"
        ),
    }


def _warning_view(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, Sequence) or isinstance(data, (str, bytes, bytearray)):
        raise RexOverviewHealthViewError("warnings query data must be a sequence")
    warnings: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, Mapping):
            raise RexOverviewHealthViewError("warning entries must be mappings")
        warnings.append(
            {
                "query": _field(item, "query", "warning query is unavailable"),
                "state": _field(item, "state", "warning state is unavailable"),
                "source_ref": _field(item, "source_ref", "warning source is unavailable"),
                "warnings": _field(item, "warnings", "warning messages are unavailable"),
                "limitations": _field(
                    item, "limitations", "warning limitations are unavailable"
                ),
            }
        )
    return warnings


def _random_coverage(verified: Mapping[str, Any] | None) -> dict[str, Any]:
    coverage = verified.get("coverage") if isinstance(verified, Mapping) else None
    coverage_map = coverage if isinstance(coverage, Mapping) else None
    reason = "random-audit coverage is not supplied by the canonical C1 audit view"
    return {
        "required_review_count": _field(coverage_map, "required_review_count", reason),
        "selected_count": _field(coverage_map, "selected_count", reason),
        "selection_shortfall": _field(coverage_map, "selection_shortfall", reason),
        "real": {
            "completed_decisive": _field(coverage_map, "completed_real_decisive", reason),
            "completed_abstain": _field(coverage_map, "completed_real_abstain", reason),
        },
        "synthetic": {
            "completed_fixture": _field(coverage_map, "completed_synthetic_fixture", reason)
        },
        "pending": _field(coverage_map, "pending", reason),
        "skipped": _field(coverage_map, "skipped", reason),
    }


def _risk_queue(risk: Mapping[str, Any] | None) -> dict[str, Any]:
    reason = "risk-audit field is not supplied by the canonical C1 audit view"
    pending_reason = (
        "risk pending count is not supplied by C1; frontend does not derive it from selected/completed"
    )
    return {
        "status": _field(risk, "status", reason),
        "selected_count": _field(risk, "selected_count", reason),
        "completed": {
            "real_human_decisive": _field(risk, "completed_real_human_decisive", reason),
            "synthetic_fixture_decisive": _field(
                risk, "completed_synthetic_fixture_decisive", reason
            ),
        },
        "pending": _field(risk, "pending_count", pending_reason),
        "descriptive_mismatch_rate": _field(risk, "risk_queue_mismatch_rate", reason),
        "descriptive_mismatch_count": _field(risk, "risk_queue_mismatch_count", reason),
        "population_error_rate_claim_allowed": _field(
            risk, "population_error_rate_claim_allowed", reason
        ),
    }


def _workload_view(workload: Mapping[str, Any] | None) -> dict[str, Any]:
    reason = "human workload is not supplied by the canonical C1 audit view"
    return {
        "review_minutes": _field(workload, "human_review_minutes", reason),
        "completed_units": {
            "real_human": _field(workload, "real_human_completed_review_units", reason),
            "synthetic_fixture": _field(
                workload, "synthetic_fixture_completed_review_units", reason
            ),
        },
        "selected_unique_decision_count": _field(
            workload, "selected_unique_decision_count", reason
        ),
        "queue_backlog_count": _field(workload, "queue_backlog_count", reason),
        "queue_backlog_status": _field(workload, "queue_backlog_status", reason),
        "missing_workload_is_zero": _field(workload, "missing_workload_is_zero", reason),
    }


def _certificate_view(certificate: Mapping[str, Any] | None) -> dict[str, Any]:
    reason = "certificate scope/expiry is not supplied by the canonical C1 audit view"
    return {
        "backend_status": _field(certificate, "status", reason),
        "scope": _field(certificate, "scope", reason),
        "expiry": _field(certificate, "expiry", reason),
    }


def _audit_health_view(data: Any) -> dict[str, Any]:
    if not isinstance(data, Mapping):
        raise RexOverviewHealthViewError("audit query data must be a mapping")
    backend_state = data.get("state")
    detail = data.get("data") if isinstance(data.get("data"), Mapping) else None
    verified = detail.get("verified_random_audit") if isinstance(detail, Mapping) else None
    risk = detail.get("risk_queue") if isinstance(detail, Mapping) else None
    workload = detail.get("workload") if isinstance(detail, Mapping) else None
    certificate = detail.get("certificate") if isinstance(detail, Mapping) else None

    verified_map = verified if isinstance(verified, Mapping) else None
    risk_map = risk if isinstance(risk, Mapping) else None
    workload_map = workload if isinstance(workload, Mapping) else None
    certificate_map = certificate if isinstance(certificate, Mapping) else None
    verified_reason = "verified random-audit error is not supplied by the canonical C1 audit view"
    proxy_reason = "proxy signal is not supplied by C1; frontend does not infer quality proxies"
    random_coverage = _random_coverage(verified_map)
    risk_queue = _risk_queue(risk_map)
    return {
        "backend_state": backend_state if backend_state is not None else _unavailable(
            "audit backend state is unavailable"
        ),
        "renewal_status": _field(detail, "renewal_status", "renewal status is unavailable"),
        "evidence_claim": _field(detail, "evidence_claim", "audit evidence claim is unavailable"),
        "verified_error": {
            "status": _field(verified_map, "status", verified_reason),
            "population_error_rate": _field(
                verified_map, "population_error_rate", verified_reason
            ),
            "uncertainty": _field(verified_map, "uncertainty", verified_reason),
        },
        "coverage": {
            "random_audit": random_coverage,
            "risk_audit": risk_queue,
        },
        "pending_audits": {
            "random": random_coverage["pending"],
            "risk": risk_queue["pending"],
        },
        "human_workload": _workload_view(workload_map),
        "certificate": _certificate_view(certificate_map),
        "proxy_signals": {
            "score": _unavailable(proxy_reason, backend_state=backend_state),
            "coins": _unavailable(proxy_reason, backend_state=backend_state),
            "clicks": _unavailable(proxy_reason, backend_state=backend_state),
        },
        "warnings": _field(data, "warnings", "audit warnings are unavailable"),
        "limitations": _field(data, "limitations", "audit limitations are unavailable"),
    }


def project_rex_overview_health(
    overview_payload: Mapping[str, Any],
    audit_payload: Mapping[str, Any],
    warnings_payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Render only whitelisted C1 truth into the read-only Rex Overview/Health view."""

    overview_data = _query_data(overview_payload, "overview")
    audit_data = _query_data(audit_payload, "audit")
    warnings_data = _query_data(warnings_payload, "warnings")
    return {
        "schema_version": "skillforge-rex-overview-health.v1",
        "mode": "read_only",
        "source_of_truth": "skillforge.control_center.query_api",
        "overview": _overview_view(overview_data),
        "audit_health": _audit_health_view(audit_data),
        "warnings": _warning_view(warnings_data),
    }


def query_rex_overview_health(project_root: str | Path) -> dict[str, Any]:
    """Query C1 only through the C2-T01 Rex adapter and render the Overview/Health view."""

    return project_rex_overview_health(
        query_rex_frontend(project_root, "overview"),
        query_rex_frontend(project_root, "audit"),
        query_rex_frontend(project_root, "warnings"),
    )



def project_rex_drill_down(
    judges_payload: Mapping[str, Any],
    champions_payload: Mapping[str, Any],
    packs_payload: Mapping[str, Any],
    seasons_payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Render Judge/Champion/Pack/Season drill-downs from C1 query truth only."""

    return {
        "schema_version": "skillforge-rex-drill-down.v1",
        "mode": "read_only",
        "source_of_truth": "skillforge.control_center.query_api",
        "judges": _drill_domain_view(_query_data(judges_payload, "judges"), "judges"),
        "champions": _drill_domain_view(
            _query_data(champions_payload, "champions"), "champions"
        ),
        "arena_packs": _drill_domain_view(_query_data(packs_payload, "packs"), "packs"),
        "seasons": _drill_domain_view(_query_data(seasons_payload, "seasons"), "seasons"),
    }


def query_rex_drill_down(project_root: str | Path) -> dict[str, Any]:
    """Query drill-down inputs only through the C2-T01 Rex frontend adapter."""

    return project_rex_drill_down(
        query_rex_frontend(project_root, "judges"),
        query_rex_frontend(project_root, "champions"),
        query_rex_frontend(project_root, "packs"),
        query_rex_frontend(project_root, "seasons"),
    )


def project_rex_warnings(warnings_payload: Mapping[str, Any]) -> dict[str, Any]:
    """Render canonical C1 warnings without inventing document or path-audit truth."""

    warnings_data = _query_data(warnings_payload, "warnings")
    return {
        "schema_version": "skillforge-rex-warnings.v1",
        "mode": "read_only",
        "source_of_truth": "skillforge.control_center.query_api",
        "warnings": _warning_view(warnings_data),
        "stale_documents": _unavailable(
            "C1 warnings backend does not expose canonical stale-document findings",
            backend_state="not_implemented",
        ),
        "protected_paths": _unavailable(
            "C1 warnings backend does not expose a canonical protected-path audit",
            backend_state="not_implemented",
        ),
    }


def query_rex_warnings(project_root: str | Path) -> dict[str, Any]:
    """Query warning inputs only through the C2-T01 Rex frontend adapter."""

    return project_rex_warnings(query_rex_frontend(project_root, "warnings"))
