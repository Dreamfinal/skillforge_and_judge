from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path
from typing import Any, Mapping


SKILLFORGE = Path(__file__).resolve().parents[1]
POLICY_PATH = SKILLFORGE / "judges" / "config" / "certification-policies" / "sf-j5-t00.v1.json"
HASH_PATH = POLICY_PATH.with_suffix(".sha256")


class PolicyInvalidError(ValueError):
    pass


def load_policy() -> dict[str, Any]:
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))


def validate_policy(policy: Mapping[str, Any]) -> None:
    if policy.get("schema_version") != "skillforge.judge-certification-acceptance-policy.v1":
        raise PolicyInvalidError("unexpected schema_version")
    if policy.get("status") not in {"PROPOSED_NOT_APPROVED", "APPROVED_FROZEN"}:
        raise PolicyInvalidError("invalid policy status")
    required = policy["evaluation_contract"]["required_numeric_threshold_fields"]
    for profile_name in ("proof_only", "editorial"):
        profile = policy["profiles"].get(profile_name)
        if not isinstance(profile, Mapping):
            raise PolicyInvalidError(f"missing profile: {profile_name}")
        thresholds = profile.get("thresholds")
        if not isinstance(thresholds, Mapping):
            raise PolicyInvalidError(f"missing thresholds: {profile_name}")
        for field in required:
            if field not in thresholds:
                raise PolicyInvalidError(f"missing required numeric field: {profile_name}.{field}")
            value = thresholds[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise PolicyInvalidError(f"non-numeric threshold: {profile_name}.{field}")


def passing_metrics(policy: Mapping[str, Any], profile_name: str) -> dict[str, float]:
    t = policy["profiles"][profile_name]["thresholds"]
    return {
        "critical_false_pass_rate": t["critical_false_pass_rate_max"],
        "false_fail_rate": t["false_fail_rate_max"],
        "criterion_alignment_rate": t["criterion_alignment_rate_min"],
        "pairwise_alignment_rate": t["pairwise_alignment_rate_min"],
        "repeat_consistency_rate": t["repeat_consistency_rate_min"],
        "decisive_coverage_rate": t["decisive_coverage_rate_min"],
        "operational_error_rate": t["operational_error_rate_max"],
        "independent_story_families": float(t["minimum_independent_story_families"]),
        "cases_per_required_subgroup": float(t["minimum_cases_per_required_subgroup"]),
        "real_independent_story_families": float(t["minimum_real_independent_story_families"]),
        "real_case_fraction": t["minimum_real_case_fraction"],
        "synthetic_case_fraction": t["synthetic_case_fraction_max"],
    }

def evaluate_metrics(
    policy: Mapping[str, Any],
    profile_name: str,
    metrics: Mapping[str, float],
    *,
    hard_gate_failures: int = 0,
    scope_match: bool = True,
    action: str = "CERTIFICATION_EVALUATION",
    label_origins: tuple[str, ...] = ("adjudicated",),
    same_judge_generated_label: bool = False,
    pending_evidence: bool = False,
) -> str:
    validate_policy(policy)
    profiles = policy["profiles"]
    if profile_name not in profiles:
        return policy["evaluation_contract"]["unknown_profile"]
    if not scope_match:
        return policy["certificate_contract"]["scope_mismatch"]
    allowed = policy["certificate_contract"]["allowed_actions_by_profile"][profile_name]
    if action not in allowed:
        return "ACTION_NOT_ALLOWED"
    if hard_gate_failures:
        return "FAIL_HARD_GATE"
    if pending_evidence:
        return policy["policy_semantics"]["pending_or_missing_evidence_result"]
    forbidden = set(policy["label_eligibility"]["forbidden_as_certification_truth"])
    if same_judge_generated_label or any(origin in forbidden for origin in label_origins):
        return "INELIGIBLE_REFERENCE_LABEL"
    t = profiles[profile_name]["thresholds"]
    maxima = {
        "critical_false_pass_rate": "critical_false_pass_rate_max",
        "false_fail_rate": "false_fail_rate_max",
        "operational_error_rate": "operational_error_rate_max",
        "synthetic_case_fraction": "synthetic_case_fraction_max",
    }
    minima = {
        "criterion_alignment_rate": "criterion_alignment_rate_min",
        "pairwise_alignment_rate": "pairwise_alignment_rate_min",
        "repeat_consistency_rate": "repeat_consistency_rate_min",
        "decisive_coverage_rate": "decisive_coverage_rate_min",
        "independent_story_families": "minimum_independent_story_families",
        "cases_per_required_subgroup": "minimum_cases_per_required_subgroup",
        "real_independent_story_families": "minimum_real_independent_story_families",
        "real_case_fraction": "minimum_real_case_fraction",
    }
    for metric, threshold in maxima.items():
        if metric not in metrics:
            return "METRIC_MISSING_NO_DEFAULT"
        if metrics[metric] > t[threshold]:
            return f"FAIL_{metric.upper()}"
    for metric, threshold in minima.items():
        if metric not in metrics:
            return "METRIC_MISSING_NO_DEFAULT"
        if metrics[metric] < t[threshold]:
            return f"FAIL_{metric.upper()}"
    return "MEETS_PROPOSED_METRIC_GATE_NOT_CERTIFIED"


def activation_allowed(policy: Mapping[str, Any], *, approval_reference: str | None, certificate_status: str) -> bool:
    gate = policy["activation_gate"]
    return bool(
        policy["status"] == gate["approved_policy_status_required"]
        and policy["numeric_provenance"]["owner_approved"] is True
        and approval_reference
        and certificate_status in gate["certificate_status_required"]
    )

class JudgeCertificationPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = load_policy()

    def test_policy_identity_hash_and_proposed_state_are_frozen(self) -> None:
        validate_policy(self.policy)
        expected = HASH_PATH.read_text(encoding="utf-8").split()[0]
        actual = hashlib.sha256(POLICY_PATH.read_bytes()).hexdigest()
        self.assertEqual(expected, actual)
        self.assertEqual(self.policy["status"], "PROPOSED_NOT_APPROVED")
        self.assertFalse(self.policy["active"])
        self.assertEqual(self.policy["certification_effect"], "NOT_CERTIFIED")
        self.assertFalse(self.policy["numeric_provenance"]["owner_approved"])
        self.assertIsNone(self.policy["numeric_provenance"]["owner_approval_reference"])
        mutated = POLICY_PATH.read_bytes().replace(b'"active": false', b'"active": true', 1)
        self.assertNotEqual(expected, hashlib.sha256(mutated).hexdigest())

    def test_no_silent_numeric_defaults(self) -> None:
        validate_policy(self.policy)
        broken = copy.deepcopy(self.policy)
        del broken["profiles"]["editorial"]["thresholds"]["false_fail_rate_max"]
        with self.assertRaisesRegex(PolicyInvalidError, "missing required numeric field"):
            validate_policy(broken)
        metrics = passing_metrics(self.policy, "editorial")
        del metrics["criterion_alignment_rate"]
        self.assertEqual(evaluate_metrics(self.policy, "editorial", metrics), "METRIC_MISSING_NO_DEFAULT")
    def test_inaccurate_but_reproducible_judge_fails(self) -> None:
        metrics = passing_metrics(self.policy, "editorial")
        metrics["repeat_consistency_rate"] = 1.0
        metrics["critical_false_pass_rate"] = 0.05
        self.assertEqual(
            evaluate_metrics(self.policy, "editorial", metrics),
            "FAIL_CRITICAL_FALSE_PASS_RATE",
        )

    def test_all_abstain_cannot_pass_on_zero_false_pass(self) -> None:
        metrics = passing_metrics(self.policy, "editorial")
        metrics["critical_false_pass_rate"] = 0.0
        metrics["decisive_coverage_rate"] = 0.0
        metrics["repeat_consistency_rate"] = 1.0
        self.assertEqual(
            evaluate_metrics(self.policy, "editorial", metrics),
            "FAIL_DECISIVE_COVERAGE_RATE",
        )
        self.assertEqual(self.policy["policy_semantics"]["all_abstain_result"], "FAIL_COVERAGE")

    def test_hard_gate_and_pending_evidence_precede_score(self) -> None:
        metrics = passing_metrics(self.policy, "editorial")
        self.assertEqual(
            evaluate_metrics(self.policy, "editorial", metrics, hard_gate_failures=1),
            "FAIL_HARD_GATE",
        )
        self.assertEqual(
            evaluate_metrics(self.policy, "editorial", metrics, pending_evidence=True),
            "FAIL_CLOSED",
        )
    def test_out_of_scope_blocks_title_match(self) -> None:
        metrics = passing_metrics(self.policy, "editorial")
        self.assertEqual(
            evaluate_metrics(
                self.policy,
                "editorial",
                metrics,
                scope_match=False,
                action="TITLE_MATCH_JUDGMENT",
            ),
            "OUT_OF_SCOPE_BLOCK",
        )
        self.assertEqual(
            evaluate_metrics(
                self.policy,
                "proof_only",
                passing_metrics(self.policy, "proof_only"),
                action="TITLE_MATCH_JUDGMENT",
            ),
            "ACTION_NOT_ALLOWED",
        )

    def test_ai_proposed_or_same_judge_labels_cannot_certify(self) -> None:
        metrics = passing_metrics(self.policy, "editorial")
        self.assertEqual(
            evaluate_metrics(self.policy, "editorial", metrics, label_origins=("ai_proposed",)),
            "INELIGIBLE_REFERENCE_LABEL",
        )
        self.assertEqual(
            evaluate_metrics(self.policy, "editorial", metrics, same_judge_generated_label=True),
            "INELIGIBLE_REFERENCE_LABEL",
        )
    def test_profiles_separate_real_synthetic_and_subgroup_requirements(self) -> None:
        proof = self.policy["profiles"]["proof_only"]
        editorial = self.policy["profiles"]["editorial"]
        self.assertLess(
            editorial["thresholds"]["synthetic_case_fraction_max"],
            proof["thresholds"]["synthetic_case_fraction_max"],
        )
        self.assertGreater(
            editorial["thresholds"]["minimum_real_independent_story_families"],
            proof["thresholds"]["minimum_real_independent_story_families"],
        )
        self.assertIn("station_role", editorial["subgroup_requirements"]["dimensions"])
        coverage = self.policy["real_synthetic_coverage"]
        self.assertTrue(coverage["separate_denominators_required"])
        self.assertFalse(coverage["synthetic_mechanics_can_satisfy_live_accuracy"])
        self.assertTrue(coverage["no_current_profile_live_eligible_from_fixture_only_evidence"])

    def test_audit_renewal_expiry_drift_and_workload_are_scope_specific(self) -> None:
        for profile_name in ("proof_only", "editorial"):
            profile = self.policy["profiles"][profile_name]
            audit = profile["audit_renewal_expiry"]
            for key in (
                "minimum_random_sample_rate",
                "minimum_random_sample_decisions",
                "renewal_interval_days",
                "max_decisions_between_renewal",
                "certificate_expiry_days",
                "human_review_budget_minutes",
            ):
                self.assertIsInstance(audit[key], (int, float))
                self.assertGreater(audit[key], 0)
            self.assertEqual(audit["risk_queue_review_fraction"], 1.0)
            self.assertIn("critical_false_pass_count_pause_at", profile["drift_thresholds"])
            self.assertEqual(profile["drift_thresholds"]["source_hash_change"], "OUTDATED")
        self.assertNotEqual(
            self.policy["profiles"]["proof_only"]["audit_renewal_expiry"]["renewal_interval_days"],
            self.policy["profiles"]["editorial"]["audit_renewal_expiry"]["renewal_interval_days"],
        )
        self.assertFalse(self.policy["audit_sampling_contract"]["convenient_replacement_allowed"])
        self.assertEqual(
            self.policy["audit_sampling_contract"]["missing_human_response"],
            "PENDING_NOT_APPROVED",
        )
        self.assertTrue(self.policy["workload_guardrails"]["workload_savings_cannot_override_quality_or_coverage"])

    def test_benchmark_reuse_refresh_preserves_independent_families(self) -> None:
        rules = self.policy["benchmark_reuse_refresh"]
        self.assertTrue(rules["story_family_is_independence_unit"])
        self.assertFalse(rules["synthetic_descendants_add_independent_family"])
        self.assertFalse(rules["multilocale_revision_same_story_adds_independent_family"])
        self.assertEqual(rules["max_adaptive_reuse_after_judge_or_policy_change"], 0)
        self.assertTrue(rules["hidden_label_exposure_requires_family_retirement"])
        for profile_name in ("proof_only", "editorial"):
            refresh = self.policy["profiles"][profile_name]["benchmark_refresh"]
            self.assertGreater(refresh["minimum_fresh_independent_family_fraction_per_renewal"], 0)
            self.assertGreater(refresh["exposed_family_fraction_refresh_at"], 0)
    def test_numeric_policy_never_silently_becomes_approved_or_active(self) -> None:
        self.assertFalse(
            activation_allowed(
                self.policy,
                approval_reference="owner:invented-reference-must-not-help",
                certificate_status="CERTIFIED",
            )
        )
        forged = copy.deepcopy(self.policy)
        forged["status"] = "APPROVED_FROZEN"
        forged["numeric_provenance"]["owner_approved"] = True
        self.assertFalse(activation_allowed(forged, approval_reference=None, certificate_status="CERTIFIED"))
        self.assertTrue(self.policy["activation_gate"]["approval_reference_required"])
        self.assertTrue(self.policy["activation_gate"]["policy_proposal_cannot_activate"])
        self.assertTrue(self.policy["activation_gate"]["certificate_cannot_self_activate"])

    def test_good_fixture_metrics_only_meet_proposed_gate_not_certification(self) -> None:
        for profile_name in ("proof_only", "editorial"):
            metrics = passing_metrics(self.policy, profile_name)
            action = self.policy["certificate_contract"]["allowed_actions_by_profile"][profile_name][0]
            self.assertEqual(
                evaluate_metrics(self.policy, profile_name, metrics, action=action),
                "MEETS_PROPOSED_METRIC_GATE_NOT_CERTIFIED",
            )
        self.assertFalse(self.policy["numeric_provenance"]["usable_for_live_certification"])


if __name__ == "__main__":
    unittest.main()
