import json
import unittest
from pathlib import Path

from skillforge import identifiers


FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "runner_compatibility"
    / "requirements.v1.json"
)


class RunnerCompatibilityRequirementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.requirements = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.scenarios = {item["id"]: item for item in cls.requirements["scenarios"]}

    def test_manifest_is_semantic_only_until_provider_contract_is_versioned(self):
        self.assertEqual(self.requirements["status"], "semantic_requirements_only")
        self.assertEqual(
            self.requirements["provider_contract_status"],
            "pending_versioned_polling_contract",
        )
        self.assertFalse(self.requirements["wire_field_names_defined"])

    def test_required_cross_architecture_scenarios_are_present(self):
        required = {
            "legacy_sequential_baseline",
            "concurrent_jobs_same_runner_scope",
            "partial_out_of_order_evidence",
            "duplicate_durable_event",
            "missing_event_gap",
            "fusion_join_binding",
            "output_exists_qc_pending",
            "parallel_elapsed_not_additive",
            "execution_mode_comparability",
            "judge_pending_failed_missing",
        }
        self.assertTrue(required.issubset(self.scenarios))
        self.assertEqual(len(self.scenarios), len(self.requirements["scenarios"]))

    def test_concurrent_stage_attempts_have_distinct_work_unit_keys(self):
        pipeline_run_id = identifiers.make_pipeline_run_id(source_scope="runner-scope")
        unit_id = identifiers.make_unit_id(source_unit="job-7-th")
        attempts = [
            identifiers.make_stage_attempt_id(
                pipeline_run=pipeline_run_id,
                station="06",
                attempt=ordinal,
            )
            for ordinal in (1, 2)
        ]
        keys = {
            identifiers.work_unit_identity_key(
                pipeline_run_id=pipeline_run_id,
                station_id="06",
                stage_attempt_id=attempt_id,
                unit_id=unit_id,
            )
            for attempt_id in attempts
        }
        self.assertEqual(len(keys), 2)

    def test_semantic_unit_variants_can_be_distinguished_without_wire_schema(self):
        variants = {
            identifiers.make_unit_id(
                source_job="job-7",
                market=market,
                locale=locale,
                revision=revision,
                attempt=attempt,
            )
            for market, locale, revision, attempt in (
                ("TH", "th-TH", 1, 1),
                ("TH", "th-TH", 2, 1),
                ("US", "en-US", 1, 1),
                ("TH", "th-TH", 1, 2),
            )
        }
        self.assertEqual(len(variants), 4)


if __name__ == "__main__":
    unittest.main()
