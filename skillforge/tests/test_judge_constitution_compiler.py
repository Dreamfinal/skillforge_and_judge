from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from skillforge.judges.constitution_compiler import (
    COMPILED_SCHEMA_VERSION,
    ConstitutionCompileError,
    build_constitution_release_record,
    compile_company_news_constitution,
    validate_compiled_constitution,
    validate_criterion_binding,
    validate_standards_rule,
    verify_source_manifest,
)
from skillforge.schemas.validator import validate_record


REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_MAP_PATH = REPO_ROOT / "skillforge/judges/mappings/company-news-v1/source_map.json"
LABEL_PROVENANCE_PATH = REPO_ROOT / "skillforge/judges/mappings/company-news-v1/label_provenance.json"
SEMANTIC_FIXTURE_PATH = (
    REPO_ROOT / "skillforge/tests/fixtures/judge_sources/company-news-v1/semantic_wrong_id.json"
)
COMPILED_ARTIFACT_PATH = (
    REPO_ROOT / "skillforge/judges/constitutions/company-news-v1/compiled.json"
)
CONTRACT_PATH = (
    REPO_ROOT / "skillforge/judges/constitutions/constitution-compiled.v1.contract.json"
)
SCORECARD_SHA256 = "6494aceff31bad51139eb6cb724980fa7e03bc27167ad190e97feb2325c8d005"
MANIFEST_SHA256 = "f512597e5d0ff0c9682d37cf12472fef7c8a2d163d1e0d50e6e83db23ac3d412"
NATIVE_S06_SHA256 = "b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3"


class ConstitutionCompilerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source_map = json.loads(SOURCE_MAP_PATH.read_text(encoding="utf-8"))
        self.labels = json.loads(LABEL_PROVENANCE_PATH.read_text(encoding="utf-8"))
        self.semantic_fixture = json.loads(SEMANTIC_FIXTURE_PATH.read_text(encoding="utf-8"))

    def assert_compile_error(self, code: str, function, *args, **kwargs) -> ConstitutionCompileError:
        with self.assertRaises(ConstitutionCompileError) as caught:
            function(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def test_semantic_wrong_id_fixture_rejects_actual_compiler_binding(self) -> None:
        error = self.assert_compile_error(
            "criterion_semantic_mismatch",
            validate_criterion_binding,
            self.semantic_fixture,
            repo_root=REPO_ROOT,
        )
        self.assertIn("claimed='So What'", error.detail)
        self.assertIn("source='Why / How / Mechanism'", error.detail)

    def test_unknown_criterion_id_is_rejected_before_id_fallback(self) -> None:
        fixture = deepcopy(self.semantic_fixture)
        fixture["identity"]["criterion_id"] = "Z9"
        self.assert_compile_error(
            "unknown_criterion_id",
            validate_criterion_binding,
            fixture,
            repo_root=REPO_ROOT,
        )

    def test_compiles_all_15_criteria_with_source_trace_and_total_100(self) -> None:
        compiled = compile_company_news_constitution(repo_root=REPO_ROOT)
        self.assertEqual(compiled["schema_version"], COMPILED_SCHEMA_VERSION)
        self.assertFalse(compiled["active"])
        criteria = compiled["standards_source_map"]["criteria"]
        self.assertEqual(len(criteria), 15)
        self.assertEqual(sum(item["max_score"] for item in criteria), 100)
        self.assertEqual(
            [item["criterion_id"] for item in criteria],
            ["A1", "A2", "A3", "A4", "A5", "A6", "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9"],
        )
        for item in criteria:
            provenance = item["source_provenance"]
            self.assertEqual(provenance["source_id"], "scorecard_v3")
            self.assertEqual(provenance["source_version"], "v3")
            self.assertEqual(provenance["source_sha256"], SCORECARD_SHA256)
            self.assertTrue(provenance["source_cells"].startswith("Scoring Spec!"))
            self.assertEqual(set(item["behavioral_anchors"]), {"0", "1", "2", "3", "4", "5"})
            self.assertTrue(item["observable_checks"])
            self.assertTrue(item["evidence_requirement"])

    def test_gatekeepers_are_source_caps_not_invented_hard_fails(self) -> None:
        compiled = compile_company_news_constitution(repo_root=REPO_ROOT)
        gates = compiled["standards_source_map"]["gatekeepers"]
        self.assertEqual([gate["gate_id"] for gate in gates], [f"G{i}" for i in range(1, 8)])
        self.assertTrue(all(gate["gate_class"] == "score_cap_gatekeeper" for gate in gates))
        self.assertTrue(all(gate["hard_fail"] is False for gate in gates))
        self.assertTrue(all(gate["publication_veto"] is False for gate in gates))
        self.assertFalse(
            compiled["standards_source_map"]["hard_gate_policy"]["source_backed_publication_veto_compiled"]
        )

    def test_scoring_order_genre_and_source_backed_scale_are_preserved(self) -> None:
        compiled = compile_company_news_constitution(repo_root=REPO_ROOT)
        self.assertEqual(
            compiled["scoring"]["order"],
            ["Story Profile", "A1-A6", "B1-B9", "G1-G7", "report"],
        )
        self.assertEqual(len(compiled["scoring"]["grade_scale"]), 6)
        self.assertEqual(len(compiled["scoring"]["x_factor"]), 3)
        self.assertEqual(len(compiled["genre_applicability"]["fields"]), 8)
        b7 = next(
            item for item in compiled["standards_source_map"]["criteria"] if item["criterion_id"] == "B7"
        )
        self.assertTrue(b7["applicability"]["genre_conditioned_by_source_map"])
        self.assertIn("Fact-check", b7["applicability"]["source_note"])

    def test_unresolved_conflict_cannot_be_silently_activated(self) -> None:
        source_map = deepcopy(self.source_map)
        source_map["semantic_conflicts"][0]["excluded_from_active_calibration"] = False
        self.assert_compile_error(
            "unresolved_conflict_activated",
            compile_company_news_constitution,
            repo_root=REPO_ROOT,
            source_map=source_map,
            label_provenance=self.labels,
        )

    def test_pending_b7_calibration_cannot_become_universal_override(self) -> None:
        source_map = deepcopy(self.source_map)
        source_map["genre_applicability"]["active_override"] = True
        self.assert_compile_error(
            "unapproved_calibration_override",
            compile_company_news_constitution,
            repo_root=REPO_ROOT,
            source_map=source_map,
            label_provenance=self.labels,
        )

    def test_pending_standing_guidance_cannot_become_policy(self) -> None:
        source_map = deepcopy(self.source_map)
        source_map["workflow_semantics"]["standing_low_60s_guidance_status"] = "active_override"
        self.assert_compile_error(
            "unapproved_policy_activation",
            compile_company_news_constitution,
            repo_root=REPO_ROOT,
            source_map=source_map,
            label_provenance=self.labels,
        )

    def test_unapproved_reference_cannot_override_native_hard_gate(self) -> None:
        rule = self._standards_rule()
        rule.update(
            {
                "source_kind": "reference_book",
                "authority_status": "authoritative",
                "admission_status": "unapproved",
                "overrides_native_hard_gate": True,
            }
        )
        self.assert_compile_error("source_not_authoritative", validate_standards_rule, rule)

    def test_ai_extracted_rule_does_not_become_authority_by_extraction(self) -> None:
        rule = self._standards_rule()
        rule.update(
            {
                "origin": "ai_extracted",
                "source_kind": "ai_extracted",
                "authority_status": "authoritative",
                "admission_status": "unapproved",
            }
        )
        self.assert_compile_error("ai_extraction_not_authority", validate_standards_rule, rule)

    def test_conflicting_weight_binding_is_rejected_against_source_cell(self) -> None:
        source_map = deepcopy(self.source_map)
        source_map["criterion_map"][0]["max_score"] = 11
        self.assert_compile_error(
            "criterion_weight_mismatch",
            compile_company_news_constitution,
            repo_root=REPO_ROOT,
            source_map=source_map,
            label_provenance=self.labels,
        )

    def test_conflicting_gate_binding_is_rejected_against_source_rule(self) -> None:
        source_map = deepcopy(self.source_map)
        source_map["gatekeeper_map"][0]["effect"] = "score_cap_99"
        self.assert_compile_error(
            "gate_source_mismatch",
            compile_company_news_constitution,
            repo_root=REPO_ROOT,
            source_map=source_map,
            label_provenance=self.labels,
        )

    def test_missing_required_anchor_is_rejected(self) -> None:
        compiled = compile_company_news_constitution(repo_root=REPO_ROOT)
        compiled["standards_source_map"]["criteria"][0]["behavioral_anchors"].pop("5")
        self.assert_compile_error("missing_required_anchors", validate_compiled_constitution, compiled)

    def test_missing_required_source_provenance_is_rejected(self) -> None:
        compiled = compile_company_news_constitution(repo_root=REPO_ROOT)
        compiled["standards_source_map"]["criteria"][0]["source_provenance"].pop("source_sha256")
        self.assert_compile_error("missing_source_provenance", validate_compiled_constitution, compiled)

    def test_ai_proposed_label_cannot_become_ground_truth(self) -> None:
        labels = deepcopy(self.labels)
        target = next(item for item in labels["entries"] if item["label_origin"] == "ai_proposed")
        target["active_ground_truth"] = True
        self.assert_compile_error(
            "ai_proposed_ground_truth_forbidden",
            compile_company_news_constitution,
            repo_root=REPO_ROOT,
            source_map=self.source_map,
            label_provenance=labels,
        )

    def test_company_news_cannot_override_native_s06_boundary(self) -> None:
        source_map = deepcopy(self.source_map)
        source_map["native_s06_boundary"]["override_allowed"] = True
        self.assert_compile_error(
            "native_hard_gate_override_forbidden",
            compile_company_news_constitution,
            repo_root=REPO_ROOT,
            source_map=source_map,
            label_provenance=self.labels,
        )

    def test_source_manifest_and_native_hashes_are_verified(self) -> None:
        verification = verify_source_manifest(repo_root=REPO_ROOT)
        self.assertEqual(verification["verified_file_count"], 11)
        self.assertEqual(verification["manifest_sha256"], MANIFEST_SHA256)
        compiled = compile_company_news_constitution(repo_root=REPO_ROOT)
        self.assertEqual(compiled["provenance"]["native_s06_sha256"], NATIVE_S06_SHA256)
        self.assertEqual(compiled["native_s06_boundary"]["override_allowed"], False)

    def test_phase1_constitution_release_envelope_is_proposed_and_schema_valid(self) -> None:
        compiled = compile_company_news_constitution(repo_root=REPO_ROOT)
        release = build_constitution_release_record(compiled, created_at="2026-09-08T03:30:00Z")
        validate_record("constitution-release.v1", release)
        self.assertEqual(release["approval_status"], "PROPOSED")
        self.assertEqual(release["status"], "COMPILED_NOT_ACTIVE")
        self.assertTrue(release["immutable_release"])
        self.assertNotIn("approved_by", release)

    def test_compiled_contract_declares_sf_judge_024_fields_and_boundaries(self) -> None:
        contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(contract["schema_name"], COMPILED_SCHEMA_VERSION)
        fields = contract["standards_source_map_fields"]
        self.assertIn("scope", fields)
        self.assertIn("source ID/version/hash", fields)
        self.assertIn("source section/cell", fields)
        self.assertIn("observable checks", fields)
        self.assertIn("evidence requirement", fields)
        self.assertIn("conflict/exception rule", fields)
        self.assertIn("authority/admission status", fields)
        constraints = contract["company_news_constraints"]
        self.assertFalse(constraints["native_s06_override_allowed"])
        self.assertFalse(constraints["compiler_activation_allowed"])

    def test_checked_in_compiled_artifact_is_exact_deterministic_output(self) -> None:
        expected = compile_company_news_constitution(repo_root=REPO_ROOT)
        actual = json.loads(COMPILED_ARTIFACT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(actual, expected)

    @staticmethod
    def _standards_rule() -> dict[str, object]:
        return {
            "scope": "high-council/company-news",
            "source_id": "reference-example",
            "source_version": "1",
            "source_sha256": "0" * 64,
            "source_section": "chapter-1",
            "observable_checks": ["observable check"],
            "worked_examples": [],
            "pass_examples": [],
            "fail_examples": [],
            "borderline_examples": [],
            "evidence_requirement": "cite admissible evidence",
            "conflict_exception_rule": "exclude unresolved conflicts",
            "authority_status": "advisory",
            "admission_status": "unapproved",
            "overrides_native_hard_gate": False,
        }


if __name__ == "__main__":
    unittest.main()
