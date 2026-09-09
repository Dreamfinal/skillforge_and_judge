"""Validated, non-executing action contract for the Skill Forge Control Center."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from types import MappingProxyType
from typing import Any, Mapping

from skillforge.identifiers import validate_identifier
from skillforge.schemas.validator import SchemaValidationError, validate_record


class ActionContractError(ValueError):
    """Raised when a Control Center action envelope violates the contract."""


class ActionName(str, Enum):
    CAPTURE = "capture.run"
    SEASON_PLAN = "season.plan"
    SEASON_START = "season.start"
    SEASON_STOP = "season.stop"
    FEEDBACK = "boss_review.submit"
    APPROVE = "approve"
    PROMOTE = "champion.promote"
    ROLLBACK = "champion.rollback"
    GC = "gc"


class ActionCapability(str, Enum):
    AVAILABLE = "AVAILABLE"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True, slots=True)
class ActionSpec:
    name: ActionName
    domain_owner: str | None
    domain_backend: str | None
    capability: ActionCapability
    supports_dry_run: bool = False
    confirmation_required: bool = False
    estimate_required: bool = False
    audit_required: bool = True
    auto_promote: bool = False
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for ref in (self.domain_owner, self.domain_backend):
            if ref and ref.startswith(("skillforge.control_center", "skillforge/control_center/")):
                raise ActionContractError("Control Center cannot own canonical action state")
        if self.auto_promote:
            raise ActionContractError("auto_promote must remain false")
        if not self.audit_required:
            raise ActionContractError("all Control Center mutations require audit binding")
        if self.capability is ActionCapability.AVAILABLE and self.domain_backend is None:
            raise ActionContractError("available action requires a canonical domain backend")
        if self.capability is not ActionCapability.AVAILABLE and not self.limitations:
            raise ActionContractError("non-executable action must explain its limitation")


_ACTION_SPECS = MappingProxyType(
    {
        ActionName.CAPTURE: ActionSpec(
            name=ActionName.CAPTURE,
            domain_owner="skillforge.capture",
            domain_backend=None,
            capability=ActionCapability.NOT_IMPLEMENTED,
            limitations=(
                "capture command/state machine is not implemented; provider-bound ledger/capture prerequisites remain gated",
            ),
        ),
        ActionName.SEASON_PLAN: ActionSpec(
            name=ActionName.SEASON_PLAN,
            domain_owner="skillforge.seasons",
            domain_backend=None,
            capability=ActionCapability.NOT_IMPLEMENTED,
            limitations=("season planning runtime/state machine is not implemented",),
        ),
        ActionName.SEASON_START: ActionSpec(
            name=ActionName.SEASON_START,
            domain_owner="skillforge.seasons",
            domain_backend=None,
            capability=ActionCapability.NOT_IMPLEMENTED,
            confirmation_required=True,
            estimate_required=True,
            limitations=("season start/Arena runtime is not implemented and expensive execution is not authorized",),
        ),
        ActionName.SEASON_STOP: ActionSpec(
            name=ActionName.SEASON_STOP,
            domain_owner="skillforge.seasons",
            domain_backend=None,
            capability=ActionCapability.NOT_IMPLEMENTED,
            limitations=("season stop state machine is not implemented",),
        ),
        ActionName.FEEDBACK: ActionSpec(
            name=ActionName.FEEDBACK,
            domain_owner="skillforge.judges.feedback",
            domain_backend="skillforge.judges.feedback.BossFeedbackInbox.submit",
            capability=ActionCapability.NOT_IMPLEMENTED,
            limitations=(
                "append-only feedback backend exists, but no audited Control Center/Core command transaction exists",
            ),
        ),
        ActionName.APPROVE: ActionSpec(
            name=ActionName.APPROVE,
            domain_owner=None,
            domain_backend=None,
            capability=ActionCapability.UNAVAILABLE,
            confirmation_required=True,
            limitations=(
                "no single canonical generic approval owner/state machine exists; approval remains domain-specific",
            ),
        ),
        ActionName.PROMOTE: ActionSpec(
            name=ActionName.PROMOTE,
            domain_owner="skillforge.champions",
            domain_backend=None,
            capability=ActionCapability.NOT_IMPLEMENTED,
            supports_dry_run=True,
            confirmation_required=True,
            limitations=("Phase 10 promotion validator/registry/manual promote command is not implemented",),
        ),
        ActionName.ROLLBACK: ActionSpec(
            name=ActionName.ROLLBACK,
            domain_owner="skillforge.champions",
            domain_backend=None,
            capability=ActionCapability.NOT_IMPLEMENTED,
            supports_dry_run=True,
            confirmation_required=True,
            limitations=("Phase 10 rollback command/state transition is not implemented",),
        ),
        ActionName.GC: ActionSpec(
            name=ActionName.GC,
            domain_owner="SF-P13-T04",
            domain_backend=None,
            capability=ActionCapability.NOT_IMPLEMENTED,
            supports_dry_run=True,
            confirmation_required=True,
            limitations=("reference-counted GC scan/execute command is not implemented",),
        ),
    }
)


_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_STALE_SENTINELS = frozenset({"*", "any", "latest", "unknown"})
_SUCCESS_RESULTS = frozenset({"VALIDATED", "COMMITTED", "ROLLED_BACK"})


def action_spec(name: ActionName | str) -> ActionSpec:
    try:
        key = name if isinstance(name, ActionName) else ActionName(name)
    except ValueError as exc:
        raise ActionContractError(f"unknown Control Center action: {name!r}") from exc
    return _ACTION_SPECS[key]


def all_action_specs() -> tuple[ActionSpec, ...]:
    return tuple(_ACTION_SPECS[name] for name in ActionName)


def _require_nonempty(record: Mapping[str, Any], field: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ActionContractError(f"{field} must be a non-empty string")
    return value


def validate_action_record(record: Mapping[str, Any]) -> ActionSpec:
    """Validate a control-action.v1 envelope without executing any domain mutation."""

    try:
        validate_record("control-action.v1", record)
    except SchemaValidationError as exc:
        raise ActionContractError(str(exc)) from exc

    spec = action_spec(_require_nonempty(record, "action"))
    _require_nonempty(record, "actor")
    _require_nonempty(record, "authority")
    expected_version = _require_nonempty(record, "expected_version")
    _require_nonempty(record, "audit_event_id")
    _require_nonempty(record, "source_id")
    _require_nonempty(record, "source_version")
    _require_nonempty(record, "status")

    if expected_version.casefold() in _STALE_SENTINELS:
        raise ActionContractError("expected_version must name an exact observed version")

    request_sha256 = record["request_sha256"]
    if not isinstance(request_sha256, str) or _DIGEST_RE.fullmatch(request_sha256) is None:
        raise ActionContractError("request_sha256 must bind the exact request/input bytes")

    try:
        validate_identifier(record["control_action_id"], "control_action_id")
    except (TypeError, ValueError) as exc:
        raise ActionContractError("invalid control_action_id") from exc

    if record["auto_promote"] is not False:
        raise ActionContractError("auto_promote must remain false")
    if record["dry_run"] and not spec.supports_dry_run:
        raise ActionContractError(f"{spec.name.value} has no canonical dry-run semantics")

    result_status = record["result_status"]
    if spec.capability is not ActionCapability.AVAILABLE:
        if result_status in _SUCCESS_RESULTS:
            raise ActionContractError(
                f"{spec.name.value} cannot report {result_status} while capability is {spec.capability.value}"
            )
        if record["status"] != spec.capability.value:
            raise ActionContractError("non-executable action status must expose its capability state")
        limitations = record.get("limitations")
        if not isinstance(limitations, list) or not limitations:
            raise ActionContractError("non-executable action must carry limitations")
        return spec

    if result_status in _SUCCESS_RESULTS and spec.confirmation_required:
        if not record["dry_run"] and record["confirmed"] is not True:
            raise ActionContractError("successful execution requires explicit confirmation")
    return spec
