from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
CAPABILITY_MAP_PATH = REPO_ROOT / "skillforge/judges/config/capability-map.json"
SOURCE_ROOT = REPO_ROOT / "skillforge/judges/source/company-news-v1"
SOURCE_MANIFEST_PATH = SOURCE_ROOT / "source_manifest.json"
SOURCE_MAP_PATH = REPO_ROOT / "skillforge/judges/mappings/company-news-v1/source_map.json"
LABEL_PROVENANCE_PATH = REPO_ROOT / "skillforge/judges/mappings/company-news-v1/label_provenance.json"
COMPILED_PATH = REPO_ROOT / "skillforge/judges/constitutions/company-news-v1/compiled.json"
NATIVE_S06_PATH = (
    REPO_ROOT / "06-translator/docs/agent-tool/03 Editor QC/มาตราฐานการตรวจงานแปล.md"
)

MANIFEST_SHA256 = "f512597e5d0ff0c9682d37cf12472fef7c8a2d163d1e0d50e6e83db23ac3d412"
SCORECARD_SHA256 = "6494aceff31bad51139eb6cb724980fa7e03bc27167ad190e97feb2325c8d005"
SOURCE_MAP_SHA256 = "0bef887791d8086b95ca2f18dee49ab5a15bc606c34105746fe291ea87f9db75"
LABEL_PROVENANCE_SHA256 = "5325439bad9ab818eaf63d1ae30f85752af98056897f74f846bb51d97c1555bb"
COMPILED_SHA256 = "253d520ca1b2411afc74bf056542ecca4ddb0f39d921b10844876e3e124c9fca"
NATIVE_S06_SHA256 = "b1156af8e406064fb08f60e11c6a2bff690159185900f73515b8a9e3f691eae3"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def nested_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from nested_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from nested_keys(child)


