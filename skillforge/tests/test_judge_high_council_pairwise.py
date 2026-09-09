from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from skillforge.judges.high_council import (
    HighCouncilContractError,
    build_publication_pass_a_view,
    load_constitution,
    lock_blind_pairwise_result,
    lock_score_pairwise_consistency,
    prepare_blind_pairwise_case,
    reveal_pairwise_mapping,
    validate_frozen_pairwise_conflict_policy,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CONSTITUTION_PATH = REPO_ROOT / "skillforge" / "judges" / "constitutions" / "company-news-v1" / "compiled.json"
RELEASE_HASH = "1" * 64
EVIDENCE_HASH = "2" * 64
SCORE_A_HASH = "3" * 64
SCORE_B_HASH = "4" * 64


def _canonical_hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class HighCouncilPairwiseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.constitution = load_constitution(CONSTITUTION_PATH, mechanics_only=True)
        self.evidence = [{"artifact_sha256": EVIDENCE_HASH, "location": "fixture/source.md#L1-L3"}]
        self.candidates = [
            {"candidate_id": "candidate-alpha", "publication_view": self._publication_view("alpha", "Alpha fixture")},
            {"candidate_id": "candidate-beta", "publication_view": self._publication_view("beta", "Beta fixture")},
        ]

    def _publication_view(self, suffix: str, headline: str) -> dict:
        package = {
            "article": {"headline": headline, "body": f"Synthetic {suffix} body."},
            "publishing": {"slug": f"synthetic-{suffix}", "locale": "en"},
        }
        return build_publication_pass_a_view(
            constitution=self.constitution,
            panel_role="evidence_journalism",
            case_id="case-pairwise-001",
            anonymous_output_id=f"anon-{suffix}",
            judge_release_hash=RELEASE_HASH,
            final_package=package,
            admissible_evidence=self.evidence,
        )

    def _prepare(self, *, counterbalance_index: int = 0, candidates: list[dict] | None = None) -> tuple[dict, dict]:
        return prepare_blind_pairwise_case(
            pair_id="pair-001",
            case_id="case-pairwise-001",
            judge_release_hash=RELEASE_HASH,
            counterbalance_index=counterbalance_index,
            mapping_seal_nonce="fixture-seal-nonce",
            candidates=candidates or self.candidates,
        )

    def _policy(self, action: str = "INCONCLUSIVE") -> dict:
        policy = {
            "schema_version": "skillforge.pairwise-conflict-policy.v1",
            "policy_id": "fixture-policy-v1",
            "score_pairwise_conflict_action": action,
            "locked": True,
        }
        policy["policy_sha256"] = _canonical_hash(policy)
        return policy

    def _result(self, view: dict, preference: str = "A", status: str = "OK") -> dict:
        return lock_blind_pairwise_result(
            pairwise_view=view,
            result_id="pairwise-result-001",
            preference=preference,
            execution_status=status,
            rationale="Synthetic mechanics-only pairwise rationale.",
        )

    def _consistency(self, view: dict, result: dict, score_preference: str = "A", action: str = "INCONCLUSIVE") -> dict:
        return lock_score_pairwise_consistency(
            pairwise_view=view,
            pairwise_result_lock=result,
            score_preference=score_preference,
            score_lock_hashes={"A": SCORE_A_HASH, "B": SCORE_B_HASH},
            frozen_policy=self._policy(action),
        )

    def test_pairwise_view_is_anonymous_and_manifest_is_sealed(self) -> None:
        view, manifest = self._prepare()
        rendered_view = json.dumps(view, sort_keys=True)
        self.assertNotIn("candidate-alpha", rendered_view)
        self.assertNotIn("candidate-beta", rendered_view)
        self.assertNotIn('"candidate_id":', rendered_view)
        self.assertTrue(manifest["sealed"])
        self.assertEqual(manifest["pairwise_view_hash"], view["pairwise_view_hash"])
        self.assertEqual(manifest["identity_mapping_commitment"], view["identity_mapping_commitment"])

    def test_counterbalance_is_deterministic_frozen_and_reversible(self) -> None:
        view_zero, manifest_zero = self._prepare(counterbalance_index=0)
        view_zero_again, manifest_zero_again = self._prepare(
            counterbalance_index=0,
            candidates=list(reversed(self.candidates)),
        )
        view_one, manifest_one = self._prepare(counterbalance_index=1)
        self.assertEqual(view_zero, view_zero_again)
        self.assertEqual(manifest_zero, manifest_zero_again)
        self.assertEqual(
            manifest_zero["mapping_core"]["mappings"]["A"]["candidate_id"],
            manifest_one["mapping_core"]["mappings"]["B"]["candidate_id"],
        )
        self.assertEqual(
            manifest_zero["mapping_core"]["mappings"]["B"]["candidate_id"],
            manifest_one["mapping_core"]["mappings"]["A"]["candidate_id"],
        )

    def test_candidate_metadata_or_identity_leak_fails_closed(self) -> None:
        bad_binding = copy.deepcopy(self.candidates)
        bad_binding[0]["coins"] = 99
        with self.assertRaises(HighCouncilContractError):
            self._prepare(candidates=bad_binding)

        leaking_view = self._publication_view("leak", "candidate-alpha should stay sealed")
        leaking_candidates = [
            {"candidate_id": "candidate-alpha", "publication_view": leaking_view},
            self.candidates[1],
        ]
        with self.assertRaises(HighCouncilContractError):
            self._prepare(candidates=leaking_candidates)

    def test_pairwise_result_supports_a_b_draw_and_fail_closed_inconclusive(self) -> None:
        view, _ = self._prepare()
        for preference in ("A", "B", "DRAW"):
            result = self._result(view, preference=preference)
            self.assertEqual(result["preference"], preference)
            self.assertFalse(result["coin_transfer_allowed"])
            self.assertFalse(result["promotion_allowed"])
            self.assertFalse(result["activation_allowed"])
        for status in ("INSUFFICIENT_EVIDENCE", "JUDGE_ERROR"):
            result = self._result(view, preference="INCONCLUSIVE", status=status)
            self.assertEqual(result["preference"], "INCONCLUSIVE")
        with self.assertRaises(HighCouncilContractError):
            self._result(view, preference="A", status="JUDGE_ERROR")

    def test_manifest_binds_case_release_output_and_source_view_hashes(self) -> None:
        view, manifest = self._prepare()
        core = manifest["mapping_core"]
        self.assertEqual(core["case_id"], view["case_id"])
        self.assertEqual(core["judge_release_hash"], view["judge_release_hash"])
        for slot in ("A", "B"):
            mapping = core["mappings"][slot]
            presentation = view["slots"][slot]
            self.assertEqual(mapping["anonymous_output_id"], presentation["anonymous_output_id"])
            self.assertEqual(mapping["output_hash"], presentation["output_hash"])
            self.assertEqual(mapping["source_view_hash"], presentation["source_view_hash"])

    def test_judge_error_remains_inconclusive_and_never_becomes_candidate_loss(self) -> None:
        view, manifest = self._prepare()
        result = self._result(view, preference="INCONCLUSIVE", status="JUDGE_ERROR")
        consistency = self._consistency(view, result, score_preference="A")
        self.assertEqual(consistency["consistency_status"], "PAIRWISE_INCONCLUSIVE")
        self.assertEqual(consistency["final_preference"], "INCONCLUSIVE")
        revealed = reveal_pairwise_mapping(sealed_manifest=manifest, consistency_lock=consistency)
        self.assertIsNone(revealed["winner_candidate_id"])
        self.assertFalse(revealed["coin_transfer_allowed"])
        self.assertFalse(revealed["promotion_allowed"])
        self.assertFalse(revealed["activation_allowed"])

    def test_score_pairwise_conflict_uses_frozen_policy_without_selecting_winner(self) -> None:
        view, manifest = self._prepare()
        result = self._result(view, preference="A")
        consistency = self._consistency(view, result, score_preference="B", action="ESCALATE")
        self.assertEqual(consistency["consistency_status"], "CONFLICT")
        self.assertEqual(consistency["final_preference"], "INCONCLUSIVE")
        self.assertEqual(consistency["required_action"], "ESCALATE")
        with self.assertRaises(HighCouncilContractError):
            reveal_pairwise_mapping(sealed_manifest=manifest, consistency_lock=consistency)

    def test_aligned_score_pairwise_result_can_reveal_only_after_consistency_lock(self) -> None:
        view, manifest = self._prepare()
        result = self._result(view, preference="A")
        with self.assertRaises(HighCouncilContractError):
            reveal_pairwise_mapping(sealed_manifest=manifest, consistency_lock=result)
        consistency = self._consistency(view, result, score_preference="A")
        revealed = reveal_pairwise_mapping(sealed_manifest=manifest, consistency_lock=consistency)
        self.assertEqual(revealed["resolved_outcome"], "A")
        self.assertEqual(
            revealed["winner_candidate_id"],
            manifest["mapping_core"]["mappings"]["A"]["candidate_id"],
        )

    def test_terminal_conflict_policy_can_end_inconclusive_without_identity_based_choice(self) -> None:
        view, manifest = self._prepare()
        result = self._result(view, preference="A")
        consistency = self._consistency(view, result, score_preference="B", action="INCONCLUSIVE")
        revealed = reveal_pairwise_mapping(sealed_manifest=manifest, consistency_lock=consistency)
        self.assertEqual(revealed["resolved_outcome"], "INCONCLUSIVE")
        self.assertIsNone(revealed["winner_candidate_id"])

    def test_tampered_view_result_manifest_and_consistency_locks_are_rejected(self) -> None:
        view, manifest = self._prepare()
        result = self._result(view, preference="A")
        consistency = self._consistency(view, result, score_preference="A")

        tampered_view = copy.deepcopy(view)
        tampered_view["slots"]["A"]["anonymous_output_id"] = "anon-tampered"
        with self.assertRaises(HighCouncilContractError):
            self._result(tampered_view, preference="A")

        tampered_result = copy.deepcopy(result)
        tampered_result["preference"] = "B"
        with self.assertRaises(HighCouncilContractError):
            self._consistency(view, tampered_result, score_preference="A")

        tampered_manifest = copy.deepcopy(manifest)
        tampered_manifest["mapping_core"]["mappings"]["A"]["candidate_id"] = "candidate-tampered"
        with self.assertRaises(HighCouncilContractError):
            reveal_pairwise_mapping(sealed_manifest=tampered_manifest, consistency_lock=consistency)

        tampered_consistency = copy.deepcopy(consistency)
        tampered_consistency["final_preference"] = "B"
        with self.assertRaises(HighCouncilContractError):
            reveal_pairwise_mapping(sealed_manifest=manifest, consistency_lock=tampered_consistency)

    def test_well_hashed_result_cannot_smuggle_lineage_or_candidate_identity(self) -> None:
        view, _ = self._prepare()
        result = self._result(view, preference="A")
        result["candidate_id"] = "candidate-alpha"
        result["pairwise_result_sha256"] = _canonical_hash({k: v for k, v in result.items() if k != "pairwise_result_sha256"})
        with self.assertRaises(HighCouncilContractError):
            self._consistency(view, result, score_preference="A")

    def test_missing_or_malformed_mapping_fails_closed(self) -> None:
        view, manifest = self._prepare()
        result = self._result(view, preference="A")
        consistency = self._consistency(view, result, score_preference="A")
        broken = copy.deepcopy(manifest)
        broken["mapping_core"]["mappings"].pop("B")
        broken["identity_mapping_commitment"] = _canonical_hash(
            {"mapping_seal_nonce": broken["mapping_seal_nonce"], "mapping_core": broken["mapping_core"]}
        )
        unsigned = {k: v for k, v in broken.items() if k != "manifest_sha256"}
        broken["manifest_sha256"] = _canonical_hash(unsigned)
        with self.assertRaises(HighCouncilContractError):
            reveal_pairwise_mapping(sealed_manifest=broken, consistency_lock=consistency)

    def test_conflict_policy_must_be_locked_and_hash_intact(self) -> None:
        policy = self._policy("REPEAT")
        self.assertEqual(validate_frozen_pairwise_conflict_policy(policy)["score_pairwise_conflict_action"], "REPEAT")
        tampered = copy.deepcopy(policy)
        tampered["score_pairwise_conflict_action"] = "ESCALATE"
        with self.assertRaises(HighCouncilContractError):
            validate_frozen_pairwise_conflict_policy(tampered)
        unlocked = self._policy("INCONCLUSIVE")
        unlocked["locked"] = False
        unlocked["policy_sha256"] = _canonical_hash({k: v for k, v in unlocked.items() if k != "policy_sha256"})
        with self.assertRaises(HighCouncilContractError):
            validate_frozen_pairwise_conflict_policy(unlocked)


if __name__ == "__main__":
    unittest.main()
