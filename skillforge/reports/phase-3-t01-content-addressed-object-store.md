# SF-P3-T01 — Content-addressed object store

## Task / scope

Implemented the provider-independent SHA-256 content-addressed object store leaf only. The store uses a caller-selected root, streams payload bytes in bounded chunks, publishes a fully written temp file atomically, deduplicates identical content, returns caller-storable metadata, verifies stored content against its address, and exposes read-only retrieval. No receipt, ledger, watcher, provider binding, Capsule, GC executor, CLI, or artifact safety-filter work was started.

## Files changed

- `skillforge/capture/object_store.py`
- `skillforge/tests/test_object_store.py`
- `skillforge/reports/phase-3-t01-content-addressed-object-store.md`

## Acceptance evidence

- Two distinct source paths with identical bytes produce the same SHA-256 and one canonical payload.
- Canonical path is `sha256/<2-char-prefix>/<remaining-hash>` below the caller-provided object root.
- Hash/copy reads are bounded by `chunk_size`; the streaming test rejects unbounded reads.
- Atomic publication occurs only after the temp payload is complete and fsynced; simulated finalization failure and simulated temp-write/fsync failure leave no final object and no temp payload.
- Metadata records include SHA-256, size, original name, source reference, relative object path, and whether the canonical object was newly created.
- Retrieval opens objects read-only and leaves hash/size unchanged.
- Normal verification passes. Tampered stored bytes raise `ObjectIntegrityError`; rehashing the tampered bytes does not make the old address valid, and re-put does not silently repair/overwrite the corrupted canonical object.
- Source bytes/size/mtime remain unchanged.
- A Python artifact fixture is stored as bytes only and is never imported or executed.
- Tests use temporary object roots; repository `skillforge/objects/sha256/**` contains no test payloads.

## Tests / commands

- `python -m unittest skillforge.tests.test_object_store -v` → PASS, 12/12, exit 0.
- `python -m unittest skillforge.tests.test_cache_boundary skillforge.tests.test_cli skillforge.tests.test_identifiers skillforge.tests.test_invariant_evidence_registry skillforge.tests.test_jsonl skillforge.tests.test_judge_constitution_compiler skillforge.tests.test_judge_release skillforge.tests.test_runner_compatibility_requirements skillforge.tests.test_schemas -q` → PASS, 100/100, exit 0.
- `python -m skillforge --help` → PASS, exit 0.
- `python -B skillforge/docs/check_plan_routing.py` → PASS, 173 tasks / 32 parts / 43 active Markdown / 0 errors, exit 0.
- Serena diagnostics for `object_store.py` and `test_object_store.py` → 0 diagnostics.

## Negative cases

- Hash mismatch is fail-closed, not PASS.
- Duplicate content does not create a second canonical payload.
- Interrupted/failed temp write or atomic finalization does not create a completed object.
- Invalid digest/path traversal input is rejected.
- Artifact content is never executed/imported.

## Protected-path audit

Conductor baseline for `01-*` through `09-*`, `pipeline/**`, `teremetry/**`, and `skillforge/judges/source/**` was empty. Final scoped `git status --short` for the same paths is also empty: unchanged.

## Provider / model / budget

None. No provider contract, model call, Arena/Replay, or paid execution was used.

## Known limitations

This leaf intentionally does not persist receipt/ledger provenance, establish stable-source retry semantics, bind provider identity, enforce artifact type/size safety policy, build Capsules, execute GC, or expose CLI commands. `ObjectMetadata` is a caller-storable intake record; durable provenance belongs to later receipt/ledger work.

## Stop condition

`SF-P3-T01` only. No next task was started.
