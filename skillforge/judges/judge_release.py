"""Operational Judge Release bundle/state contract for SF-J1-T03/T04.

The shared ``judge-release.v1`` schema remains the release-record authority.
This module seals that record together with its frozen constituent release
records and runner/model/runtime provenance, then projects append-only external
state, source drift, and verified pointer mechanics without rewriting sealed bytes.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from skillforge.identifiers import make_judge_release_id
from skillforge.jsonl import DuplicateKeyError, JsonlError, append_record, read_records
from skillforge.schemas.validator import SchemaValidationError, validate_record

BUNDLE_FORMAT = "skillforge.judge-release-bundle.v1"
RECORD_SCHEMA = "judge-release.v1"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_CERTIFIED_STATES = frozenset({"PROVISIONAL_CERTIFIED", "CERTIFIED"})


class JudgeReleaseError(ValueError):
    """Fail-closed Judge Release contract error with a stable code."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def _canonical_bytes(value: Mapping[str, Any]) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def canonical_sha256(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _require_nonempty(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise JudgeReleaseError("missing_provenance", f"{field} must be non-empty")
    return value


def _require_sha256(value: Any, field: str, *, allow_unknown: bool = False) -> str:
    if allow_unknown and value == "unknown":
        return "unknown"
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise JudgeReleaseError("malformed_hash", f"{field} must be lowercase SHA-256")
    return value


def validate_runner_provenance(provenance: Mapping[str, Any]) -> None:
    required = {
        "runner_version",
        "runner_artifact_sha256",
        "model_version",
        "model_sha256",
        "runtime_version",
        "runtime_sha256",
    }
    missing = sorted(required - set(provenance))
    extra = sorted(set(provenance) - required)
    if missing:
        raise JudgeReleaseError("missing_runner_provenance", ", ".join(missing))
    if extra:
        raise JudgeReleaseError("unknown_runner_provenance", ", ".join(extra))
    for field in ("runner_version", "model_version", "runtime_version"):
        _require_nonempty(provenance[field], field)
    for field in ("runner_artifact_sha256", "model_sha256", "runtime_sha256"):
        _require_sha256(provenance[field], field, allow_unknown=True)


def _validate_source_hashes(source_hashes: Mapping[str, Any]) -> None:
    if not isinstance(source_hashes, Mapping) or not source_hashes:
        raise JudgeReleaseError("missing_source_hashes", "source_hashes must be non-empty")
    for source_name, digest in source_hashes.items():
        _require_nonempty(source_name, "source_hashes key")
        _require_sha256(digest, f"source_hashes[{source_name!r}]")


def _validate_shared(schema_name: str, record: Mapping[str, Any]) -> None:
    try:
        validate_record(schema_name, record)
    except SchemaValidationError as exc:
        raise JudgeReleaseError("shared_schema_invalid", str(exc)) from exc


def _merge_limitations(*groups: Iterable[str]) -> list[str]:
    merged: list[str] = []
    for group in groups:
        for item in group:
            if item not in merged:
                merged.append(item)
    return merged


def _release_identity_material(bundle: Mapping[str, Any]) -> dict[str, Any]:
    record = dict(bundle["release_record"])
    record.pop("judge_release_id", None)
    return {
        "release_record": record,
        "constitution_release": bundle["constitution_release"],
        "calibration_release": bundle["calibration_release"],
        "runner_provenance": bundle["runner_provenance"],
    }


