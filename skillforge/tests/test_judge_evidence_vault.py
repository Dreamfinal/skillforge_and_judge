from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from typing import Any

from skillforge.judges.datasets import (
    DatasetEligibilityError,
    DatasetIntegrityError,
    JudgeDatasetStore,
)
from skillforge.judges.vault import (
    EvidenceHashMismatchError,
    EvidenceMissingError,
    EvidenceVaultError,
    JudgeEvidenceVault,
    ReceiptIntegrityError,
)
from skillforge.judges.verification.verifier import (
    DeterministicLabelVerifier,
    VerificationOutcome,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
CAPABILITY_MAP_PATH = REPO_ROOT / "skillforge" / "judges" / "config" / "capability-map.json"
CORPUS_SHA256 = hashlib.sha256(b"fixture calibration corpus").hexdigest()


class JudgeEvidenceVaultTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.tempdir.name)
        self.source_root = self.workspace / "source"
        self.source_root.mkdir()
        self.vault = JudgeEvidenceVault(self.workspace / "judge-vault", chunk_size=7)
        self.datasets = JudgeDatasetStore(self.vault)
        self.verifier = DeterministicLabelVerifier(CAPABILITY_MAP_PATH)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def _source(self, name: str, payload: bytes) -> Path:
        path = self.source_root / name
        path.write_bytes(payload)
        return path

    def _verification_record(
        self,
        artifact_sha256: str,
        *,
        label_id: str,
        synthetic: bool,
    ) -> dict[str, object]:
        outcome = VerificationOutcome(
            verification_status="verified",
            outcome_code="fixture_exact_source_verified",
            content_defect=False,
            criterion_scope=("A4",),
            expected_local_effect="fixture-only exact source binding",
            evidence_refs=("fixture:exact-source",),
            limitations=("synthetic mechanics only",),
        )
        return self.verifier.build_verification_record(
            outcome=outcome,
            verification_id=f"verify-{label_id}",
            label_id=label_id,
            label_version=1,
            artifact_sha256=artifact_sha256,
            source_id="fixture-source",
            source_version="fixture-v1",
            source_sha256=artifact_sha256,
            created_at="2026-09-08T16:00:00Z",
            synthetic=synthetic,
        )

    def _eligibility(
        self,
        artifact_sha256: str,
        *,
        label_id: str = "label-fixture",
        benchmark_eligibility: str = "development_only",
        synthetic: bool = True,
        with_proof: bool = False,
    ) -> dict[str, object]:
        value: dict[str, object] = {
            "benchmark_eligibility": benchmark_eligibility,
            "verification_status": "verified",
            "verification_method": "deterministic:sf-j5-t05.v1",
            "label_origin": "deterministic_verified",
            "label_id": label_id,
            "label_version": 1,
            "story_family": f"family-{label_id}",
            "source_sha256": artifact_sha256,
            "criterion_scope": ["A4"],
            "synthetic": synthetic,
        }
        if with_proof:
            value["verification_record"] = self._verification_record(
                artifact_sha256,
                label_id=label_id,
                synthetic=synthetic,
            )
        return value

    def _materialize(
        self,
        *,
        dataset_id: str,
        case_id: str,
        payload: bytes,
        benchmark_eligibility: str = "development_only",
        with_proof: bool = False,
        synthetic: bool = True,
    ) -> tuple[Path, dict[str, Any]]:
        source = self._source(f"{dataset_id}-{case_id}.bin", payload)
        digest = hashlib.sha256(payload).hexdigest()
        receipt = self.vault.materialize_file(
            source,
            expected_sha256=digest,
            dataset_id=dataset_id,
            case_id=case_id,
            role="case_input",
            source_ref=f"fixture:{dataset_id}:{case_id}",
            received_at="2026-09-08T16:01:00Z",
            eligibility=self._eligibility(
                digest,
                label_id=f"label-{case_id}",
                benchmark_eligibility=benchmark_eligibility,
                synthetic=synthetic,
                with_proof=with_proof,
            ),
        )
        return source, receipt

    def _seal(
        self,
        dataset_id: str,
        split: str,
        receipts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return self.datasets.seal_dataset(
            dataset_id=dataset_id,
            split=split,
            receipts=receipts,
            created_at="2026-09-08T16:02:00Z",
            source_corpus_id="fixture-corpus-v1",
            source_snapshot_sha256=CORPUS_SHA256,
            exposure_refs=("exposure-record.v1:fixture",),
        )

    def test_materializes_selected_bytes_and_deduplicates_in_judge_namespace(self) -> None:
        payload = b"judge-owned evidence\n" * 4
        _, first = self._materialize(dataset_id="learn-set", case_id="case-a", payload=payload)
        _, second = self._materialize(dataset_id="learn-set", case_id="case-b", payload=payload)

        expected_sha256 = hashlib.sha256(payload).hexdigest()
        object_path = self.vault.object_path(expected_sha256)
        self.assertEqual(first["vault_sha256"], expected_sha256)
        self.assertEqual(second["vault_sha256"], expected_sha256)
        self.assertEqual(first["retention_domain"], "judge")
        self.assertEqual(first["retention_ref"], f"judge-vault:sha256:{expected_sha256}")
        self.assertEqual(object_path.read_bytes(), payload)
        payload_files = [path for path in (self.vault.root / "sha256").rglob("*") if path.is_file()]
        self.assertEqual(payload_files, [object_path])
        self.assertNotEqual(first["receipt_id"], second["receipt_id"])
        self.assertTrue(self.vault.verify_receipt(first))
        self.assertTrue(self.vault.verify_receipt(second))

    def test_source_deleted_after_receipt_and_seal_still_verifies_and_reads(self) -> None:
        payload = b"source may disappear after receipt"
        source, receipt = self._materialize(
            dataset_id="hidden-set",
            case_id="hidden-a",
            payload=payload,
        )
        manifest = self._seal("hidden-set", "hidden", [receipt])
        source.unlink()

        verified = self.datasets.verify_dataset("hidden-set")
        self.assertEqual(verified["seal_sha256"], manifest["seal_sha256"])
        self.assertEqual(
            self.datasets.read_case_bytes("hidden-set", case_id="hidden-a"),
            payload,
        )
        self.assertEqual(verified["source_read_policy"], "vault_only_after_seal")
        self.assertEqual(verified["certification_claim"], "NOT_CERTIFIED")
        self.assertFalse(source.exists())

    def test_dataset_seal_requires_persisted_receipt_not_in_memory_claim(self) -> None:
        _, receipt = self._materialize(
            dataset_id="receipt-required",
            case_id="case-a",
            payload=b"persisted receipt required",
        )
        self.vault.receipt_path(receipt["receipt_id"]).unlink()

        with self.assertRaises(ReceiptIntegrityError):
            self._seal("receipt-required", "regression", [receipt])

    def test_missing_before_receipt_is_ineligible_and_never_reconstructed(self) -> None:
        payload = b"already present under another successful receipt"
        _, first = self._materialize(
            dataset_id="reg-set",
            case_id="case-present",
            payload=payload,
        )
        missing = self.source_root / "never-received.bin"
        digest = hashlib.sha256(payload).hexdigest()
        receipts_before = list((self.vault.root / "receipts").rglob("*.json"))

        with self.assertRaises(EvidenceMissingError) as caught:
            self.vault.materialize_file(
                missing,
                expected_sha256=digest,
                dataset_id="reg-set",
                case_id="case-missing",
                role="case_input",
                source_ref="fixture:missing-source",
                received_at="2026-09-08T16:03:00Z",
                eligibility=self._eligibility(digest, label_id="missing-label"),
            )

        self.assertEqual(caught.exception.status, "missing")
        self.assertFalse(caught.exception.eligible)
        self.assertEqual(self.vault.read_receipt_bytes(first), payload)
        self.assertEqual(list((self.vault.root / "receipts").rglob("*.json")), receipts_before)
    def test_hash_mismatch_fails_before_object_or_receipt_is_trusted(self) -> None:
        payload = b"actual bytes"
        source = self._source("hash-mismatch.bin", payload)
        wrong_sha256 = hashlib.sha256(b"different bytes").hexdigest()

        with self.assertRaises(EvidenceHashMismatchError):
            self.vault.materialize_file(
                source,
                expected_sha256=wrong_sha256,
                dataset_id="hash-set",
                case_id="hash-case",
                role="case_input",
                source_ref="fixture:hash-mismatch",
                received_at="2026-09-08T16:04:00Z",
                eligibility=self._eligibility(wrong_sha256, label_id="hash-label"),
            )

        self.assertFalse(self.vault.object_path(wrong_sha256).exists())
        self.assertEqual(list((self.vault.root / "receipts").rglob("*.json")), [])

    def test_learning_hidden_regression_and_certification_sets_seal(self) -> None:
        for split in ("learning", "hidden", "regression", "certification"):
            dataset_id = f"{split}-dataset"
            certification = split == "certification"
            _, receipt = self._materialize(
                dataset_id=dataset_id,
                case_id=f"{split}-case",
                payload=f"{split} bytes".encode("utf-8"),
                benchmark_eligibility=(
                    "certification_eligible" if certification else "development_only"
                ),
                with_proof=certification,
            )
            manifest = self._seal(dataset_id, split, [receipt])
            self.assertEqual(manifest["split"], split)
            self.assertEqual(manifest["status"], "active")
            self.assertEqual(manifest["retention"]["domain"], "judge")
            self.assertEqual(manifest["certification_claim"], "NOT_CERTIFIED")
            self.assertEqual(manifest["coverage"], {"real": 0, "synthetic": 1})
            self.assertTrue(self.datasets.verify_dataset(dataset_id))

    def test_certification_set_requires_t05_verified_exact_source_proof(self) -> None:
        _, development_receipt = self._materialize(
            dataset_id="cert-dev",
            case_id="case-a",
            payload=b"not certification eligible",
            benchmark_eligibility="development_only",
            with_proof=True,
        )
        with self.assertRaises(DatasetEligibilityError):
            self._seal("cert-dev", "certification", [development_receipt])

        _, no_proof_receipt = self._materialize(
            dataset_id="cert-no-proof",
            case_id="case-b",
            payload=b"eligible flag without proof",
            benchmark_eligibility="certification_eligible",
            with_proof=False,
        )
        with self.assertRaises(DatasetEligibilityError):
            self._seal("cert-no-proof", "certification", [no_proof_receipt])

        payload = b"proof bound to exact bytes"
        source = self._source("cert-wrong-proof.bin", payload)
        digest = hashlib.sha256(payload).hexdigest()
        wrong_digest = hashlib.sha256(b"other bytes").hexdigest()
        eligibility = self._eligibility(
            digest,
            label_id="label-case-c",
            benchmark_eligibility="certification_eligible",
            with_proof=False,
        )
        eligibility["verification_record"] = self._verification_record(
            wrong_digest,
            label_id="label-case-c",
            synthetic=True,
        )
        wrong_proof_receipt = self.vault.materialize_file(
            source,
            expected_sha256=digest,
            dataset_id="cert-wrong-proof",
            case_id="case-c",
            role="case_input",
            source_ref="fixture:cert-wrong-proof:case-c",
            received_at="2026-09-08T16:04:30Z",
            eligibility=eligibility,
        )
        self.assertTrue(self.vault.verify_receipt(wrong_proof_receipt))
        with self.assertRaises(DatasetEligibilityError):
            self._seal("cert-wrong-proof", "certification", [wrong_proof_receipt])

    def test_active_manifest_pins_hashes_against_cleanup_candidates(self) -> None:
        _, pinned = self._materialize(
            dataset_id="pinned-set",
            case_id="pinned",
            payload=b"active manifest bytes",
        )
        _, unpinned = self._materialize(
            dataset_id="unpinned-set",
            case_id="unpinned",
            payload=b"receipt only, not active manifest",
        )
        self._seal("pinned-set", "regression", [pinned])

        candidates = [pinned["vault_sha256"], unpinned["vault_sha256"]]
        self.assertEqual(
            self.datasets.filter_cleanup_candidates(candidates),
            (unpinned["vault_sha256"],),
        )
        self.assertIn(pinned["vault_sha256"], self.datasets.active_retention_hashes())

        manifest_path = self.datasets.manifest_path("pinned-set")
        tampered = json.loads(manifest_path.read_text(encoding="utf-8"))
        tampered["retention"]["refs"] = []
        manifest_path.write_text(json.dumps(tampered), encoding="utf-8")
        with self.assertRaises(DatasetIntegrityError):
            self.datasets.active_retention_hashes()

    def test_receipt_tamper_is_detected(self) -> None:
        _, receipt = self._materialize(
            dataset_id="receipt-set",
            case_id="receipt-case",
            payload=b"receipt-bound evidence",
        )
        receipt_path = self.vault.receipt_path(receipt["receipt_id"])
        tampered = json.loads(receipt_path.read_text(encoding="utf-8"))
        tampered["source_ref"] = "fixture:forged"
        receipt_path.write_text(json.dumps(tampered), encoding="utf-8")

        with self.assertRaises(ReceiptIntegrityError):
            self.vault.verify_receipt(receipt["receipt_id"])

    def test_artifact_is_data_only_and_hidden_answer_cannot_leak_into_metadata(self) -> None:
        marker = self.workspace / "executed.marker"
        script = (
            "from pathlib import Path\n"
            f"Path({str(marker)!r}).write_text('executed')\n"
        ).encode("utf-8")
        source = self._source("untrusted.py", script)
        digest = hashlib.sha256(script).hexdigest()
        eligibility = self._eligibility(digest, label_id="script-label")
        eligibility["expected_result"] = "hidden truth must not be inline metadata"

        with self.assertRaises(EvidenceVaultError):
            self.vault.materialize_file(
                source,
                expected_sha256=digest,
                dataset_id="script-set",
                case_id="script-case",
                role="case_input",
                source_ref="fixture:untrusted-python",
                received_at="2026-09-08T16:05:00Z",
                eligibility=eligibility,
            )
        self.assertFalse(marker.exists())

        clean_eligibility = self._eligibility(digest, label_id="script-label")
        receipt = self.vault.materialize_file(
            source,
            expected_sha256=digest,
            dataset_id="script-set",
            case_id="script-case",
            role="case_input",
            source_ref="fixture:untrusted-python",
            received_at="2026-09-08T16:06:00Z",
            eligibility=clean_eligibility,
        )
        self.assertEqual(self.vault.read_receipt_bytes(receipt), script)
        self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