class JudgeCapabilityMapTests(unittest.TestCase):
    def setUp(self) -> None:
        self.capability_map = json.loads(CAPABILITY_MAP_PATH.read_text(encoding="utf-8"))
        self.source_map = json.loads(SOURCE_MAP_PATH.read_text(encoding="utf-8"))
        self.labels = json.loads(LABEL_PROVENANCE_PATH.read_text(encoding="utf-8"))
        self.compiled = json.loads(COMPILED_PATH.read_text(encoding="utf-8"))

    def test_authoritative_sources_and_manifest_hashes_are_unchanged(self) -> None:
        self.assertEqual(sha256(SOURCE_MANIFEST_PATH), MANIFEST_SHA256)
        self.assertEqual(sha256(SOURCE_MAP_PATH), SOURCE_MAP_SHA256)
        self.assertEqual(sha256(LABEL_PROVENANCE_PATH), LABEL_PROVENANCE_SHA256)
        self.assertEqual(sha256(COMPILED_PATH), COMPILED_SHA256)
        self.assertEqual(sha256(NATIVE_S06_PATH), NATIVE_S06_SHA256)

        manifest = json.loads(SOURCE_MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["files"]), 11)
        for source_file in manifest["files"]:
            self.assertEqual(
                sha256(SOURCE_ROOT / source_file["path"]),
                source_file["sha256"],
                source_file["path"],
            )
        scorecard = SOURCE_ROOT / "original/News_Writing_Scorecard_AI_Ready_v3.xlsx"
        self.assertEqual(sha256(scorecard), SCORECARD_SHA256)

    def test_all_article_criteria_map_exactly_to_authoritative_source_rows(self) -> None:
        expected = {row["criterion_id"]: row for row in self.source_map["criterion_map"]}
        actual = {
            row["authority"]["criterion_id"]: row
            for row in self.capability_map["article_capabilities"]
        }
        self.assertEqual(set(actual), set(expected))
        self.assertEqual(len(actual), 15)

        for criterion_id, source_row in expected.items():
            mapped = actual[criterion_id]
            self.assertEqual(mapped["required_capability"], source_row["semantic_name"])
            self.assertEqual(mapped["authority"]["source_id"], "scorecard_v3")
            self.assertEqual(mapped["authority"]["source_cells"], source_row["source_cells"])
            self.assertEqual(mapped["authority"]["max_score"], source_row["max_score"])
            self.assertEqual(mapped["modality"], "article_text")
            self.assertTrue(mapped["coverage_status"].startswith("SOURCE_BACKED"))

    def test_story_profile_and_gatekeepers_remain_article_source_rules(self) -> None:
        profile = self.capability_map["story_profile"]
        self.assertEqual(profile["authority"]["source_cells"], "Story Profile!A2:B9")
        self.assertEqual(
            profile["genre_applicability"]["story_types"],
            [
                "Straight News",
                "Analysis",
                "Investigative",
                "Fact-check",
                "Opinion",
                "Market-Service",
                "Feature",
            ],
        )

        gate_map = self.capability_map["article_gatekeepers"]
        source_gate_ids = [gate["gate_id"] for gate in self.source_map["gatekeeper_map"]]
        self.assertEqual(gate_map["authority"]["gate_ids"], source_gate_ids)
        self.assertFalse(gate_map["publication_veto_compiled"])
        self.assertFalse(gate_map["hard_fail_compiled"])
        for compiled_gate in self.compiled["standards_source_map"]["gatekeepers"]:
            self.assertFalse(compiled_gate["publication_veto"])
            self.assertFalse(compiled_gate["hard_fail"])

    def test_image_and_cross_modal_gaps_have_no_invented_score_weights(self) -> None:
        gap_statuses = {"PENDING", "OUT_OF_SCOPE", "UNSUPPORTED"}
        for capability in self.capability_map["non_article_capabilities"]:
            self.assertIn(capability["coverage_status"], gap_statuses)
            self.assertIsNone(capability["authoritative_source"])
            keys = {key.lower() for key in nested_keys(capability)}
            self.assertFalse(any("weight" in key for key in keys), capability["capability_id"])

        domains = self.capability_map["coverage_domains"]
        self.assertEqual(domains["image_visual"]["coverage_status"], "OUT_OF_SCOPE")
        self.assertEqual(domains["cross_modal_package"]["coverage_status"], "PENDING")
        self.assertIsNone(domains["image_visual"]["source"])
        self.assertIsNone(domains["cross_modal_package"]["source"])

    def test_required_publication_gaps_block_full_publication_claim(self) -> None:
        claim = self.capability_map["full_publication_claim"]
        self.assertFalse(claim["supported"])
        capabilities = {
            row["capability_id"]: row
            for row in self.capability_map["non_article_capabilities"]
        }
        self.assertTrue(claim["blocking_gap_capability_ids"])
        for capability_id in claim["blocking_gap_capability_ids"]:
            self.assertTrue(capabilities[capability_id]["full_publication_required"])
            self.assertIn(
                capabilities[capability_id]["coverage_status"],
                {"PENDING", "OUT_OF_SCOPE", "UNSUPPORTED"},
            )

    def test_out_of_scope_and_missing_source_are_never_pass_or_zero_score(self) -> None:
        semantics = self.capability_map["negative_semantics"]
        self.assertFalse(semantics["out_of_scope_is_pass"])
        self.assertFalse(semantics["missing_source_means_zero_score"])
        self.assertFalse(semantics["missing_source_means_supported"])

        for capability in self.capability_map["non_article_capabilities"]:
            self.assertNotEqual(capability["coverage_status"], "PASS")
            self.assertNotIn("zero_score", capability)
            self.assertNotIn("supported", capability)

    def test_native_s06_remains_local_fitness_for_handoff_authority(self) -> None:
        boundary = self.capability_map["local_s06_boundary"]
        native_text = NATIVE_S06_PATH.read_text(encoding="utf-8")
        self.assertEqual(boundary["authority_scope"], "local/station-06_fitness_for_handoff_only")
        self.assertEqual(boundary["approved_final_min_score"], 90)
        self.assertTrue(boundary["critical_fail_must_be_absent"])
        self.assertEqual(boundary["approved_verdict"], "APPROVED_FINAL")
        self.assertFalse(boundary["company_news_override_allowed"])
        self.assertFalse(boundary["high_council_replacement"])
        self.assertIn("90/100", native_text)
        self.assertIn("APPROVED_FINAL", native_text)
        self.assertIn("## 4. Critical fail", native_text)

    def test_company_news_mapping_cannot_override_s06_hard_gates(self) -> None:
        source_boundary = self.source_map["native_s06_boundary"]
        mapped_boundary = self.capability_map["local_s06_boundary"]
        self.assertFalse(source_boundary["override_allowed"])
        self.assertFalse(mapped_boundary["company_news_override_allowed"])
        self.assertFalse(self.capability_map["negative_semantics"]["company_news_overrides_s06_hard_gates"])
        self.assertEqual(
            self.compiled["native_s06_boundary"]["source_sha256"],
            NATIVE_S06_SHA256,
        )

    def test_inherited_originality_and_evidence_are_not_translator_mutation_requests(self) -> None:
        semantics = self.capability_map["absolute_vs_relative_semantics"]
        inherited = semantics["inherited_originality_evidence"]
        self.assertEqual(inherited["criterion_examples"], ["A1", "A2"])
        self.assertFalse(
            semantics["relative_translator_regression"][
                "inherited_upstream_limitation_is_candidate_defect"
            ]
        )
        self.assertFalse(
            semantics["relative_translator_regression"][
                "translator_may_invent_reporting_to_fix_originality_or_evidence"
            ]
        )
        self.assertFalse(semantics["absolute_publication_blocker"]["candidate_origin_implied"])
        self.assertFalse(semantics["absolute_publication_blocker"]["translator_penalty_implied"])

    def test_absolute_publication_readiness_and_relative_translator_regression_are_separate(self) -> None:
        pilot = self.capability_map["pilot_scope"]
        self.assertEqual(pilot["mode"], "RELATIVE_ARTICLE_PUBLICATION_REGRESSION")
        self.assertTrue(pilot["local_handoff_must_remain_authoritative"])
        self.assertTrue(pilot["article_source_backed_only"])
        self.assertTrue(pilot["image_and_cross_modal_claims_excluded"])
        self.assertFalse(pilot["absolute_full_publication_claim_supported"])
        self.assertTrue(pilot["relative_translator_regression_supported_by_map"])

    def test_a5_b7_and_standing_guidance_preserve_pending_state(self) -> None:
        pending = {
            row["item_id"]: row for row in self.capability_map["pending_policy_items"]
        }
        a5 = pending["A5-SO-WHAT-CALIBRATION"]
        self.assertEqual(a5["coverage_status"], "PENDING")
        self.assertEqual(a5["resolution_status"], "unresolved_pending_owner_approval")
        self.assertTrue(a5["excluded_from_active_calibration"])
        self.assertEqual(a5["current_scorecard_a5"], "Why / How / Mechanism")
        self.assertIn("Significance & Public Value", a5["current_scorecard_a6"])

        b7 = pending["B7-UNIVERSAL-GENRE-BEHAVIOR"]
        self.assertEqual(b7["coverage_status"], "PENDING")
        self.assertFalse(b7["universal_override_active"])
        standing = pending["STANDING-LOW-MID-60S-GUIDANCE"]
        self.assertEqual(standing["coverage_status"], "PENDING")
        self.assertFalse(standing["approved_numeric_policy"])

        conflict = self.source_map["semantic_conflicts"][0]
        self.assertEqual(conflict["resolution_status"], "unresolved_pending_owner_approval")
        self.assertTrue(conflict["excluded_from_active_calibration"])
        self.assertFalse(self.source_map["genre_applicability"]["active_override"])
        self.assertEqual(
            self.source_map["workflow_semantics"]["standing_low_60s_guidance_status"],
            "proposal_only_pending_approval",
        )

    def test_locale_and_genre_support_are_not_inferred_from_absence_of_failure(self) -> None:
        self.assertEqual(
            self.capability_map["coverage_domains"]["locale_certification"]["coverage_status"],
            "PENDING",
        )
        for capability in self.capability_map["article_capabilities"]:
            locale = capability["locale_applicability"]
            self.assertEqual(locale["coverage_status"], "PENDING")
            self.assertEqual(locale["supported_locales"], [])

        by_id = {
            row["authority"]["criterion_id"]: row
            for row in self.capability_map["article_capabilities"]
        }
        self.assertFalse(by_id["B7"]["genre_applicability"]["universal_human_scene_rule_approved"])
        for criterion_id in ("B7", "B8", "B9"):
            self.assertEqual(
                by_id[criterion_id]["genre_applicability"]["coverage_status"],
                "SOURCE_BACKED_GENRE_CONDITIONED",
            )

    def test_article_rubric_does_not_certify_image_or_package(self) -> None:
        semantics = self.capability_map["negative_semantics"]
        self.assertFalse(semantics["article_rubric_certifies_image"])
        self.assertFalse(semantics["native_package_rule_becomes_company_weight"])
        by_id = {
            row["capability_id"]: row
            for row in self.capability_map["non_article_capabilities"]
        }
        self.assertIsNone(by_id["HC-VISUAL-THESIS-ALIGNMENT"]["authoritative_source"])
        self.assertIsNone(by_id["HC-ALT-CAPTION-COMPATIBILITY"]["authoritative_source"])
        self.assertIsNone(by_id["HC-PACKAGE-INTEGRATION"]["authoritative_source"])

    def test_detector_is_not_origin_and_mechanics_are_not_certification(self) -> None:
        semantics = self.capability_map["negative_semantics"]
        self.assertFalse(semantics["detector_implies_translator_origin"])
        self.assertFalse(semantics["mock_or_deterministic_mechanics_are_accuracy_certification"])
        self.assertEqual(
            self.capability_map["coverage_domains"]["accuracy_certification"]["coverage_status"],
            "PENDING",
        )

    def test_map_does_not_activate_or_certify_judge_release(self) -> None:
        release = self.capability_map["release_and_certification"]
        self.assertFalse(self.capability_map["active"])
        self.assertFalse(self.capability_map["certified"])
        self.assertFalse(release["judge_release_created_by_task"])
        self.assertFalse(release["judge_release_activated_by_task"])
        self.assertFalse(release["real_certification_claimed"])
        self.assertEqual(release["model_run"], "none")
        self.assertEqual(release["budget"], "none")
        self.assertEqual(self.compiled["status"], "COMPILED_PROPOSAL_NOT_ACTIVE")
        self.assertFalse(self.compiled["active"])
        self.assertFalse(self.source_map["activation"]["active_judge"])
        self.assertFalse(self.source_map["activation"]["active_calibration"])
        self.assertFalse(self.source_map["activation"]["threshold_or_policy_activated"])


if __name__ == "__main__":
    unittest.main()
