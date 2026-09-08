"""Audit, drift, renewal, and workload evidence derived from T06 ledgers."""

from __future__ import annotations

import copy
import math
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from skillforge.judges.audit.core import AuditMechanicsError


def _number(name: str, value: Any, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AuditMechanicsError(f"{name} must be numeric")
    result = float(value)
    if not math.isfinite(result) or result < minimum:
        raise AuditMechanicsError(f"{name} must be finite and >= {minimum}")
    return result


def _parse_timestamp(name: str, value: Any) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AuditMechanicsError(f"{name} must be an ISO-8601 string")
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AuditMechanicsError(f"{name} must be ISO-8601") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _wilson_interval(errors: int, denominator: int, z: float = 1.959963984540054) -> dict[str, Any]:
    if denominator <= 0:
        raise AuditMechanicsError("Wilson interval requires positive denominator")
    p = errors / denominator
    z2 = z * z
    scale = 1.0 + z2 / denominator
    center = (p + z2 / (2.0 * denominator)) / scale
    radius = (
        z
        * math.sqrt((p * (1.0 - p) / denominator) + z2 / (4.0 * denominator * denominator))
        / scale
    )
    return {
        "level": 0.95,
        "lower": max(0.0, center - radius),
        "upper": min(1.0, center + radius),
        "method": "wilson_equal_probability_binomial",
    }


def _dedupe_rows_by_review(rows: list[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    seen: set[str] = set()
    unique: list[Mapping[str, Any]] = []
    for row in rows:
        review_id = row.get("review_id")
        if not isinstance(review_id, str) or not review_id or review_id in seen:
            continue
        seen.add(review_id)
        unique.append(row)
    return unique


def _random_estimate(
    audit_plan: Mapping[str, Any],
    ledger_rows: list[Mapping[str, Any]],
) -> dict[str, Any]:
    random_config = audit_plan["random_audit"]
    required = int(random_config["required_review_count"])
    selected = int(random_config["selected_count"])
    shortfall = int(random_config["selection_shortfall"])
    rows = [row for row in ledger_rows if row.get("selection_channel") == "random"]
    real_decisive = [
        row
        for row in rows
        if row.get("status") == "COMPLETED"
        and row.get("evidence_origin") == "human"
        and row.get("abstained") is False
        and isinstance(row.get("mismatch"), bool)
    ]
    synthetic_completed = sum(
        row.get("status") == "COMPLETED"
        and row.get("evidence_origin") == "synthetic_fixture"
        for row in rows
    )
    pending = sum(row.get("status") == "PENDING" for row in rows)
    skipped = sum(row.get("status") == "SKIPPED" for row in rows)
    real_abstain = sum(
        row.get("status") == "COMPLETED"
        and row.get("evidence_origin") == "human"
        and row.get("abstained") is True
        for row in rows
    )
    coverage = {
        "required_review_count": required,
        "selected_count": selected,
        "selection_shortfall": shortfall,
        "completed_real_decisive": len(real_decisive),
        "completed_real_abstain": real_abstain,
        "completed_synthetic_fixture": synthetic_completed,
        "pending": pending,
        "skipped": skipped,
    }

    if shortfall > 0:
        return {
            "status": "UNAVAILABLE_AUDIT_QUOTA_SELECTION_SHORTFALL",
            "population_error_rate": None,
            "uncertainty": None,
            "coverage": coverage,
        }
    if selected < required:
        return {
            "status": "UNAVAILABLE_AUDIT_QUOTA_NOT_SELECTED",
            "population_error_rate": None,
            "uncertainty": None,
            "coverage": coverage,
        }
    if synthetic_completed and not real_decisive:
        return {
            "status": "UNAVAILABLE_SYNTHETIC_MECHANICS_NOT_HUMAN_ACCURACY",
            "population_error_rate": None,
            "uncertainty": None,
            "coverage": coverage,
        }
    if pending or skipped or real_abstain or len(real_decisive) != selected:
        return {
            "status": "UNAVAILABLE_INCOMPLETE_OR_NONDECISIVE_RANDOM_AUDIT",
            "population_error_rate": None,
            "uncertainty": None,
            "coverage": coverage,
        }
    if not real_decisive:
        return {
            "status": "UNAVAILABLE_NO_REAL_HUMAN_RANDOM_AUDIT",
            "population_error_rate": None,
            "uncertainty": None,
            "coverage": coverage,
        }

    probabilities = [float(row["inclusion_probability"]) for row in real_decisive]
    if any(probability <= 0.0 or probability > 1.0 for probability in probabilities):
        raise AuditMechanicsError("random audit inclusion_probability must be in (0, 1]")
    weights = [1.0 / probability for probability in probabilities]
    mismatches = [1.0 if row["mismatch"] else 0.0 for row in real_decisive]
    estimate = sum(weight * mismatch for weight, mismatch in zip(weights, mismatches)) / sum(weights)
    equal_probability = max(probabilities) - min(probabilities) <= 1e-12
    uncertainty: dict[str, Any]
    if equal_probability:
        uncertainty = _wilson_interval(int(sum(mismatches)), len(mismatches))
    else:
        uncertainty = {
            "status": "UNAVAILABLE_UNEQUAL_PROBABILITY_VARIANCE_NOT_IMPLEMENTED",
            "reason": "rate is inverse-probability weighted; no variance estimator is claimed",
        }
    return {
        "status": "AVAILABLE_REAL_HUMAN_RANDOM_AUDIT",
        "population_error_rate": estimate,
        "estimate_method": "inverse_probability_weighted_ratio",
        "denominator_completed_real_human": len(real_decisive),
        "uncertainty": uncertainty,
        "coverage": coverage,
    }


def _risk_metrics(ledger_rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    rows = [row for row in ledger_rows if row.get("selection_channel") == "risk"]
    real_decisive = [
        row
        for row in rows
        if row.get("status") == "COMPLETED"
        and row.get("evidence_origin") == "human"
        and row.get("abstained") is False
        and isinstance(row.get("mismatch"), bool)
    ]
    synthetic_decisive = [
        row
        for row in rows
        if row.get("status") == "COMPLETED"
        and row.get("evidence_origin") == "synthetic_fixture"
        and row.get("abstained") is False
        and isinstance(row.get("mismatch"), bool)
    ]
    result: dict[str, Any] = {
        "selected_count": len(rows),
        "completed_real_human_decisive": len(real_decisive),
        "completed_synthetic_fixture_decisive": len(synthetic_decisive),
        "population_error_rate_claim_allowed": False,
        "population_error_rate": None,
    }
    if real_decisive:
        result.update(
            {
                "status": "AVAILABLE_RISK_QUEUE_DESCRIPTIVE_ONLY",
                "risk_queue_mismatch_rate": sum(bool(row["mismatch"]) for row in real_decisive)
                / len(real_decisive),
                "risk_queue_mismatch_count": sum(bool(row["mismatch"]) for row in real_decisive),
            }
        )
    elif synthetic_decisive:
        result.update(
            {
                "status": "MECHANICS_ONLY_SYNTHETIC_RISK_QUEUE",
                "risk_queue_mismatch_rate": None,
                "risk_queue_mismatch_count": None,
            }
        )
    else:
        result.update(
            {
                "status": "UNAVAILABLE_NO_REAL_HUMAN_RISK_REVIEW",
                "risk_queue_mismatch_rate": None,
                "risk_queue_mismatch_count": None,
            }
        )
    return result


def _workload(ledger_rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    unique_rows = _dedupe_rows_by_review(ledger_rows)
    real_completed = [
        row
        for row in unique_rows
        if row.get("status") == "COMPLETED" and row.get("evidence_origin") == "human"
    ]
    synthetic_completed = [
        row
        for row in unique_rows
        if row.get("status") == "COMPLETED"
        and row.get("evidence_origin") == "synthetic_fixture"
    ]
    selected_decisions = {str(row.get("decision_id")) for row in ledger_rows}
    completed_real_decisions = {
        str(row.get("decision_id"))
        for row in ledger_rows
        if row.get("status") == "COMPLETED" and row.get("evidence_origin") == "human"
    }
    backlog = len(selected_decisions - completed_real_decisions)

    minutes_values = [row.get("review_minutes") for row in real_completed]
    if not real_completed:
        human_minutes: dict[str, Any] = {
            "status": "UNAVAILABLE_NO_REAL_HUMAN_AUDIT",
            "minutes": None,
        }
    elif any(value is None for value in minutes_values):
        human_minutes = {
            "status": "UNAVAILABLE_NOT_ZERO_MISSING_REVIEW_MINUTES",
            "minutes": None,
        }
    else:
        human_minutes = {
            "status": "AVAILABLE",
            "minutes": sum(_number("review_minutes", value) for value in minutes_values),
        }

    return {
        "human_review_minutes": human_minutes,
        "real_human_completed_review_units": len(real_completed),
        "synthetic_fixture_completed_review_units": len(synthetic_completed),
        "selected_unique_decision_count": len(selected_decisions),
        "queue_backlog_count": backlog,
        "queue_backlog_status": "AVAILABLE_FROM_LEDGER",
        "missing_workload_is_zero": False,
    }


def _drift_evidence(
    audit_plan: Mapping[str, Any],
    random_estimate: Mapping[str, Any],
    observations: Mapping[str, Any] | None,
) -> dict[str, Any]:
    thresholds = copy.deepcopy(audit_plan["frozen_policy"]["drift_thresholds"])
    live_triggers: list[dict[str, Any]] = []
    mechanics_triggers: list[dict[str, Any]] = []

    if random_estimate.get("status") == "AVAILABLE_REAL_HUMAN_RANDOM_AUDIT":
        rate = float(random_estimate["population_error_rate"])
        maximum = _number(
            "random_audit_mismatch_rate_max",
            thresholds["random_audit_mismatch_rate_max"],
        )
        if rate > maximum:
            live_triggers.append(
                {
                    "trigger": "random_audit_mismatch_rate",
                    "observed": rate,
                    "threshold": maximum,
                    "action": "PAUSE_RENEWAL_PENDING_REVIEW",
                }
            )

    evidence_origin = None
    if observations is not None:
        if not isinstance(observations, Mapping):
            raise AuditMechanicsError("drift observations must be an object")
        evidence_origin = observations.get("evidence_origin")
        if evidence_origin not in {"observed", "synthetic_fixture"}:
            raise AuditMechanicsError(
                "drift evidence_origin must be observed or synthetic_fixture"
            )
        destination = live_triggers if evidence_origin == "observed" else mechanics_triggers

        if observations.get("critical_false_pass_count") is not None:
            value = int(_number("critical_false_pass_count", observations["critical_false_pass_count"]))
            threshold = int(
                _number(
                    "critical_false_pass_count_pause_at",
                    thresholds["critical_false_pass_count_pause_at"],
                )
            )
            if value >= threshold:
                destination.append(
                    {
                        "trigger": "critical_false_pass_count",
                        "observed": value,
                        "threshold": threshold,
                        "action": "PAUSE",
                    }
                )

        if observations.get("decisive_coverage_drop_absolute") is not None:
            value = _number(
                "decisive_coverage_drop_absolute",
                observations["decisive_coverage_drop_absolute"],
            )
            threshold = _number(
                "decisive_coverage_drop_absolute_max",
                thresholds["decisive_coverage_drop_absolute_max"],
            )
            if value > threshold:
                destination.append(
                    {
                        "trigger": "decisive_coverage_drop_absolute",
                        "observed": value,
                        "threshold": threshold,
                        "action": "PAUSE_RENEWAL_PENDING_REVIEW",
                    }
                )

        if observations.get("operational_error_rate") is not None:
            value = _number("operational_error_rate", observations["operational_error_rate"])
            threshold = _number(
                "operational_error_rate_pause_at",
                thresholds["operational_error_rate_pause_at"],
            )
            if value >= threshold:
                destination.append(
                    {
                        "trigger": "operational_error_rate",
                        "observed": value,
                        "threshold": threshold,
                        "action": "PAUSE",
                    }
                )

        if observations.get("source_hash_changed") is True:
            destination.append(
                {
                    "trigger": "source_hash_change",
                    "observed": True,
                    "threshold": thresholds["source_hash_change"],
                    "action": thresholds["source_hash_change"],
                }
            )
        if observations.get("new_domain_or_locale") is True:
            destination.append(
                {
                    "trigger": "new_domain_or_locale",
                    "observed": True,
                    "threshold": thresholds["new_domain_or_locale"],
                    "action": thresholds["new_domain_or_locale"],
                }
            )

    live_status = (
        "TRIGGERED"
        if live_triggers
        else (
            "CLEAR_ON_AVAILABLE_REAL_EVIDENCE"
            if random_estimate.get("status") == "AVAILABLE_REAL_HUMAN_RANDOM_AUDIT"
            or evidence_origin == "observed"
            else "UNAVAILABLE_NO_REAL_DRIFT_EVIDENCE"
        )
    )
    return {
        "frozen_thresholds": thresholds,
        "live_status": live_status,
        "live_triggers": live_triggers,
        "mechanics_only_status": "TRIGGERED" if mechanics_triggers else "CLEAR_OR_NOT_PROVIDED",
        "mechanics_only_triggers": mechanics_triggers,
        "synthetic_triggers_are_live_evidence": False,
    }


def _renewal_timing(
    audit_plan: Mapping[str, Any],
    context: Mapping[str, Any] | None,
) -> dict[str, Any]:
    config = audit_plan["frozen_policy"]["audit_renewal_expiry"]
    if context is None:
        return {
            "status": "UNAVAILABLE_NO_RENEWAL_CONTEXT",
            "due_reasons": [],
        }
    if not isinstance(context, Mapping):
        raise AuditMechanicsError("renewal context must be an object")
    origin = context.get("evidence_origin")
    if origin not in {"observed", "synthetic_fixture"}:
        raise AuditMechanicsError(
            "renewal context evidence_origin must be observed or synthetic_fixture"
        )
    due_reasons: list[str] = []

    as_of = _parse_timestamp("as_of", context.get("as_of"))
    if context.get("last_renewal_at") is not None:
        last = _parse_timestamp("last_renewal_at", context["last_renewal_at"])
        elapsed_days = (as_of - last).total_seconds() / 86400.0
        if elapsed_days >= _number("renewal_interval_days", config["renewal_interval_days"]):
            due_reasons.append("renewal_interval_days")
    if context.get("certificate_issued_at") is not None:
        issued = _parse_timestamp("certificate_issued_at", context["certificate_issued_at"])
        certificate_days = (as_of - issued).total_seconds() / 86400.0
        if certificate_days >= _number("certificate_expiry_days", config["certificate_expiry_days"]):
            due_reasons.append("certificate_expiry_days")
    if context.get("decisions_since_renewal") is not None:
        decisions = int(_number("decisions_since_renewal", context["decisions_since_renewal"]))
        if decisions >= int(
            _number("max_decisions_between_renewal", config["max_decisions_between_renewal"])
        ):
            due_reasons.append("max_decisions_between_renewal")

    return {
        "status": "DUE" if due_reasons else "NOT_DUE_ON_PROVIDED_CONTEXT",
        "evidence_origin": origin,
        "due_reasons": due_reasons,
        "synthetic_context_is_live_evidence": False,
    }


def summarize_audit_evidence(
    audit_plan: Mapping[str, Any],
    audit_ledger: Mapping[str, Any],
    *,
    drift_observations: Mapping[str, Any] | None = None,
    renewal_context: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Summarize T06 evidence without auto-renewing or inventing unavailable facts."""

    if audit_plan.get("schema_version") != "judge-human-audit-plan.v1":
        raise AuditMechanicsError("unsupported audit plan schema")
    if audit_ledger.get("schema_version") != "judge-human-audit-ledger.v1":
        raise AuditMechanicsError("unsupported audit ledger schema")
    if audit_ledger.get("audit_plan_sha256") != audit_plan.get("plan_sha256"):
        raise AuditMechanicsError("audit ledger does not bind to the supplied audit plan")
    rows = audit_ledger.get("rows")
    if not isinstance(rows, list):
        raise AuditMechanicsError("audit ledger rows are missing")

    random_estimate = _random_estimate(audit_plan, rows)
    risk = _risk_metrics(rows)
    workload = _workload(rows)
    drift = _drift_evidence(audit_plan, random_estimate, drift_observations)
    timing = _renewal_timing(audit_plan, renewal_context)

    policy = audit_plan["frozen_policy"]
    approved = bool(policy.get("approved_for_live_audit"))
    random_available = random_estimate.get("status") == "AVAILABLE_REAL_HUMAN_RANDOM_AUDIT"
    live_drift_triggered = drift["live_status"] == "TRIGGERED"
    observed_timing = timing.get("evidence_origin") == "observed"

    if not approved:
        renewal_status = "BLOCKED_POLICY_NOT_APPROVED"
    elif not random_available:
        renewal_status = str(
            policy["audit_renewal_expiry"].get(
                "on_unmet_audit_coverage",
                "PENDING_BLOCK_RENEWAL_OR_SCOPE_EXPANSION",
            )
        )
    elif live_drift_triggered:
        renewal_status = "BLOCKED_DRIFT_REVIEW_REQUIRED"
    elif timing.get("status") == "DUE" and not observed_timing:
        renewal_status = "PENDING_REAL_RENEWAL_CONTEXT_REQUIRED"
    else:
        renewal_status = "ELIGIBLE_FOR_RENEWAL_REVIEW_NOT_AUTO_APPROVED"

    evidence_claim = (
        "REAL_HUMAN_AUDIT_EVIDENCE_PRESENT"
        if random_available
        else "NO_COMPLETE_REAL_HUMAN_RANDOM_AUDIT_EVIDENCE"
    )
    return {
        "schema_version": "judge-human-audit-summary.v1",
        "task_id": "SF-J5-T06",
        "audit_plan_id": audit_plan.get("audit_plan_id"),
        "audit_plan_sha256": audit_plan.get("plan_sha256"),
        "audit_ledger_sha256": audit_ledger.get("ledger_sha256"),
        "frozen_policy": {
            "policy_id": policy.get("policy_id"),
            "policy_version": policy.get("policy_version"),
            "policy_sha256": policy.get("policy_sha256"),
            "profile": policy.get("profile"),
            "status": policy.get("status"),
            "owner_approved": policy.get("owner_approved"),
            "approved_for_live_audit": approved,
        },
        "random_audit_estimate": random_estimate,
        "risk_queue_metrics": risk,
        "human_review_workload": workload,
        "drift_evidence": drift,
        "renewal_timing": timing,
        "renewal_status": renewal_status,
        "renewal_is_automatic": False,
        "evidence_claim": evidence_claim,
        "synthetic_or_mock_evidence_can_certify_accuracy": False,
        "risk_queue_can_claim_population_error_rate": False,
    }
