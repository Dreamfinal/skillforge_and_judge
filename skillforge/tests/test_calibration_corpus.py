from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from skillforge.jsonl import DuplicateKeyError
from skillforge.judges.calibration import (
    CalibrationCorpusError,
    SnapshotInvalidationLedger,
    build_calibration_corpus,
    development_view,
    hidden_case_view,
    hidden_label_view,
)


H1 = "1" * 64
H2 = "2" * 64
H3 = "3" * 64
H4 = "4" * 64


class CalibrationCorpusTests(unittest.TestCase):
    def _label(
        self,
        *,
        label_id: str,
        family: str,
        eligibility: str = "development_only",
        synthetic: bool = False,
        origin: str = "deterministic_verified",
        verification: str = "verified",
        method: str = "deterministic:fixture:sf-j5-t05.v1",
        version: int = 1,
        expected: str = "expected-local-result",
    ) -> dict[str, object]:
        record: dict[str, object] = {
            "schema_version": "reference-label.v1",
            "created_at": "2026-09-08T16:00:00Z",
            "source_id": "fixture-source",
            "source_version": "fixture-v1",
            "source_sha256": H1,
            "status": "fixture_reference_label",
            "label_id": label_id,
            "label_version": version,
            "artifact_sha256": H2,
            "story_family": family,
            "criterion_scope": ["A4"],
            "expected_result": expected,
            "evidence_refs": [f"source-sha256:{H1}"],
            "verification_method": method,
            "verification_status": verification,
            "label_origin": origin,
            "dependency_provenance": ["fixture-contract:v1"],
            "model_provenance": ["proposal-model"] if origin == "ai_proposed" else [],
            "benchmark_eligibility": eligibility,
            "synthetic": synthetic,
            "warnings": [],
            "limitations": [],
        }
        if verification in {"verified", "adjudicated"}:
            record.update(
                {
                    "verifier_id": "fixture.verifier",
                    "verifier_version": "v1",
                    "verifier_sha256": H3,
                }
            )
        return record

    def _assignment(
        self,
        label: dict[str, object],
        split: str,
        *,
        case_id: str,
        family_status: str = "resolved",
        worked_example: bool = False,
        adaptive_reuse: bool = False,
    ) -> dict[str, object]:
        row: dict[str, object] = {
            "case_id": case_id,
            "split": split,
            "label": label,
            "family_status": family_status,
            "worked_example": worked_example,
            "adaptive_reuse": adaptive_reuse,
        }
        if label["synthetic"]:
            row["parent_story_family"] = label["story_family"]
        return row

    def _exposure(self, family: str, *, event_type: str = "retired") -> dict[str, object]:
        return {
            "schema_version": "exposure-record.v1",
            "created_at": "2026-09-08T16:10:00Z",
            "source_id": "fixture-source",
            "source_version": "fixture-v1",
            "source_sha256": H1,
            "status": "fixture_exposure",
            "exposure_id": f"exposure-{family}",
            "story_family": family,
            "subject_id": f"case-{family}",
            "subject_type": "input",
            "exposed_to": "judge-candidate",
            "event_type": event_type,
            "visibility_after": "retired" if event_type == "retired" else "exposed_regression",
            "release_or_generator_id": "fixture-generator",
            "session_id": "fixture-session",
            "event_sha256": H4,
            "warnings": [],
            "limitations": [],
        }

    def _build(
        self,
        assignments: list[dict[str, object]],
        *,
        exposures: list[dict[str, object]] | None = None,
    ) -> dict[str, Any]:
        return build_calibration_corpus(
            assignments,
            exposure_records=exposures or [],
            corpus_id="fixture-calibration-corpus",
            created_at="2026-09-08T16:20:00Z",
            annotation_snapshot_hash=H4,
        )

    def test_builds_four_splits_and_separates_role_views(self) -> None:
        learning = self._label(
            label_id="learn-ai", family="family-learning", origin="ai_proposed",
            verification="proposed", method="model:proposal-only",
        )
        validation = self._label(label_id="validate", family="family-validation")
        hidden = self._label(
            label_id="hidden", family="family-hidden", eligibility="certification_eligible"
        )
        regression = self._label(
            label_id="regression", family="family-regression",
            eligibility="regression_only", synthetic=True,
        )
        corpus = self._build(
            [
                self._assignment(learning, "learning", case_id="case-learning", worked_example=True),
                self._assignment(validation, "validation", case_id="case-validation"),
                self._assignment(hidden, "hidden", case_id="case-hidden"),
                self._assignment(regression, "regression", case_id="case-regression"),
            ]
        )
        self.assertEqual(corpus["coverage"]["learning"], {"real": 1, "synthetic": 0})
        self.assertEqual(corpus["coverage"]["regression"], {"real": 0, "synthetic": 1})
        self.assertEqual(corpus["independent_hidden_family_count"], 1)
        self.assertEqual(corpus["certification_claim"], "NOT_CERTIFIED")

        dev = development_view(corpus)
        self.assertEqual({row["case_id"] for row in dev}, {
            "case-learning", "case-validation", "case-regression"
        })
        by_case = {row["case_id"]: row for row in dev}
        self.assertIn("expected_result", by_case["case-learning"])
        self.assertNotIn("expected_result", by_case["case-validation"])
        self.assertIn("expected_result", by_case["case-regression"])
        self.assertNotIn("case-hidden", json.dumps(dev, sort_keys=True))
        scorer_hidden = hidden_case_view(corpus)
        evaluator_hidden = hidden_label_view(corpus)
        self.assertEqual(scorer_hidden[0]["case_id"], "case-hidden")
        self.assertNotIn("label_id", scorer_hidden[0])
        self.assertNotIn("expected_result", scorer_hidden[0])
        self.assertEqual(evaluator_hidden[0]["label_id"], "hidden")
        self.assertEqual(evaluator_hidden[0]["expected_result"], "expected-local-result")

    def test_book_or_ai_proposal_cannot_be_hidden_truth_but_can_teach(self) -> None:
        ai_hidden = self._label(
            label_id="ai-hidden", family="family-ai", eligibility="certification_eligible",
            origin="ai_proposed", verification="verified", method="external:independent-review",
        )
        with self.assertRaisesRegex(CalibrationCorpusError, "book/AI proposal"):
            self._build([self._assignment(ai_hidden, "hidden", case_id="case-ai-hidden")])

        book_hidden = self._label(
            label_id="book-hidden", family="family-book", eligibility="certification_eligible",
            origin="adjudicated", verification="adjudicated", method="book:worked-example",
        )
        with self.assertRaisesRegex(CalibrationCorpusError, "book/AI proposal"):
            self._build([self._assignment(book_hidden, "hidden", case_id="case-book-hidden")])

    def test_synthetic_descendant_inherits_family_and_never_adds_independent_family(self) -> None:
        synthetic = self._label(
            label_id="synthetic-hidden", family="family-synthetic",
            eligibility="certification_eligible", synthetic=True,
        )
        assignment = self._assignment(synthetic, "hidden", case_id="case-synthetic-hidden")
        corpus = self._build([assignment])
        self.assertEqual(corpus["coverage"]["hidden"], {"real": 0, "synthetic": 1})
        self.assertEqual(corpus["independent_hidden_family_count"], 0)
        self.assertEqual(corpus["certification_claim"], "NOT_CERTIFIED")

        bad = copy.deepcopy(assignment)
        bad["parent_story_family"] = "different-family"
        with self.assertRaisesRegex(CalibrationCorpusError, "inherit parent story_family"):
            self._build([bad])

    def test_family_split_and_unresolved_near_duplicate_fail_closed_for_hidden(self) -> None:
        hidden = self._label(
            label_id="hidden-family", family="shared-family", eligibility="certification_eligible"
        )
        unresolved = self._assignment(
            hidden, "hidden", case_id="case-unresolved",
            family_status="unresolved_near_duplicate",
        )
        with self.assertRaisesRegex(CalibrationCorpusError, "unresolved near-duplicate"):
            self._build([unresolved])

        learning = self._label(label_id="learning-family", family="shared-family")
        with self.assertRaisesRegex(CalibrationCorpusError, "cannot cross base splits"):
            self._build(
                [
                    self._assignment(learning, "learning", case_id="case-learning-shared"),
                    self._assignment(hidden, "hidden", case_id="case-hidden-shared"),
                ]
            )

        regression = self._label(
            label_id="regression-shared", family="shared-family", eligibility="regression_only"
        )
        with self.assertRaisesRegex(CalibrationCorpusError, "development/regression"):
            self._build(
                [
                    self._assignment(hidden, "hidden", case_id="case-hidden-regression-shared"),
                    self._assignment(regression, "regression", case_id="case-regression-shared"),
                ]
            )

    def test_exposure_retires_hidden_and_adaptive_reuse_requires_ledger(self) -> None:
        hidden = self._label(
            label_id="exposed-hidden", family="family-exposed", eligibility="certification_eligible"
        )
        exposure = self._exposure("family-exposed", event_type="retired")
        with self.assertRaisesRegex(CalibrationCorpusError, "cannot return to hidden"):
            self._build(
                [self._assignment(hidden, "hidden", case_id="case-exposed-hidden")],
                exposures=[exposure],
            )

        regression = self._label(
            label_id="reused-regression", family="family-exposed", eligibility="regression_only"
        )
        reused = self._assignment(
            regression, "regression", case_id="case-reused-regression", adaptive_reuse=True
        )
        with self.assertRaisesRegex(CalibrationCorpusError, "requires exposure/retirement"):
            self._build([reused])
        corpus = self._build([reused], exposures=[exposure])
        self.assertEqual(corpus["coverage"]["regression"], {"real": 1, "synthetic": 0})

    def test_amendment_invalidates_snapshot_append_only_without_rewriting_answer(self) -> None:
        v1 = self._label(
            label_id="amended-label", family="family-amendment",
            eligibility="certification_eligible", expected="original-answer",
        )
        corpus = self._build([self._assignment(v1, "hidden", case_id="case-amendment")])
        before_corpus = json.dumps(corpus, sort_keys=True, separators=(",", ":"))

        v2 = self._label(
            label_id="amended-label", family="family-amendment",
            eligibility="certification_eligible", version=2, expected="amended-answer",
            origin="adjudicated", verification="adjudicated",
            method="human:independent-adjudication",
        )
        with tempfile.TemporaryDirectory() as tmp:
            ledger = SnapshotInvalidationLedger(Path(tmp) / "invalidations.jsonl")
            event = ledger.append_amendment(corpus, v2, created_at="2026-09-08T16:30:00Z")
            self.assertIsNotNone(event)
            assert event is not None
            self.assertEqual(event["prior_label_version"], 1)
            self.assertEqual(event["amended_label_version"], 2)
            self.assertEqual(event["action"], "rebuild_required")
            self.assertEqual(len(ledger.records()), 1)
            self.assertEqual(corpus["entries"][0]["expected_result"], "original-answer")
            self.assertEqual(
                json.dumps(corpus, sort_keys=True, separators=(",", ":")), before_corpus
            )

            before_ledger = ledger.path.read_bytes()
            with self.assertRaises(DuplicateKeyError):
                ledger.append_amendment(corpus, v2, created_at="2026-09-08T16:31:00Z")
            self.assertEqual(ledger.path.read_bytes(), before_ledger)

    def test_unreferenced_or_non_newer_amendment_does_not_invalidate_snapshot(self) -> None:
        hidden = self._label(
            label_id="held-label", family="family-held", eligibility="certification_eligible"
        )
        corpus = self._build([self._assignment(hidden, "hidden", case_id="case-held")])
        unrelated = self._label(
            label_id="other-label", family="family-other", eligibility="certification_eligible", version=2
        )
        with tempfile.TemporaryDirectory() as tmp:
            ledger = SnapshotInvalidationLedger(Path(tmp) / "invalidations.jsonl")
            self.assertIsNone(
                ledger.append_amendment(corpus, unrelated, created_at="2026-09-08T16:40:00Z")
            )
            self.assertEqual(ledger.records(), ())
            self.assertIsNone(
                ledger.append_amendment(corpus, hidden, created_at="2026-09-08T16:41:00Z")
            )
            self.assertEqual(ledger.records(), ())


if __name__ == "__main__":
    unittest.main()
