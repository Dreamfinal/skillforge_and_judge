from __future__ import annotations

import copy
import hashlib
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Mapping, Sequence

_HASH_RE = re.compile(r"^[0-9a-f]{64}$")
_EXECUTION_STATUSES = {"OK", "INSUFFICIENT_EVIDENCE", "JUDGE_ERROR"}
_PANEL_PREFIX = {"evidence_journalism": "A", "company_style": "B"}
_FORBIDDEN_JUDGMENT_FIELDS = {
    "candidate_id", "candidate_name", "coins", "final_score", "match_outcome",
    "promote", "promotion", "local_scores", "prior_verdicts", "skill_diff",
}
_FORBIDDEN_VIEW_KEYS = {
    "candidate_id", "candidate_name", "coins", "skill_diff", "local_scores",
    "prior_local_scores", "production_history", "station_failure_history",
    "session_log", "lineage", "current_case_labels", "hidden_labels",
}
_PATH_KEYS = {"path", "filename", "file_name", "uri", "source_path", "log_path"}
_PATH_TOKENS = ("/candidates/", "\\candidates\\", "candidate_", "local_score", "session_log", "lineage")


class HighCouncilContractError(ValueError):
    """Raised when a High Council mechanics contract fails closed."""


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _canonical_hash(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _nonempty(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise HighCouncilContractError(f"{name} must be a non-empty string")
    return value


def _require_hash(name: str, value: Any) -> str:
    value = _nonempty(name, value)
    if _HASH_RE.fullmatch(value) is None:
        raise HighCouncilContractError(f"{name} must be a sha256 hex digest")
    return value


def _criteria(constitution: Mapping[str, Any]) -> list[dict[str, Any]]:
    standards = constitution.get("standards_source_map")
    if not isinstance(standards, Mapping):
        raise HighCouncilContractError("constitution missing standards_source_map")
    criteria = standards.get("criteria")
    if not isinstance(criteria, list) or not criteria:
        raise HighCouncilContractError("constitution missing source-backed criteria")
    return [dict(item) for item in criteria if isinstance(item, Mapping)]


def _gatekeepers(constitution: Mapping[str, Any]) -> list[dict[str, Any]]:
    standards = constitution.get("standards_source_map")
    if not isinstance(standards, Mapping):
        raise HighCouncilContractError("constitution missing standards_source_map")
    gates = standards.get("gatekeepers")
    if not isinstance(gates, list):
        raise HighCouncilContractError("constitution missing source-backed gatekeepers")
    return [dict(item) for item in gates if isinstance(item, Mapping)]


def load_constitution(path: str | Path, *, mechanics_only: bool) -> dict[str, Any]:
    try:
        constitution = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HighCouncilContractError(f"constitution cannot be loaded: {path}") from exc
    if not isinstance(constitution, dict):
        raise HighCouncilContractError("constitution root must be an object")
    if constitution.get("schema_version") != "skillforge.judge-constitution.compiled.v1":
        raise HighCouncilContractError("unsupported compiled constitution schema")
    if constitution.get("family") != "high-council/company-news":
        raise HighCouncilContractError("wrong constitution family")
    _criteria(constitution)
    _gatekeepers(constitution)
    if not mechanics_only and constitution.get("active") is not True:
        raise HighCouncilContractError("live High Council use requires an active approved constitution")
    return copy.deepcopy(constitution)


def _reject_forbidden_view_metadata(value: Any, *, parent_key: str = "") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            key_text = str(key)
            lowered = key_text.lower()
            if lowered in _FORBIDDEN_VIEW_KEYS:
                raise HighCouncilContractError(f"blind view contains forbidden metadata: {key_text}")
            _reject_forbidden_view_metadata(child, parent_key=lowered)
        return
    if isinstance(value, list):
        for child in value:
            _reject_forbidden_view_metadata(child, parent_key=parent_key)
        return
    if parent_key in _PATH_KEYS and isinstance(value, str):
        normalized = value.lower()
        if any(token in normalized for token in _PATH_TOKENS):
            raise HighCouncilContractError("blind view path leaks forbidden metadata")


def _criteria_for_role(constitution: Mapping[str, Any], panel_role: str) -> list[dict[str, Any]]:
    prefix = _PANEL_PREFIX.get(panel_role)
    if prefix is None:
        raise HighCouncilContractError(f"unknown panel role: {panel_role}")
    selected = [item for item in _criteria(constitution) if str(item.get("criterion_id", "")).startswith(prefix)]
    if not selected:
        raise HighCouncilContractError(f"constitution has no criteria for panel role: {panel_role}")
    return selected


def build_publication_pass_a_view(
    *,
    constitution: Mapping[str, Any],
    panel_role: str,
    case_id: str,
    anonymous_output_id: str,
    judge_release_hash: str,
    final_package: Mapping[str, Any],
    admissible_evidence: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    _nonempty("case_id", case_id)
    _nonempty("anonymous_output_id", anonymous_output_id)
    _require_hash("judge_release_hash", judge_release_hash)
    if not isinstance(final_package, Mapping):
        raise HighCouncilContractError("final_package must be an object")
    if not isinstance(admissible_evidence, Sequence) or isinstance(admissible_evidence, (str, bytes)):
        raise HighCouncilContractError("admissible_evidence must be a sequence")
    _reject_forbidden_view_metadata(final_package)
    _reject_forbidden_view_metadata(list(admissible_evidence))
    role_criteria = _criteria_for_role(constitution, panel_role)
    output_hash = _canonical_hash(final_package)
    constitution_slice = {
        "family": constitution.get("family"),
        "constitution_version": constitution.get("constitution_version"),
        "criteria": role_criteria,
        "gatekeepers": _gatekeepers(constitution),
        "genre_applicability": copy.deepcopy(constitution.get("genre_applicability")),
    }
    view = {
        "schema_version": "skillforge.high-council-pass-a-view.v1",
        "view_role": "publication_pass_a",
        "panel_role": panel_role,
        "case_id": case_id,
        "anonymous_output_id": anonymous_output_id,
        "output_hash": output_hash,
        "judge_release_hash": judge_release_hash,
        "allowlist": ["final_package", "admissible_evidence", "constitution_slice"],
        "final_package": copy.deepcopy(dict(final_package)),
        "admissible_evidence": copy.deepcopy(list(admissible_evidence)),
        "constitution_slice": constitution_slice,
        "forbidden_classes": sorted(_FORBIDDEN_VIEW_KEYS),
    }
    view["view_hash"] = _canonical_hash(view)
    return view


def _validate_evidence_ref(ref: Any, index: int) -> None:
    if not isinstance(ref, Mapping):
        raise HighCouncilContractError(f"evidence_refs[{index}] must be an object")
    _require_hash(f"evidence_refs[{index}].artifact_sha256", ref.get("artifact_sha256"))
    _nonempty(f"evidence_refs[{index}].location", ref.get("location"))


def _criterion_map(constitution: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(item["criterion_id"]): item for item in _criteria(constitution)}


def validate_judgment_record(record: Mapping[str, Any], constitution: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise HighCouncilContractError("judgment record must be an object")
    required = {
        "judgment_id", "anonymous_output_id", "output_hash", "case_id", "view_hash",
        "judge_release_hash", "panel_role", "criterion_id", "applicability",
        "evidence_refs", "rationale", "defect_occurrence_ids", "proposed_gate_triggers",
        "unverifiable_findings", "execution_status",
    }
    missing = sorted(required - set(record))
    if missing:
        raise HighCouncilContractError("judgment record missing fields: " + ", ".join(missing))
    forbidden = sorted(set(record) & _FORBIDDEN_JUDGMENT_FIELDS)
    if forbidden:
        raise HighCouncilContractError("judgment record contains forbidden fields: " + ", ".join(forbidden))
    allowed = required | {"raw_level"}
    extras = sorted(set(record) - allowed)
    if extras:
        raise HighCouncilContractError("judgment record contains unknown fields: " + ", ".join(extras))
    _nonempty("judgment_id", record["judgment_id"])
    _nonempty("anonymous_output_id", record["anonymous_output_id"])
    _nonempty("case_id", record["case_id"])
    _require_hash("output_hash", record["output_hash"])
    _require_hash("view_hash", record["view_hash"])
    _require_hash("judge_release_hash", record["judge_release_hash"])
    panel_role = _nonempty("panel_role", record["panel_role"])
    prefix = _PANEL_PREFIX.get(panel_role)
    if prefix is None:
        raise HighCouncilContractError(f"unknown panel role: {panel_role}")
    criterion_id = _nonempty("criterion_id", record["criterion_id"])
    criteria = _criterion_map(constitution)
    if criterion_id not in criteria:
        raise HighCouncilContractError(f"unknown criterion_id: {criterion_id}")
    if not criterion_id.startswith(prefix):
        raise HighCouncilContractError(f"criterion {criterion_id} is outside {panel_role} panel scope")
    status = record["execution_status"]
    if status not in _EXECUTION_STATUSES:
        raise HighCouncilContractError(f"unsupported execution_status: {status}")
    applicability = record["applicability"]
    if applicability not in {"APPLICABLE", "NOT_APPLICABLE"}:
        raise HighCouncilContractError(f"unsupported applicability: {applicability}")
    for name in ("evidence_refs", "defect_occurrence_ids", "proposed_gate_triggers", "unverifiable_findings"):
        if not isinstance(record[name], list):
            raise HighCouncilContractError(f"{name} must be an array")
    _nonempty("rationale", record["rationale"])
    gate_ids = {str(item.get("gate_id")) for item in _gatekeepers(constitution)}
    unknown_gates = sorted(set(record["proposed_gate_triggers"]) - gate_ids)
    if unknown_gates:
        raise HighCouncilContractError("judgment proposes unknown gatekeepers: " + ", ".join(unknown_gates))
    if status == "OK":
        if applicability != "APPLICABLE":
            criterion = criteria[criterion_id]
            if not isinstance(criterion.get("na_denominator_policy"), Mapping):
                raise HighCouncilContractError("N/A is unavailable without a source-defined denominator policy")
        raw_level = record.get("raw_level")
        if not isinstance(raw_level, int) or isinstance(raw_level, bool) or not 0 <= raw_level <= 5:
            raise HighCouncilContractError("OK judgment requires integer raw_level in range 0..5")
        if not record["evidence_refs"]:
            raise HighCouncilContractError("OK judgment requires at least one exact evidence reference")
        for index, ref in enumerate(record["evidence_refs"]):
            _validate_evidence_ref(ref, index)
    else:
        if "raw_level" in record:
            raise HighCouncilContractError(f"{status} judgment must not carry raw_level")
        if record["proposed_gate_triggers"]:
            raise HighCouncilContractError(f"{status} judgment cannot trigger score gates")
        if status == "INSUFFICIENT_EVIDENCE" and not record["unverifiable_findings"]:
            raise HighCouncilContractError("INSUFFICIENT_EVIDENCE requires explicit unverifiable findings")
    for name in ("defect_occurrence_ids", "proposed_gate_triggers", "unverifiable_findings"):
        for value in record[name]:
            _nonempty(f"{name} entry", value)
    return copy.deepcopy(dict(record))


def lock_panel_judgments(
    *,
    panel_id: str,
    records: Sequence[Mapping[str, Any]],
    constitution: Mapping[str, Any],
) -> dict[str, Any]:
    _nonempty("panel_id", panel_id)
    if not records:
        raise HighCouncilContractError("panel requires judgment records")
    validated = [validate_judgment_record(record, constitution) for record in records]
    panel_roles = {record["panel_role"] for record in validated}
    if len(panel_roles) != 1:
        raise HighCouncilContractError("panel lock cannot mix panel roles")
    panel_role = next(iter(panel_roles))
    expected = {str(item["criterion_id"]) for item in _criteria_for_role(constitution, panel_role)}
    actual = [record["criterion_id"] for record in validated]
    if len(actual) != len(set(actual)):
        raise HighCouncilContractError("panel lock contains duplicate criteria")
    if set(actual) != expected:
        missing = sorted(expected - set(actual))
        extra = sorted(set(actual) - expected)
        raise HighCouncilContractError(f"panel criterion coverage mismatch missing={missing} extra={extra}")
    judgment_ids = [record["judgment_id"] for record in validated]
    if len(judgment_ids) != len(set(judgment_ids)):
        raise HighCouncilContractError("panel lock contains duplicate judgment IDs")
    bindings = (
        "case_id", "anonymous_output_id", "output_hash", "view_hash", "judge_release_hash"
    )
    for name in bindings:
        values = {record[name] for record in validated}
        if len(values) != 1:
            raise HighCouncilContractError(f"panel lock mixes {name} bindings")
    order = {criterion_id: index for index, criterion_id in enumerate(constitution.get("criteria_order", []))}
    validated.sort(key=lambda record: order.get(record["criterion_id"], 10_000))
    lock = {
        "schema_version": "skillforge.high-council-panel-lock.v1",
        "panel_id": panel_id,
        "panel_role": panel_role,
        "case_id": validated[0]["case_id"],
        "anonymous_output_id": validated[0]["anonymous_output_id"],
        "output_hash": validated[0]["output_hash"],
        "view_hash": validated[0]["view_hash"],
        "judge_release_hash": validated[0]["judge_release_hash"],
        "locked": True,
        "judgments": validated,
    }
    lock["panel_lock_sha256"] = _canonical_hash(lock)
    return lock


def _verify_panel_lock(lock: Mapping[str, Any], constitution: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(lock, Mapping) or lock.get("locked") is not True:
        raise HighCouncilContractError("panel result is not locked")
    supplied_hash = _require_hash("panel_lock_sha256", lock.get("panel_lock_sha256"))
    unsigned = dict(lock)
    unsigned.pop("panel_lock_sha256", None)
    if _canonical_hash(unsigned) != supplied_hash:
        raise HighCouncilContractError("panel lock hash mismatch")
    records = lock.get("judgments")
    if not isinstance(records, list):
        raise HighCouncilContractError("panel lock judgments must be an array")
    rebuilt = lock_panel_judgments(
        panel_id=_nonempty("panel_id", lock.get("panel_id")),
        records=records,
        constitution=constitution,
    )
    if rebuilt != dict(lock):
        raise HighCouncilContractError("panel lock does not match canonical locked content")
    return rebuilt


def _weighted_score(raw_level: int, max_score: Any) -> Decimal:
    if not isinstance(max_score, int) or isinstance(max_score, bool) or max_score < 0:
        raise HighCouncilContractError("criterion max_score must be a non-negative integer")
    value = (Decimal(raw_level) / Decimal(5)) * Decimal(max_score)
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _gate_cap(gate: Mapping[str, Any]) -> int | None:
    effect = str(gate.get("effect_code", ""))
    match = re.search(r"score_cap_(\d+)", effect)
    return int(match.group(1)) if match else None


def _grade_for_score(score: Decimal, constitution: Mapping[str, Any]) -> str:
    scoring = constitution.get("scoring")
    if not isinstance(scoring, Mapping):
        raise HighCouncilContractError("constitution missing scoring contract")
    scale = scoring.get("grade_scale")
    if not isinstance(scale, list) or not scale:
        raise HighCouncilContractError("constitution missing grade scale")
    numeric = float(score)
    for row in scale:
        if not isinstance(row, Mapping):
            continue
        label = _nonempty("grade", row.get("grade"))
        spec = _nonempty("grade score", row.get("score"))
        numbers = [int(value) for value in re.findall(r"\d+", spec)]
        if spec.startswith("<") and numbers and numeric < numbers[0]:
            return label
        if len(numbers) >= 2 and numbers[0] <= numeric <= numbers[1]:
            return label
    raise HighCouncilContractError(f"score {numeric} does not map to source grade scale")


def _error_report(status: str, locks: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    if not locks:
        raise HighCouncilContractError("operational aggregation requires locked panel bindings")
    first = locks[0]
    report = {
        "schema_version": "skillforge.high-council-aggregation.v1",
        "aggregation_status": status,
        "case_id": first["case_id"],
        "anonymous_output_id": first["anonymous_output_id"],
        "output_hash": first["output_hash"],
        "judge_release_hash": first["judge_release_hash"],
        "raw_score": None,
        "final_score": None,
        "grade": None,
        "hard_failures": [],
        "blockers": [status.lower()],
        "publication_blocked": False,
        "candidate_penalty_allowed": False,
        "panel_lock_hashes": [lock["panel_lock_sha256"] for lock in locks],
    }
    report["report_sha256"] = _canonical_hash(report)
    return report


def aggregate_locked_panels(
    *,
    constitution: Mapping[str, Any],
    evidence_panel: Mapping[str, Any],
    style_panel: Mapping[str, Any],
) -> dict[str, Any]:
    evidence = _verify_panel_lock(evidence_panel, constitution)
    style = _verify_panel_lock(style_panel, constitution)
    if evidence["panel_role"] != "evidence_journalism":
        raise HighCouncilContractError("evidence_panel has wrong role")
    if style["panel_role"] != "company_style":
        raise HighCouncilContractError("style_panel has wrong role")
    if evidence["panel_id"] == style["panel_id"]:
        raise HighCouncilContractError("independent panels require distinct panel IDs")
    for name in ("case_id", "anonymous_output_id", "output_hash", "judge_release_hash"):
        if evidence[name] != style[name]:
            raise HighCouncilContractError(f"panels disagree on {name} binding")
    locks = [evidence, style]
    records = list(evidence["judgments"]) + list(style["judgments"])
    statuses = {record["execution_status"] for record in records}
    if "JUDGE_ERROR" in statuses:
        return _error_report("JUDGE_ERROR", locks)
    if "INSUFFICIENT_EVIDENCE" in statuses:
        return _error_report("INSUFFICIENT_EVIDENCE", locks)
    criteria = _criterion_map(constitution)
    weighted_rows: list[dict[str, Any]] = []
    raw_score = Decimal("0.00")
    triggered_gate_ids: set[str] = set()
    for record in records:
        criterion = criteria[record["criterion_id"]]
        weighted = _weighted_score(record["raw_level"], criterion.get("max_score"))
        raw_score += weighted
        weighted_rows.append({
            "criterion_id": record["criterion_id"],
            "raw_level": record["raw_level"],
            "max_score": criterion.get("max_score"),
            "weighted_score": float(weighted),
            "panel_role": record["panel_role"],
        })
        triggered_gate_ids.update(record["proposed_gate_triggers"])
    gates = {str(gate.get("gate_id")): gate for gate in _gatekeepers(constitution)}
    applied_gates: list[dict[str, Any]] = []
    caps: list[int] = []
    hard_failures: list[str] = []
    blockers: list[str] = []
    for gate_id in sorted(triggered_gate_ids):
        gate = gates[gate_id]
        cap = _gate_cap(gate)
        if cap is None and not gate.get("hard_fail") and not gate.get("publication_veto"):
            raise HighCouncilContractError(f"gate {gate_id} has no deterministic source-backed effect")
        if cap is not None:
            caps.append(cap)
        if gate.get("hard_fail") is True:
            hard_failures.append(gate_id)
        if gate.get("publication_veto") is True:
            blockers.append(gate_id)
        applied_gates.append({
            "gate_id": gate_id,
            "score_cap": cap,
            "hard_fail": bool(gate.get("hard_fail")),
            "publication_veto": bool(gate.get("publication_veto")),
            "source_provenance": copy.deepcopy(gate.get("source_provenance")),
        })
    final_score = raw_score
    if caps:
        final_score = min(final_score, Decimal(min(caps)))
    report = {
        "schema_version": "skillforge.high-council-aggregation.v1",
        "aggregation_status": "OK",
        "case_id": evidence["case_id"],
        "anonymous_output_id": evidence["anonymous_output_id"],
        "output_hash": evidence["output_hash"],
        "judge_release_hash": evidence["judge_release_hash"],
        "raw_score": float(raw_score),
        "final_score": float(final_score),
        "grade": _grade_for_score(final_score, constitution),
        "criterion_scores": weighted_rows,
        "applied_gates": applied_gates,
        "hard_failures": hard_failures,
        "blockers": blockers,
        "publication_blocked": bool(hard_failures or blockers),
        "candidate_penalty_allowed": True,
        "panel_lock_hashes": [evidence["panel_lock_sha256"], style["panel_lock_sha256"]],
    }
    report["report_sha256"] = _canonical_hash(report)
    return report
