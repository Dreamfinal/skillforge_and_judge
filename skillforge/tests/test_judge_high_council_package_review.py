from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from skillforge.judges.high_council import (
    HighCouncilContractError,
    aggregate_locked_panels,
    build_publication_pass_a_view,
    load_capability_map,
    load_constitution,
    lock_blind_pairwise_result,
    lock_panel_judgments,
    lock_score_pairwise_consistency,
    prepare_blind_pairwise_case,
    review_publication_package,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CONSTITUTION_PATH = REPO_ROOT / "skillforge" / "judges" / "constitutions" / "company-news-v1" / "compiled.json"
CAPABILITY_MAP_PATH = REPO_ROOT / "skillforge" / "judges" / "config" / "capability-map.json"
RELEASE_HASH = "1" * 64
EVIDENCE_HASH = "2" * 64
SCORE_A_HASH = "3" * 64
SCORE_B_HASH = "4" * 64


def _canonical_hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class HighCouncilPublicationPackageReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.constitution = load_constitution(CONSTITUTION_PATH, mechanics_only=True)
        self.capability_map = load_capability_map(CAPABILITY_MAP_PATH)
        self.evidence = [{"artifact_sha256": EVIDENCE_HASH, "location": "fixture/source.md#L1-L3"}]
        self.package = {
            "article": {"headline": "Synthetic package fixture", "body": "Fixture body."},
            "image": {"artifact_sha256": "5" * 64},
            "publishing": {"slug": "synthetic-package", "locale": "en", "caption": "Fixture caption"},
        }
        self.evidence_view = self._view("evidence_journalism", "anon-package", self.package)
        self.style_view = self._view("company_style", "anon-package", self.package)

    def _view(self, role: str, anonymous_id: str, package: dict) -> dict:
        return build_publication_pass_a_view(
            constitution=self.constitution,
            panel_role=role,
            case_id="case-package-001",
            anonymous_output_id=anonymous_id,
            judge_release_hash=RELEASE_HASH,
            final_package=package,
            admissible_evidence=self.evidence,
        )

    def _record(self, view: dict, criterion_id: str, *, status: str = "OK") -> dict:
        record = {
            "judgment_id": f"judgment-{view['panel_role']}-{criterion_id}",
            "anonymous_output_id": view["anonymous_output_id"],
            "output_hash": view["output_hash"],
            "case_id": view["case_id"],
            "view_hash": view["view_hash"],
            "judge_release_hash": view["judge_release_hash"],
            "panel_role": view["panel_role"],
            "criterion_id": criterion_id,
            "applicability": "APPLICABLE",
            "evidence_refs": copy.deepcopy(self.evidence),
            "rationale": "Synthetic deterministic mechanics fixture.",
            "defect_occurrence_ids": [],
            "proposed_gate_triggers": [],
            "unverifiable_findings": [],
            "execution_status": status,
        }
        if status == "OK":
            record["raw_level"] = 5
        else:
            record["evidence_refs"] = []
            if status == "INSUFFICIENT_EVIDENCE":
                record["unverifiable_findings"] = ["required evidence unavailable"]
        return record

    def _panel_lock(self, view: dict, *, status: str = "OK") -> dict:
        criteria = [row["criterion_id"] for row in view["constitution_slice"]["criteria"]]
        records = [
            self._record(view, criterion_id, status=status if index == 0 else "OK")
            for index, criterion_id in enumerate(criteria)
        ]
        return lock_panel_judgments(
            panel_id=f"panel-{view['panel_role']}-{status}",
            records=records,
            constitution=self.constitution,
        )

    def _aggregation(self, *, status: str = "OK") -> dict:
        evidence_status = status if status != "OK" else "OK"
        return aggregate_locked_panels(
            constitution=self.constitution,
            evidence_panel=self._panel_lock(self.evidence_view, status=evidence_status),
            style_panel=self._panel_lock(self.style_view),
        )

    def _review(
        self,
        *,
        aggregation: dict | None = None,
        capability_map: dict | None = None,
        pairwise_view: dict | None = None,
        pairwise_consistency_lock: dict | None = None,
    ) -> dict:
        return review_publication_package(
            publication_view=self.evidence_view,
            article_aggregation=aggregation or self._aggregation(),
            capability_map=capability_map or self.capability_map,
            pairwise_view=pairwise_view,
            pairwise_consistency_lock=pairwise_consistency_lock,
        )

    def _pairwise(self, *, preference: str = "A", score_preference: str = "A", action: str = "INCONCLUSIVE") -> tuple[dict, dict]:
        other_package = {
            "article": {"headline": "Other synthetic fixture", "body": "Other body."},
            "publishing": {"slug": "other-synthetic", "locale": "en"},
        }
        other_view = self._view("evidence_journalism", "anon-other", other_package)
        pairwise_view, _ = prepare_blind_pairwise_case(
            pair_id="pair-package-001",
            case_id="case-package-001",
            judge_release_hash=RELEASE_HASH,
            counterbalance_index=0,
            mapping_seal_nonce="package-review-seal",
            candidates=[
                {"candidate_id": "candidate-alpha", "publication_view": self.evidence_view},
                {"candidate_id": "candidate-beta", "publication_view": other_view},
            ],
        )
        result = lock_blind_pairwise_result(
            pairwise_view=pairwise_view,
            result_id="package-pair-result",
            preference=preference,
            execution_status="OK",
            rationale="Synthetic blind pairwise fixture.",
        )
        policy = {
            "schema_version": "skillforge.pairwise-conflict-policy.v1",
            "policy_id": "package-review-policy",
            "score_pairwise_conflict_action": action,
            "locked": True,
        }
        policy["policy_sha256"] = _canonical_hash(policy)
        consistency = lock_score_pairwise_consistency(
            pairwise_view=pairwise_view,
            pairwise_result_lock=result,
            score_preference=score_preference,
            score_lock_hashes={"A": SCORE_A_HASH, "B": SCORE_B_HASH},
            frozen_policy=policy,
        )
        return pairwise_view, consistency

    def test_source_backed_article_score_is_preserved_without_package_score(self) -> None:
        aggregation = self._aggregation()
        review = self._review(aggregation=aggregation)
        self.assertEqual(review["article_review"]["final_score"], aggregation["final_score"])
        self.assertTrue(review["article_review"]["source_backed_scoring_only"])
        self.assertFalse(review["unsupported_modality_score_created"])
        for row in review["package_capability_coverage"]:
            self.assertNotIn("score", row)
            self.assertNotIn("weight", row)
            self.assertNotIn("veto", row)

    def test_required_image_and_package_gaps_fail_closed_not_pass(self) -> None:
        review = self._review()
        self.assertEqual(
            set(review["required_capability_gaps"]),
            {
                "HC-IMAGE-QUALITY",
                "HC-VISUAL-THESIS-ALIGNMENT",
                "HC-ALT-CAPTION-COMPATIBILITY",
                "HC-PACKAGE-INTEGRATION",
            },
        )
        self.assertFalse(review["full_publication_claim_supported_by_authority"])
        self.assertEqual(review["full_publication_status"], "INCONCLUSIVE_REQUIRED_CAPABILITY_GAPS")
        self.assertNotEqual(review["full_publication_status"], "PASS")

    def test_out_of_scope_and_pending_never_become_implicit_support(self) -> None:
        review = self._review()
        statuses = {row["capability_id"]: row for row in review["package_capability_coverage"]}
        self.assertEqual(statuses["HC-IMAGE-QUALITY"]["coverage_status"], "OUT_OF_SCOPE")
        self.assertFalse(statuses["HC-IMAGE-QUALITY"]["decisive_scoring_allowed"])
        for capability_id in (
            "HC-VISUAL-THESIS-ALIGNMENT",
            "HC-ALT-CAPTION-COMPATIBILITY",
            "HC-PACKAGE-INTEGRATION",
        ):
            self.assertEqual(statuses[capability_id]["coverage_status"], "PENDING")
            self.assertFalse(statuses[capability_id]["decisive_scoring_allowed"])

    def test_image_presence_is_observation_not_quality_verdict(self) -> None:
        review = self._review()
        observed = review["observed_package_components"]
        self.assertTrue(observed["image_present"])
        self.assertFalse(observed["observation_is_quality_verdict"])
        self.assertEqual(review["full_publication_status"], "INCONCLUSIVE_REQUIRED_CAPABILITY_GAPS")

    def test_publishing_fields_are_observed_without_caption_alt_scoring(self) -> None:
        review = self._review()
        observed = review["observed_package_components"]
        self.assertTrue(observed["publishing_present"])
        self.assertIn("caption", observed["publishing_fields_observed"])
        compatibility = next(
            row for row in review["package_capability_coverage"] if row["capability_id"] == "HC-ALT-CAPTION-COMPATIBILITY"
        )
        self.assertEqual(compatibility["coverage_status"], "PENDING")
        self.assertFalse(compatibility["decisive_scoring_allowed"])

    def test_local_authority_boundary_is_preserved_without_exposing_case_verdict(self) -> None:
        review = self._review()
        boundary = review["local_authority_boundary"]
        self.assertFalse(boundary["company_news_override_allowed"])
        self.assertFalse(boundary["high_council_replacement"])
        self.assertFalse(boundary["case_local_qc_verdict_exposed_in_pass_a"])

    def test_judge_error_is_operational_and_never_candidate_penalty(self) -> None:
        aggregation = self._aggregation(status="JUDGE_ERROR")
        review = self._review(aggregation=aggregation)
        self.assertEqual(review["article_review"]["status"], "JUDGE_ERROR")
        self.assertEqual(review["full_publication_status"], "INCONCLUSIVE_OPERATIONAL_ERROR")
        self.assertFalse(review["candidate_penalty_authorized"])
        self.assertIsNone(review["article_review"]["final_score"])

    def test_insufficient_evidence_is_not_zero_score_or_pass(self) -> None:
        aggregation = self._aggregation(status="INSUFFICIENT_EVIDENCE")
        review = self._review(aggregation=aggregation)
        self.assertEqual(review["article_review"]["status"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(review["full_publication_status"], "INCONCLUSIVE_INSUFFICIENT_EVIDENCE")
        self.assertIsNone(review["article_review"]["raw_score"])
        self.assertFalse(review["candidate_penalty_authorized"])

    def test_article_aggregation_tamper_is_rejected(self) -> None:
        aggregation = self._aggregation()
        aggregation["final_score"] = 0.0
        with self.assertRaises(HighCouncilContractError):
            self._review(aggregation=aggregation)

    def test_publication_view_tamper_is_rejected(self) -> None:
        tampered = copy.deepcopy(self.evidence_view)
        tampered["final_package"]["article"]["headline"] = "Tampered"
        with self.assertRaises(HighCouncilContractError):
            review_publication_package(
                publication_view=tampered,
                article_aggregation=self._aggregation(),
                capability_map=self.capability_map,
            )

    def test_capability_map_cannot_claim_full_publication_with_unresolved_modalities(self) -> None:
        tampered = copy.deepcopy(self.capability_map)
        tampered["full_publication_claim"]["supported"] = True
        with self.assertRaises(HighCouncilContractError):
            self._review(capability_map=tampered)

    def test_capability_map_cannot_turn_out_of_scope_into_pass_semantics(self) -> None:
        tampered = copy.deepcopy(self.capability_map)
        tampered["negative_semantics"]["out_of_scope_is_pass"] = True
        with self.assertRaises(HighCouncilContractError):
            self._review(capability_map=tampered)

    def test_capability_map_cannot_override_local_s06_authority(self) -> None:
        tampered = copy.deepcopy(self.capability_map)
        tampered["local_s06_boundary"]["company_news_override_allowed"] = True
        with self.assertRaises(HighCouncilContractError):
            self._review(capability_map=tampered)

    def test_aligned_pairwise_lock_binds_anonymously_without_identity_reveal(self) -> None:
        pairwise_view, consistency = self._pairwise(preference="A", score_preference="A")
        review = self._review(pairwise_view=pairwise_view, pairwise_consistency_lock=consistency)
        pairwise = review["pairwise_evidence"]
        self.assertIsNotNone(pairwise)
        self.assertEqual(pairwise["consistency_status"], "ALIGNED")
        self.assertFalse(pairwise["identity_revealed"])
        rendered = json.dumps(review, sort_keys=True)
        self.assertNotIn("candidate-alpha", rendered)
        self.assertNotIn("candidate-beta", rendered)

    def test_pairwise_conflict_remains_inconclusive_and_does_not_select_identity(self) -> None:
        pairwise_view, consistency = self._pairwise(preference="A", score_preference="B", action="ESCALATE")
        review = self._review(pairwise_view=pairwise_view, pairwise_consistency_lock=consistency)
        pairwise = review["pairwise_evidence"]
        self.assertEqual(pairwise["consistency_status"], "CONFLICT")
        self.assertEqual(pairwise["final_preference"], "INCONCLUSIVE")
        self.assertEqual(pairwise["required_action"], "ESCALATE")
        self.assertFalse(review["candidate_penalty_authorized"])

    def test_pairwise_evidence_requires_both_view_and_consistency_lock(self) -> None:
        pairwise_view, consistency = self._pairwise()
        with self.assertRaises(HighCouncilContractError):
            self._review(pairwise_view=pairwise_view)
        with self.assertRaises(HighCouncilContractError):
            self._review(pairwise_consistency_lock=consistency)

    def test_pairwise_consistency_tamper_is_rejected(self) -> None:
        pairwise_view, consistency = self._pairwise()
        tampered = copy.deepcopy(consistency)
        tampered["final_preference"] = "B"
        with self.assertRaises(HighCouncilContractError):
            self._review(pairwise_view=pairwise_view, pairwise_consistency_lock=tampered)

    def test_review_never_authorizes_coins_promotion_activation_or_lineage(self) -> None:
        review = self._review()
        self.assertTrue(review["blind_result_locked"])
        self.assertFalse(review["coin_transfer_allowed"])
        self.assertFalse(review["promotion_allowed"])
        self.assertFalse(review["activation_allowed"])
        self.assertFalse(review["lineage_opened"])
        self.assertFalse(review["accuracy_certification_claimed"])
        self.assertFalse(review["unsupported_modality_penalty_allowed"])


if __name__ == "__main__":
    unittest.main()
