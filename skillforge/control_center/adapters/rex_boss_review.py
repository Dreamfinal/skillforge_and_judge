"""Read-only blind A/B and sampled-audit presentation for Rex."""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from typing import Any


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_FORBIDDEN_EVIDENCE_KEYS = {
    "candidate_id",
    "candidate_a_id",
    "candidate_b_id",
    "candidate_identity",
    "candidate_name",
    "hidden_label",
    "hidden_labels",
    "ai_verdict",
    "ai_rationale",
    "ai_recommendation",
    "ai_suggestion",
    "judge_verdict",
    "judge_rationale",
    "skill_diff",
    "coins",
    "lineage",
}
_COUNT_FIELDS = (
    "selected",
    "completed",
    "completed_real_human",
    "completed_synthetic_fixture",
    "pending",
    "skipped",
    "missing_human_response",
)


class RexBlindABPresentationError(ValueError):
    """Raised when a blind-review presentation payload cannot be trusted."""


def _mapping(name: str, value: Any) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise RexBlindABPresentationError(f"{name} must be a mapping")
    return value


def _nonempty(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RexBlindABPresentationError(f"{name} must be a non-empty string")
    return value


def _boolean(name: str, value: Any) -> bool:
    if not isinstance(value, bool):
        raise RexBlindABPresentationError(f"{name} must be a boolean")
    return value


def _sha256(name: str, value: Any) -> str:
    text = _nonempty(name, value)
    if _SHA256_RE.fullmatch(text) is None:
        raise RexBlindABPresentationError(f"{name} must be a lowercase sha256")
    return text


def _assert_admissible_evidence(value: Any, *, path: str = "admissible_evidence") -> None:
    if isinstance(value, Mapping):
        for raw_key, child in value.items():
            key = str(raw_key).strip().lower().replace("-", "_").replace(" ", "_")
            if key in _FORBIDDEN_EVIDENCE_KEYS:
                raise RexBlindABPresentationError(
                    f"{path} contains forbidden blind-review field: {raw_key}"
                )
            _assert_admissible_evidence(child, path=f"{path}.{raw_key}")
        return
    if isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            _assert_admissible_evidence(child, path=f"{path}[{index}]")


def _ledger_rows(ledger: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    rows = ledger.get("rows")
    if not isinstance(rows, list):
        raise RexBlindABPresentationError("audit ledger rows must be a list")
    by_selection: dict[str, Mapping[str, Any]] = {}
    for raw in rows:
        row = _mapping("audit ledger row", raw)
        selection_id = _nonempty("selection_id", row.get("selection_id"))
        if selection_id in by_selection:
            raise RexBlindABPresentationError(f"duplicate ledger selection_id: {selection_id}")
        by_selection[selection_id] = row
    return by_selection


def _coverage(counts: Mapping[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for field in _COUNT_FIELDS:
        value = counts.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise RexBlindABPresentationError(f"audit count {field} must be a non-negative integer")
        result[field] = value
    return result


def _queue_view(
    channel: str,
    section: Mapping[str, Any],
    counts: Mapping[str, Any],
    ledger_rows: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    queue = section.get("queue")
    if not isinstance(queue, list):
        raise RexBlindABPresentationError(f"{channel} audit queue must be a list")
    selected_count = section.get("selected_count")
    if not isinstance(selected_count, int) or isinstance(selected_count, bool):
        raise RexBlindABPresentationError(f"{channel} selected_count must be an integer")
    if selected_count != len(queue):
        raise RexBlindABPresentationError(f"{channel} selected_count does not match queue")

    coverage = _coverage(counts)
    if coverage["selected"] != selected_count:
        raise RexBlindABPresentationError(f"{channel} ledger count does not match audit plan")

    items: list[dict[str, Any]] = []
    for raw in queue:
        selection = _mapping(f"{channel} audit selection", raw)
        if selection.get("selection_channel") != channel:
            raise RexBlindABPresentationError(f"{channel} queue contains another selection channel")
        selection_id = _nonempty("selection_id", selection.get("selection_id"))
        decision_id = _nonempty("decision_id", selection.get("decision_id"))
        ledger_row = ledger_rows.get(selection_id)
        if ledger_row is None:
            raise RexBlindABPresentationError(f"missing ledger row for selection: {selection_id}")
        if ledger_row.get("selection_channel") != channel:
            raise RexBlindABPresentationError(f"ledger channel mismatch for selection: {selection_id}")
        if ledger_row.get("decision_id") != decision_id:
            raise RexBlindABPresentationError(f"ledger decision mismatch for selection: {selection_id}")
        status = _nonempty("audit row status", ledger_row.get("status")).upper()
        if status not in {"PENDING", "COMPLETED", "SKIPPED"}:
            raise RexBlindABPresentationError(f"unsupported audit row status: {status}")
        items.append(
            {
                "selection_id": selection_id,
                "decision_id": decision_id,
                "selection_channel": channel,
                "status": status.lower(),
                "missingness": ledger_row.get("missingness"),
            }
        )

    view: dict[str, Any] = {
        "selection_channel": channel,
        "selected_count": selected_count,
        "coverage": coverage,
        "items": items,
    }
    if channel == "random":
        view["required_review_count"] = section.get("required_review_count")
        view["selection_shortfall"] = section.get("selection_shortfall")
    else:
        view["candidate_count"] = section.get("candidate_count")
        view["population_estimate_allowed"] = section.get("population_estimate_allowed")
    return view


def _review_state(raw_state: Mapping[str, Any]) -> dict[str, Any]:
    locked = _boolean("first_pass_locked", raw_state.get("first_pass_locked"))
    ai_revealed = _boolean(
        "ai_recommendation_revealed", raw_state.get("ai_recommendation_revealed")
    )
    if ai_revealed and not locked:
        raise RexBlindABPresentationError("AI assistance cannot be revealed before first-pass lock")

    lock_sha = raw_state.get("blind_lock_sha256")
    abstained = raw_state.get("first_pass_abstained")
    verdict = raw_state.get("first_pass_verdict")
    locked_at = raw_state.get("first_pass_locked_at")
    if not locked:
        if any(value is not None for value in (lock_sha, abstained, verdict, locked_at)):
            raise RexBlindABPresentationError("unlocked first pass cannot carry locked verdict state")
        return {
            "state": "open",
            "verdict": None,
            "abstained": None,
            "blind_lock_sha256": None,
            "locked_at": None,
            "ai_recommendation_revealed": False,
        }

    lock_sha = _sha256("blind_lock_sha256", lock_sha)
    locked_at = _nonempty("first_pass_locked_at", locked_at)
    abstained = _boolean("first_pass_abstained", abstained)
    if abstained:
        if verdict is not None:
            raise RexBlindABPresentationError("abstained first pass cannot also carry a verdict")
        safe_verdict = None
    else:
        safe_verdict = _nonempty("first_pass_verdict", verdict)
    return {
        "state": "locked",
        "verdict": safe_verdict,
        "abstained": abstained,
        "blind_lock_sha256": lock_sha,
        "locked_at": locked_at,
        "ai_recommendation_revealed": ai_revealed,
    }


def _assistance_view(
    state: Mapping[str, Any],
    assistance: Mapping[str, Any] | None,
    *,
    reveal_assistance: bool,
) -> dict[str, Any]:
    if not reveal_assistance:
        return {"state": "hidden"}
    if state["state"] != "locked":
        raise RexBlindABPresentationError("AI assistance reveal requires a locked first pass")
    if not state["ai_recommendation_revealed"]:
        raise RexBlindABPresentationError("backend has not recorded a post-lock AI reveal")
    payload = _mapping("AI assistance", assistance)
    provenance = _nonempty("AI assistance provenance", payload.get("provenance"))
    if provenance != "ai_proposed":
        raise RexBlindABPresentationError("AI assistance provenance must remain ai_proposed")
    return {
        "state": "revealed",
        "suggestion": _nonempty("AI suggestion", payload.get("suggestion")),
        "rationale": _nonempty("AI rationale", payload.get("rationale")),
        "provenance": provenance,
    }


def project_rex_blind_ab_presentation(
    audit_plan: Mapping[str, Any],
    audit_ledger: Mapping[str, Any],
    review_case: Mapping[str, Any],
    review_state: Mapping[str, Any],
    *,
    ai_assistance: Mapping[str, Any] | None = None,
    reveal_assistance: bool = False,
) -> dict[str, Any]:
    """Project J5 audit/blind-review truth without selecting, scoring, or mutating it."""

    plan = _mapping("audit_plan", audit_plan)
    ledger = _mapping("audit_ledger", audit_ledger)
    case = _mapping("review_case", review_case)
    state_input = _mapping("review_state", review_state)
    if plan.get("schema_version") != "judge-human-audit-plan.v1":
        raise RexBlindABPresentationError("unsupported audit plan schema")
    if ledger.get("schema_version") != "judge-human-audit-ledger.v1":
        raise RexBlindABPresentationError("unsupported audit ledger schema")
    if ledger.get("audit_plan_id") != plan.get("audit_plan_id"):
        raise RexBlindABPresentationError("audit plan/ledger identity mismatch")
    if ledger.get("audit_plan_sha256") != plan.get("plan_sha256"):
        raise RexBlindABPresentationError("audit plan/ledger hash mismatch")

    random_section = _mapping("random_audit", plan.get("random_audit"))
    risk_section = _mapping("risk_audit", plan.get("risk_audit"))
    counts = _mapping("audit counts", ledger.get("counts"))
    ledger_rows = _ledger_rows(ledger)
    random_view = _queue_view(
        "random", random_section, _mapping("random counts", counts.get("random")), ledger_rows
    )
    risk_view = _queue_view(
        "risk", risk_section, _mapping("risk counts", counts.get("risk")), ledger_rows
    )

    selection_id = _nonempty("review selection_id", case.get("selection_id"))
    decision_id = _nonempty("review decision_id", case.get("decision_id"))
    selection = ledger_rows.get(selection_id)
    if selection is None or selection.get("decision_id") != decision_id:
        raise RexBlindABPresentationError("review case is not bound to the audit ledger selection")
    output_a = _nonempty("output_a", case.get("output_a"))
    output_b = _nonempty("output_b", case.get("output_b"))
    evidence = case.get("admissible_evidence")
    if not isinstance(evidence, list):
        raise RexBlindABPresentationError("admissible_evidence must be a list")
    _assert_admissible_evidence(evidence)

    first_pass = _review_state(state_input)
    assisted = _assistance_view(
        first_pass, ai_assistance, reveal_assistance=reveal_assistance
    )
    return {
        "schema_version": "skillforge-rex-blind-ab-presentation.v1",
        "mode": "read_only",
        "source_of_truth": {
            "audit_selection_and_counts": "skillforge.judges.audit",
            "blind_lock_and_ai_reveal": "skillforge.judges.feedback",
        },
        "audit_queues": {
            "random": random_view,
            "risk": risk_view,
        },
        "review": {
            "selection_id": selection_id,
            "decision_id": decision_id,
            "outputs": [
                {"anonymous_label": "A", "content": output_a},
                {"anonymous_label": "B", "content": output_b},
            ],
            "admissible_evidence": copy.deepcopy(evidence),
            "candidate_identity": {"state": "hidden"},
            "independent_first_pass": first_pass,
            "assisted_second_pass": assisted,
        },
        "limitations": [
            "presentation_only_no_audit_selection_or_rate_calculation",
            "candidate_identity_reveal_not_implemented_in_this_task",
            "no_feedback_submission_or_release_action",
        ],
    }