def _validate_approval_boundary(
    release_record: Mapping[str, Any],
    constitution_release: Mapping[str, Any],
    calibration_release: Mapping[str, Any],
) -> None:
    certification = release_record["certification_status"]
    activation = release_record["activation_status"]
    approved_by = release_record.get("approved_by")

    if approved_by is not None:
        _require_nonempty(approved_by, "approved_by")
    if activation == "ACTIVE" and approved_by is None:
        raise JudgeReleaseError("approval_required", "ACTIVE release requires explicit approval")
    if certification in _CERTIFIED_STATES:
        if approved_by is None:
            raise JudgeReleaseError("approval_required", f"{certification} requires explicit approval")
        if release_record["certification_report_sha256"] == "unknown":
            raise JudgeReleaseError("certification_evidence_missing", "certified state requires report hash")

    if activation == "ACTIVE" or certification in _CERTIFIED_STATES:
        if constitution_release["approval_status"] != "APPROVED":
            raise JudgeReleaseError("constitution_not_approved", "proposal cannot become active/certified")
        if calibration_release["approval_status"] != "APPROVED":
            raise JudgeReleaseError("calibration_not_approved", "calibration must be approved first")


def validate_frozen_bundle(bundle: Mapping[str, Any]) -> None:
    required = {
        "bundle_format",
        "record_schema",
        "release_identity_sha256",
        "release_record",
        "constitution_release",
        "calibration_release",
        "runner_provenance",
    }
    missing = sorted(required - set(bundle))
    extra = sorted(set(bundle) - required)
    if missing:
        raise JudgeReleaseError("missing_bundle_field", ", ".join(missing))
    if extra:
        raise JudgeReleaseError("unknown_bundle_field", ", ".join(extra))
    if bundle["bundle_format"] != BUNDLE_FORMAT or bundle["record_schema"] != RECORD_SCHEMA:
        raise JudgeReleaseError("bundle_contract_mismatch", "unexpected bundle/schema version")

    record = bundle["release_record"]
    constitution = bundle["constitution_release"]
    calibration = bundle["calibration_release"]
    runner = bundle["runner_provenance"]
    if not all(isinstance(value, Mapping) for value in (record, constitution, calibration, runner)):
        raise JudgeReleaseError("bundle_shape_invalid", "release components must be mappings")

    _validate_shared("constitution-release.v1", constitution)
    _validate_shared("calibration-release.v1", calibration)
    if "source_hashes" in record:
        _validate_source_hashes(record["source_hashes"])
    _validate_shared(RECORD_SCHEMA, record)
    validate_runner_provenance(runner)

    if calibration["constitution_id"] != constitution["constitution_id"]:
        raise JudgeReleaseError("calibration_constitution_mismatch", "calibration binds another Constitution")
    if record["constitution_id"] != constitution["constitution_id"]:
        raise JudgeReleaseError("constitution_binding_mismatch", "record Constitution ID differs")
    if record["constitution_sha256"] != constitution["constitution_sha256"]:
        raise JudgeReleaseError("constitution_binding_mismatch", "record Constitution hash differs")
    if record["calibration_release_id"] != calibration["calibration_release_id"]:
        raise JudgeReleaseError("calibration_binding_mismatch", "record calibration ID differs")
    if record["calibration_sha256"] != calibration["calibration_sha256"]:
        raise JudgeReleaseError("calibration_binding_mismatch", "record calibration hash differs")

    runner_manifest_sha256 = canonical_sha256(runner)
    if record["runner_version"] != runner["runner_version"]:
        raise JudgeReleaseError("runner_binding_mismatch", "runner version differs")
    if record["runner_sha256"] != runner_manifest_sha256:
        raise JudgeReleaseError("runner_binding_mismatch", "runner provenance manifest hash differs")

    _require_nonempty(record["aggregator_version"], "aggregator_version")
    _require_sha256(record["aggregator_sha256"], "aggregator_sha256", allow_unknown=True)
    _validate_approval_boundary(record, constitution, calibration)

    required_limitations = _merge_limitations(
        constitution.get("limitations", []), calibration.get("limitations", [])
    )
    if not set(required_limitations).issubset(set(record.get("limitations", []))):
        raise JudgeReleaseError("limitation_provenance_lost", "constituent limitations must persist")

    expected_hash = canonical_sha256(_release_identity_material(bundle))
    _require_sha256(bundle["release_identity_sha256"], "release_identity_sha256")
    if bundle["release_identity_sha256"] != expected_hash:
        raise JudgeReleaseError("release_hash_mismatch", "release identity hash is inconsistent")
    expected_id = make_judge_release_id(release_identity_sha256=expected_hash)
    if record["judge_release_id"] != expected_id:
        raise JudgeReleaseError("release_id_mismatch", "judge_release_id is inconsistent with release hash")


