from __future__ import annotations

import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path
from typing import Any, Callable, Mapping

from ...schemas.validator import validate_record

VERIFIER_ID = "skillforge.reference-label.deterministic"
VERIFIER_VERSION = "sf-j5-t05.v1"
_MANIFEST_SCHEMA = "skillforge.perturbation-manifest.v1"
_NUMERIC_RE = re.compile(r"(?<![A-Za-z0-9])[-+]?\d[\d,]*(?:\.\d+)?(?![A-Za-z0-9])")
_BROAD_SCOPE_TOKENS = {"article", "article-wide", "article_wide", "publication", "whole_article"}


class PerturbationManifestError(ValueError):
    """Raised when a perturbation manifest is structurally unsafe or inconsistent."""


@dataclass(frozen=True)
class VerificationOutcome:
    verification_status: str
    outcome_code: str
    content_defect: bool
    criterion_scope: tuple[str, ...]
    expected_local_effect: str
    evidence_refs: tuple[str, ...]
    limitations: tuple[str, ...] = ()


def sha256_bytes(data: bytes) -> str:
    return sha256(data).hexdigest()


def verifier_sha256() -> str:
    return sha256_bytes(Path(__file__).read_bytes())


def exact_byte_diff(original: bytes, modified: bytes) -> dict[str, Any]:
    prefix = 0
    limit = min(len(original), len(modified))
    while prefix < limit and original[prefix] == modified[prefix]:
        prefix += 1

    suffix = 0
    original_remaining = len(original) - prefix
    modified_remaining = len(modified) - prefix
    while (
        suffix < original_remaining
        and suffix < modified_remaining
        and original[len(original) - 1 - suffix] == modified[len(modified) - 1 - suffix]
    ):
        suffix += 1

    original_end = len(original) - suffix if suffix else len(original)
    modified_end = len(modified) - suffix if suffix else len(modified)
    return {
        "prefix_bytes": prefix,
        "suffix_bytes": suffix,
        "old_hex": original[prefix:original_end].hex(),
        "new_hex": modified[prefix:modified_end].hex(),
    }


