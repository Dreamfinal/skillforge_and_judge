# SF-J5-T00 — Judge Certification Acceptance Policy Closeout

**Task:** `SF-J5-T00`  
**Result:** `COMPLETE` for proposed-policy scope  
**Policy status:** `PROPOSED_NOT_APPROVED` / `NOT_CERTIFIED`  
**Date:** 2026-09-09

## Scope completed

Created a versioned proposed Judge certification acceptance policy under the canonical T00 write scope. The policy is deterministic configuration only: it does not call a model, evaluate a live Judge, issue a certificate, activate a Judge Release, or alter any native rubric/business rule.

Policy artifacts:

- `skillforge/judges/config/certification-policies/sf-j5-t00.v1.json`
- `skillforge/judges/config/certification-policies/sf-j5-t00.v1.sha256`
- SHA-256: `41db7ba754c25415c936ff75c0e5d31ae8d6dcb88f3657551f5778b816da33c7`
- Tests: `skillforge/tests/test_judge_certification_policy.py`

## Policy provenance and authority boundary

The policy implements the proposal contract for `SF-JUDGE-019` and `SF-JUDGE-025–028`. Numeric values are explicitly marked `AI_PROPOSED_ENGINEERING_VALUES`, with `owner_approved=false`, no approval reference, `active=false`, and `usable_for_live_certification=false`.

Development evidence remains mechanics-only: verified T05 fixture coverage is `real=0 / synthetic=5`. No live Judge calibration, accuracy benchmark, human audit, Arena, Replay, Candidate Generation, Tournament, Promote, Rollback, certificate issuance, or activation was run by this task.

## Proposed acceptance profiles

The policy separates `proof_only` from `editorial` scope. Both require explicit numeric thresholds with no runtime fallback/default.

| Proposed threshold | proof_only | editorial |
|---|---:|---:|
| critical false-pass rate max | 0.00 | 0.00 |
| false-fail rate max | 0.02 | 0.08 |
| criterion alignment min | 0.98 | 0.92 |
| pairwise alignment min | 0.95 | 0.90 |
| repeat consistency min | 0.99 | 0.96 |
| decisive coverage min | 0.98 | 0.90 |
| operational error rate max | 0.01 | 0.02 |
| independent story families min | 20 | 60 |
| cases per required subgroup min | 5 | 10 |
| real independent families min | 10 | 48 |
| real case fraction min | 0.50 | 0.80 |
| synthetic case fraction max | 0.50 | 0.20 |

These are proposal values only. Live use requires an owner-approved frozen policy version and independent evidence from later J5 tasks.

`proof_only` permits certification-evidence checks only; it does not permit Title Match judgment. `editorial` defines a Title Match action but any scope mismatch returns `OUT_OF_SCOPE_BLOCK`, and activation remains a separate explicit-approval boundary.

## Audit, renewal, expiry, drift, and reuse

The frozen proposal includes scope-specific random-audit minimums/rates, full review of risk queues, renewal cadence, decision-count renewal boundaries, expiry windows, human-review minute budgets, critical drift pause triggers, source-hash invalidation, and new-domain/locale review gates.

Human response gaps remain pending; convenient replacement of difficult sampled cases is forbidden. Exhausted review budget does not approve missing evidence and cannot be used to lower coverage silently.

Benchmark rules use `story_family` as the independence unit. Synthetic descendants and multilocale/revision variants of the same story do not add independent-family count. Adaptive hidden-benchmark reuse after Judge/policy change is proposed as zero; hidden-label exposure retires the affected family to learning/regression use. Real and synthetic denominators remain separate.

## Acceptance evidence

Targeted T00 tests: `python -m unittest skillforge.tests.test_judge_certification_policy -v` → **12/12 PASS**, exit 0.

Negative/guard coverage includes:

- inaccurate but perfectly repeatable Judge fails on critical false-pass threshold;
- all-abstain fails decisive coverage despite zero false-pass count;
- hard-gate failure and pending evidence precede aggregate metrics;
- out-of-scope certificate blocks Title Match and proof-only scope cannot claim that action;
- `ai_proposed`, model-majority-only, candidate self-label, and same-Judge-generated truth are ineligible;
- removing a required numeric field makes the policy invalid instead of applying a default;
- proposed metrics can only reach `MEETS_PROPOSED_METRIC_GATE_NOT_CERTIFIED`;
- proposed numeric policy cannot activate without approved/frozen state plus explicit approval reference.

## Regression and closeout commands

- T05 + T02 + T07 + T00 regression: **47/47 PASS**, exit 0.
- Full Skillforge suite: `python -m unittest discover -s skillforge/tests -v` → **203/203 PASS**, exit 0.
- `python -m skillforge --help` → PASS, exit 0.
- `python -B skillforge/docs/check_plan_routing.py` → PASS, `173 tasks / 32 parts / 43 active Markdown / 0 errors`, exit 0.
- `python -B skillforge/docs/check_plan_routing.py --self-test` → PASS, `9/9` negative cases, exit 0.
- `python -m skillforge docs check` → `NOT_IMPLEMENTED` / unrecognized arguments, exit 2.
- Serena diagnostics for `skillforge/tests/test_judge_certification_policy.py` → **0 diagnostics**.

## Manual Document Contract review

Because `python -m skillforge docs check` is not implemented, T00 used the documented manual gate:

- Canonical ownership: PASS — policy config is under T00 canonical write scope; Judge rules remain owned by `judges/design_spec.md`.
- Rule references: PASS — policy cites `SF-JUDGE-019` and `SF-JUDGE-025–028`; no Design/Constitution rule was modified.
- Dependency review: PASS — J1/J3/T01/T05/T02/T07 dependency baseline passed 109/109 before implementation.
- Current-state pointer: updated only after all T00 tests/gates passed.
- Generated docs: NOT_IMPLEMENTED; no generated document was edited by T00.
- Broken routing links: 0 via standalone routing check.
- Stale active document introduced by T00: none identified; plan/design versions were not changed.

## Safety and remaining gates

Protected Production/Station 01–09, `pipeline/**`, `teremetry/**`, root files, and immutable `skillforge/judges/source/**` were not intentionally written by T00. No `pipeline/run.py` approval was used. Pre-existing WIP was preserved and not cleaned up or reverted.

The policy hash sidecar binds the exact proposal bytes; mutation changes the digest and is covered by the targeted tests. Missing numeric policy fields fail closed, and aggregate quality cannot override hard gates, abstention coverage, operational errors, label eligibility, audit coverage, or scope.

T00 completion does **not** approve the proposal. Remaining live gates include owner approval/revision of numerical policy, T06 independent sampled audit/renewal evidence, T03 metrics, T04 held-out certification with Judge-owned evidence, and explicit activation approval.

## Next Judge task

Canonical execution order after this completed proposal task is `SF-J5-T06 — Stratified human audit and renewal evidence`.

T06 implementation/tests may use the proposed fixture policy mechanically, but actual audit/renewal evidence and any live policy use remain gated on an approved policy version and any required human/model budget. T00 did not start T06.