def build_judge_release_bundle(
    *,
    constitution_release: Mapping[str, Any],
    calibration_release: Mapping[str, Any],
    runner_provenance: Mapping[str, Any],
    aggregator_version: str,
    aggregator_sha256: str,
    source_hashes: Mapping[str, str],
    created_at: str,
    effective_at: str,
    certification_report_sha256: str = "unknown",
    certification_status: str = "DRAFT",
    activation_status: str = "INACTIVE",
    source_compatibility: str = "CURRENT",
    approved_by: str | None = None,
    limitations: Iterable[str] = (),
    warnings: Iterable[str] = (),
) -> dict[str, Any]:
    """Seal an immutable Judge Release bundle without activating it implicitly."""

    _validate_shared("constitution-release.v1", constitution_release)
    _validate_shared("calibration-release.v1", calibration_release)
    validate_runner_provenance(runner_provenance)
    _validate_source_hashes(source_hashes)
    _require_nonempty(aggregator_version, "aggregator_version")
    _require_sha256(aggregator_sha256, "aggregator_sha256", allow_unknown=True)
    _require_sha256(
        certification_report_sha256,
        "certification_report_sha256",
        allow_unknown=True,
    )

    merged_limitations = _merge_limitations(
        constitution_release.get("limitations", []),
        calibration_release.get("limitations", []),
        limitations,
    )
    record: dict[str, Any] = {
        "schema_version": RECORD_SCHEMA,
        "created_at": created_at,
        "source_id": constitution_release["source_id"],
        "source_version": constitution_release["source_version"],
        "source_sha256": constitution_release["source_sha256"],
        "status": "FROZEN",
        "constitution_id": constitution_release["constitution_id"],
        "calibration_release_id": calibration_release["calibration_release_id"],
        "constitution_sha256": constitution_release["constitution_sha256"],
        "calibration_sha256": calibration_release["calibration_sha256"],
        "runner_version": runner_provenance["runner_version"],
        "runner_sha256": canonical_sha256(runner_provenance),
        "aggregator_version": aggregator_version,
        "aggregator_sha256": aggregator_sha256,
        "source_hashes": dict(source_hashes),
        "certification_report_sha256": certification_report_sha256,
        "certification_status": certification_status,
        "activation_status": activation_status,
        "source_compatibility": source_compatibility,
        "effective_at": effective_at,
        "frozen_bundle": True,
        "limitations": merged_limitations,
        "warnings": list(warnings),
    }
    if approved_by is not None:
        record["approved_by"] = approved_by

    provisional_bundle: dict[str, Any] = {
        "bundle_format": BUNDLE_FORMAT,
        "record_schema": RECORD_SCHEMA,
        "release_identity_sha256": "0" * 64,
        "release_record": record,
        "constitution_release": copy.deepcopy(dict(constitution_release)),
        "calibration_release": copy.deepcopy(dict(calibration_release)),
        "runner_provenance": copy.deepcopy(dict(runner_provenance)),
    }
    release_hash = canonical_sha256(_release_identity_material(provisional_bundle))
    record["judge_release_id"] = make_judge_release_id(release_identity_sha256=release_hash)
    provisional_bundle["release_identity_sha256"] = release_hash

    validate_frozen_bundle(provisional_bundle)
    return provisional_bundle


def seal_bundle_bytes(bundle: Mapping[str, Any]) -> bytes:
    """Return deterministic sealed bytes after full validation."""
    validate_frozen_bundle(bundle)
    return _canonical_bytes(bundle)