def exact_diff_sha256(diff: Mapping[str, Any]) -> str:
    payload = json.dumps(dict(diff), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(payload.encode("utf-8")).hexdigest()


def _safe_fixture_path(base: Path, relative: str) -> Path:
    candidate = (base / relative).resolve()
    try:
        candidate.relative_to(base.resolve())
    except ValueError as exc:
        raise PerturbationManifestError(f"fixture path escapes manifest directory: {relative}") from exc
    return candidate


def load_perturbation_manifest(path: str | Path) -> dict[str, Any]:
    manifest_path = Path(path)
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PerturbationManifestError(f"cannot load perturbation manifest: {exc}") from exc
    if data.get("schema_version") != _MANIFEST_SCHEMA or data.get("manifest_version") != 1:
        raise PerturbationManifestError("unsupported perturbation manifest version")
    entries = data.get("entries")
    coverage = data.get("coverage")
    if not isinstance(entries, list) or not entries:
        raise PerturbationManifestError("manifest requires entries")
    if not isinstance(coverage, dict) or set(coverage) != {"real", "synthetic"}:
        raise PerturbationManifestError("coverage must separate real and synthetic counts")
    seen: set[str] = set()
    actual = {"real": 0, "synthetic": 0}
    for entry in entries:
        if not isinstance(entry, dict):
            raise PerturbationManifestError("manifest entry must be an object")
        perturbation_id = entry.get("perturbation_id")
        if not isinstance(perturbation_id, str) or not perturbation_id:
            raise PerturbationManifestError("perturbation_id is required")
        if perturbation_id in seen:
            raise PerturbationManifestError(f"duplicate perturbation_id: {perturbation_id}")
        seen.add(perturbation_id)
        synthetic = entry.get("synthetic")
        if not isinstance(synthetic, bool):
            raise PerturbationManifestError(f"{perturbation_id}: synthetic must be boolean")
        actual["synthetic" if synthetic else "real"] += 1
        if entry.get("scope") != "criterion_specific":
            raise PerturbationManifestError(f"{perturbation_id}: perturbation scope must be criterion_specific")
        criterion = entry.get("targeted_criterion")
        if not isinstance(criterion, str) or not criterion or criterion.lower() in _BROAD_SCOPE_TOKENS:
            raise PerturbationManifestError(f"{perturbation_id}: targeted criterion must be narrow")
        if entry.get("control_kind") not in {"changed", "unchanged", "meaning_preserving"}:
            raise PerturbationManifestError(f"{perturbation_id}: unsupported control_kind")
        for field in ("source_path", "original_path", "modified_path"):
            value = entry.get(field)
            if not isinstance(value, str) or not value:
                raise PerturbationManifestError(f"{perturbation_id}: {field} is required")
            _safe_fixture_path(manifest_path.parent, value)
        if not isinstance(entry.get("seed"), int) or isinstance(entry.get("seed"), bool) or entry["seed"] < 0:
            raise PerturbationManifestError(f"{perturbation_id}: seed must be a non-negative integer")
        diff = entry.get("exact_diff")
        if not isinstance(diff, dict) or entry.get("exact_diff_sha256") != exact_diff_sha256(diff):
            raise PerturbationManifestError(f"{perturbation_id}: exact diff hash mismatch")
    if actual != coverage:
        raise PerturbationManifestError(f"coverage mismatch: expected {coverage}, observed {actual}")
    return data


def _normalize_whitespace(data: bytes) -> bytes:
    return b" ".join(data.split())


def _single_numeric(text: str) -> Decimal | None:
    matches = _NUMERIC_RE.findall(text)
    if len(matches) != 1:
        return None
    try:
        return Decimal(matches[0].replace(",", ""))
    except InvalidOperation:
        return None


def _replace_numeric_token(text: str) -> str | None:
    matches = list(_NUMERIC_RE.finditer(text))
    if len(matches) != 1:
        return None
    match = matches[0]
    return text[: match.start()] + "<NUMBER>" + text[match.end() :]


class DeterministicLabelVerifier:
    """Versioned proof-only verifier for exact-source perturbation fixtures."""

    def __init__(self, criterion_contract_path: str | Path) -> None:
        self.criterion_contract_path = Path(criterion_contract_path)
        self._criterion_contract = json.loads(self.criterion_contract_path.read_text(encoding="utf-8"))
        self._criterion_contract_sha256 = sha256_bytes(self.criterion_contract_path.read_bytes())
        self._criteria = {
            item["authority"]["criterion_id"]: item
            for item in self._criterion_contract.get("article_capabilities", [])
            if item.get("coverage_status") in {"SOURCE_BACKED", "SOURCE_BACKED_GENRE_CONDITIONED"}
            and isinstance(item.get("authority"), dict)
            and isinstance(item["authority"].get("criterion_id"), str)
        }

    @property
    def verifier_id(self) -> str:
        return VERIFIER_ID

    @property
    def verifier_version(self) -> str:
        return VERIFIER_VERSION

    @property
    def code_sha256(self) -> str:
        return verifier_sha256()

    @property
    def criterion_contract_sha256(self) -> str:
        return self._criterion_contract_sha256

    def _outcome(
        self,
        *,
        status: str,
        code: str,
        defect: bool,
        criterion: str,
        expected: str,
        refs: list[str],
        limitations: tuple[str, ...] = (),
    ) -> VerificationOutcome:
        return VerificationOutcome(status, code, defect, (criterion,), expected, tuple(refs), limitations)

    def verify_manifest_entry(
        self,
        manifest_path: str | Path,
        perturbation_id: str,
        *,
        loader: Callable[[Path], bytes] | None = None,
    ) -> VerificationOutcome:
        manifest_file = Path(manifest_path)
        manifest = load_perturbation_manifest(manifest_file)
        entry = next((item for item in manifest["entries"] if item["perturbation_id"] == perturbation_id), None)
        if entry is None:
            raise PerturbationManifestError(f"unknown perturbation_id: {perturbation_id}")
        criterion = entry["targeted_criterion"]
        expected = entry["expected_local_effect"]
        if criterion not in self._criteria:
            return self._outcome(
                status="rejected",
                code="unsupported_criterion",
                defect=False,
                criterion=criterion,
                expected=expected,
                refs=[f"criterion-contract:{self._criterion_contract_sha256}"],
                limitations=("No source-backed criterion contract for this deterministic proof.",),
            )

        read_bytes = loader or (lambda path: path.read_bytes())
        base = manifest_file.parent
        paths = {
            name: _safe_fixture_path(base, entry[f"{name}_path"])
            for name in ("source", "original", "modified")
        }
        try:
            blobs = {name: read_bytes(path) for name, path in paths.items()}
        except OSError as exc:
            return self._outcome(
                status="undetermined",
                code="operational_error",
                defect=False,
                criterion=criterion,
                expected=expected,
                refs=[f"criterion-contract:{self._criterion_contract_sha256}"],
                limitations=(f"Evidence access failed: {type(exc).__name__}",),
            )

        observed_diff = exact_byte_diff(blobs["original"], blobs["modified"])
        observed_diff_hash = exact_diff_sha256(observed_diff)
        refs = [
            f"source-sha256:{sha256_bytes(blobs['source'])}",
            f"original-sha256:{sha256_bytes(blobs['original'])}",
            f"modified-sha256:{sha256_bytes(blobs['modified'])}",
            f"diff-sha256:{observed_diff_hash}",
            f"criterion-contract:{self._criterion_contract_sha256}",
        ]
        if observed_diff != entry["exact_diff"] or observed_diff_hash != entry["exact_diff_sha256"]:
            return self._outcome(
                status="rejected",
                code="fixture_drift",
                defect=False,
                criterion=criterion,
                expected=expected,
                refs=refs,
                limitations=("Observed artifact bytes no longer match the sealed perturbation diff.",),
            )

        kind = entry["control_kind"]
        transformation = entry["transformation"]
        if kind == "unchanged":
            if blobs["original"] != blobs["modified"]:
                return self._outcome(status="rejected", code="invalid_unchanged_control", defect=False, criterion=criterion, expected=expected, refs=refs)
            return self._outcome(status="verified", code="control_preserved", defect=False, criterion=criterion, expected=expected, refs=refs)

        if kind == "meaning_preserving":
            if transformation != "whitespace_normalization":
                return self._outcome(status="undetermined", code="unsupported_meaning_preserving_transform", defect=False, criterion=criterion, expected=expected, refs=refs)
            if _normalize_whitespace(blobs["original"]) != _normalize_whitespace(blobs["modified"]):
                return self._outcome(status="undetermined", code="ambiguous_meaning_change", defect=False, criterion=criterion, expected=expected, refs=refs)
            return self._outcome(status="verified", code="meaning_preserved", defect=False, criterion=criterion, expected=expected, refs=refs)

        if transformation != "numeric_replace_exact_source":
            return self._outcome(status="undetermined", code="unsupported_mutation", defect=False, criterion=criterion, expected=expected, refs=refs)

        source_span = entry.get("source_span")
        original_span = entry.get("original_span")
        modified_span = entry.get("modified_span")
        if not all(isinstance(value, str) and value for value in (source_span, original_span, modified_span)):
            return self._outcome(status="undetermined", code="ambiguous_mutation", defect=False, criterion=criterion, expected=expected, refs=refs)
        if blobs["source"].count(source_span.encode("utf-8")) != 1:
            return self._outcome(status="undetermined", code="ambiguous_source_span", defect=False, criterion=criterion, expected=expected, refs=refs)
        if blobs["original"].count(original_span.encode("utf-8")) != 1 or source_span != original_span:
            return self._outcome(status="rejected", code="unsupported_original", defect=False, criterion=criterion, expected=expected, refs=refs)
        if blobs["modified"].count(modified_span.encode("utf-8")) != 1:
            return self._outcome(status="undetermined", code="ambiguous_mutation", defect=False, criterion=criterion, expected=expected, refs=refs)

        source_number = _single_numeric(source_span)
        original_number = _single_numeric(original_span)
        modified_number = _single_numeric(modified_span)
        source_shape = _replace_numeric_token(source_span)
        original_shape = _replace_numeric_token(original_span)
        modified_shape = _replace_numeric_token(modified_span)
        if None in {source_number, original_number, modified_number, source_shape, original_shape, modified_shape}:
            return self._outcome(status="undetermined", code="ambiguous_mutation", defect=False, criterion=criterion, expected=expected, refs=refs)
        if source_number != original_number or source_shape != original_shape:
            return self._outcome(status="rejected", code="unsupported_original", defect=False, criterion=criterion, expected=expected, refs=refs)
        if modified_number == source_number or modified_shape != original_shape:
            return self._outcome(status="undetermined", code="ambiguous_mutation", defect=False, criterion=criterion, expected=expected, refs=refs)
        return self._outcome(status="verified", code="numeric_source_mismatch", defect=True, criterion=criterion, expected=expected, refs=refs)

    def build_verification_record(
        self,
        *,
        outcome: VerificationOutcome,
        verification_id: str,
        label_id: str,
        label_version: int,
        artifact_sha256: str,
        source_id: str,
        source_version: str,
        source_sha256: str,
        created_at: str,
        synthetic: bool,
    ) -> dict[str, Any]:
        record = {
            "schema_version": "verification-record.v1",
            "created_at": created_at,
            "source_id": source_id,
            "source_version": source_version,
            "source_sha256": source_sha256,
            "status": "verification_record",
            "verification_id": verification_id,
            "label_id": label_id,
            "label_version": label_version,
            "artifact_sha256": artifact_sha256,
            "criterion_scope": list(outcome.criterion_scope),
            "synthetic": synthetic,
            "verification_method": f"deterministic:{VERIFIER_ID}:{VERIFIER_VERSION}",
            "verification_status": outcome.verification_status,
            "outcome_code": outcome.outcome_code,
            "content_defect": outcome.content_defect,
            "verifier_id": VERIFIER_ID,
            "verifier_version": VERIFIER_VERSION,
            "verifier_sha256": self.code_sha256,
            "evidence_refs": list(outcome.evidence_refs),
            "dependency_hashes": [self._criterion_contract_sha256],
            "model_provenance": [],
            "independence_class": "deterministic",
            "warnings": [],
            "limitations": list(outcome.limitations),
        }
        validate_record("verification-record.v1", record)
        return record
