from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any, Iterable, Mapping, Sequence

from skillforge.judges.vault import (
    JudgeEvidenceVault,
    canonical_json_bytes,
    canonical_sha256,
    validate_identifier,
    validate_sha256,
)
from skillforge.judges.verification.verifier import VERIFIER_ID, VERIFIER_VERSION
from skillforge.schemas.validator import SchemaValidationError, validate_record


_DATASET_SPLITS = frozenset(
    {"learning", "validation", "hidden", "regression", "certification"}
)


class JudgeDatasetError(RuntimeError):
    pass


class DatasetIntegrityError(JudgeDatasetError):
    pass


class DatasetEligibilityError(JudgeDatasetError):
    pass


class DatasetNotFoundError(JudgeDatasetError):
    pass


class ImmutableDatasetError(JudgeDatasetError):
    pass


def _write_immutable_manifest(path: Path, payload: Mapping[str, Any]) -> None:
    data = canonical_json_bytes(payload) + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() == data:
            return
        raise ImmutableDatasetError(f"sealed dataset already exists: {path.name}")
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            if path.read_bytes() != data:
                raise ImmutableDatasetError(f"sealed dataset already exists: {path.name}")
            return
        os.replace(temp_path, path)
    finally:
        if fd >= 0:
            os.close(fd)
        try:
            temp_path.unlink()
        except FileNotFoundError:
            pass


def _receipt_summary(receipt: Mapping[str, Any]) -> dict[str, Any]:
    eligibility = dict(receipt.get("eligibility", {}))
    proof = eligibility.pop("verification_record", None)
    if isinstance(proof, Mapping):
        eligibility["verification_record_sha256"] = canonical_sha256(dict(proof))
    return {
        "receipt_id": receipt["receipt_id"],
        "receipt_sha256": receipt["receipt_sha256"],
        "case_id": receipt["case_id"],
        "role": receipt["role"],
        "vault_sha256": receipt["vault_sha256"],
        "size_bytes": receipt["size_bytes"],
        "retention_ref": receipt["retention_ref"],
        "source_ref": receipt["source_ref"],
        "eligibility": eligibility,
    }


def _validate_certification_receipt(receipt: Mapping[str, Any]) -> None:
    eligibility = receipt.get("eligibility")
    if not isinstance(eligibility, Mapping):
        raise DatasetEligibilityError("certification receipt missing eligibility metadata")
    if eligibility.get("benchmark_eligibility") != "certification_eligible":
        raise DatasetEligibilityError("certification evidence is not certification_eligible")
    if eligibility.get("verification_status") != "verified":
        raise DatasetEligibilityError("certification evidence is not verified")
    proof = eligibility.get("verification_record")
    if not isinstance(proof, Mapping):
        raise DatasetEligibilityError("certification evidence requires T05 verification record")
    try:
        validate_record("verification-record.v1", dict(proof))
    except SchemaValidationError as exc:
        raise DatasetEligibilityError("invalid T05 verification record") from exc
    if proof.get("artifact_sha256") != receipt.get("vault_sha256"):
        raise DatasetEligibilityError("verification record does not bind exact vault bytes")
    if proof.get("verification_status") != "verified":
        raise DatasetEligibilityError("T05 verification record is not verified")
    if proof.get("verifier_id") != VERIFIER_ID or proof.get("verifier_version") != VERIFIER_VERSION:
        raise DatasetEligibilityError("certification evidence requires current T05 verifier identity")
    if proof.get("model_provenance") != []:
        raise DatasetEligibilityError("T05 deterministic proof cannot contain model provenance")
    if proof.get("independence_class") != "deterministic":
        raise DatasetEligibilityError("T05 proof must be deterministic")
    if "label_id" in eligibility and proof.get("label_id") != eligibility["label_id"]:
        raise DatasetEligibilityError("verification record label_id mismatch")
    if "label_version" in eligibility and proof.get("label_version") != eligibility["label_version"]:
        raise DatasetEligibilityError("verification record label_version mismatch")
    if "synthetic" in eligibility and proof.get("synthetic") is not eligibility["synthetic"]:
        raise DatasetEligibilityError("verification record synthetic provenance mismatch")