def sealed_bundle_sha256(bundle: Mapping[str, Any]) -> str:
    return hashlib.sha256(seal_bundle_bytes(bundle)).hexdigest()


def verify_release_source_bindings(
    bundle: Mapping[str, Any],
    source_bindings: Mapping[str, str | os.PathLike[str]],
) -> dict[str, Any]:
    """Verify frozen source hashes against explicitly bound source files.

    Missing, invalid, unreadable, or mismatched expected sources fail closed to
    ``OUTDATED``. Extra bindings are ignored because they are not part of the
    frozen release snapshot.
    """
    validate_frozen_bundle(bundle)
    expected_hashes = bundle["release_record"]["source_hashes"]
    checks: list[dict[str, Any]] = []
    compatible = True

    for source_name in sorted(expected_hashes):
        expected_sha256 = expected_hashes[source_name]
        binding = source_bindings.get(source_name)
        check: dict[str, Any] = {
            "source_name": source_name,
            "expected_sha256": expected_sha256,
        }
        if binding is None:
            compatible = False
            check["status"] = "BINDING_MISSING"
            checks.append(check)
            continue

        try:
            path = Path(binding)
        except (TypeError, ValueError):
            compatible = False
            check["status"] = "BINDING_INVALID"
            checks.append(check)
            continue

        check["path"] = str(path)
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            compatible = False
            check["status"] = "SOURCE_MISSING"
            checks.append(check)
            continue
        except OSError as exc:
            compatible = False
            check["status"] = "SOURCE_UNREADABLE"
            check["error_type"] = type(exc).__name__
            checks.append(check)
            continue

        actual_sha256 = hashlib.sha256(data).hexdigest()
        check["actual_sha256"] = actual_sha256
        if actual_sha256 != expected_sha256:
            compatible = False
            check["status"] = "HASH_MISMATCH"
        else:
            check["status"] = "MATCH"
        checks.append(check)

    return {
        "release_identity_sha256": bundle["release_identity_sha256"],
        "source_compatibility": "CURRENT" if compatible else "OUTDATED",
        "checks": checks,
    }


