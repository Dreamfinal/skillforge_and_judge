import os
import random
import socket
import subprocess
import sys
import unittest
import uuid
from unittest import mock

from skillforge import identifiers


class IdentifierTests(unittest.TestCase):
    def test_declares_all_required_identifier_families(self):
        self.assertEqual(
            identifiers.IDENTIFIER_FAMILIES,
            (
                "pipeline_run_id",
                "stage_attempt_id",
                "unit_id",
                "case_id",
                "capsule_id",
                "arena_pack_id",
                "season_id",
                "candidate_id",
                "champion_id",
                "judge_release_id",
                "constitution_id",
                "calibration_release_id",
                "attribution_id",
                "boss_review_id",
                "control_action_id",
            ),
        )

    def test_same_identity_is_deterministic_and_mapping_order_is_irrelevant(self):
        first = identifiers.generate_identifier("case_id", run="run-1", ordinal=7)
        second = identifiers.generate_identifier("case_id", ordinal=7, run="run-1")
        self.assertEqual(first, second)
        self.assertEqual(identifiers.validate_identifier(first, "case_id"), first)

    def test_distinct_fixture_identity_is_distinct(self):
        baseline = identifiers.generate_identifier("case_id", run="run-1", ordinal=7)
        changed_value = identifiers.generate_identifier("case_id", run="run-1", ordinal=8)
        changed_label = identifiers.generate_identifier("case_id", source="run-1", ordinal=7)
        self.assertEqual(len({baseline, changed_value, changed_label}), 3)

    def test_identifier_family_namespace_is_distinct_for_same_components(self):
        generated = {
            identifiers.generate_identifier(family, source="fixture", ordinal=1)
            for family in identifiers.IDENTIFIER_FAMILIES
        }
        self.assertEqual(len(generated), len(identifiers.IDENTIFIER_FAMILIES))
        for identifier in generated:
            self.assertIn(identifiers.identifier_family(identifier), identifiers.IDENTIFIER_FAMILIES)

    def test_family_specific_builders_match_generic_generator(self):
        for family in identifiers.IDENTIFIER_FAMILIES:
            with self.subTest(family=family):
                builder = getattr(identifiers, f"make_{family}")
                expected = identifiers.generate_identifier(family, source="fixture", ordinal=2)
                self.assertEqual(builder(source="fixture", ordinal=2), expected)

    def test_invalid_or_missing_identity_components_are_rejected(self):
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.generate_identifier("case_id")
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.generate_identifier("case_id", source="   ")
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.generate_identifier("case_id", source=True)
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.generate_identifier("case_id", source=1.5)
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.generate_identifier("not_a_family", source="fixture")
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.generate_identifier(None, source="fixture")  # type: ignore[arg-type]

    def test_identifier_validation_rejects_wrong_family_and_tampering(self):
        case_id = identifiers.make_case_id(source="fixture")
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.validate_identifier(case_id, "capsule_id")
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.validate_identifier(case_id[:-1] + "Z", "case_id")
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.validate_identifier("case_id_without_digest", "case_id")

    def test_work_unit_identity_requires_exact_contract_components(self):
        pipeline_run_id = identifiers.make_pipeline_run_id(source_run="run-42")
        stage_attempt_id = identifiers.make_stage_attempt_id(
            pipeline_run=pipeline_run_id,
            station="06",
            attempt=1,
        )
        unit_id = identifiers.make_unit_id(source_unit="variant-en")

        key = identifiers.work_unit_identity_key(
            pipeline_run_id=pipeline_run_id,
            station_id="06",
            stage_attempt_id=stage_attempt_id,
            unit_id=unit_id,
        )
        self.assertEqual(key, (pipeline_run_id, "06", stage_attempt_id, unit_id))

        with self.assertRaises(identifiers.IdentifierError):
            identifiers.work_unit_identity_key(
                pipeline_run_id=pipeline_run_id,
                station_id=" ",
                stage_attempt_id=stage_attempt_id,
                unit_id=unit_id,
            )
        with self.assertRaises(identifiers.IdentifierError):
            identifiers.work_unit_identity_key(
                pipeline_run_id=pipeline_run_id,
                station_id="06",
                stage_attempt_id=identifiers.make_case_id(source="wrong-family"),
                unit_id=unit_id,
            )
        with self.assertRaises(TypeError):
            identifiers.work_unit_identity_key(  # type: ignore[call-arg]
                pipeline_run_id=pipeline_run_id,
                station_id="06",
                stage_attempt_id=stage_attempt_id,
            )

    def test_determinism_is_stable_across_process_hash_seeds(self):
        script = (
            "from skillforge.identifiers import generate_identifier; "
            "print(generate_identifier('candidate_id', source='fixture', ordinal=9))"
        )
        outputs = []
        for seed in ("1", "987654"):
            env = os.environ.copy()
            env["PYTHONHASHSEED"] = seed
            outputs.append(
                subprocess.check_output(
                    [sys.executable, "-c", script],
                    cwd=os.getcwd(),
                    env=env,
                    text=True,
                ).strip()
            )
        self.assertEqual(outputs[0], outputs[1])

    def test_identifier_operations_do_not_use_io_network_process_or_randomness(self):
        blocked = AssertionError("identifier operation attempted external or random access")
        with (
            mock.patch("builtins.open", side_effect=blocked),
            mock.patch.object(socket, "socket", side_effect=blocked),
            mock.patch.object(subprocess, "Popen", side_effect=blocked),
            mock.patch.object(random, "getrandbits", side_effect=blocked),
            mock.patch.object(uuid, "uuid4", side_effect=blocked),
        ):
            identifier = identifiers.make_control_action_id(source="fixture", ordinal=3)
            self.assertEqual(
                identifiers.validate_identifier(identifier, "control_action_id"),
                identifier,
            )


if __name__ == "__main__":
    unittest.main()
