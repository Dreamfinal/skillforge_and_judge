# SF-J5-T02 — Calibration corpus

**Status:** COMPLETE — deterministic mechanics / fixture evidence only  
**Date:** 2026-09-08  
**Task:** `SF-J5-T02`

## Scope and authority

Owner approved this session to write only:

- `skillforge/judges/calibration/**`
- `skillforge/schemas/**`
- `skillforge/tests/**`
- `skillforge/reports/judge-j5-t02-calibration-corpus.md`
- `skillforge/current_state.md`

No plan, Production, pipeline, Teremetry, or immutable Judge-source write was authorized or performed.

## Implementation

- Added deterministic calibration-corpus builder using existing `reference-label.v1` and `exposure-record.v1` contracts.
- Creates `learning`, `validation`, `hidden`, and `regression` split entries without inventing a second P4 family/exposure policy.
- Uses canonical `story_family` and exposure history directly until the P4 reusable helper exists.
- Keeps worked-example answers visible only where development policy permits them.
- Separates development, hidden scorer-input, and evaluator-only hidden-label views.
- Rejects unresolved near-duplicate families from hidden use and prevents hidden-family overlap with any development/regression view.
- Synthetic descendants must declare and preserve parent `story_family`; synthetic hidden cases never increase independent-family count.
- Exposure/retirement is persistent by family: exposed families cannot return to an unseen hidden role.
- Adaptive reuse requires a valid exposure/retirement record and cannot remain hidden.
- Hidden truth rejects book/AI-proposed answers even when such material may be used as teaching input.
- Real/synthetic counts and label/verification provenance remain explicit; corpus always reports `NOT_CERTIFIED`.
- Later ReferenceLabel amendments append snapshot-invalidation events and never rewrite the frozen historical answer.

## Verification

- `python -m unittest skillforge.tests.test_calibration_corpus -v` → PASS 7/7, exit 0.
- Dependency + T02 targeted suite (`test_schemas`, `test_boss_feedback`, `test_label_verification`, `test_calibration_corpus`) → PASS 52/52, exit 0.
- `python -m unittest discover -s skillforge/tests -v` → PASS 181/181, exit 0.
- Serena diagnostics: `corpus.py` 0; `test_calibration_corpus.py` 0.

The targeted suite explicitly covers worked-example visibility, hidden-label isolation, AI/book hidden rejection, synthetic family inheritance, independent-family counting, unresolved-family rejection, hidden/regression family leakage, exposure retirement, adaptive reuse, and append-only amendment invalidation.

## Evidence limits

T05 perturbation evidence remains `real=0 / synthetic=5`. T02 tests are deterministic fixture mechanics; no real calibration corpus, live Judge evaluation, model call, certification, Arena, Replay, Candidate Generation, or Tournament was run. Synthetic/mechanics evidence therefore does not establish real Judge accuracy or certification readiness.

## Closeout gates

- `python -m skillforge --help` → PASS, exit 0.
- `python -B skillforge/docs/check_plan_routing.py` → final PASS: 173 tasks / 32 parts / 43 active Markdown / 0 errors, exit 0.
- `python -B skillforge/docs/check_plan_routing.py --self-test` → PASS 9 negative cases, exit 0.
- `python -m skillforge docs check` → NOT_IMPLEMENTED: CLI rejects `docs check`, exit 2.
- Manual Document Contract review: current-state Next Judge anchor exists and dependency is verified; plan/registry/generated docs were not modified; current-state context budget passes final routing check.

The first routing attempt after checkpoint update correctly failed because `current_state.md` exceeded the 12,000-byte budget. The checkpoint was compacted without changing verified facts and the final routing/self-test gates passed.
