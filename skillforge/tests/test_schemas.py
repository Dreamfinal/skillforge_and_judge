import copy
import json
import unittest
from pathlib import Path

from skillforge.schemas import (
    SCHEMA_NAMES,
    SchemaValidationError,
    load_schema,
    schema_path,
    validate_record,
)


FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "schemas"
VALID_FIXTURES = FIXTURE_DIR / "valid-schema-records.json"
INVALID_FIXTURES = FIXTURE_DIR / "invalid-schema-records.json"


def _load_fixture_rows(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class SchemaContractTests(unittest.TestCase):
    def test_declares_core_and_judge_evidence_schema_families(self):
        self.assertEqual(len(SCHEMA_NAMES), 22)
        self.assertEqual(len(set(SCHEMA_NAMES)), len(SCHEMA_NAMES))
        for required in (
            "case-record.v1",
            "capture-policy.v1",
            "promotion-policy.v1",
            "reference-label.v1",
            "verification-record.v1",
            "perturbation-provenance.v1",
            "exposure-record.v1",
            "audit-selection.v1",
            "audit-result.v1",
        ):
            self.assertIn(required, SCHEMA_NAMES)

    def test_each_schema_has_required_envelope_identity_and_source_fields(self):
        required_envelope = {
            "schema_version",
            "created_at",
            "source_id",
            "source_version",
            "source_sha256",
            "status",
        }
        for name in SCHEMA_NAMES:
            with self.subTest(schema=name):
                contract = load_schema(name)
                self.assertEqual(contract["schema_name"], name)
                self.assertEqual(contract["contract_version"], 1)
                self.assertFalse(contract["allow_extra_fields"])
                self.assertTrue(required_envelope <= set(contract["required_fields"]))
                self.assertTrue(set(contract["identity_fields"]) <= set(contract["required_fields"]))
                self.assertEqual(contract["fields"]["schema_version"]["const"], name)
                self.assertTrue(schema_path(name).is_file())

    def test_valid_fixtures_cover_every_schema_and_validate(self):
        rows = _load_fixture_rows(VALID_FIXTURES)
        covered = {row["schema"] for row in rows}
        self.assertEqual(covered, set(SCHEMA_NAMES))
        for row in rows:
            with self.subTest(fixture=row["fixture"]):
                validate_record(row["schema"], row["record"])

    def test_invalid_fixtures_cover_every_schema_and_are_rejected(self):
        rows = _load_fixture_rows(INVALID_FIXTURES)
        covered = {row["schema"] for row in rows}
        self.assertEqual(covered, set(SCHEMA_NAMES))
        for row in rows:
            with self.subTest(fixture=row["fixture"]):
                with self.assertRaises(SchemaValidationError):
                    validate_record(row["schema"], row["record"])

    def test_missing_common_and_identity_fields_are_rejected_for_each_schema(self):
        rows = _load_fixture_rows(VALID_FIXTURES)
        first_by_schema = {}
        for row in rows:
            first_by_schema.setdefault(row["schema"], row["record"])
        for name, record in first_by_schema.items():
            contract = load_schema(name)
            fields = [
                "schema_version",
                "created_at",
                "source_id",
                "source_version",
                "source_sha256",
                "status",
                *contract["identity_fields"],
            ]
            for field in fields:
                with self.subTest(schema=name, missing=field):
                    mutated = copy.deepcopy(record)
                    mutated.pop(field)
                    with self.assertRaises(SchemaValidationError):
                        validate_record(name, mutated)

    def test_reference_label_origin_does_not_grant_or_require_approval(self):
        rows = _load_fixture_rows(VALID_FIXTURES)
        by_fixture = {row["fixture"]: row["record"] for row in rows}
        ai = by_fixture["reference-label.ai-proposed-with-approval.valid"]
        deterministic = by_fixture["reference-label.deterministic-verified.valid"]
        validate_record("reference-label.v1", ai)
        validate_record("reference-label.v1", deterministic)
        self.assertEqual(ai["label_origin"], "ai_proposed")
        self.assertEqual(ai["approved_by"], "owner")
        self.assertEqual(ai["benchmark_eligibility"], "development_only")
        self.assertEqual(deterministic["label_origin"], "deterministic_verified")
        self.assertNotIn("approved_by", deterministic)
        self.assertEqual(deterministic["benchmark_eligibility"], "certification_eligible")

    def test_reference_label_certification_requires_non_model_verification(self):
        rows = _load_fixture_rows(VALID_FIXTURES)
        proposed = next(row["record"] for row in rows if row["fixture"] == "reference-label.v1.valid")
        promoted = copy.deepcopy(proposed)
        promoted["benchmark_eligibility"] = "certification_eligible"
        with self.assertRaisesRegex(SchemaValidationError, "externally verified"):
            validate_record("reference-label.v1", promoted)

    def test_unknown_fields_and_wrong_schema_version_are_rejected(self):
        row = _load_fixture_rows(VALID_FIXTURES)[0]
        extra = copy.deepcopy(row["record"])
        extra["fabricated_truth"] = True
        with self.assertRaises(SchemaValidationError):
            validate_record(row["schema"], extra)
        wrong_version = copy.deepcopy(row["record"])
        wrong_version["schema_version"] = "case-record.v2"
        with self.assertRaises(SchemaValidationError):
            validate_record(row["schema"], wrong_version)

    def test_unknown_lineage_hash_is_explicitly_allowed_not_inferred(self):
        rows = _load_fixture_rows(VALID_FIXTURES)
        case = copy.deepcopy(next(row["record"] for row in rows if row["schema"] == "case-record.v1"))
        case["producer_overlay_version"] = "unknown"
        case["producer_overlay_sha256"] = "unknown"
        case["version_confidence"] = "partial"
        validate_record("case-record.v1", case)

    def test_required_safety_negative_fixtures_are_present(self):
        names = {row["fixture"] for row in _load_fixture_rows(INVALID_FIXTURES)}
        expected = {
            "candidate.self-score.invalid",
            "match.judge-coin-transfer.invalid",
            "season.no-incumbent-title.invalid",
            "capture.model-call.invalid",
            "promotion.auto-manual-bypass.invalid",
            "reference-label.ai-proposed-certification.invalid",
            "reference-label.deterministic-with-model-proof.invalid",
            "exposure.hidden-after-exposure.invalid",
            "audit-selection.ai-visible.invalid",
            "audit-result.ai-before-lock.invalid",
        }
        self.assertTrue(expected <= names)


if __name__ == "__main__":
    unittest.main()