def _read_event_log(path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    try:
        return read_records(path)
    except (JsonlError, OSError) as exc:
        raise JudgeReleaseError("state_event_log_invalid", str(exc)) from exc


def _events_for_release(
    bundle: Mapping[str, Any], events: Iterable[Mapping[str, Any]]
) -> list[Mapping[str, Any]]:
    release_hash = bundle["release_identity_sha256"]
    return [event for event in events if event.get("release_identity_sha256") == release_hash]


def _source_drift_event(
    bundle: Mapping[str, Any], *, occurred_at: str, actor: str
) -> dict[str, Any]:
    _require_nonempty(occurred_at, "occurred_at")
    _require_nonempty(actor, "actor")
    material = {
        "release_identity_sha256": bundle["release_identity_sha256"],
        "event_type": "SOURCE_COMPATIBILITY_SET",
        "value": "OUTDATED",
        "occurred_at": occurred_at,
        "actor": actor,
    }
    return {"event_id": canonical_sha256(material), **material}


def detect_and_record_source_drift(
    bundle: Mapping[str, Any],
    source_bindings: Mapping[str, str | os.PathLike[str]],
    *,
    event_log_path: str | os.PathLike[str],
    occurred_at: str,
    actor: str,
) -> dict[str, Any]:
    """Detect source drift and append one external OUTDATED event when needed.

    The detector never writes CURRENT, never rewrites the sealed bundle, and
    leaves an already-OUTDATED projection OUTDATED on repeated checks.
    """
    detection = verify_release_source_bindings(bundle, source_bindings)
    existing = _read_event_log(event_log_path)
    release_events = _events_for_release(bundle, existing)
    state = project_release_state(bundle, release_events)

    if state["source_compatibility"] == "OUTDATED":
        return {
            **detection,
            "projected_source_compatibility": "OUTDATED",
            "event_appended": False,
            "event": None,
        }

    if detection["source_compatibility"] == "CURRENT":
        return {
            **detection,
            "projected_source_compatibility": "CURRENT",
            "event_appended": False,
            "event": None,
        }

    event = _source_drift_event(bundle, occurred_at=occurred_at, actor=actor)
    appended = True
    try:
        append_record(event_log_path, event, key_field="event_id")
    except DuplicateKeyError:
        appended = False
    except (JsonlError, OSError) as exc:
        raise JudgeReleaseError("state_event_append_failed", str(exc)) from exc

    persisted = _read_event_log(event_log_path)
    projected = project_release_state(bundle, _events_for_release(bundle, persisted))
    if projected["source_compatibility"] != "OUTDATED":
        raise JudgeReleaseError(
            "state_event_projection_failed", "drift event did not project OUTDATED"
        )
    return {
        **detection,
        "projected_source_compatibility": "OUTDATED",
        "event_appended": appended,
        "event": event,
    }


def validate_new_producer_season_release(
    bundle: Mapping[str, Any],
    source_bindings: Mapping[str, str | os.PathLike[str]],
    events: Iterable[Mapping[str, Any]] = (),
) -> dict[str, str]:
    """Fail closed unless a new Producer Season can verify sources as CURRENT."""
    detection = verify_release_source_bindings(bundle, source_bindings)
    state = project_release_state(bundle, events)
    if (
        detection["source_compatibility"] != "CURRENT"
        or state["source_compatibility"] != "CURRENT"
    ):
        raise JudgeReleaseError(
            "producer_season_source_outdated",
            "new Producer Season requires a CURRENT Judge Release source snapshot",
        )
    return state


def _validate_active_pointer_eligibility(
    bundle: Mapping[str, Any],
    source_bindings: Mapping[str, str | os.PathLike[str]],
    state_events: Iterable[Mapping[str, Any]],
) -> dict[str, str]:
    validate_frozen_bundle(bundle)
    detection = verify_release_source_bindings(bundle, source_bindings)
    state = project_release_state(bundle, state_events)
    record = bundle["release_record"]

    if (
        detection["source_compatibility"] != "CURRENT"
        or state["source_compatibility"] != "CURRENT"
    ):
        raise JudgeReleaseError(
            "active_pointer_source_outdated", "active pointer cannot select OUTDATED release"
        )
    if state["activation"] != "ACTIVE":
        raise JudgeReleaseError(
            "active_pointer_release_inactive", "release must already be explicitly ACTIVE"
        )
    if record["certification_status"] not in _CERTIFIED_STATES:
        raise JudgeReleaseError(
            "active_pointer_release_not_certified",
            "release must already be PROVISIONAL_CERTIFIED or CERTIFIED",
        )
    if record.get("approved_by") is None:
        raise JudgeReleaseError(
            "active_pointer_approval_missing", "release must carry explicit approval provenance"
        )
    if bundle["constitution_release"]["approval_status"] != "APPROVED":
        raise JudgeReleaseError(
            "active_pointer_constitution_unapproved", "Constitution must already be APPROVED"
        )
    if bundle["calibration_release"]["approval_status"] != "APPROVED":
        raise JudgeReleaseError(
            "active_pointer_calibration_unapproved", "Calibration must already be APPROVED"
        )
    return state


def project_active_release_pointer(
    events: Iterable[Mapping[str, Any]],
) -> dict[str, Any] | None:
    """Project the latest validated active-pointer event from an append-only log."""
    required = {
        "event_id",
        "event_type",
        "release_identity_sha256",
        "judge_release_id",
        "sealed_bundle_sha256",
        "occurred_at",
        "actor",
    }
    pointer: dict[str, Any] | None = None
    for event in events:
        if set(event) != required or event.get("event_type") != "ACTIVE_RELEASE_POINTER_SET":
            raise JudgeReleaseError(
                "active_pointer_event_invalid", "pointer event fields/type must match contract"
            )
        _require_sha256(event["event_id"], "event_id")
        _require_sha256(event["release_identity_sha256"], "release_identity_sha256")
        _require_sha256(event["sealed_bundle_sha256"], "sealed_bundle_sha256")
        _require_nonempty(event["judge_release_id"], "judge_release_id")
        _require_nonempty(event["occurred_at"], "occurred_at")
        _require_nonempty(event["actor"], "actor")
        material = {key: event[key] for key in required if key != "event_id"}
        if event["event_id"] != canonical_sha256(material):
            raise JudgeReleaseError(
                "active_pointer_event_invalid", "pointer event identity is inconsistent"
            )
        pointer = dict(event)
    return pointer

def assign_active_release_pointer(
    pointer_log_path: str | os.PathLike[str],
    bundle: Mapping[str, Any],
    source_bindings: Mapping[str, str | os.PathLike[str]],
    state_events: Iterable[Mapping[str, Any]],
    *,
    occurred_at: str,
    actor: str,
) -> dict[str, Any]:
    """Append a verified active-pointer event without activating any release."""
    _require_nonempty(occurred_at, "occurred_at")
    _require_nonempty(actor, "actor")
    _validate_active_pointer_eligibility(bundle, source_bindings, state_events)
    material = {
        "event_type": "ACTIVE_RELEASE_POINTER_SET",
        "release_identity_sha256": bundle["release_identity_sha256"],
        "judge_release_id": bundle["release_record"]["judge_release_id"],
        "sealed_bundle_sha256": sealed_bundle_sha256(bundle),
        "occurred_at": occurred_at,
        "actor": actor,
    }
    event = {"event_id": canonical_sha256(material), **material}
    project_active_release_pointer([event])
    try:
        append_record(pointer_log_path, event, key_field="event_id")
    except DuplicateKeyError:
        pass
    except (JsonlError, OSError) as exc:
        raise JudgeReleaseError("active_pointer_append_failed", str(exc)) from exc
    return event


def project_release_state(
    bundle: Mapping[str, Any], events: Iterable[Mapping[str, Any]] = ()
) -> dict[str, str]:
    """Project external release state while preserving sealed bundle bytes."""
    validate_frozen_bundle(bundle)
    record = bundle["release_record"]
    state = {
        "certification": record["certification_status"],
        "activation": record["activation_status"],
        "source_compatibility": record["source_compatibility"],
    }
    for event in events:
        _apply_state_event(bundle, state, event)
    return state


def _apply_state_event(
    bundle: Mapping[str, Any],
    state: dict[str, str],
    event: Mapping[str, Any],
) -> None:
    required = {"release_identity_sha256", "event_type", "value", "occurred_at", "actor"}
    fields = set(event)
    if fields not in (required, required | {"event_id"}):
        raise JudgeReleaseError("state_event_invalid", "event fields must match contract")
    if "event_id" in event:
        _require_sha256(event["event_id"], "event_id")
    if event["release_identity_sha256"] != bundle["release_identity_sha256"]:
        raise JudgeReleaseError("state_event_release_mismatch", "event targets another release")
    _require_nonempty(event["occurred_at"], "occurred_at")
    _require_nonempty(event["actor"], "actor")

    event_type = event["event_type"]
    value = event["value"]
    if event_type == "ACTIVATION_STATUS_SET":
        if value not in {"INACTIVE", "ACTIVE", "PREVIOUS", "RETIRED"}:
            raise JudgeReleaseError("state_event_invalid", "invalid activation status")
        state["activation"] = value
    elif event_type == "SOURCE_COMPATIBILITY_SET":
        if value not in {"CURRENT", "OUTDATED"}:
            raise JudgeReleaseError("state_event_invalid", "invalid source compatibility")
        state["source_compatibility"] = value
    else:
        raise JudgeReleaseError("state_event_invalid", "certification is frozen into a new release")
