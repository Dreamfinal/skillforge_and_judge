# skillforge — Indexed plan migration audit

Date: 2026-09-05  
Scope: owner-authorized plan split, scoped resume inputs, compact checkpoint and durable documentation guard.

## Outcome

- SF-PLAN@0.3.2 is one logical plan with 32 canonical phase/workstream parts.
- plan.md remains the stable entry point; current_state owns Next Task and exact part#task pointer.
- Original task bodies, dependencies, acceptance and phase/workstream gate text preserved: 168/168, verified by comparing each migrated part's original body after removing added task anchors and rebasing relative links.
- Across both modules: 271 task definitions, no duplicates or unresolved fully qualified task references.
- Added Read/Input to every part: outputs/contracts and specific prior evidence; completed dependency does not imply loading its whole plan.
- Runtime checkpoints unchanged: Phase 0 complete; SF-P1-T01 ready; SF-J1-T00 source proposal ready, runtime not started.

## Context measurements

UTF-8 bytes below normalize line endings to LF; bytes are document size, not tokenizer counts or context-window percentages.

| Document | Before bytes / lines | After bytes / lines |
|---|---:|---:|
| plan.md | 101085 / 2312 | 10634 / 121 |
| current_state.md | 15837 / 241 | 4863 / 56 |

The current part adds 6131 bytes when resuming.
Design, relevant code/tests and required evidence remain additional inputs; savings depend on what the previous worker actually loaded.
The complete prior state is retained in current-state-before-plan-split-2026-09-05.md for audit only.

## Resume walkthrough

1. Same owner command → AGENTS → current_state → plan.md#worker-resume → plan/phase-01.md#sf-p1-t01.
2. Skeleton starts with design structure/boundary sections; schema tasks add the relevant data/Judge/Control contracts.
3. Judge work uses the same state/index → plan/judge-01.md#sf-j1-t00; immutable source import is not repeated.
4. Phase 7 reads delivered Phase 5 mapping, Phase 6 receipts and relevant Judge outputs; P7-T09 consumes J5 certificate rather than imposing a circular dependency.
5. Offline and production activation branches remain distinct; provider/policy waits retain permitted early slices.

This is a document-routing walkthrough and static validation, not an executed Rex implementation session or a runtime gate.

## Durable maintenance rules

AGENTS#context-budget, index resume and handoff/closeout templates require:
- replace current_state snapshot after each task; put logs/history into reports;
- Next Task ID plus exact file/anchor, current limitations and pending gates;
- state ≤120 lines/12,000 bytes; index ≤220 lines/22,000 bytes; part ≤260 lines/24,000 bytes;
- no wildcard plan/history preload; old evidence is loaded only when Read/Input/contract verification requires it;
- run standalone documentation guard before closing plan/state/routing work; do not raise limits to bypass it without owner instruction.

## Verification

- `python -B skillforge/docs/check_plan_routing.py`: PASS, exit 0; 168 tasks / 32 parts; active Markdown links, task pointers, unique definitions and metadata checked.
- `python -B skillforge/docs/check_plan_routing.py --self-test`: PASS, exit 0; 9 in-memory negative cases; wrong next link, line/byte growth, phase body restored in index, unindexed part, duplicate task, missing Read/Input, unknown dependency, stale registry.
- One-off migration fidelity comparison: original task and gate bodies 168/168 unchanged.
- Cross-module reference audit: 271 definitions; unknown fully qualified task references = 0.
- `git diff --check`: exit 0. Both modules were already untracked, so migration checks additionally inspect actual files; Git alone cannot show their changes.
- Existing application runtime tests not rerun: this change adds only documentation tooling; existing runtime/schema/tests were hash-verified unchanged.
- Document Contract manual impact review: PATCH; 43 registry documents; IDs/owns/dependency versions current. No generated artifacts require rebuilding; runtime docs check/build remains NOT_IMPLEMENTED. Standalone guard is not that future CLI.

## Scope preservation

Baseline WIP: modified 01-source-scout/process/known-ids.txt, known-urls.txt and pipeline/pipeline.json; untracked round/root project documents and both modules.
Existing outside-module files: 3180, unchanged hash `97c599e68553ce622bafc344e60e936e441e3befb45f2749a380d283172b7e9c`.
Existing protected module files (runtime, tests, source snapshots and historical evidence): 199, unchanged hash `65680938b4d8b4c49040d1eded236ff101e16382ef6a00c379a383b7b5be7a13`.
New migration reports/checker scripts are excluded from the pre-existing protected set comparison.
No production execution, external mutation, model invocation, commit or push.

## Follow-up

Worker resumes the current Task above, updates snapshot by replacement, and runs the documentation guard at closeout.
The guard validates document structure and budget, not actual dependency readiness, model behavior or business correctness.
