"""Command-line interface for Skillforge."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from skillforge.judges.audit import (
    AuditMechanicsError,
    build_audit_ledger,
    build_audit_plan,
    load_frozen_audit_policy,
)
from skillforge.control_center.query_api import (
    ControlQueryError,
    all_control_query_targets,
    query_control_center,
)
from skillforge.control_center.read_models import ReadModelError
from skillforge.judges.metrics import summarize_audit_evidence


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _control_query(args: argparse.Namespace) -> int:
    payload = query_control_center(args.project_root, args.query)
    _write_json(payload, None)
    return 0

def _load_json(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(payload: Mapping[str, Any], output: str | None) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if output:
        Path(output).write_text(text, encoding="utf-8")
        return
    byte_stream = getattr(sys.stdout, "buffer", None)
    if byte_stream is None:
        sys.stdout.write(text)
        return
    byte_stream.write(text.encode("utf-8"))
    byte_stream.flush()


def _decisions_payload(payload: Any) -> list[Mapping[str, Any]]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("decisions"), list):
        return payload["decisions"]
    raise AuditMechanicsError("population JSON must be an array or {\"decisions\": [...]} object")


def _reviews_payload(payload: Any) -> list[Mapping[str, Any]]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("reviews"), list):
        return payload["reviews"]
    raise AuditMechanicsError("reviews JSON must be an array or {\"reviews\": [...]} object")


def _audit_build_queue(args: argparse.Namespace) -> int:
    policy = load_frozen_audit_policy(
        args.policy,
        profile=args.profile,
        mechanics_only=args.mechanics_only,
    )
    decisions = _decisions_payload(_load_json(args.population))
    plan = build_audit_plan(
        decisions,
        frozen_policy=policy,
        population_frame_id=args.frame_id,
        seed=args.seed,
        created_at=args.created_at,
    )
    _write_json(plan, args.output)
    return 0


def _audit_summarize(args: argparse.Namespace) -> int:
    plan = _load_json(args.plan)
    if not isinstance(plan, dict):
        raise AuditMechanicsError("audit plan JSON must be an object")
    reviews = _reviews_payload(_load_json(args.reviews))
    drift = _load_json(args.drift) if args.drift else None
    renewal = _load_json(args.renewal_context) if args.renewal_context else None
    if drift is not None and not isinstance(drift, dict):
        raise AuditMechanicsError("drift JSON must be an object")
    if renewal is not None and not isinstance(renewal, dict):
        raise AuditMechanicsError("renewal context JSON must be an object")
    ledger = build_audit_ledger(plan, reviews=reviews, created_at=args.created_at)
    summary = summarize_audit_evidence(
        plan,
        ledger,
        drift_observations=drift,
        renewal_context=renewal,
    )
    _write_json({"ledger": ledger, "summary": summary}, args.output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level parser without performing any domain action."""

    parser = argparse.ArgumentParser(
        prog="skillforge",
        description="Offline Skillforge development and operations CLI.",
    )
    command = parser.add_subparsers(dest="command")
    control = command.add_parser("control", help="Control Center read-only queries.")
    control_command = control.add_subparsers(dest="control_command")
    query = control_command.add_parser(
        "query",
        help="Read a deterministic Control Center view from canonical sources.",
    )
    query.add_argument(
        "query",
        help="Read-only target: " + ", ".join(all_control_query_targets()),
    )
    query.add_argument(
        "--project-root",
        default=str(PROJECT_ROOT),
        help=argparse.SUPPRESS,
    )
    query.set_defaults(handler=_control_query)

    judge = command.add_parser("judge", help="Judge Council deterministic operations.")
    judge_command = judge.add_subparsers(dest="judge_command")
    audit = judge_command.add_parser("audit", help="Human-audit queue and evidence mechanics.")
    audit_command = audit.add_subparsers(dest="audit_command")

    queue = audit_command.add_parser(
        "build-queue",
        help="Build deterministic random/risk audit queues from a frozen decision frame.",
    )
    queue.add_argument("--population", required=True, help="JSON decision population path.")
    queue.add_argument("--policy", required=True, help="Frozen certification policy JSON path.")
    queue.add_argument("--profile", required=True, help="Policy profile, e.g. proof_only.")
    queue.add_argument("--seed", required=True, help="Recorded deterministic sampling seed.")
    queue.add_argument("--frame-id", required=True, help="Frozen population frame identifier.")
    queue.add_argument("--created-at", required=True, help="Recorded plan creation timestamp.")
    queue.add_argument("--output", help="Optional JSON output path; stdout when omitted.")
    queue.add_argument(
        "--mechanics-only",
        action="store_true",
        help="Allow proposed policy only for deterministic fixture/mechanics proof.",
    )
    queue.set_defaults(handler=_audit_build_queue)

    summarize = audit_command.add_parser(
        "summarize",
        help="Build completion ledger and audit/renewal evidence summary.",
    )
    summarize.add_argument("--plan", required=True, help="Audit plan JSON path.")
    summarize.add_argument("--reviews", required=True, help="Human/synthetic review input JSON path.")
    summarize.add_argument("--created-at", required=True, help="Recorded ledger creation timestamp.")
    summarize.add_argument("--drift", help="Optional drift observation JSON path.")
    summarize.add_argument("--renewal-context", help="Optional renewal timing context JSON path.")
    summarize.add_argument("--output", help="Optional JSON output path; stdout when omitted.")
    summarize.set_defaults(handler=_audit_summarize)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse top-level arguments and execute deterministic domain actions."""

    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        return 0
    try:
        return int(handler(args))
    except (AuditMechanicsError, ControlQueryError, ReadModelError, OSError, json.JSONDecodeError) as exc:
        print(f"skillforge: error: {exc}", file=sys.stderr)
        return 2
