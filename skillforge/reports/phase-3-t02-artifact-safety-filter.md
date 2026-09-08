# SF-P3-T02 — Artifact safety filter

## Task / scope

Result: **COMPLETE — SF-P3-T02 acceptance only**.

Implemented a provider-independent safety filter that treats captured artifacts as untrusted data. The filter performs metadata checks plus a one-byte inert readability probe only after safety/type/size checks; it never executes or imports artifact content, opens Office macros, extracts archives, calls a model, or launches an external application.

Caller-owned policy is explicit through `ArtifactSafetyPolicy(max_size_bytes, allowed_extensions)`. The implementation contains no authoritative production max-size value or production file-type allowlist. Macro-capable and archive extensions are hard safety blocks required by this task, independent of caller allowlisting.

## Files changed

- `skillforge/capture/artifact_safety.py`
- `skillforge/tests/test_artifact_safety.py`
- `skillforge/reports/phase-3-t02-artifact-safety-filter.md`

No shared state, plan, schema, registry, CLI, Judge, W1, W3, Production, pipeline, or Teremetry file was edited by W2.

## Test results

- `python -m unittest skillforge.tests.test_artifact_safety -v` → **PASS 12/12**, exit `0`.
- `python -m unittest skillforge.tests.test_cache_boundary skillforge.tests.test_cli skillforge.tests.test_identifiers skillforge.tests.test_invariant_evidence_registry skillforge.tests.test_jsonl skillforge.tests.test_judge_constitution_compiler skillforge.tests.test_judge_release skillforge.tests.test_runner_compatibility_requirements skillforge.tests.test_schemas -q` → **PASS 100/100**, exit `0`.
- `python -m skillforge --help` → **PASS**, exit `0`.
- `python -B skillforge/docs/check_plan_routing.py` → **PASS**, `173` tasks / `32` parts / `43` active Markdown / `0` errors, exit `0`.
- Serena diagnostics for `artifact_safety.py` and `test_artifact_safety.py` → **0 diagnostics**.

Per Worker instruction, full `unittest discover` was not used because W1/W3 were writing concurrently; Conductor owns the integration discovery.

## Negative / safety cases

| Case | Verified result |
|---|---|
| Malicious `.py` fixture | Caller test policy disallowed `.py`; filter returned `TYPE_NOT_ALLOWED`, emitted warning, did not import/execute code, sentinel was not created, source bytes stayed unchanged. |
| Malicious instruction text in allowed `.txt` | Treated as inert data; returned `ALLOWED`; instruction text was never interpreted and sentinel was not created. |
| Macro-capable `.xlsm` | Returned `MACRO_BLOCKED` even when synthetic caller policy included `.xlsm`; test patched `Path.open` to prove macro artifact was not opened. |
| Archive `.zip` | Returned `ARCHIVE_BLOCKED` even when synthetic caller policy included `.zip`; `extractall` was not called and no extracted directory appeared. |
| Over-size artifact | Synthetic max-size policy rejected with `SIZE_LIMIT_EXCEEDED`. |
| Disallowed type | Synthetic extension policy rejected with `TYPE_NOT_ALLOWED`. |
| Allowed safe data | Explicit synthetic policy allowed `.txt` data with `ALLOWED`. |
| Missing / unreadable / unsupported | Fail closed as `MISSING`, `UNREADABLE`, or `UNSUPPORTED_KIND`; none become allowed. |
| Missing policy | `policy=None` fails closed as `POLICY_REQUIRED`; constructor also requires explicit max-size and allowed extensions. |
| Source mutation | Allowed artifact bytes, size, and `mtime_ns` remained unchanged after filtering. |
| External execution | Test proved no `importlib.import_module`, `subprocess.run`, or `subprocess.Popen` invocation by the filter. |

Skipped artifacts carry deterministic reason codes and an auditable warning string of the form `artifact_safety_skip reason=<CODE> path=<PATH>`.

## Policy-mechanics boundary

The numeric limits and extension sets used in tests (`4`, `1024`, `4096`, `.txt`, `.json`, etc.) are **synthetic unit-test policy only**. They are not production defaults and are not exported as authoritative policy. No business-rule threshold or production allowlist was invented.

The module enforces only mechanics required here: fail-closed caller policy, macro/archive hard blocks, inert readability checking, deterministic decisions, and warnings. Production policy ownership remains outside this Task.

## Protected-path audit

Before W2 write: no `git status --short` entries under:

- `01-source-scout/**` through `09-content-fusion/**`
- `pipeline/**`
- `teremetry/**`
- `skillforge/judges/source/**`

Post-implementation audit before this report: again no status entries under those protected paths. W2 target status showed only the two implementation/test files as new before the report was created.

## Provider / model / budget

- Provider: **none**
- Model execution: **none**
- Budget: **none**

## Limitations

- File-type, macro-capable, and archive classification is extension-based safety mechanics, not forensic MIME/content detection.
- The filter does not implement CAS, receipts/ledger, watcher, provider binding, Capsule, or CLI integration.
- It does not set retention, production size, production allowlist, or business policy.
- Readability is checked with an inert one-byte binary read only for artifacts that have already passed macro/archive/size/type checks.

## Closeout

No next task was started. Shared canonical state is intentionally left for the Conductor to reconcile after the parallel wave.
