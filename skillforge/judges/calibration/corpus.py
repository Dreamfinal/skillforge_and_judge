from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from ...jsonl import append_record, read_records
from ...schemas.validator import validate_record


_SPLITS = {"learning", "validation", "hidden", "regression"}
_BASE_SPLITS = {"learning", "validation", "hidden"}
_VERIFIED = {"verified", "adjudicated"}


class CalibrationCorpusError(ValueError):
    """Raised when a calibration corpus would violate family/exposure safety."""


def _canonical_sha256(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _validate_exposures(records: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], ...]:
    validated: list[dict[str, Any]] = []
    for record in records:
        candidate = dict(record)
        validate_record("exposure-record.v1", candidate)
        validated.append(candidate)
    return tuple(validated)


def _validate_assignment(assignment: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    required = {"case_id", "split", "label", "family_status"}
    missing = sorted(required - set(assignment))
    if missing:
        raise CalibrationCorpusError(f"assignment missing fields: {', '.join(missing)}")
    split = assignment["split"]
    if split not in _SPLITS:
        raise CalibrationCorpusError(f"unsupported split: {split}")
    if assignment["family_status"] not in {"resolved", "unresolved_near_duplicate"}:
        raise CalibrationCorpusError("family_status must be resolved or unresolved_near_duplicate")
    label = dict(assignment["label"])
    validate_record("reference-label.v1", label)
    if label["synthetic"]:
        parent_family = assignment.get("parent_story_family")
        if not isinstance(parent_family, str) or not parent_family:
            raise CalibrationCorpusError("synthetic assignment requires parent_story_family")
        if parent_family != label["story_family"]:
            raise CalibrationCorpusError("synthetic descendant must inherit parent story_family")
    return dict(assignment), label


def _enforce_split_eligibility(assignment: Mapping[str, Any], label: Mapping[str, Any]) -> None:
    split = assignment["split"]
    eligibility = label["benchmark_eligibility"]
    verification = label["verification_status"]
    origin = label["label_origin"]
    method = str(label["verification_method"])

    if eligibility == "ineligible":
        raise CalibrationCorpusError("ineligible ReferenceLabel cannot enter calibration corpus")
    if split == "validation" and eligibility not in {"development_only", "certification_eligible"}:
        raise CalibrationCorpusError("validation requires development or certification eligible label")
    if split == "validation" and verification not in _VERIFIED:
        raise CalibrationCorpusError("validation truth requires verified/adjudicated label")
    if split == "hidden":
        if assignment["family_status"] != "resolved":
            raise CalibrationCorpusError("unresolved near-duplicate family cannot enter hidden split")
        if eligibility != "certification_eligible" or verification not in _VERIFIED:
            raise CalibrationCorpusError("hidden truth requires certification-eligible verified/adjudicated label")
        if origin == "ai_proposed" or method.startswith(("book:", "model:", "candidate:", "majority:")):
            raise CalibrationCorpusError("book/AI proposal cannot be hidden truth")
    if split == "regression" and verification not in _VERIFIED:
        raise CalibrationCorpusError("regression truth requires verified/adjudicated label")


def _entry(case: Mapping[str, Any], label: Mapping[str, Any]) -> dict[str, Any]:
    split = case["split"]
    worked_example = bool(case.get("worked_example", False))
    return {
        "case_id": case["case_id"],
        "split": split,
        "story_family": label["story_family"],
        "family_status": case["family_status"],
        "label_id": label["label_id"],
        "label_version": label["label_version"],
        "artifact_sha256": label["artifact_sha256"],
        "source_sha256": label["source_sha256"],
        "criterion_scope": list(label["criterion_scope"]),
        "expected_result": label["expected_result"],
        "evidence_refs": list(label["evidence_refs"]),
        "label_origin": label["label_origin"],
        "verification_status": label["verification_status"],
        "benchmark_eligibility": label["benchmark_eligibility"],
        "synthetic": bool(label["synthetic"]),
        "worked_example": worked_example,
        "adaptive_reuse": bool(case.get("adaptive_reuse", False)),
    }


def build_calibration_corpus(
    assignments: Sequence[Mapping[str, Any]],
    *,
    exposure_records: Sequence[Mapping[str, Any]] = (),
    corpus_id: str,
    created_at: str,
    annotation_snapshot_hash: str,
) -> dict[str, Any]:
    exposures = _validate_exposures(exposure_records)
    exposed_families = {record["story_family"] for record in exposures}
    base_split_by_family: dict[str, str] = {}
    seen_cases: set[str] = set()
    entries: list[dict[str, Any]] = []

    for raw_assignment in assignments:
        assignment, label = _validate_assignment(raw_assignment)
        case_id = assignment["case_id"]
        if case_id in seen_cases:
            raise CalibrationCorpusError(f"duplicate case_id: {case_id}")
        seen_cases.add(case_id)
        _enforce_split_eligibility(assignment, label)
        family = label["story_family"]
        split = assignment["split"]
        if split in _BASE_SPLITS:
            prior = base_split_by_family.get(family)
            if prior is not None and prior != split:
                raise CalibrationCorpusError(
                    f"story_family {family} cannot cross base splits: {prior} -> {split}"
                )
            base_split_by_family[family] = split

        if split == "hidden" and family in exposed_families:
            raise CalibrationCorpusError("exposed/retired family cannot return to hidden unseen role")
        if assignment.get("adaptive_reuse"):
            if split == "hidden":
                raise CalibrationCorpusError("adaptively reused case cannot remain hidden")
            if family not in exposed_families:
                raise CalibrationCorpusError("adaptive reuse requires exposure/retirement record")
        entries.append(_entry(assignment, label))

    hidden_families = {
        entry["story_family"] for entry in entries if entry["split"] == "hidden"
    }
    development_visible_families = {
        entry["story_family"] for entry in entries if entry["split"] != "hidden"
    }
    overlap = hidden_families & development_visible_families
    if overlap:
        raise CalibrationCorpusError(
            "hidden story_family cannot also appear in development/regression view: "
            + ", ".join(sorted(overlap))
        )

    coverage: dict[str, dict[str, int]] = {}
    for split in sorted(_SPLITS):
        split_entries = [entry for entry in entries if entry["split"] == split]
        coverage[split] = {
            "real": sum(not entry["synthetic"] for entry in split_entries),
            "synthetic": sum(entry["synthetic"] for entry in split_entries),
        }
    hidden_real_families = {
        entry["story_family"]
        for entry in entries
        if entry["split"] == "hidden" and not entry["synthetic"]
    }
    payload: dict[str, Any] = {
        "schema_version": "calibration-corpus.v1",
        "corpus_id": corpus_id,
        "created_at": created_at,
        "annotation_snapshot_hash": annotation_snapshot_hash,
        "family_contract": "SF-DATA-007/story_family",
        "exposure_contract": "exposure-record.v1",
        "entries": entries,
        "coverage": coverage,
        "independent_hidden_family_count": len(hidden_real_families),
        "certification_claim": "NOT_CERTIFIED",
    }
    payload["snapshot_sha256"] = _canonical_sha256(payload)
    return payload


def development_view(corpus: Mapping[str, Any]) -> tuple[dict[str, Any], ...]:
    """Return development-safe rows; hidden cases and labels are absent entirely."""

    rows: list[dict[str, Any]] = []
    for entry in corpus["entries"]:
        if entry["split"] == "hidden":
            continue
        row = {
            "case_id": entry["case_id"],
            "split": entry["split"],
            "story_family": entry["story_family"],
            "artifact_sha256": entry["artifact_sha256"],
            "criterion_scope": list(entry["criterion_scope"]),
            "synthetic": entry["synthetic"],
        }
        if entry["split"] == "regression" or (
            entry["split"] == "learning" and entry["worked_example"]
        ):
            row["expected_result"] = entry["expected_result"]
            row["evidence_refs"] = list(entry["evidence_refs"])
        rows.append(row)
    return tuple(rows)


def hidden_case_view(corpus: Mapping[str, Any]) -> tuple[dict[str, Any], ...]:
    """Return scorer inputs without hidden labels/answers."""

    return tuple(
        {
            "case_id": entry["case_id"],
            "story_family": entry["story_family"],
            "artifact_sha256": entry["artifact_sha256"],
            "criterion_scope": list(entry["criterion_scope"]),
            "synthetic": entry["synthetic"],
        }
        for entry in corpus["entries"]
        if entry["split"] == "hidden"
    )


def hidden_label_view(corpus: Mapping[str, Any]) -> tuple[dict[str, Any], ...]:
    """Return evaluator-only hidden answers, separate from scorer/development views."""

    return tuple(
        {
            "case_id": entry["case_id"],
            "label_id": entry["label_id"],
            "label_version": entry["label_version"],
            "expected_result": entry["expected_result"],
            "evidence_refs": list(entry["evidence_refs"]),
        }
        for entry in corpus["entries"]
        if entry["split"] == "hidden"
    )


class SnapshotInvalidationLedger:
    """Append-only invalidations caused by later ReferenceLabel amendments."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def records(self) -> tuple[dict[str, Any], ...]:
        rows = read_records(self.path)
        seen: set[str] = set()
        for row in rows:
            event_id = row.get("event_id")
            if not isinstance(event_id, str) or not event_id:
                raise CalibrationCorpusError("invalidation record missing event_id")
            if event_id in seen:
                raise CalibrationCorpusError(f"duplicate invalidation event_id: {event_id}")
            seen.add(event_id)
        return tuple(rows)

    def append_amendment(
        self,
        corpus: Mapping[str, Any],
        amended_label: Mapping[str, Any],
        *,
        created_at: str,
    ) -> dict[str, Any] | None:
        label = dict(amended_label)
        validate_record("reference-label.v1", label)
        referenced = [
            entry for entry in corpus["entries"] if entry["label_id"] == label["label_id"]
        ]
        if not referenced:
            return None
        prior_version = max(int(entry["label_version"]) for entry in referenced)
        if int(label["label_version"]) <= prior_version:
            return None
        snapshot_sha = str(corpus["snapshot_sha256"])
        event_seed = {
            "snapshot_sha256": snapshot_sha,
            "label_id": label["label_id"],
            "amended_label_version": label["label_version"],
        }
        record = {
            "event_id": f"invalidate:{_canonical_sha256(event_seed)}",
            "created_at": created_at,
            "event_type": "benchmark_snapshot_invalidated",
            "snapshot_sha256": snapshot_sha,
            "corpus_id": corpus["corpus_id"],
            "label_id": label["label_id"],
            "prior_label_version": prior_version,
            "amended_label_version": label["label_version"],
            "reason": "reference_label_amendment",
            "action": "rebuild_required",
        }
        self.records()
        append_record(self.path, record, key_field="event_id")
        return record
