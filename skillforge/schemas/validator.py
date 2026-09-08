from __future__ import annotations

import json
import re
from hashlib import sha256
from pathlib import Path
from typing import Any, Mapping

SCHEMA_NAMES = (
    "case-record.v1",
    "annotation.v1",
    "capsule-manifest.v1",
    "arena-pack.v1",
    "candidate.v1",
    "match-result.v1",
    "season-manifest.v1",
    "champion.v1",
    "judge-release.v1",
    "constitution-release.v1",
    "calibration-release.v1",
    "attribution.v1",
    "boss-feedback.v1",
    "control-action.v1",
    "capture-policy.v1",
    "promotion-policy.v1",
    "reference-label.v1",
    "verification-record.v1",
    "perturbation-provenance.v1",
    "exposure-record.v1",
    "audit-selection.v1",
    "audit-result.v1",
)

_SCHEMA_DIR = Path(__file__).resolve().parent
_STRICT_HASH_RE = re.compile(r"^[0-9a-f]{64}$")


class SchemaValidationError(ValueError):
    """Raised when a record violates a Skillforge v1 schema contract."""

    def __init__(self, schema_name: str, errors: list[str]):
        self.schema_name = schema_name
        self.errors = tuple(errors)
        super().__init__(f"{schema_name}: " + "; ".join(errors))


def schema_path(schema_name: str) -> Path:
    if schema_name not in SCHEMA_NAMES:
        raise SchemaValidationError(schema_name, ["unknown schema"])
    return _SCHEMA_DIR / f"{schema_name}.json"


def load_schema(schema_name: str) -> dict[str, Any]:
    path = schema_path(schema_name)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SchemaValidationError(schema_name, [f"schema cannot be loaded: {exc}"]) from exc
    if data.get("schema_name") != schema_name or data.get("contract_version") != 1:
        raise SchemaValidationError(schema_name, ["schema metadata mismatch"])
    return data

