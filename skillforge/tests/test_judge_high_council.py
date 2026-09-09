from __future__ import annotations

import copy
import unittest
from pathlib import Path

from skillforge.judges.high_council import (
    HighCouncilContractError,
    aggregate_locked_panels,
    build_publication_pass_a_view,
    load_constitution,
    lock_panel_judgments,
    validate_judgment_record,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CONSTITUTION_PATH = REPO_ROOT / "skillforge" / "judges" / "constitutions" / "company-news-v1" / "compiled.json"
RELEASE_HASH = "1" * 64
EVIDENCE_HASH = "2" * 64


class HighCouncilRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.constitution = load_constitution(CONSTITUTION_PATH, mechanics_only=True)
        self.final_package = {
            "article": {"headline": "Synthetic fixture", "body": "Fixture body."},
            "publishing": {"slug": "synthetic-fixture", "locale": "en"},
        }
        self.evidence = [{"artifact_sha256": EVIDENCE_HASH, "location": "fixture/source.md#L1-L3"}]

    def _view(self, role: str, package: dict | None = None) -> dict:
        return build_publication_pass_a_view(
            constitution=self.constitution,
            panel_role=role,
            case_id="case-fixture-001",
            anonymous_output_id="anon-output-001",
            judge_release_hash=RELEASE_HASH,
            final_package=package or self.final_package,
            admissible_evidence=self.evidence,
        )

    def _record(
        self,
        view: dict,
        criterion_id: str,
        *,
        raw_level: int = 5,
        status: str = "OK",
        gates: list[str] | None = None,
        applicability: str = "APPLICABLE",
    ) -> dict:
        record = {
            "judgment_id": f"judgment-{view['panel_role']}-{criterion_id}",
            "anonymous_output_id": view["anonymous_output_id"],
            "output_hash": view["output_hash"],
            "case_id": view["case_id"],
            "view_hash": view["view_hash"],
            "judge_release_hash": view["judge_release_hash"],
            "panel_role": view["panel_role"],
            "criterion_id": criterion_id,
            "applicability": applicability,
            "evidence_refs": copy.deepcopy(self.evidence),
            "rationale": "Synthetic mechanics-only rationale.",
            "defect_occurrence_ids": [],
            "proposed_gate_triggers": list(gates or []),
            "unverifiable_findings": [],
            "execution_status": status,
        }
        if status == "OK":
            record["raw_level"] = raw_level
        else:
            record["evidence_refs"] = []
            if status == "INSUFFICIENT_EVIDENCE":
                record["unverifiable_findings"] = ["required evidence unavailable"]
        return record

    def _lock(
        self,
        role: str,
        *,
        status_by_criterion: dict[str, str] | None = None,
        gates_by_criterion: dict[str, list[str]] | None = None,
        package: dict | None = None,
    ) -> dict:
        view = self._view(role, package)
        status_by_criterion = status_by_criterion or {}
        gates_by_criterion = gates_by_criterion or {}
        criteria = [row["criterion_id"] for row in view["constitution_slice"]["criteria"]]
        records = [
            self._record(
                view,
                criterion_id,
                status=status_by_criterion.get(criterion_id, "OK"),
                gates=gates_by_criterion.get(criterion_id, []),
            )
            for criterion_id in criteria
        ]
        return lock_panel_judgments(
            panel_id=f"panel-{role}",
            records=records,
            constitution=self.constitution,
        )

    def test_live_use_rejects_inactive_compiled_proposal(self) -> None:
        with self.assertRaisesRegex(HighCouncilContractError, "active approved constitution"):
            load_constitution(CONSTITUTION_PATH, mechanics_only=False)

    def test_role_views_are_blind_and_criterion_scoped(self) -> None:
        evidence = self._view("evidence_journalism")
        style = self._view("company_style")
        self.assertTrue(all(row["criterion_id"].startswith("A") for row in evidence["constitution_slice"]["criteria"]))
        self.assertTrue(all(row["criterion_id"].startswith("B") for row in style["constitution_slice"]["criteria"]))
        serialized_keys = set(evidence) | set(style)
        self.assertNotIn("candidate_id", serialized_keys)
        self.assertNotIn("local_scores", serialized_keys)

    def test_blind_view_rejects_identity_and_path_metadata_leaks(self) -> None:
        bad_identity = copy.deepcopy(self.final_package)
        bad_identity["candidate_id"] = {"value": "candidate-007"}
        with self.assertRaisesRegex(HighCouncilContractError, "forbidden metadata"):
            self._view("evidence_journalism", bad_identity)
        bad_path = copy.deepcopy(self.final_package)
        bad_path["publishing"]["source_path"] = "skillforge/candidates/candidate_007/output.md"
        with self.assertRaisesRegex(HighCouncilContractError, "path leaks"):
            self._view("evidence_journalism", bad_path)

    def test_judgment_rejects_self_scoring_and_missing_evidence(self) -> None:
        view = self._view("evidence_journalism")
        record = self._record(view, "A1")
        record["final_score"] = 100
        with self.assertRaisesRegex(HighCouncilContractError, "forbidden fields"):
            validate_judgment_record(record, self.constitution)
        record = self._record(view, "A1")
        record["evidence_refs"] = []
        with self.assertRaisesRegex(HighCouncilContractError, "exact evidence"):
            validate_judgment_record(record, self.constitution)

    def test_n_a_fails_closed_without_source_defined_denominator(self) -> None:
        view = self._view("company_style")
        record = self._record(view, "B7", applicability="NOT_APPLICABLE")
        with self.assertRaisesRegex(HighCouncilContractError, "denominator policy"):
            validate_judgment_record(record, self.constitution)

    def test_unknown_gate_is_rejected_before_aggregation(self) -> None:
        view = self._view("evidence_journalism")
        record = self._record(view, "A1", gates=["G999"])
        with self.assertRaisesRegex(HighCouncilContractError, "unknown gatekeepers"):
            validate_judgment_record(record, self.constitution)

    def test_panel_lock_requires_complete_role_coverage(self) -> None:
        view = self._view("evidence_journalism")
        criteria = [row["criterion_id"] for row in view["constitution_slice"]["criteria"]]
        records = [self._record(view, criterion_id) for criterion_id in criteria[:-1]]
        with self.assertRaisesRegex(HighCouncilContractError, "coverage mismatch"):
            lock_panel_judgments(
                panel_id="panel-evidence-incomplete",
                records=records,
                constitution=self.constitution,
            )

    def test_full_source_backed_aggregation_scores_without_invented_veto(self) -> None:
        report = aggregate_locked_panels(
            constitution=self.constitution,
            evidence_panel=self._lock("evidence_journalism"),
            style_panel=self._lock("company_style"),
        )
        self.assertEqual(report["aggregation_status"], "OK")
        self.assertEqual(report["raw_score"], 100.0)
        self.assertEqual(report["final_score"], 100.0)
        self.assertEqual(report["grade"], "Exceptional")
        self.assertFalse(report["publication_blocked"])
        self.assertEqual(report["hard_failures"], [])
        self.assertEqual(report["blockers"], [])

    def test_source_gate_caps_apply_strictest_without_becoming_hard_fail(self) -> None:
        report = aggregate_locked_panels(
            constitution=self.constitution,
            evidence_panel=self._lock(
                "evidence_journalism",
                gates_by_criterion={"A1": ["G4"], "A2": ["G1"]},
            ),
            style_panel=self._lock("company_style"),
        )
        self.assertEqual(report["raw_score"], 100.0)
        self.assertEqual(report["final_score"], 69.0)
        self.assertEqual(report["grade"], "Weak")
        self.assertEqual(report["hard_failures"], [])
        self.assertEqual(report["blockers"], [])
        self.assertFalse(report["publication_blocked"])
        self.assertEqual({row["gate_id"] for row in report["applied_gates"]}, {"G1", "G4"})

    def test_judge_error_is_operational_and_never_candidate_penalty(self) -> None:
        report = aggregate_locked_panels(
            constitution=self.constitution,
            evidence_panel=self._lock("evidence_journalism", status_by_criterion={"A2": "JUDGE_ERROR"}),
            style_panel=self._lock("company_style"),
        )
        self.assertEqual(report["aggregation_status"], "JUDGE_ERROR")
        self.assertIsNone(report["final_score"])
        self.assertFalse(report["candidate_penalty_allowed"])

    def test_insufficient_evidence_blocks_score_without_zero_fill(self) -> None:
        report = aggregate_locked_panels(
            constitution=self.constitution,
            evidence_panel=self._lock(
                "evidence_journalism",
                status_by_criterion={"A3": "INSUFFICIENT_EVIDENCE"},
            ),
            style_panel=self._lock("company_style"),
        )
        self.assertEqual(report["aggregation_status"], "INSUFFICIENT_EVIDENCE")
        self.assertIsNone(report["raw_score"])
        self.assertIsNone(report["final_score"])
        self.assertFalse(report["candidate_penalty_allowed"])

    def test_panel_lock_hash_detects_tampering(self) -> None:
        evidence = self._lock("evidence_journalism")
        style = self._lock("company_style")
        evidence["judgments"][0]["raw_level"] = 0
        with self.assertRaisesRegex(HighCouncilContractError, "hash mismatch"):
            aggregate_locked_panels(
                constitution=self.constitution,
                evidence_panel=evidence,
                style_panel=style,
            )

    def test_independent_panels_require_distinct_ids(self) -> None:
        evidence = self._lock("evidence_journalism")
        style = self._lock("company_style")
        style["panel_id"] = evidence["panel_id"]
        unsigned = dict(style)
        unsigned.pop("panel_lock_sha256")
        # Re-lock under the duplicate ID so hash integrity is valid but independence is not.
        style = lock_panel_judgments(
            panel_id=evidence["panel_id"],
            records=style["judgments"],
            constitution=self.constitution,
        )
        with self.assertRaisesRegex(HighCouncilContractError, "distinct panel IDs"):
            aggregate_locked_panels(
                constitution=self.constitution,
                evidence_panel=evidence,
                style_panel=style,
            )


if __name__ == "__main__":
    unittest.main()
