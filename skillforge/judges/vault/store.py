from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Mapping


DEFAULT_CHUNK_SIZE = 1024 * 1024
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_ELIGIBILITY_KEYS = frozenset(
    {
        "benchmark_eligibility",
        "verification_status",
        "verification_method",
        "label_origin",
        "label_id",
        "label_version",
        "story_family",
        "source_sha256",
        "criterion_scope",
        "synthetic",
        "verification_record",
    }
)


class EvidenceVaultError(RuntimeError):
    pass


class InvalidEvidenceDigestError(EvidenceVaultError):
    pass


class InvalidEvidenceIdentifierError(EvidenceVaultError):
    pass


class EvidenceMissingError(EvidenceVaultError):
    status = "missing"
    eligible = False


class EvidenceHashMismatchError(EvidenceVaultError):
    pass


class EvidenceIntegrityError(EvidenceVaultError):
    pass


class ReceiptIntegrityError(EvidenceVaultError):
    pass


class ImmutableReceiptError(EvidenceVaultError):
    pass


def canonical_json_bytes(value: Mapping[str, Any]) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def canonical_sha256(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def validate_sha256(value: str) -> str:
    digest = value.lower()
    if not _SHA256_RE.fullmatch(digest):
        raise InvalidEvidenceDigestError(f"invalid sha256 digest: {value!r}")
    return digest


def validate_identifier(value: str, *, field: str) -> str:
    if not _ID_RE.fullmatch(value):
        raise InvalidEvidenceIdentifierError(f"invalid {field}: {value!r}")
    return value


def _normalize_eligibility(value: Mapping[str, Any] | None) -> dict[str, Any]:
    record = dict(value or {})
    unknown = sorted(set(record) - _ELIGIBILITY_KEYS)
    if unknown:
        raise EvidenceVaultError(
            "unsupported eligibility metadata keys: " + ", ".join(unknown)
        )
    required = {"benchmark_eligibility", "verification_status", "synthetic"}
    missing = sorted(required - set(record))
    if missing:
        raise EvidenceVaultError(
            "missing eligibility metadata keys: " + ", ".join(missing)
        )
    if not isinstance(record["synthetic"], bool):
        raise EvidenceVaultError("eligibility synthetic must be boolean")
    if "criterion_scope" in record:
        scope = record["criterion_scope"]
        if not isinstance(scope, (list, tuple)) or not all(
            isinstance(item, str) and item for item in scope
        ):
            raise EvidenceVaultError("criterion_scope must be a non-empty string sequence")
        record["criterion_scope"] = list(scope)
    proof = record.get("verification_record")
    if proof is not None and not isinstance(proof, Mapping):
        raise EvidenceVaultError("verification_record must be a mapping")
    if proof is not None:
        record["verification_record"] = dict(proof)
    return record


def _hash_file(path: Path, *, chunk_size: int) -> tuple[str, int]:
    hasher = hashlib.sha256()
    size_bytes = 0
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            hasher.update(chunk)
            size_bytes += len(chunk)
    return hasher.hexdigest(), size_bytes


def _write_immutable_json(path: Path, payload: Mapping[str, Any]) -> None:
    data = canonical_json_bytes(payload) + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() == data:
            return
        raise ImmutableReceiptError(f"immutable record already exists: {path.name}")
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
                raise ImmutableReceiptError(f"immutable record already exists: {path.name}")
            return
        os.replace(temp_path, path)
    finally:
        if fd >= 0:
            os.close(fd)
        try:
            temp_path.unlink()
        except FileNotFoundError:
            pass


class JudgeEvidenceVault:
    """Judge-owned SHA-256 store whose trust begins at immutable receipt creation."""

    def __init__(self, root: str | os.PathLike[str], *, chunk_size: int = DEFAULT_CHUNK_SIZE) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        self.root = Path(root)
        self.chunk_size = chunk_size

    def object_path(self, sha256: str) -> Path:
        digest = validate_sha256(sha256)
        return self.root / "sha256" / digest[:2] / digest[2:]

    def receipt_path(self, receipt_id: str) -> Path:
        receipt = validate_identifier(receipt_id, field="receipt_id")
        return self.root / "receipts" / receipt[:2] / f"{receipt}.json"

    def _verify_object_path(
        self,
        path: Path,
        expected_sha256: str,
        *,
        expected_size: int | None = None,
    ) -> None:
        if not path.is_file():
            raise EvidenceIntegrityError(f"vault object missing: {expected_sha256}")
        actual_sha256, size_bytes = _hash_file(path, chunk_size=self.chunk_size)
        if actual_sha256 != expected_sha256:
            raise EvidenceIntegrityError(
                f"vault object hash mismatch: expected {expected_sha256}, got {actual_sha256}"
            )
        if expected_size is not None and size_bytes != expected_size:
            raise EvidenceIntegrityError(
                f"vault object size mismatch: expected {expected_size}, got {size_bytes}"
            )

    def verify_object(self, sha256: str, *, expected_size: int | None = None) -> bool:
        digest = validate_sha256(sha256)
        self._verify_object_path(
            self.object_path(digest),
            digest,
            expected_size=expected_size,
        )
        return True

    def materialize_file(
        self,
        source_path: str | os.PathLike[str],
        *,
        expected_sha256: str,
        dataset_id: str,
        case_id: str,
        role: str,
        source_ref: str,
        received_at: str,
        eligibility: Mapping[str, Any],
    ) -> dict[str, Any]:
        source = Path(source_path)
        digest = validate_sha256(expected_sha256)
        validate_identifier(dataset_id, field="dataset_id")
        validate_identifier(role, field="role")
        if not isinstance(case_id, str) or not case_id:
            raise InvalidEvidenceIdentifierError("case_id must be a non-empty string")
        if not source.is_file():
            raise EvidenceMissingError(
                f"source evidence missing before Judge receipt: {source_ref}"
            )
        normalized_eligibility = _normalize_eligibility(eligibility)
        staging_dir = self.root / ".tmp"
        staging_dir.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(dir=staging_dir, prefix="evidence-", suffix=".tmp")
        temp_path = Path(temp_name)
        published = False
        try:
            hasher = hashlib.sha256()
            size_bytes = 0
            with source.open("rb") as source_handle, os.fdopen(fd, "wb") as temp_handle:
                fd = -1
                while True:
                    chunk = source_handle.read(self.chunk_size)
                    if not chunk:
                        break
                    hasher.update(chunk)
                    size_bytes += len(chunk)
                    temp_handle.write(chunk)
                temp_handle.flush()
                os.fsync(temp_handle.fileno())
            actual_sha256 = hasher.hexdigest()
            if actual_sha256 != digest:
                raise EvidenceHashMismatchError(
                    f"source hash mismatch: expected {digest}, got {actual_sha256}"
                )
            final_path = self.object_path(digest)
            final_path.parent.mkdir(parents=True, exist_ok=True)
            if final_path.exists():
                self._verify_object_path(final_path, digest, expected_size=size_bytes)
            else:
                os.replace(temp_path, final_path)
                published = True

            receipt_seed: dict[str, Any] = {
                "schema_version": "judge-evidence-receipt.v1",
                "dataset_id": dataset_id,
                "case_id": case_id,
                "role": role,
                "source_ref": source_ref,
                "received_at": received_at,
                "vault_sha256": digest,
                "size_bytes": size_bytes,
                "object_relpath": final_path.relative_to(self.root).as_posix(),
                "retention_domain": "judge",
                "retention_ref": f"judge-vault:sha256:{digest}",
                "source_present_at_receipt": True,
                "eligibility": normalized_eligibility,
            }
            receipt_id = f"jer-{canonical_sha256(receipt_seed)[:24]}"
            receipt = dict(receipt_seed)
            receipt["receipt_id"] = receipt_id
            receipt["receipt_sha256"] = canonical_sha256(receipt)
            _write_immutable_json(self.receipt_path(receipt_id), receipt)
            return receipt
        finally:
            if fd >= 0:
                os.close(fd)
            if not published:
                try:
                    temp_path.unlink()
                except FileNotFoundError:
                    pass
            else:
                try:
                    temp_path.unlink()
                except FileNotFoundError:
                    pass

    def load_receipt(self, receipt_id: str) -> dict[str, Any]:
        path = self.receipt_path(receipt_id)
        if not path.is_file():
            raise ReceiptIntegrityError(f"receipt missing: {receipt_id}")
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ReceiptIntegrityError(f"receipt unreadable: {receipt_id}") from exc
        if not isinstance(record, dict):
            raise ReceiptIntegrityError(f"receipt must be an object: {receipt_id}")
        return record

    def verify_receipt(self, receipt: str | Mapping[str, Any]) -> dict[str, Any]:
        if isinstance(receipt, str):
            record = self.load_receipt(receipt)
        else:
            supplied = dict(receipt)
            receipt_id = supplied.get("receipt_id")
            if not isinstance(receipt_id, str):
                raise ReceiptIntegrityError("receipt_id missing")
            record = self.load_receipt(receipt_id)
            if record != supplied:
                raise ReceiptIntegrityError(
                    f"receipt does not match persisted immutable record: {receipt_id}"
                )

        receipt_id = record.get("receipt_id")
        if not isinstance(receipt_id, str):
            raise ReceiptIntegrityError("receipt_id missing")
        stored_sha256 = record.get("receipt_sha256")
        if not isinstance(stored_sha256, str):
            raise ReceiptIntegrityError(f"receipt_sha256 missing: {receipt_id}")
        unsigned = dict(record)
        unsigned.pop("receipt_sha256", None)
        actual_receipt_sha256 = canonical_sha256(unsigned)
        if actual_receipt_sha256 != stored_sha256:
            raise ReceiptIntegrityError(
                f"receipt hash mismatch: expected {stored_sha256}, got {actual_receipt_sha256}"
            )
        vault_sha256 = record.get("vault_sha256")
        size_bytes = record.get("size_bytes")
        if not isinstance(vault_sha256, str) or not isinstance(size_bytes, int):
            raise ReceiptIntegrityError(f"invalid object identity in receipt: {receipt_id}")
        try:
            self.verify_object(vault_sha256, expected_size=size_bytes)
        except EvidenceVaultError as exc:
            raise ReceiptIntegrityError(f"receipt object invalid: {receipt_id}") from exc
        if record.get("retention_domain") != "judge":
            raise ReceiptIntegrityError(f"wrong retention domain: {receipt_id}")
        if record.get("retention_ref") != f"judge-vault:sha256:{vault_sha256}":
            raise ReceiptIntegrityError(f"invalid retention ref: {receipt_id}")
        return record

    def read_receipt_bytes(self, receipt: str | Mapping[str, Any]) -> bytes:
        record = self.verify_receipt(receipt)
        return self.object_path(record["vault_sha256"]).read_bytes()