def _matches_type(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return False


def _validate_field(name: str, value: Any, contract: Mapping[str, Any], errors: list[str]) -> None:
    expected = contract.get("type")
    if not isinstance(expected, str) or not _matches_type(value, expected):
        errors.append(f"{name}: expected {expected}")
        return
    if expected == "string" and not value.strip():
        errors.append(f"{name}: empty string")
    if "const" in contract and value != contract["const"]:
        errors.append(f"{name}: must equal {contract['const']!r}")
    enum = contract.get("enum")
    if enum is not None and value not in enum:
        errors.append(f"{name}: unsupported value {value!r}")
    pattern = contract.get("pattern")
    if pattern and isinstance(value, str) and re.fullmatch(pattern, value) is None:
        errors.append(f"{name}: pattern mismatch")

_NONEMPTY_ARRAYS = {
    "artifact_refs",
    "capsule_ids",
    "case_ids",
    "candidate_ids",
    "arena_pack_ids",
    "judge_release_ids",
    "label_ids",
    "criterion_scope",
    "evidence_refs",
}


def _validate_collections(record: Mapping[str, Any], errors: list[str]) -> None:
    for field in _NONEMPTY_ARRAYS:
        if field in record and isinstance(record[field], list) and not record[field]:
            errors.append(f"{field}: must not be empty")
    for field in ("object_hashes", "dependency_hashes"):
        values = record.get(field)
        if isinstance(values, list):
            for index, value in enumerate(values):
                if not isinstance(value, str) or _STRICT_HASH_RE.fullmatch(value) is None:
                    errors.append(f"{field}[{index}]: invalid sha256")
    source_hashes = record.get("source_hashes")
    if isinstance(source_hashes, dict):
        if not source_hashes:
            errors.append("source_hashes: must not be empty")
        for key, value in source_hashes.items():
            if not isinstance(key, str) or not key.strip():
                errors.append("source_hashes: empty source key")
            if not isinstance(value, str) or _STRICT_HASH_RE.fullmatch(value) is None:
                errors.append(f"source_hashes[{key!r}]: invalid sha256")

def _validate_artifact_refs(record: Mapping[str, Any], errors: list[str]) -> None:
    refs = record.get("artifact_refs")
    if not isinstance(refs, list):
        return
    for index, ref in enumerate(refs):
        if not isinstance(ref, dict):
            errors.append(f"artifact_refs[{index}]: expected object")
            continue
        missing = {"artifact_role", "sha256", "size_bytes"} - set(ref)
        if missing:
            errors.append(f"artifact_refs[{index}]: missing {sorted(missing)}")
            continue
        if not isinstance(ref["artifact_role"], str) or not ref["artifact_role"].strip():
            errors.append(f"artifact_refs[{index}].artifact_role: empty")
        if not isinstance(ref["sha256"], str) or _STRICT_HASH_RE.fullmatch(ref["sha256"]) is None:
            errors.append(f"artifact_refs[{index}].sha256: invalid")
        size = ref["size_bytes"]
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            errors.append(f"artifact_refs[{index}].size_bytes: invalid")


def _validate_balanced_categories(record: Mapping[str, Any], errors: list[str]) -> None:
    categories = record.get("balanced_categories")
    if not isinstance(categories, dict):
        return
    required = {"failure", "borderline", "clean", "exceptional"}
    if set(categories) != required:
        errors.append("balanced_categories: requires failure/borderline/clean/exceptional only")
        return
    for key, value in categories.items():
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            errors.append(f"balanced_categories.{key}: invalid count")

def _validate_numeric_bounds(record: Mapping[str, Any], errors: list[str]) -> None:
    positive = ("annotation_version", "mutation_budget", "label_version", "feedback_version", "close_after_run_groups", "work_unit_limit", "max_age_days")
    for field in positive:
        value = record.get(field)
        if value is not None and isinstance(value, int) and not isinstance(value, bool) and value < 1:
            errors.append(f"{field}: must be >= 1")
    for field in ("random_seed", "seed"):
        value = record.get(field)
        if value is not None and isinstance(value, int) and not isinstance(value, bool) and value < 0:
            errors.append(f"{field}: must be >= 0")
    probability = record.get("inclusion_probability")
    if isinstance(probability, (int, float)) and not isinstance(probability, bool):
        if probability <= 0 or probability > 1:
            errors.append("inclusion_probability: must be > 0 and <= 1")
    weight = record.get("sampling_weight")
    if isinstance(weight, (int, float)) and not isinstance(weight, bool) and weight <= 0:
        errors.append("sampling_weight: must be > 0")


def _validate_reference_label(record: Mapping[str, Any], errors: list[str]) -> None:
    origin = record.get("label_origin")
    verification = record.get("verification_status")
    method = record.get("verification_method")
    eligibility = record.get("benchmark_eligibility")
    criterion_scope = record.get("criterion_scope")
    model_provenance = record.get("model_provenance")

    if origin == "deterministic_verified":
        if verification != "verified" or not isinstance(method, str) or not method.startswith("deterministic:"):
            errors.append("deterministic_verified requires verified deterministic provenance")
        if isinstance(model_provenance, list) and model_provenance:
            errors.append("deterministic_verified cannot carry model provenance")

    if verification in {"verified", "adjudicated"}:
        if record.get("source_sha256") == "unknown" or record.get("artifact_sha256") == "unknown":
            errors.append("verified/adjudicated reference label requires concrete source and artifact hashes")
        verifier_id = record.get("verifier_id")
        verifier_version = record.get("verifier_version")
        verifier_hash = record.get("verifier_sha256")
        if not isinstance(verifier_id, str) or not verifier_id.strip():
            errors.append("verified/adjudicated reference label requires verifier_id")
        if not isinstance(verifier_version, str) or not verifier_version.strip():
            errors.append("verified/adjudicated reference label requires verifier_version")
        if not isinstance(verifier_hash, str) or _STRICT_HASH_RE.fullmatch(verifier_hash) is None:
            errors.append("verified/adjudicated reference label requires concrete verifier_sha256")

    if isinstance(method, str) and method.startswith("claim:") and verification in {"verified", "adjudicated"}:
        errors.append("unresolved claim provenance cannot be a verified reference label")

    if eligibility == "certification_eligible":
        if verification not in {"verified", "adjudicated"}:
            errors.append("certification_eligible requires externally verified/adjudicated evidence")
        if isinstance(method, str) and method.startswith(("model:", "candidate:", "majority:")):
            errors.append("candidate/model-majority-only verification cannot certify a reference label")

    if isinstance(criterion_scope, list):
        broad = {"article", "article-wide", "article_wide", "publication", "whole_article"}
        for scope in criterion_scope:
            if not isinstance(scope, str) or not scope.strip():
                errors.append("criterion_scope entries must be non-empty strings")
            elif scope.lower() in broad:
                errors.append("criterion-scoped reference label cannot expand to article-wide verdict")


def _validate_verification_record(record: Mapping[str, Any], errors: list[str]) -> None:
    verification = record.get("verification_status")
    method = record.get("verification_method")
    independence = record.get("independence_class")
    content_defect = record.get("content_defect")
    outcome_code = record.get("outcome_code")
    criterion_scope = record.get("criterion_scope")

    if verification != "verified" and content_defect is True:
        errors.append("unverified verification record cannot assert a content defect")
    if outcome_code == "operational_error":
        if verification != "undetermined" or content_defect is not False:
            errors.append("operational error must remain undetermined and not a content defect")
    if independence == "deterministic":
        if not isinstance(method, str) or not method.startswith("deterministic:"):
            errors.append("deterministic verification requires deterministic method provenance")
        if record.get("model_provenance"):
            errors.append("deterministic verification cannot carry model provenance")
        if record.get("source_sha256") == "unknown":
            errors.append("deterministic verification requires concrete source hash")
        verifier_hash = record.get("verifier_sha256")
        if not isinstance(verifier_hash, str) or _STRICT_HASH_RE.fullmatch(verifier_hash) is None:
            errors.append("deterministic verification requires concrete verifier_sha256")
    if isinstance(criterion_scope, list):
        broad = {"article", "article-wide", "article_wide", "publication", "whole_article"}
        for scope in criterion_scope:
            if not isinstance(scope, str) or not scope.strip():
                errors.append("criterion_scope entries must be non-empty strings")
            elif scope.lower() in broad:
                errors.append("verification record cannot expand a criterion proof to article-wide verdict")


def _validate_perturbation_provenance(record: Mapping[str, Any], errors: list[str]) -> None:
    parent = record.get("parent_artifact_sha256")
    modified = record.get("modified_artifact_sha256")
    kind = record.get("control_kind")
    if kind == "changed" and parent == modified:
        errors.append("changed perturbation must change artifact bytes")
    if kind == "unchanged" and parent != modified:
        errors.append("unchanged control must preserve artifact bytes")
    target = record.get("targeted_criterion")
    if isinstance(target, str) and target.lower() in {"article", "article-wide", "article_wide", "publication", "whole_article"}:
        errors.append("perturbation must target one criterion, not an article-wide verdict")
    diff = record.get("exact_diff")
    expected_hash = record.get("exact_diff_sha256")
    if isinstance(diff, dict) and isinstance(expected_hash, str):
        payload = json.dumps(diff, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if sha256(payload).hexdigest() != expected_hash:
            errors.append("exact_diff_sha256 does not match exact_diff")


def _validate_boss_feedback(record: Mapping[str, Any], errors: list[str]) -> None:
    abstained = record.get("first_pass_abstained")
    first_verdict = record.get("first_pass_verdict")
    if abstained is True and first_verdict is not None:
        errors.append("abstained first pass must not carry a verdict")
    if abstained is False and (not isinstance(first_verdict, str) or not first_verdict.strip()):
        errors.append("non-abstained first pass requires a verdict")
    blind_hash = record.get("blind_lock_sha256")
    if blind_hash == "unknown":
        errors.append("boss feedback requires a concrete first-pass lock hash")

    ai_revealed = record.get("ai_recommendation_revealed")
    ai_hash = record.get("ai_recommendation_sha256")
    if ai_revealed is True and not isinstance(ai_hash, str):
        errors.append("revealed AI recommendation requires its sha256")
    if ai_revealed is False and ai_hash is not None:
        errors.append("hidden AI recommendation must not carry a recommendation sha256")
    if record.get("feedback_origin") == "ai_proposed" and ai_revealed is not True:
        errors.append("ai_proposed feedback requires post-lock AI reveal")

    explicit = record.get("explicit_owner_confirmation")
    status = record.get("confirmation_status")
    confirmed_by = record.get("confirmed_by")
    if explicit is True:
        if status != "owner_confirmed" or not isinstance(confirmed_by, str) or not confirmed_by.strip():
            errors.append("explicit owner confirmation requires owner_confirmed status and confirmed_by")
        if not record.get("criterion_refs") and record.get("scope") != "attribution_correction":
            errors.append("owner confirmation requires criterion refs outside attribution correction")
    else:
        if status != "pending_confirmation":
            errors.append("unconfirmed feedback must remain pending_confirmation")
        if confirmed_by is not None:
            errors.append("pending feedback must not carry confirmed_by")

    if record.get("scope") == "attribution_correction" and not record.get("target_attribution_id"):
        errors.append("attribution_correction requires target_attribution_id")


def _validate_semantics(schema_name: str, record: Mapping[str, Any], errors: list[str]) -> None:
    _validate_collections(record, errors)
    _validate_artifact_refs(record, errors)
    _validate_balanced_categories(record, errors)
    _validate_numeric_bounds(record, errors)
    if schema_name == "reference-label.v1":
        _validate_reference_label(record, errors)
    elif schema_name == "verification-record.v1":
        _validate_verification_record(record, errors)
    elif schema_name == "boss-feedback.v1":
        _validate_boss_feedback(record, errors)
    elif schema_name == "perturbation-provenance.v1":
        _validate_perturbation_provenance(record, errors)
    elif schema_name == "exposure-record.v1":
        if record.get("event_type") == "exposed" and record.get("visibility_after") == "hidden_certification":
            errors.append("exposed material cannot remain hidden certification material")


def validate_record(schema_name: str, record: Mapping[str, Any]) -> None:
    if not isinstance(record, Mapping):
        raise SchemaValidationError(schema_name, ["record must be a mapping"])
    schema = load_schema(schema_name)
    errors: list[str] = []
    required = schema["required_fields"]
    for field in required:
        if field not in record:
            errors.append(f"missing required field: {field}")
    allowed = set(schema["fields"])
    if not schema.get("allow_extra_fields", False):
        for field in sorted(set(record) - allowed):
            errors.append(f"unknown field: {field}")
    for field, value in record.items():
        contract = schema["fields"].get(field)
        if contract is not None:
            _validate_field(field, value, contract, errors)
    _validate_semantics(schema_name, record, errors)
    if errors:
        raise SchemaValidationError(schema_name, errors)
