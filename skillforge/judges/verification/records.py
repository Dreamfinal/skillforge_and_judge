from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

from ...jsonl import append_record, read_records
from ...schemas.validator import validate_record


class VerificationHistoryError(ValueError):
    """Raised when append-only label or verification history is inconsistent."""


class VerificationLedger:
    """Append-only verification-record.v1 ledger keyed by verification_id."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def records(self) -> tuple[dict[str, Any], ...]:
        rows = read_records(self.path)
        seen: set[str] = set()
        for row in rows:
            validate_record("verification-record.v1", row)
            verification_id = row["verification_id"]
            if verification_id in seen:
                raise VerificationHistoryError(f"duplicate verification_id: {verification_id}")
            seen.add(verification_id)
        return tuple(rows)

    def append(self, record: Mapping[str, Any]) -> None:
        candidate = dict(record)
        validate_record("verification-record.v1", candidate)
        self.records()
        append_record(self.path, candidate, key_field="verification_id")


class ReferenceLabelLedger:
    """Append-only stream for one label_id; amendments append rather than rewrite."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def records(self) -> tuple[dict[str, Any], ...]:
        rows = read_records(self.path)
        if not rows:
            return ()
        label_id = rows[0].get("label_id")
        for index, row in enumerate(rows, start=1):
            validate_record("reference-label.v1", row)
            if row["label_id"] != label_id:
                raise VerificationHistoryError("a ReferenceLabelLedger may contain only one label_id")
            if row["label_version"] != index:
                raise VerificationHistoryError("label versions must be append-only and contiguous from 1")
        return tuple(rows)

    def history(self, label_id: str) -> tuple[dict[str, Any], ...]:
        rows = self.records()
        if rows and rows[0]["label_id"] != label_id:
            return ()
        return rows

    def append(self, record: Mapping[str, Any]) -> None:
        candidate = dict(record)
        validate_record("reference-label.v1", candidate)
        rows = self.records()
        if rows and candidate["label_id"] != rows[0]["label_id"]:
            raise VerificationHistoryError("a ReferenceLabelLedger may contain only one label_id")
        expected_version = len(rows) + 1
        if candidate["label_version"] != expected_version:
            raise VerificationHistoryError(
                f"expected label_version {expected_version}, got {candidate['label_version']}"
            )
        append_record(self.path, candidate, key_field="created_at")


def summarize_coverage(labels: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, int]]:
    """Report real/synthetic verification coverage without implying accuracy."""

    summary = {
        "real": {"total": 0, "verified": 0, "rejected": 0, "undetermined": 0, "proposed": 0, "adjudicated": 0},
        "synthetic": {"total": 0, "verified": 0, "rejected": 0, "undetermined": 0, "proposed": 0, "adjudicated": 0},
    }
    for label in labels:
        validate_record("reference-label.v1", label)
        bucket = "synthetic" if label["synthetic"] else "real"
        status = label["verification_status"]
        summary[bucket]["total"] += 1
        summary[bucket][status] += 1
    return summary
