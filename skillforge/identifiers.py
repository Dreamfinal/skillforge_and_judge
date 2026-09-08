"""Deterministic, namespaced identifier utilities for Skillforge.

Identifiers are derived only from caller-supplied identity components.  This module
performs no filesystem, network, model, or production access and does not infer
lineage or version identity that the caller did not provide.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Mapping, TypeAlias

IdentityValue: TypeAlias = str | int

IDENTIFIER_FAMILIES = (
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
)

_FAMILY_SET = frozenset(IDENTIFIER_FAMILIES)
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_NAMESPACE_VERSION = "skillforge.identifier.v1"


class IdentifierError(ValueError):
    """Raised when an identifier family, value, or identity component is invalid."""


def _validate_family(family: str) -> str:
    if not isinstance(family, str) or family not in _FAMILY_SET:
        raise IdentifierError(f"unsupported identifier family: {family!r}")
    return family


def _validate_identity_value(name: str, value: object) -> IdentityValue:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise IdentifierError(
            f"identity component {name!r} must be a non-empty string or integer"
        )
    if isinstance(value, str) and not value.strip():
        raise IdentifierError(f"identity component {name!r} must not be empty")
    return value


def _canonical_identity(identity: Mapping[str, object]) -> dict[str, IdentityValue]:
    if not identity:
        raise IdentifierError("at least one identity component is required")

    canonical: dict[str, IdentityValue] = {}
    for name, value in identity.items():
        if not isinstance(name, str) or not name.strip():
            raise IdentifierError("identity component names must be non-empty strings")
        canonical[name] = _validate_identity_value(name, value)
    return canonical


def generate_identifier(family: str, /, **identity: object) -> str:
    """Generate a deterministic identifier from explicit identity components.

    Component names are part of the identity.  JSON key sorting makes mapping order
    irrelevant, while the family-specific namespace prevents accidental cross-family
    equality for the same fixture components.
    """

    family = _validate_family(family)
    canonical = _canonical_identity(identity)
    payload = {
        "identity": canonical,
        "namespace": f"{_NAMESPACE_VERSION}:{family}",
    }
    encoded = json.dumps(
        payload,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    digest = hashlib.sha256(encoded).hexdigest()
    return f"{family}__{digest}"


def identifier_family(identifier: str) -> str:
    """Return the validated family encoded in *identifier*."""

    if not isinstance(identifier, str):
        raise IdentifierError("identifier must be a string")
    family, separator, digest = identifier.partition("__")
    if not separator:
        raise IdentifierError("identifier is missing the family separator")
    _validate_family(family)
    if not _DIGEST_RE.fullmatch(digest):
        raise IdentifierError("identifier digest must be 64 lowercase hexadecimal chars")
    return family


def validate_identifier(identifier: str, family: str | None = None) -> str:
    """Validate identifier syntax and, optionally, its required family."""

    actual_family = identifier_family(identifier)
    if family is not None:
        expected_family = _validate_family(family)
        if actual_family != expected_family:
            raise IdentifierError(
                f"identifier family {actual_family!r} does not match {expected_family!r}"
            )
    return identifier


def work_unit_identity_key(
    *,
    pipeline_run_id: str,
    station_id: str,
    stage_attempt_id: str,
    unit_id: str,
) -> tuple[str, str, str, str]:
    """Validate and return the mandatory four-part Work Unit identity key.

    This preserves the Section 9 identity contract without deriving or guessing any
    lineage/version fields.
    """

    validate_identifier(pipeline_run_id, "pipeline_run_id")
    if not isinstance(station_id, str) or not station_id.strip():
        raise IdentifierError("station_id must be a non-empty string")
    validate_identifier(stage_attempt_id, "stage_attempt_id")
    validate_identifier(unit_id, "unit_id")
    return pipeline_run_id, station_id, stage_attempt_id, unit_id


def make_pipeline_run_id(**identity: object) -> str:
    return generate_identifier("pipeline_run_id", **identity)


def make_stage_attempt_id(**identity: object) -> str:
    return generate_identifier("stage_attempt_id", **identity)


def make_unit_id(**identity: object) -> str:
    return generate_identifier("unit_id", **identity)


def make_case_id(**identity: object) -> str:
    return generate_identifier("case_id", **identity)


def make_capsule_id(**identity: object) -> str:
    return generate_identifier("capsule_id", **identity)


def make_arena_pack_id(**identity: object) -> str:
    return generate_identifier("arena_pack_id", **identity)


def make_season_id(**identity: object) -> str:
    return generate_identifier("season_id", **identity)


def make_candidate_id(**identity: object) -> str:
    return generate_identifier("candidate_id", **identity)


def make_champion_id(**identity: object) -> str:
    return generate_identifier("champion_id", **identity)


def make_judge_release_id(**identity: object) -> str:
    return generate_identifier("judge_release_id", **identity)


def make_constitution_id(**identity: object) -> str:
    return generate_identifier("constitution_id", **identity)


def make_calibration_release_id(**identity: object) -> str:
    return generate_identifier("calibration_release_id", **identity)


def make_attribution_id(**identity: object) -> str:
    return generate_identifier("attribution_id", **identity)


def make_boss_review_id(**identity: object) -> str:
    return generate_identifier("boss_review_id", **identity)


def make_control_action_id(**identity: object) -> str:
    return generate_identifier("control_action_id", **identity)
