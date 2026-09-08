"""Deterministic Boss feedback review session and append-only inbox."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from skillforge.identifiers import generate_identifier, validate_identifier
from skillforge.jsonl import append_record, read_records
from skillforge.schemas import validate_record

DEFAULT_SCOPE = "case_specific"
FEEDBACK_SCOPES = (
    DEFAULT_SCOPE,
    "calibration_candidate",
    "policy_candidate",
    "attribution_correction",
)
FEEDBACK_ORIGINS = ("owner_entered", "ai_proposed")


class BossFeedbackError(ValueError):
    """Base error for Boss feedback mechanics."""


class BlindReviewError(BossFeedbackError):
    """Raised when blind first-pass ordering is violated."""

class FeedbackHistoryError(BossFeedbackError):
    """Raised when append-only case history is inconsistent."""


def _nonempty(name: str, value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BossFeedbackError(f"{name} must be a non-empty string")
    return value


def _sha256_payload(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        payload,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class BossFeedbackReviewSession:
    """Enforces blind-first-pass ordering before assisted Boss review."""

    def __init__(
        self,
        *,
        case_id: str,
        actor: str,
        source_id: str,
        source_version: str,
        source_sha256: str,
    ) -> None:
        validate_identifier(case_id, "case_id")
        self.case_id = case_id
        self.actor = _nonempty("actor", actor)
        self.source_id = _nonempty("source_id", source_id)
        self.source_version = _nonempty("source_version", source_version)
        self.source_sha256 = _nonempty("source_sha256", source_sha256)
        self._first_pass: dict[str, Any] | None = None
        self._blind_lock_sha256: str | None = None
        self._ai_recommendation_sha256: str | None = None

    @property
    def first_pass_locked(self) -> bool:
        return self._first_pass is not None

    @property
    def ai_recommendation_revealed(self) -> bool:
        return self._ai_recommendation_sha256 is not None

    @property
    def blind_lock_sha256(self) -> str | None:
        return self._blind_lock_sha256

    def lock_first_pass(
        self,
        *,
        locked_at: str,
        verdict: str | None = None,
        abstain: bool = False,
    ) -> str:
        if self.first_pass_locked:
            raise BlindReviewError("first pass is already locked")
        _nonempty("locked_at", locked_at)
        if abstain:
            if verdict is not None:
                raise BlindReviewError("abstention and verdict are mutually exclusive")
        else:
            verdict = _nonempty("verdict", verdict)

        first_pass = {
            "case_id": self.case_id,
            "actor": self.actor,
            "locked_at": locked_at,
            "abstained": bool(abstain),
            "verdict": verdict,
        }
        self._first_pass = first_pass
        self._blind_lock_sha256 = _sha256_payload(first_pass)
        return self._blind_lock_sha256

    def reveal_ai_recommendation(self, recommendation: str) -> str:
        if not self.first_pass_locked:
            raise BlindReviewError("AI recommendation cannot be revealed before first-pass lock")
        recommendation = _nonempty("recommendation", recommendation)
        self._ai_recommendation_sha256 = hashlib.sha256(
            recommendation.encode("utf-8")
        ).hexdigest()
        return self._ai_recommendation_sha256

    def build_record(
        self,
        *,
        feedback_version: int,
        created_at: str,
        verdict: str,
        feedback_text: str,
        criterion_refs: Sequence[str],
        evidence_refs: Sequence[str],
        rationale: str,
        scope: str | None = None,
        feedback_origin: str = "owner_entered",
        explicit_owner_confirmation: bool = False,
        confirmed_by: str | None = None,
        previous_boss_review_id: str | None = None,
        target_attribution_id: str | None = None,
    ) -> dict[str, Any]:
        if not self.first_pass_locked or self._blind_lock_sha256 is None:
            raise BlindReviewError("first pass must be locked before feedback is built")
        first_pass = self._first_pass
        if first_pass is None:
            raise BlindReviewError("first pass must be locked before feedback is built")
        if not isinstance(feedback_version, int) or isinstance(feedback_version, bool) or feedback_version < 1:
            raise BossFeedbackError("feedback_version must be >= 1")
        created_at = _nonempty("created_at", created_at)
        verdict = _nonempty("verdict", verdict)
        feedback_text = _nonempty("feedback_text", feedback_text)
        rationale = _nonempty("rationale", rationale)
        resolved_scope = DEFAULT_SCOPE if scope is None else scope
        if resolved_scope not in FEEDBACK_SCOPES:
            raise BossFeedbackError(f"unsupported feedback scope: {resolved_scope!r}")
        if feedback_origin not in FEEDBACK_ORIGINS:
            raise BossFeedbackError(f"unsupported feedback origin: {feedback_origin!r}")
        if feedback_origin == "ai_proposed" and not self.ai_recommendation_revealed:
            raise BlindReviewError("AI-proposed feedback requires a post-lock AI reveal")
        criterion_refs = list(criterion_refs)
        evidence_refs = list(evidence_refs)
        if not evidence_refs:
            raise BossFeedbackError("feedback requires evidence_refs")
        if explicit_owner_confirmation:
            confirmed_by = _nonempty("confirmed_by", confirmed_by)
            if not criterion_refs and resolved_scope != "attribution_correction":
                raise BossFeedbackError("owner confirmation requires criterion_refs")
            confirmation_status = "owner_confirmed"
        else:
            if confirmed_by is not None:
                raise BossFeedbackError("pending feedback cannot carry confirmed_by")
            confirmation_status = "pending_confirmation"

        if resolved_scope == "attribution_correction":
            if target_attribution_id is None:
                raise BossFeedbackError("attribution_correction requires target_attribution_id")
            validate_identifier(target_attribution_id, "attribution_id")

        boss_review_id = generate_identifier(
            "boss_review_id",
            case_id=self.case_id,
            feedback_version=feedback_version,
        )
        record: dict[str, Any] = {
            "schema_version": "boss-feedback.v1",
            "created_at": created_at,
            "source_id": self.source_id,
            "source_version": self.source_version,
            "source_sha256": self.source_sha256,            "status": confirmation_status,
            "boss_review_id": boss_review_id,
            "case_id": self.case_id,
            "feedback_version": feedback_version,
            "scope": resolved_scope,
            "verdict": verdict,
            "actor": self.actor,
            "blind_lock_sha256": self._blind_lock_sha256,
            "first_pass_abstained": bool(first_pass["abstained"]),
            "first_pass_locked_at": first_pass["locked_at"],
            "ai_recommendation_revealed": self.ai_recommendation_revealed,
            "criterion_refs": criterion_refs,
            "evidence_refs": evidence_refs,
            "rationale": rationale,
            "feedback_origin": feedback_origin,
            "explicit_owner_confirmation": bool(explicit_owner_confirmation),
            "confirmation_status": confirmation_status,
            "feedback_text": feedback_text,
            "warnings": [],
            "limitations": [],
        }
        if not first_pass["abstained"]:
            record["first_pass_verdict"] = first_pass["verdict"]
        if self._ai_recommendation_sha256 is not None:
            record["ai_recommendation_sha256"] = self._ai_recommendation_sha256
        if confirmed_by is not None:
            record["confirmed_by"] = confirmed_by
        if previous_boss_review_id is not None:
            validate_identifier(previous_boss_review_id, "boss_review_id")
            record["previous_boss_review_id"] = previous_boss_review_id
        if target_attribution_id is not None:
            record["target_attribution_id"] = target_attribution_id

        validate_record("boss-feedback.v1", record)
        return record


class BossFeedbackInbox:
    """Append-only JSONL inbox with deterministic per-case feedback versions."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def records(self) -> tuple[dict[str, Any], ...]:
        rows = read_records(self.path)
        for row in rows:
            validate_record("boss-feedback.v1", row)
            expected_id = generate_identifier(
                "boss_review_id",
                case_id=row["case_id"],
                feedback_version=row["feedback_version"],
            )
            if row["boss_review_id"] != expected_id:
                raise FeedbackHistoryError("boss_review_id does not match case/version identity")
        return tuple(rows)

    def case_history(self, case_id: str) -> tuple[dict[str, Any], ...]:
        validate_identifier(case_id, "case_id")
        rows = sorted(
            (row for row in self.records() if row["case_id"] == case_id),
            key=lambda row: row["feedback_version"],
        )
        for index, row in enumerate(rows, start=1):
            if row["feedback_version"] != index:
                raise FeedbackHistoryError("case feedback versions must be contiguous from 1")
            previous = row.get("previous_boss_review_id")
            if index == 1:
                if previous is not None:
                    raise FeedbackHistoryError("first feedback version cannot supersede a prior review")
            else:
                expected_previous = rows[index - 2]["boss_review_id"]
                if previous != expected_previous:
                    raise FeedbackHistoryError("feedback version must reference the immediately prior review")
        return tuple(rows)

    def append(self, record: Mapping[str, Any]) -> None:
        candidate = dict(record)
        validate_record("boss-feedback.v1", candidate)
        case_id = candidate["case_id"]
        history = self.case_history(case_id)
        expected_version = len(history) + 1
        if candidate["feedback_version"] != expected_version:
            raise FeedbackHistoryError(
                f"expected feedback_version {expected_version}, got {candidate['feedback_version']}"
            )
        expected_id = generate_identifier(
            "boss_review_id",
            case_id=case_id,
            feedback_version=expected_version,
        )
        if candidate["boss_review_id"] != expected_id:
            raise FeedbackHistoryError("boss_review_id does not match the next case version")
        expected_previous = history[-1]["boss_review_id"] if history else None
        if candidate.get("previous_boss_review_id") != expected_previous:
            raise FeedbackHistoryError("previous_boss_review_id does not match case history")
        append_record(self.path, candidate, key_field="boss_review_id")

    def submit(
        self,
        session: BossFeedbackReviewSession,
        *,
        created_at: str,
        verdict: str,
        feedback_text: str,
        criterion_refs: Sequence[str],
        evidence_refs: Sequence[str],
        rationale: str,
        scope: str | None = None,
        feedback_origin: str = "owner_entered",
        explicit_owner_confirmation: bool = False,
        confirmed_by: str | None = None,
        target_attribution_id: str | None = None,
    ) -> dict[str, Any]:
        history = self.case_history(session.case_id)
        next_version = len(history) + 1
        previous = history[-1]["boss_review_id"] if history else None
        record = session.build_record(
            feedback_version=next_version,
            created_at=created_at,
            verdict=verdict,
            feedback_text=feedback_text,
            criterion_refs=criterion_refs,
            evidence_refs=evidence_refs,
            rationale=rationale,
            scope=scope,
            feedback_origin=feedback_origin,
            explicit_owner_confirmation=explicit_owner_confirmation,
            confirmed_by=confirmed_by,
            previous_boss_review_id=previous,
            target_attribution_id=target_attribution_id,
        )
        self.append(record)
        return record
