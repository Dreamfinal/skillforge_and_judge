# Runner/Teremetry Polling Architecture — Skillforge/Judge Impact Assessment

**Date:** 2026-09-08  
**Scope:** `skillforge/**` only; `teremetry/**` reviewed read-only  
**Provider source of truth:** `teremetry/docs/skillforge-export-contract.md` (`TM-SF-EXPORT-CONTRACT@0.1.0`)  
**Provider status:** design-only; polling successor schema/implementation not yet confirmed

## Executive result

The announced polling Runner architecture is compatible with the direction of Skillforge/Judge, but it invalidates any implementation that treats a runner run/batch as one sequential 01–09 lifecycle. No Skillforge wire schema was changed in this assessment because the provider contract is not yet versioned.

Current foundations already support several needed properties: attempt-aware identity, explicit missing evidence, superseding snapshots, partial capture/restart, story-family isolation, and Judge insufficient-evidence semantics. The plan required hardening around closure scope, concurrent job isolation, final join binding, QC disposition, timing semantics, execution-mode comparability, and Judge status handling.

## Already supported by current design/plan

- Work-unit identity is attempt-aware: `pipeline_run_id + station_id + stage_attempt_id + unit_id`.
- Retry/revision is not supposed to become an independent production run automatically.
- Teremetry remains authority for canonical run/attempt/unit and normalized native QC/runtime meaning.
- Consumer ingest already plans idempotence, supersedes/as-of snapshots, unbound quarantine, and explicit source loss.
- Passive capture already supports partial receipt, restart recovery, gaps, and `EVIDENCE_LOST` rather than historical reconstruction.
- Story-family splitting already forbids filename resemblance as identity authority and prevents EN/TH/revision leakage across hidden splits.
- Judge already distinguishes insufficient evidence / operational error from candidate quality failure and cannot invent missing evidence.
## Gaps that required plan hardening

| Risk | Impact | Plan response |
|---|---|---|
| Runner session/batch interpreted as one closed run | One completed job could close/count unrelated concurrent jobs | SF-P2-T00/T01 now require provider-declared closure scope and concurrent-job isolation |
| Durable event replay/duplicate/gap not represented in old contract | duplicate attempts or silent lost evidence | SF-P2-T00/T02 require idempotent event/snapshot handling once provider contract confirms semantics |
| 09 join under concurrency not explicit in consumer acceptance | wrong article/image/revision can be fused into one case | SF-P2-T00, P4-T00, P5-T01–T03 require provider-authorized job/market-locale/revision binding |
| Output existence confused with QC success | false PASS/closed evidence | SF-P2-T01, P5-T04, J3-T02 now explicitly reject this inference |
| Single `duration_seconds` style summaries under parallelism | invalid total elapsed and cost/time comparisons | J5-T03 now requires elapsed/active/waiting separation and non-additive parallel elapsed |
| Sequential and polling measurements compared without conditioning | concurrency change could masquerade as efficiency/quality change | P4-T02, J5-T03 and J6-T04 require execution-mode/test-condition strata or non-comparable status |
| Judge selection collapses pending/failed/missing | biased denominators and false quality claims | J3-T02/J5-T03 require explicit status separation |

## Schema assessment

`case-record.v1` remains unchanged deliberately. It currently carries the four-part internal work-unit identity and opaque runtime/pipeline profiles, but it does not prove the future provider's runner-session/batch/job/join/timing semantics. Changing it now would require guessing the provider's new contract.

The identifier runtime is sufficiently generic to derive deterministic IDs from explicit semantic components, and tests now prove distinct concurrent attempts and job/market/locale/revision/attempt variants can remain distinct. This demonstrates capability, not provider binding correctness.

No claim is made that `pipeline_run_id` in the current Skillforge schema maps to the future Runner's session, batch, or job concept. That mapping is blocked until the provider publishes the versioned contract.
## Compatibility requirements prepared now

A semantic-only fixture manifest was added at `skillforge/tests/fixtures/runner_compatibility/requirements.v1.json`. It intentionally defines scenarios, not wire field names.

Required coverage includes legacy sequential baseline, concurrent jobs, forked downstream branches, stage retry versus unit revision, partial/out-of-order evidence, duplicate durable events, missing-event gaps, restart recovery, 09 join binding, similar-name non-identity, QC pending/failed with output present, elapsed/active/waiting time, non-additive parallel elapsed, execution-mode comparability, cross-market/locale/revision/attempt isolation, superseding snapshots, Judge pending/failed/missing states, and bounded retry.

Provider conformance remains PENDING until a versioned polling export contract and fixtures exist. When they arrive, SF-P2-T00 must test both the retained sequential mode and the new polling mode before downstream capture gates rely on the new semantics.

## Tests executed

- `python -m unittest skillforge.tests.test_runner_compatibility_requirements skillforge.tests.test_identifiers -v` from repo root: PASS, 14/14, exit 0.
- `python -m unittest discover -s skillforge/tests -v`: PASS, 25/25, exit 0.
- `python -B skillforge/docs/check_plan_routing.py`: PASS, 172 task definitions / 32 plan parts / 43 active Markdown / 0 errors.
- Protected-path status check for Stations 01–09, `pipeline/**`, and `teremetry/**`: no changes reported.
- One initial targeted unittest invocation was run from the wrong working directory and failed with `ModuleNotFoundError: skillforge`; rerun from repo root passed. No files were changed by that failed invocation.

## Blocked pending Runner/Teremetry

- Exact successor schema/version and whether it is additive or breaking.
- Canonical mapping among runner session, batch, job, stage attempt, unit revision, and existing `pipeline_run_id` semantics.
- Durable event identity, ordering/replay, duplicate handling, and gap-detection contract.
- Provider-authoritative final 09 join identity and lineage semantics.
- Exact elapsed/active/waiting definitions and execution-mode representation.
- Golden provider fixtures for both sequential compatibility and polling architecture.

These blockers do not stop SF-P1-T04 or SF-J1-T02. They block only consumer/schema decisions and live compatibility claims that depend on the successor provider contract.