class JudgeDatasetStore:
    """Seals Judge datasets using vault receipts only; source paths are never reopened."""

    def __init__(self, vault: JudgeEvidenceVault) -> None:
        self.vault = vault
        self.manifests_root = vault.root / "manifests"

    def manifest_path(self, dataset_id: str) -> Path:
        dataset = validate_identifier(dataset_id, field="dataset_id")
        return self.manifests_root / f"{dataset}.json"

    def seal_dataset(
        self,
        *,
        dataset_id: str,
        split: str,
        receipts: Sequence[str | Mapping[str, Any]],
        created_at: str,
        source_corpus_id: str,
        source_snapshot_sha256: str,
        exposure_refs: Sequence[str] = (),
    ) -> dict[str, Any]:
        validate_identifier(dataset_id, field="dataset_id")
        if split not in _DATASET_SPLITS:
            raise JudgeDatasetError(f"unsupported dataset split: {split}")
        snapshot_sha256 = validate_sha256(source_snapshot_sha256)
        if not receipts:
            raise JudgeDatasetError("dataset requires at least one receipt")
        if not isinstance(source_corpus_id, str) or not source_corpus_id:
            raise JudgeDatasetError("source_corpus_id must be non-empty")
        if not all(isinstance(ref, str) and ref for ref in exposure_refs):
            raise JudgeDatasetError("exposure_refs must contain non-empty strings")

        verified = [self.vault.verify_receipt(item) for item in receipts]
        seen_roles: set[tuple[str, str]] = set()
        case_input_ids: set[str] = set()
        for receipt in verified:
            if receipt.get("dataset_id") != dataset_id:
                raise JudgeDatasetError("receipt dataset_id mismatch")
            key = (receipt["case_id"], receipt["role"])
            if key in seen_roles:
                raise JudgeDatasetError(f"duplicate case/role receipt: {key[0]}:{key[1]}")
            seen_roles.add(key)
            if receipt["role"] == "case_input":
                case_input_ids.add(receipt["case_id"])
                if split == "certification":
                    _validate_certification_receipt(receipt)
        if not case_input_ids:
            raise JudgeDatasetError("dataset requires at least one case_input receipt")

        summaries = sorted(
            (_receipt_summary(receipt) for receipt in verified),
            key=lambda item: (item["case_id"], item["role"], item["receipt_id"]),
        )
        object_hashes = sorted({item["vault_sha256"] for item in summaries})
        retention_refs = [f"judge-vault:sha256:{digest}" for digest in object_hashes]
        case_inputs = [item for item in summaries if item["role"] == "case_input"]
        coverage = {
            "real": sum(not bool(item["eligibility"].get("synthetic")) for item in case_inputs),
            "synthetic": sum(bool(item["eligibility"].get("synthetic")) for item in case_inputs),
        }
        manifest: dict[str, Any] = {
            "schema_version": "judge-dataset-manifest.v1",
            "dataset_id": dataset_id,
            "split": split,
            "status": "active",
            "created_at": created_at,
            "source_corpus_id": source_corpus_id,
            "source_snapshot_sha256": snapshot_sha256,
            "exposure_refs": sorted(set(exposure_refs)),
            "receipts": summaries,
            "coverage": coverage,
            "retention": {
                "domain": "judge",
                "state": "active",
                "refs": retention_refs,
            },
            "source_read_policy": "vault_only_after_seal",
            "certification_claim": "NOT_CERTIFIED",
        }
        manifest["seal_sha256"] = canonical_sha256(manifest)
        _write_immutable_manifest(self.manifest_path(dataset_id), manifest)
        return manifest

    def load_manifest(self, dataset_id: str) -> dict[str, Any]:
        path = self.manifest_path(dataset_id)
        if not path.is_file():
            raise DatasetNotFoundError(f"dataset manifest missing: {dataset_id}")
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise DatasetIntegrityError(f"dataset manifest unreadable: {dataset_id}") from exc
        if not isinstance(manifest, dict):
            raise DatasetIntegrityError(f"dataset manifest must be an object: {dataset_id}")
        if manifest.get("dataset_id") != dataset_id:
            raise DatasetIntegrityError(f"dataset identity mismatch: {dataset_id}")
        stored_seal = manifest.get("seal_sha256")
        if not isinstance(stored_seal, str):
            raise DatasetIntegrityError(f"dataset seal missing: {dataset_id}")
        unsigned = dict(manifest)
        unsigned.pop("seal_sha256", None)
        actual_seal = canonical_sha256(unsigned)
        if actual_seal != stored_seal:
            raise DatasetIntegrityError(
                f"dataset seal mismatch: expected {stored_seal}, got {actual_seal}"
            )
        if manifest.get("retention", {}).get("domain") != "judge":
            raise DatasetIntegrityError(f"dataset retention domain mismatch: {dataset_id}")
        if manifest.get("certification_claim") != "NOT_CERTIFIED":
            raise DatasetIntegrityError(f"unexpected certification claim: {dataset_id}")
        return manifest

    def verify_dataset(self, dataset_id: str) -> dict[str, Any]:
        manifest = self.load_manifest(dataset_id)
        summaries = manifest.get("receipts")
        if not isinstance(summaries, list) or not summaries:
            raise DatasetIntegrityError(f"dataset receipts missing: {dataset_id}")
        for summary in summaries:
            if not isinstance(summary, dict):
                raise DatasetIntegrityError(f"invalid receipt summary: {dataset_id}")
            receipt_id = summary.get("receipt_id")
            if not isinstance(receipt_id, str):
                raise DatasetIntegrityError(f"receipt id missing: {dataset_id}")
            receipt = self.vault.verify_receipt(receipt_id)
            expected = _receipt_summary(receipt)
            if expected != summary:
                raise DatasetIntegrityError(f"receipt summary mismatch: {receipt_id}")
        expected_refs = sorted(
            {f"judge-vault:sha256:{item['vault_sha256']}" for item in summaries}
        )
        if manifest.get("retention", {}).get("refs") != expected_refs:
            raise DatasetIntegrityError(f"retention refs mismatch: {dataset_id}")
        return manifest

    def read_case_bytes(self, dataset_id: str, *, case_id: str, role: str = "case_input") -> bytes:
        manifest = self.verify_dataset(dataset_id)
        matches = [
            item
            for item in manifest["receipts"]
            if item["case_id"] == case_id and item["role"] == role
        ]
        if len(matches) != 1:
            raise DatasetIntegrityError(
                f"expected exactly one receipt for {case_id}:{role}, got {len(matches)}"
            )
        return self.vault.read_receipt_bytes(matches[0]["receipt_id"])

    def active_retention_hashes(self) -> frozenset[str]:
        if not self.manifests_root.exists():
            return frozenset()
        retained: set[str] = set()
        for path in sorted(self.manifests_root.glob("*.json")):
            manifest = self.load_manifest(path.stem)
            if manifest.get("status") != "active":
                continue
            if manifest.get("retention", {}).get("state") != "active":
                raise DatasetIntegrityError(f"active manifest has non-active retention: {path.stem}")
            for ref in manifest["retention"]["refs"]:
                prefix = "judge-vault:sha256:"
                if not isinstance(ref, str) or not ref.startswith(prefix):
                    raise DatasetIntegrityError(f"invalid retention ref: {path.stem}")
                retained.add(validate_sha256(ref[len(prefix) :]))
        return frozenset(retained)

    def filter_cleanup_candidates(self, candidates: Iterable[str]) -> tuple[str, ...]:
        retained = self.active_retention_hashes()
        result: list[str] = []
        for candidate in candidates:
            digest = validate_sha256(candidate)
            if digest not in retained:
                result.append(digest)
        return tuple(result)
