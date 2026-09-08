from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from skillforge.jsonl import DuplicateKeyError
from skillforge.judges.verification import (
    DeterministicLabelVerifier,
    PerturbationManifestError,
    ReferenceLabelLedger,
    VerificationHistoryError,
    VerificationLedger,
    load_perturbation_manifest,
    summarize_coverage,
)
from skillforge.schemas.validator import SchemaValidationError, validate_record


REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_ROOT = REPO_ROOT / "skillforge" / "tests" / "fixtures" / "judge_verification"
MANIFEST_PATH = FIXTURE_ROOT / "perturbation_manifest.v1.json"
CAPABILITY_MAP_PATH = REPO_ROOT / "skillforge" / "judges" / "config" / "capability-map.json"
SOURCE_PATH = FIXTURE_ROOT / "source_a4.txt"
ORIGINAL_PATH = FIXTURE_ROOT / "original_a4.txt"
MUTATED_PATH = FIXTURE_ROOT / "mutated_a4.txt"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class LabelVerificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.verifier = DeterministicLabelVerifier(CAPABILITY_MAP_PATH)
        self.source_sha = _sha256(SOURCE_PATH)
        self.original_sha = _sha256(ORIGINAL_PATH)
        self.mutated_sha = _sha256(MUTATED_PATH)

    def _label(
        self,
        *,
        label_id: str = "fixture-a4-label",
        version: int = 1,
        created_at: str = "2026-09-08T10:00:00Z",
        artifact_sha256: str | None = None,
        synthetic: bool = True,
        origin: str = "deterministic_verified",
        verification_status: str = "verified",
        verification_method: str | None = None,
        benchmark_eligibility: str = "development_only",
        model_provenance: list[str] | None = None,
        include_verifier: bool = True,
    ) -> dict[str, object]:
        method = verification_method or (
            f"deterministic:{self.verifier.verifier_id}:{self.verifier.verifier_version}"
        )
        record: dict[str, object] = {
            "schema_version": "reference-label.v1",
            "created_at": created_at,
            "source_id": "fixture-company-source",
            "source_version": "fixture-v1",
            "source_sha256": self.source_sha,
            "status": "fixture_reference_label",
            "label_id": label_id,
            "label_version": version,
            "artifact_sha256": artifact_sha256 or self.mutated_sha,
            "story_family": "fixture-company-news-a4",
            "criterion_scope": ["A4"],
            "expected_result": "numeric_mismatch",
            "evidence_refs": [f"source-sha256:{self.source_sha}"],
            "verification_method": method,
            "verification_status": verification_status,
            "label_origin": origin,
            "dependency_provenance": [
                f"capability-map-sha256:{self.verifier.criterion_contract_sha256}"
            ],
            "model_provenance": model_provenance or [],
            "benchmark_eligibility": benchmark_eligibility,
            "synthetic": synthetic,
            "warnings": [],
            "limitations": [],
        }
        if include_verifier:
            record.update(
                {
                    "verifier_id": self.verifier.verifier_id,
                    "verifier_version": self.verifier.verifier_version,
                    "verifier_sha256": self.verifier.code_sha256,
                }
            )
        return record

    def test_manifest_separates_real_and_synthetic_coverage_and_seals_exact_diff(self) -> None:
        manifest = load_perturbation_manifest(MANIFEST_PATH)
        self.assertEqual(manifest["coverage"], {"real": 0, "synthetic": 5})
        self.assertTrue(all(entry["synthetic"] for entry in manifest["entries"]))
        self.assertTrue(all(entry["scope"] == "criterion_specific" for entry in manifest["entries"]))
        self.assertTrue(all(len(entry["exact_diff_sha256"]) == 64 for entry in manifest["entries"]))

    def test_numeric_mutation_is_verified_against_exact_source_and_stays_criterion_scoped(self) -> None:
        outcome = self.verifier.verify_manifest_entry(MANIFEST_PATH, "a4-numeric-change")
        self.assertEqual(outcome.verification_status, "verified")
        self.assertEqual(outcome.outcome_code, "numeric_source_mismatch")
        self.assertTrue(outcome.content_defect)
        self.assertEqual(outcome.criterion_scope, ("A4",))
        self.assertNotIn("article", {scope.lower() for scope in outcome.criterion_scope})
        self.assertIn(f"source-sha256:{self.source_sha}", outcome.evidence_refs)

    def test_unchanged_and_meaning_preserving_controls_are_not_false_rejections(self) -> None:
        unchanged = self.verifier.verify_manifest_entry(MANIFEST_PATH, "a4-unchanged-control")
        whitespace = self.verifier.verify_manifest_entry(MANIFEST_PATH, "a4-whitespace-control")
        self.assertEqual((unchanged.verification_status, unchanged.content_defect), ("verified", False))
        self.assertEqual(unchanged.outcome_code, "control_preserved")
        self.assertEqual((whitespace.verification_status, whitespace.content_defect), ("verified", False))
        self.assertEqual(whitespace.outcome_code, "meaning_preserved")

    def test_unsupported_original_is_rejected_and_ambiguous_mutation_is_undetermined(self) -> None:
        unsupported = self.verifier.verify_manifest_entry(MANIFEST_PATH, "a4-unsupported-original")
        ambiguous = self.verifier.verify_manifest_entry(MANIFEST_PATH, "a4-ambiguous-mutation")
        self.assertEqual((unsupported.verification_status, unsupported.outcome_code), ("rejected", "unsupported_original"))
        self.assertFalse(unsupported.content_defect)
        self.assertEqual((ambiguous.verification_status, ambiguous.outcome_code), ("undetermined", "ambiguous_mutation"))
        self.assertFalse(ambiguous.content_defect)

    def test_access_failure_is_operational_error_not_content_defect(self) -> None:
        def fail_loader(_: Path) -> bytes:
            raise OSError("fixture access unavailable")

        outcome = self.verifier.verify_manifest_entry(
            MANIFEST_PATH,
            "a4-numeric-change",
            loader=fail_loader,
        )
        self.assertEqual(outcome.verification_status, "undetermined")
        self.assertEqual(outcome.outcome_code, "operational_error")
        self.assertFalse(outcome.content_defect)

    def test_unsupported_criterion_is_rejected_without_creating_a_quality_verdict(self) -> None:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["entries"][0]["targeted_criterion"] = "HC-IMAGE-QUALITY"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for source in FIXTURE_ROOT.glob("*.txt"):
                (root / source.name).write_bytes(source.read_bytes())
            candidate = root / "manifest.json"
            candidate.write_text(json.dumps(manifest), encoding="utf-8")
            outcome = self.verifier.verify_manifest_entry(candidate, "a4-numeric-change")
        self.assertEqual(outcome.verification_status, "rejected")
        self.assertEqual(outcome.outcome_code, "unsupported_criterion")
        self.assertFalse(outcome.content_defect)
        self.assertEqual(outcome.criterion_scope, ("HC-IMAGE-QUALITY",))

    def test_manifest_rejects_article_wide_target_and_coverage_forgery(self) -> None:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["entries"][0]["targeted_criterion"] = "article-wide"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(PerturbationManifestError, "targeted criterion must be narrow"):
                load_perturbation_manifest(path)
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["coverage"] = {"real": 5, "synthetic": 0}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(PerturbationManifestError, "coverage mismatch"):
                load_perturbation_manifest(path)

    def test_verified_reference_label_requires_versioned_verifier_provenance(self) -> None:
        record = self._label(include_verifier=False)
        with self.assertRaisesRegex(SchemaValidationError, "requires verifier_id"):
            validate_record("reference-label.v1", record)

    def test_unresolved_downstream_feedback_remains_claim_not_verified_truth(self) -> None:
        record = self._label(
            origin="owner_confirmed",
            verification_method="claim:downstream-feedback",
            verification_status="verified",
        )
        with self.assertRaisesRegex(SchemaValidationError, "unresolved claim provenance"):
            validate_record("reference-label.v1", record)

    def test_candidate_self_label_and_model_majority_alone_cannot_certify(self) -> None:
        for method in ("candidate:self", "majority:model-vote"):
            with self.subTest(method=method):
                record = self._label(
                    origin="ai_proposed",
                    verification_method=method,
                    benchmark_eligibility="certification_eligible",
                )
                with self.assertRaisesRegex(SchemaValidationError, "cannot certify"):
                    validate_record("reference-label.v1", record)

    def test_label_origin_is_provenance_not_certification_authority(self) -> None:
        owner_claim = self._label(
            origin="owner_confirmed",
            verification_status="proposed",
            verification_method="claim:owner-feedback",
            benchmark_eligibility="certification_eligible",
            include_verifier=False,
        )
        with self.assertRaisesRegex(SchemaValidationError, "externally verified"):
            validate_record("reference-label.v1", owner_claim)

        externally_verified_ai_proposal = self._label(
            origin="ai_proposed",
            verification_method="external:independent-review",
            benchmark_eligibility="certification_eligible",
            model_provenance=["proposal-model"],
        )
        validate_record("reference-label.v1", externally_verified_ai_proposal)
        self.assertEqual(externally_verified_ai_proposal["label_origin"], "ai_proposed")

    def test_reference_label_validator_rejects_article_wide_scope(self) -> None:
        record = self._label()
        record["criterion_scope"] = ["article-wide"]
        with self.assertRaisesRegex(SchemaValidationError, "article-wide verdict"):
            validate_record("reference-label.v1", record)

    def test_operational_outcome_builds_valid_appendable_verification_record_without_defect(self) -> None:
        def fail_loader(_: Path) -> bytes:
            raise OSError("network-like access failure")

        outcome = self.verifier.verify_manifest_entry(
            MANIFEST_PATH,
            "a4-numeric-change",
            loader=fail_loader,
        )
        record = self.verifier.build_verification_record(
            outcome=outcome,
            verification_id="verify-a4-operational-1",
            label_id="fixture-a4-label",
            label_version=1,
            artifact_sha256=self.mutated_sha,
            source_id="fixture-company-source",
            source_version="fixture-v1",
            source_sha256=self.source_sha,
            created_at="2026-09-08T10:01:00Z",
            synthetic=True,
        )
        validate_record("verification-record.v1", record)
        self.assertEqual(record["verification_status"], "undetermined")
        self.assertFalse(record["content_defect"])
        self.assertEqual(record["criterion_scope"], ["A4"])

    def test_deterministic_verification_record_requires_concrete_verifier_hash(self) -> None:
        outcome = self.verifier.verify_manifest_entry(MANIFEST_PATH, "a4-numeric-change")
        record = self.verifier.build_verification_record(
            outcome=outcome,
            verification_id="verify-a4-hash-guard",
            label_id="fixture-a4-label",
            label_version=1,
            artifact_sha256=self.mutated_sha,
            source_id="fixture-company-source",
            source_version="fixture-v1",
            source_sha256=self.source_sha,
            created_at="2026-09-08T10:01:30Z",
            synthetic=True,
        )
        record["verifier_sha256"] = "unknown"
        with self.assertRaisesRegex(SchemaValidationError, "concrete verifier_sha256"):
            validate_record("verification-record.v1", record)

    def test_verification_ledger_is_append_only_and_duplicate_id_does_not_rewrite(self) -> None:
        outcome = self.verifier.verify_manifest_entry(MANIFEST_PATH, "a4-numeric-change")
        record = self.verifier.build_verification_record(
            outcome=outcome,
            verification_id="verify-a4-1",
            label_id="fixture-a4-label",
            label_version=1,
            artifact_sha256=self.mutated_sha,
            source_id="fixture-company-source",
            source_version="fixture-v1",
            source_sha256=self.source_sha,
            created_at="2026-09-08T10:02:00Z",
            synthetic=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "verification.jsonl"
            ledger = VerificationLedger(path)
            ledger.append(record)
            before = path.read_bytes()
            with self.assertRaises(DuplicateKeyError):
                ledger.append(record)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(ledger.records(), (record,))

    def test_reference_label_amendment_appends_v2_without_rewriting_v1(self) -> None:
        v1 = self._label(created_at="2026-09-08T10:03:00Z")
        v2 = self._label(
            version=2,
            created_at="2026-09-08T10:04:00Z",
            origin="adjudicated",
            verification_status="adjudicated",
            verification_method="human:independent-adjudication",
        )
        v2["expected_result"] = "amended_local_result"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "label.jsonl"
            ledger = ReferenceLabelLedger(path)
            ledger.append(v1)
            first_bytes = path.read_bytes()
            ledger.append(v2)
            self.assertTrue(path.read_bytes().startswith(first_bytes))
            self.assertEqual(ledger.records(), (v1, v2))
            invalid_v4 = copy.deepcopy(v2)
            invalid_v4["label_version"] = 4
            invalid_v4["created_at"] = "2026-09-08T10:05:00Z"
            before = path.read_bytes()
            with self.assertRaisesRegex(VerificationHistoryError, "expected label_version 3"):
                ledger.append(invalid_v4)
            self.assertEqual(path.read_bytes(), before)

    def test_real_and_synthetic_coverage_remain_separate_and_do_not_imply_accuracy(self) -> None:
        real = self._label(
            label_id="real-proposed",
            artifact_sha256=self.original_sha,
            synthetic=False,
            origin="ai_proposed",
            verification_status="proposed",
            verification_method="model:proposal-only",
            benchmark_eligibility="development_only",
            model_provenance=["proposal-model"],
            include_verifier=False,
        )
        synthetic = self._label(label_id="synthetic-verified")
        coverage = summarize_coverage([real, synthetic])
        self.assertEqual(coverage["real"], {
            "total": 1,
            "verified": 0,
            "rejected": 0,
            "undetermined": 0,
            "proposed": 1,
            "adjudicated": 0,
        })
        self.assertEqual(coverage["synthetic"]["total"], 1)
        self.assertEqual(coverage["synthetic"]["verified"], 1)

    def test_perturbation_provenance_schema_binds_exact_diff_and_narrow_scope(self) -> None:
        manifest = load_perturbation_manifest(MANIFEST_PATH)
        entry = manifest["entries"][0]
        record = {
            "schema_version": "perturbation-provenance.v1",
            "created_at": "2026-09-08T10:06:00Z",
            "source_id": "fixture-company-source",
            "source_version": "fixture-v1",
            "source_sha256": self.source_sha,
            "status": "fixture_perturbation",
            "perturbation_id": entry["perturbation_id"],
            "story_family": entry["story_family"],
            "parent_artifact_sha256": self.original_sha,
            "modified_artifact_sha256": self.mutated_sha,
            "exact_diff": entry["exact_diff"],
            "exact_diff_sha256": entry["exact_diff_sha256"],
            "scope": entry["scope"],
            "transformation": entry["transformation"],
            "seed": entry["seed"],
            "targeted_criterion": entry["targeted_criterion"],
            "expected_local_effect": entry["expected_local_effect"],
            "verifier_result": "verified",
            "synthetic": True,
            "control_kind": entry["control_kind"],
            "warnings": [],
            "limitations": [],
        }
        validate_record("perturbation-provenance.v1", record)
        broad = copy.deepcopy(record)
        broad["targeted_criterion"] = "publication"
        with self.assertRaisesRegex(SchemaValidationError, "one criterion"):
            validate_record("perturbation-provenance.v1", broad)
        bad_diff = copy.deepcopy(record)
        bad_diff["exact_diff"]["new_hex"] = "00"
        with self.assertRaisesRegex(SchemaValidationError, "does not match exact_diff"):
            validate_record("perturbation-provenance.v1", bad_diff)


if __name__ == "__main__":
    unittest.main()
