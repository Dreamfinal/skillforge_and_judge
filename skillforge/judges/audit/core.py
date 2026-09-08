"""Deterministic sampled human-audit queue and completion ledger.

This module implements SF-JUDGE-027 mechanics only.  It never creates human
findings, calls a model, changes a Judge release, or treats an unapproved
policy as live certification authority.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_RANDOM_VERDICTS = {"PASS", "FAIL"}
_CONFIDENCE_BANDS = {"high", "lower"}
_REVIEW_ORIGINS = {"human", "synthetic_fixture"}
_REVIEW_STATUSES = {"COMPLETED", "SKIPPED"}


class AuditMechanicsError(ValueError):
    """Raised when audit mechanics input violates the frozen contract."""


class AuditPolicyApprovalError(AuditMechanicsError):
    """Raised when an unapproved policy is requested for live audit use."""


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def _canonical_sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _nonempty(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AuditMechanicsError(f"{name} must be a non-empty string")
    return value.strip()


def _sha256(name: str, value: Any) -> str:
    text = _nonempty(name, value).lower()
    if not _SHA256_RE.fullmatch(text):
        raise AuditMechanicsError(f"{name} must be a lowercase SHA-256 hex digest")
    return text


def _require_bool(name: str, value: Any) -> bool:
    if not isinstance(value, bool):
        raise AuditMechanicsError(f"{name} must be boolean")
    return value


def _require_number(name: str, value: Any, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AuditMechanicsError(f"{name} must be numeric")
    number = float(value)
    if not math.isfinite(number) or number < minimum:
        raise AuditMechanicsError(f"{name} must be finite and >= {minimum}")
    return number


def load_frozen_audit_policy(
    policy_path: str | Path,
    *,
    profile: str,
    mechanics_only: bool,
) -> dict[str, Any]:
    """Load and freeze only the T06-relevant policy surface.

    Proposed policy values may be used only when ``mechanics_only`` is true.
    Live audit use requires an owner-approved ``APPROVED_FROZEN`` policy.
    """

    path = Path(policy_path)
    raw = path.read_bytes()
    try:
        policy = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuditMechanicsError(f"invalid audit policy JSON: {path}") from exc
    if not isinstance(policy, dict):
        raise AuditMechanicsError("audit policy root must be an object")
    if policy.get("schema_version") != "skillforge.judge-certification-acceptance-policy.v1":
        raise AuditMechanicsError("unsupported audit policy schema")

    profiles = policy.get("profiles")
    if not isinstance(profiles, dict) or profile not in profiles:
        raise AuditMechanicsError(f"unknown audit policy profile: {profile}")
    profile_config = profiles[profile]
    if not isinstance(profile_config, dict):
        raise AuditMechanicsError("policy profile must be an object")

    audit_config = profile_config.get("audit_renewal_expiry")
    drift_config = profile_config.get("drift_thresholds")
    sampling_contract = policy.get("audit_sampling_contract")
    workload_guardrails = policy.get("workload_guardrails")
    if not isinstance(audit_config, dict):
        raise AuditMechanicsError("policy is missing audit_renewal_expiry configuration")
    if not isinstance(drift_config, dict):
        raise AuditMechanicsError("policy is missing drift_thresholds configuration")
    if not isinstance(sampling_contract, dict):
        raise AuditMechanicsError("policy is missing audit_sampling_contract configuration")
    if not isinstance(workload_guardrails, dict):
        raise AuditMechanicsError("policy is missing workload_guardrails configuration")

    numeric = policy.get("numeric_provenance")
    owner_approved = bool(isinstance(numeric, dict) and numeric.get("owner_approved") is True)
    approved = policy.get("status") == "APPROVED_FROZEN" and owner_approved
    if not mechanics_only and not approved:
        raise AuditPolicyApprovalError(
            "live audit/renewal requires owner-approved APPROVED_FROZEN policy"
        )

    required_sampling_fields = (
        "minimum_random_sample_rate",
        "minimum_random_sample_decisions",
        "risk_queue_review_fraction",
        "human_review_budget_minutes",
        "on_unmet_audit_coverage",
        "on_budget_exhausted",
    )
    missing = [name for name in required_sampling_fields if name not in audit_config]
    if missing:
        raise AuditMechanicsError(
            "policy profile missing audit fields: " + ", ".join(sorted(missing))
        )
    _require_number("minimum_random_sample_rate", audit_config["minimum_random_sample_rate"])
    _require_number("minimum_random_sample_decisions", audit_config["minimum_random_sample_decisions"])
    _require_number("risk_queue_review_fraction", audit_config["risk_queue_review_fraction"])
    if float(audit_config["minimum_random_sample_rate"]) > 1.0:
        raise AuditMechanicsError("minimum_random_sample_rate cannot exceed 1")
    if float(audit_config["risk_queue_review_fraction"]) > 1.0:
        raise AuditMechanicsError("risk_queue_review_fraction cannot exceed 1")

    frozen = {
        "policy_id": _nonempty("policy_id", policy.get("policy_id")),
        "policy_version": _nonempty("policy_version", policy.get("policy_version")),
        "policy_sha256": hashlib.sha256(raw).hexdigest(),
        "status": _nonempty("policy status", policy.get("status")),
        "owner_approved": owner_approved,
        "owner_approval_reference": (
            numeric.get("owner_approval_reference") if isinstance(numeric, dict) else None
        ),
        "approved_for_live_audit": approved,
        "mechanics_only": bool(mechanics_only),
        "profile": profile,
        "audit_renewal_expiry": copy.deepcopy(audit_config),
        "drift_thresholds": copy.deepcopy(drift_config),
        "audit_sampling_contract": copy.deepcopy(sampling_contract),
        "workload_guardrails": copy.deepcopy(workload_guardrails),
    }
    frozen["frozen_config_sha256"] = _canonical_sha256(frozen)
    return frozen


def _normalize_decision(raw: Mapping[str, Any], allowed_risk_triggers: set[str]) -> dict[str, Any]:
    decision_id = _nonempty("decision_id", raw.get("decision_id"))
    judgment_sha256 = _sha256("judgment_sha256", raw.get("judgment_sha256"))
    verdict = _nonempty("verdict", raw.get("verdict")).upper()
    in_scope = _require_bool("in_scope", raw.get("in_scope"))
    random_eligible = _require_bool("random_eligible", raw.get("random_eligible"))

    confidence_band = raw.get("confidence_band")
    if random_eligible:
        if verdict not in _RANDOM_VERDICTS:
            raise AuditMechanicsError(
                f"random-eligible decision {decision_id} must be PASS or FAIL"
            )
        confidence_band = _nonempty("confidence_band", confidence_band).lower()
        if confidence_band not in _CONFIDENCE_BANDS:
            raise AuditMechanicsError(
                f"decision {decision_id} confidence_band must be high or lower"
            )
    elif confidence_band is not None:
        confidence_band = _nonempty("confidence_band", confidence_band).lower()

    strata = raw.get("strata", {})
    if not isinstance(strata, Mapping):
        raise AuditMechanicsError(f"decision {decision_id} strata must be an object")
    normalized_strata: dict[str, str] = {}
    for key, value in sorted(strata.items(), key=lambda item: str(item[0])):
        normalized_strata[_nonempty("strata key", key)] = _nonempty(
            f"strata[{key}]", value
        )

    triggers = raw.get("risk_triggers", [])
    if not isinstance(triggers, Sequence) or isinstance(triggers, (str, bytes)):
        raise AuditMechanicsError(f"decision {decision_id} risk_triggers must be an array")
    normalized_triggers: list[str] = []
    for trigger in triggers:
        trigger_name = _nonempty("risk trigger", trigger)
        if trigger_name not in allowed_risk_triggers:
            raise AuditMechanicsError(
                f"decision {decision_id} has unknown risk trigger: {trigger_name}"
            )
        if trigger_name not in normalized_triggers:
            normalized_triggers.append(trigger_name)

    return {
        "decision_id": decision_id,
        "judgment_sha256": judgment_sha256,
        "verdict": verdict,
        "confidence_band": confidence_band,
        "in_scope": in_scope,
        "random_eligible": random_eligible,
        "strata": normalized_strata,
        "risk_triggers": sorted(normalized_triggers),
    }


def _frame_category(decision: Mapping[str, Any]) -> str:
    return f"{decision['confidence_band']}_confidence_{str(decision['verdict']).lower()}"


def _stratum_key(decision: Mapping[str, Any]) -> tuple[str, dict[str, str]]:
    dimensions: dict[str, str] = {
        "verdict": str(decision["verdict"]),
        "confidence_band": str(decision["confidence_band"]),
    }
    dimensions.update({str(key): str(value) for key, value in decision["strata"].items()})
    text = "|".join(f"{key}={dimensions[key]}" for key in sorted(dimensions))
    return text, dimensions


def _allocate_proportional_quotas(
    groups: Mapping[str, Sequence[Mapping[str, Any]]], sample_size: int
) -> dict[str, int]:
    total = sum(len(items) for items in groups.values())
    if total == 0 or sample_size <= 0:
        return {key: 0 for key in groups}
    sample_size = min(sample_size, total)
    exact = {key: sample_size * len(items) / total for key, items in groups.items()}
    quotas = {key: min(len(groups[key]), int(math.floor(value))) for key, value in exact.items()}
    remaining = sample_size - sum(quotas.values())
    order = sorted(
        groups,
        key=lambda key: (-(exact[key] - math.floor(exact[key])), key),
    )
    while remaining > 0:
        progressed = False
        for key in order:
            if quotas[key] < len(groups[key]):
                quotas[key] += 1
                remaining -= 1
                progressed = True
                if remaining == 0:
                    break
        if not progressed:
            break
    return quotas


def _priority(seed: str, channel: str, decision: Mapping[str, Any]) -> str:
    payload = (
        f"{seed}\0{channel}\0{decision['decision_id']}\0{decision['judgment_sha256']}"
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _selection_id(plan_basis: str, channel: str, decision_id: str) -> str:
    return hashlib.sha256(
        f"{plan_basis}\0{channel}\0{decision_id}".encode("utf-8")
    ).hexdigest()


def build_audit_plan(
    decisions: Sequence[Mapping[str, Any]],
    *,
    frozen_policy: Mapping[str, Any],
    population_frame_id: str,
    seed: str,
    created_at: str,
) -> dict[str, Any]:
    """Build deterministic random and risk queues from a frozen population frame."""

    frame_id = _nonempty("population_frame_id", population_frame_id)
    seed = _nonempty("seed", seed)
    created_at = _nonempty("created_at", created_at)
    policy = copy.deepcopy(dict(frozen_policy))
    required_policy_keys = {
        "policy_id",
        "policy_version",
        "policy_sha256",
        "profile",
        "audit_renewal_expiry",
        "audit_sampling_contract",
        "drift_thresholds",
        "workload_guardrails",
        "approved_for_live_audit",
        "mechanics_only",
    }
    missing_policy = sorted(required_policy_keys - set(policy))
    if missing_policy:
        raise AuditMechanicsError(
            "frozen policy missing fields: " + ", ".join(missing_policy)
        )
    _sha256("policy_sha256", policy["policy_sha256"])

    sampling_contract = policy["audit_sampling_contract"]
    audit_config = policy["audit_renewal_expiry"]
    risk_trigger_values = sampling_contract.get("risk_queue_triggers")
    if not isinstance(risk_trigger_values, list) or not risk_trigger_values:
        raise AuditMechanicsError("policy risk_queue_triggers must be a non-empty array")
    allowed_risk_triggers = {_nonempty("risk_queue_trigger", value) for value in risk_trigger_values}

    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for raw in decisions:
        if not isinstance(raw, Mapping):
            raise AuditMechanicsError("every population decision must be an object")
        decision = _normalize_decision(raw, allowed_risk_triggers)
        if decision["decision_id"] in seen_ids:
            raise AuditMechanicsError(f"duplicate decision_id: {decision['decision_id']}")
        seen_ids.add(decision["decision_id"])
        normalized.append(decision)

    normalized.sort(key=lambda item: item["decision_id"])
    frame_identity = [
        {
            "decision_id": item["decision_id"],
            "judgment_sha256": item["judgment_sha256"],
            "verdict": item["verdict"],
            "confidence_band": item["confidence_band"],
            "in_scope": item["in_scope"],
            "random_eligible": item["random_eligible"],
            "strata": item["strata"],
            "risk_triggers": item["risk_triggers"],
        }
        for item in normalized
    ]
    frame_sha256 = _canonical_sha256(frame_identity)

    eligible = [
        item
        for item in normalized
        if item["in_scope"] and item["random_eligible"]
    ]
    excluded = [item for item in normalized if item not in eligible]

    category_counts: dict[str, int] = defaultdict(int)
    for item in eligible:
        category_counts[_frame_category(item)] += 1
    required_categories = sampling_contract.get("random_frame_must_include", [])
    if not isinstance(required_categories, list):
        raise AuditMechanicsError("random_frame_must_include must be an array")
    required_category_gaps = [
        category
        for category in required_categories
        if category_counts.get(str(category), 0) == 0
    ]

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    stratum_dimensions: dict[str, dict[str, str]] = {}
    for item in eligible:
        key, dimensions = _stratum_key(item)
        groups[key].append(item)
        stratum_dimensions[key] = dimensions

    rate = float(audit_config["minimum_random_sample_rate"])
    minimum_decisions = int(audit_config["minimum_random_sample_decisions"])
    required_random = max(math.ceil(len(eligible) * rate), minimum_decisions)
    random_sample_size = min(len(eligible), required_random)
    quotas = _allocate_proportional_quotas(groups, random_sample_size)

    plan_basis = _canonical_sha256(
        {
            "population_frame_id": frame_id,
            "frame_sha256": frame_sha256,
            "policy_sha256": policy["policy_sha256"],
            "profile": policy["profile"],
            "seed": seed,
        }
    )
    random_queue: list[dict[str, Any]] = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda item: (_priority(seed, "random", item), item["decision_id"]))
        quota = quotas[key]
        probability = quota / len(group) if group else 0.0
        for rank, item in enumerate(group[:quota], start=1):
            random_queue.append(
                {
                    "selection_id": _selection_id(plan_basis, "random", item["decision_id"]),
                    "selection_channel": "random",
                    "decision_id": item["decision_id"],
                    "judgment_sha256": item["judgment_sha256"],
                    "judge_verdict": item["verdict"],
                    "confidence_band": item["confidence_band"],
                    "stratum_key": key,
                    "strata": copy.deepcopy(stratum_dimensions[key]),
                    "seed": seed,
                    "inclusion_probability": probability,
                    "selected_rank_within_stratum": rank,
                    "population_estimate_eligible": True,
                }
            )
    random_queue.sort(key=lambda item: (item["stratum_key"], item["selected_rank_within_stratum"], item["decision_id"]))

    risk_candidates = [
        item for item in normalized if item["in_scope"] and item["risk_triggers"]
    ]
    risk_fraction = float(audit_config["risk_queue_review_fraction"])
    risk_target = min(len(risk_candidates), math.ceil(len(risk_candidates) * risk_fraction))
    risk_sorted = sorted(
        risk_candidates,
        key=lambda item: (_priority(seed, "risk", item), item["decision_id"]),
    )
    risk_probability = risk_target / len(risk_candidates) if risk_candidates else 0.0
    risk_queue: list[dict[str, Any]] = []
    for rank, item in enumerate(risk_sorted[:risk_target], start=1):
        risk_queue.append(
            {
                "selection_id": _selection_id(plan_basis, "risk", item["decision_id"]),
                "selection_channel": "risk",
                "decision_id": item["decision_id"],
                "judgment_sha256": item["judgment_sha256"],
                "judge_verdict": item["verdict"],
                "confidence_band": item["confidence_band"],
                "risk_triggers": copy.deepcopy(item["risk_triggers"]),
                "seed": seed,
                "inclusion_probability": risk_probability,
                "selected_rank": rank,
                "population_estimate_eligible": False,
            }
        )

    stratum_census = [
        {
            "stratum_key": key,
            "strata": copy.deepcopy(stratum_dimensions[key]),
            "eligible_count": len(groups[key]),
            "selected_count": quotas[key],
            "inclusion_probability": quotas[key] / len(groups[key]) if groups[key] else 0.0,
        }
        for key in sorted(groups)
    ]
    excluded_census: dict[str, int] = defaultdict(int)
    for item in excluded:
        reason = "out_of_scope" if not item["in_scope"] else "not_random_eligible"
        excluded_census[reason] += 1

    evidence_scope = (
        "MECHANICS_ONLY_NOT_HUMAN_AUDIT"
        if policy.get("mechanics_only") or not policy.get("approved_for_live_audit")
        else "APPROVED_POLICY_AUDIT_PLAN"
    )
    plan: dict[str, Any] = {
        "schema_version": "judge-human-audit-plan.v1",
        "task_id": "SF-J5-T06",
        "created_at": created_at,
        "audit_plan_id": plan_basis,
        "population_frame": {
            "population_frame_id": frame_id,
            "frame_sha256": frame_sha256,
            "input_decision_count": len(normalized),
            "eligible_random_count": len(eligible),
            "excluded_count": len(excluded),
            "excluded_by_reason": dict(sorted(excluded_census.items())),
            "random_frame_category_counts": dict(sorted(category_counts.items())),
            "required_random_frame_categories": list(required_categories),
            "required_category_gaps": required_category_gaps,
            "strata": stratum_census,
        },
        "frozen_policy": policy,
        "random_audit": {
            "required_review_count": required_random,
            "selected_count": len(random_queue),
            "selection_shortfall": max(0, required_random - len(random_queue)),
            "minimum_random_sample_rate": rate,
            "minimum_random_sample_decisions": minimum_decisions,
            "seed": seed,
            "queue": random_queue,
        },
        "risk_audit": {
            "candidate_count": len(risk_candidates),
            "required_review_fraction": risk_fraction,
            "selected_count": len(risk_queue),
            "seed": seed,
            "queue": risk_queue,
            "population_estimate_allowed": False,
        },
        "evidence_scope": evidence_scope,
        "human_audit_status": "PENDING_NO_HUMAN_FINDINGS",
        "convenient_replacement_allowed": False,
    }
    plan["plan_sha256"] = _canonical_sha256(plan)
    return plan


def _validate_review(raw: Mapping[str, Any], selected_decisions: set[str]) -> dict[str, Any]:
    if "replacement_for" in raw or "replacement_decision_id" in raw:
        raise AuditMechanicsError("convenient replacement is forbidden")
    decision_id = _nonempty("review decision_id", raw.get("decision_id"))
    if decision_id not in selected_decisions:
        raise AuditMechanicsError(
            f"review cannot be attached to unselected decision: {decision_id}"
        )
    review_id = _nonempty("review_id", raw.get("review_id"))
    status = _nonempty("review status", raw.get("status")).upper()
    if status not in _REVIEW_STATUSES:
        raise AuditMechanicsError(f"unsupported review status: {status}")
    origin = _nonempty("review evidence_origin", raw.get("evidence_origin"))
    if origin not in _REVIEW_ORIGINS:
        raise AuditMechanicsError(
            "review evidence_origin must be human or synthetic_fixture"
        )

    result: dict[str, Any] = {
        "decision_id": decision_id,
        "review_id": review_id,
        "status": status,
        "evidence_origin": origin,
    }
    if status == "SKIPPED":
        result["reason"] = _nonempty("skip reason", raw.get("reason"))
        if raw.get("review_minutes") is not None:
            result["review_minutes"] = _require_number(
                "review_minutes", raw.get("review_minutes")
            )
        return result

    result.update(
        {
            "reviewer_id": _nonempty("reviewer_id", raw.get("reviewer_id")),
            "completed_at": _nonempty("completed_at", raw.get("completed_at")),
            "blind_lock_sha256": _sha256(
                "blind_lock_sha256", raw.get("blind_lock_sha256")
            ),
            "ai_revealed_before_lock": _require_bool(
                "ai_revealed_before_lock", raw.get("ai_revealed_before_lock")
            ),
            "abstained": _require_bool("abstained", raw.get("abstained")),
        }
    )
    if result["ai_revealed_before_lock"]:
        raise AuditMechanicsError("independent first pass must lock before AI reveal")
    if result["abstained"]:
        if raw.get("human_verdict") is not None:
            raise AuditMechanicsError("abstained review cannot also contain human_verdict")
        result["human_verdict"] = None
    else:
        human_verdict = _nonempty("human_verdict", raw.get("human_verdict")).upper()
        if human_verdict not in _RANDOM_VERDICTS:
            raise AuditMechanicsError("human_verdict must be PASS or FAIL")
        result["human_verdict"] = human_verdict

    evidence_refs = raw.get("evidence_refs")
    if not isinstance(evidence_refs, list) or not evidence_refs:
        raise AuditMechanicsError("completed review requires evidence_refs")
    result["criterion"] = _nonempty("criterion", raw.get("criterion"))
    result["evidence_refs"] = [_nonempty("evidence_ref", value) for value in evidence_refs]
    result["rationale"] = _nonempty("rationale", raw.get("rationale"))
    if raw.get("review_minutes") is not None:
        result["review_minutes"] = _require_number(
            "review_minutes", raw.get("review_minutes")
        )
    return result


def build_audit_ledger(
    audit_plan: Mapping[str, Any],
    *,
    reviews: Sequence[Mapping[str, Any]] = (),
    created_at: str,
) -> dict[str, Any]:
    """Build selected/completed/pending/skipped ledger without replacements."""

    created_at = _nonempty("created_at", created_at)
    if audit_plan.get("schema_version") != "judge-human-audit-plan.v1":
        raise AuditMechanicsError("unsupported audit plan schema")
    plan_sha256 = _sha256("plan_sha256", audit_plan.get("plan_sha256"))
    random_queue = audit_plan.get("random_audit", {}).get("queue")
    risk_queue = audit_plan.get("risk_audit", {}).get("queue")
    if not isinstance(random_queue, list) or not isinstance(risk_queue, list):
        raise AuditMechanicsError("audit plan queues are missing")
    selections = [copy.deepcopy(item) for item in random_queue + risk_queue]
    selected_decisions = {str(item.get("decision_id")) for item in selections}

    review_by_decision: dict[str, dict[str, Any]] = {}
    seen_review_ids: set[str] = set()
    for raw in reviews:
        if not isinstance(raw, Mapping):
            raise AuditMechanicsError("every review must be an object")
        review = _validate_review(raw, selected_decisions)
        if review["review_id"] in seen_review_ids:
            raise AuditMechanicsError(f"duplicate review_id: {review['review_id']}")
        if review["decision_id"] in review_by_decision:
            raise AuditMechanicsError(
                f"multiple review records for selected decision: {review['decision_id']}"
            )
        seen_review_ids.add(review["review_id"])
        review_by_decision[review["decision_id"]] = review

    ledger_rows: list[dict[str, Any]] = []
    for selection in selections:
        decision_id = selection["decision_id"]
        review = review_by_decision.get(decision_id)
        row = {
            "selection_id": selection["selection_id"],
            "selection_channel": selection["selection_channel"],
            "decision_id": decision_id,
            "judgment_sha256": selection["judgment_sha256"],
            "judge_verdict": selection["judge_verdict"],
            "inclusion_probability": selection["inclusion_probability"],
            "population_estimate_eligible": bool(
                selection.get("population_estimate_eligible")
            ),
        }
        if review is None:
            row.update(
                {
                    "status": "PENDING",
                    "missingness": "MISSING_HUMAN_RESPONSE",
                    "review_id": None,
                    "evidence_origin": None,
                    "human_verdict": None,
                    "abstained": None,
                    "mismatch": None,
                }
            )
        elif review["status"] == "SKIPPED":
            row.update(
                {
                    "status": "SKIPPED",
                    "missingness": "SKIPPED_NO_REPLACEMENT",
                    "review_id": review["review_id"],
                    "evidence_origin": review["evidence_origin"],
                    "human_verdict": None,
                    "abstained": None,
                    "mismatch": None,
                    "reason": review["reason"],
                }
            )
            if "review_minutes" in review:
                row["review_minutes"] = review["review_minutes"]
        else:
            human_verdict = review["human_verdict"]
            mismatch = (
                None
                if review["abstained"]
                else human_verdict != selection["judge_verdict"]
            )
            row.update(
                {
                    "status": "COMPLETED",
                    "missingness": None,
                    "review_id": review["review_id"],
                    "evidence_origin": review["evidence_origin"],
                    "reviewer_id": review["reviewer_id"],
                    "completed_at": review["completed_at"],
                    "blind_lock_sha256": review["blind_lock_sha256"],
                    "ai_revealed_before_lock": review["ai_revealed_before_lock"],
                    "human_verdict": human_verdict,
                    "abstained": review["abstained"],
                    "mismatch": mismatch,
                    "criterion": review["criterion"],
                    "evidence_refs": copy.deepcopy(review["evidence_refs"]),
                    "rationale": review["rationale"],
                }
            )
            if "review_minutes" in review:
                row["review_minutes"] = review["review_minutes"]
        ledger_rows.append(row)

    def counts(channel: str) -> dict[str, int]:
        rows = [row for row in ledger_rows if row["selection_channel"] == channel]
        return {
            "selected": len(rows),
            "completed": sum(row["status"] == "COMPLETED" for row in rows),
            "completed_real_human": sum(
                row["status"] == "COMPLETED" and row["evidence_origin"] == "human"
                for row in rows
            ),
            "completed_synthetic_fixture": sum(
                row["status"] == "COMPLETED"
                and row["evidence_origin"] == "synthetic_fixture"
                for row in rows
            ),
            "pending": sum(row["status"] == "PENDING" for row in rows),
            "skipped": sum(row["status"] == "SKIPPED" for row in rows),
            "missing_human_response": sum(
                row.get("missingness") == "MISSING_HUMAN_RESPONSE" for row in rows
            ),
        }

    real_completed = any(
        row["status"] == "COMPLETED" and row["evidence_origin"] == "human"
        for row in ledger_rows
    )
    ledger: dict[str, Any] = {
        "schema_version": "judge-human-audit-ledger.v1",
        "task_id": "SF-J5-T06",
        "created_at": created_at,
        "audit_plan_id": audit_plan.get("audit_plan_id"),
        "audit_plan_sha256": plan_sha256,
        "evidence_scope": audit_plan.get("evidence_scope"),
        "convenient_replacement_allowed": False,
        "rows": ledger_rows,
        "counts": {
            "random": counts("random"),
            "risk": counts("risk"),
        },
        "human_audit_status": (
            "PARTIAL_OR_COMPLETE_REAL_HUMAN_EVIDENCE"
            if real_completed
            else "PENDING_NO_REAL_HUMAN_AUDIT"
        ),
    }
    ledger["ledger_sha256"] = _canonical_sha256(ledger)
    return ledger
