# SF-P1-T05 — Cache Boundary Closeout

**Task:** `SF-P1-T05 — Establish cache boundary`  
**Result:** COMPLETE  
**Date:** 2026-09-08

## Files changed

- `skillforge/cache/__init__.py`
- `skillforge/cache/boundary.py`
- `skillforge/tests/test_cache_boundary.py`
- `skillforge/tests/fixtures/cache/manifest.json`
- `skillforge/tests/fixtures/cache/records.jsonl`
- `skillforge/reports/phase-1-t05-cache-boundary.md`

Pre-existing `.gitkeep` and all unrelated WIP were preserved.

## Cache / source-of-truth architecture

`skillforge.cache` exposes a deterministic derived-cache boundary around SQLite. JSON, JSONL, manifests, hashes, and their owning registries remain authoritative; SQLite contains only materialized rows and rebuild metadata.

Public boundary:

- `CacheSource(name, path, kind)` declares a logical `manifest` or `jsonl` source.
- `initialize_cache(...)` creates an empty derived/rebuildable cache.
- `rebuild_cache(...)` snapshots and validates sources, builds a temporary SQLite database, then atomically replaces only an existing verified derived cache.
- `open_cache(...)` opens SQLite read-only and validates schema/derived metadata.
- `query_metadata(...)` and `query_records(...)` read derived state.
- `delete_cache(...)` deletes only a verified derived cache and refuses arbitrary/non-cache files.

Cache metadata records:

- `cache_schema_version = 1`
- `cache_role = derived`
- `rebuildable = true`
- `authority = source_inputs_only`
- deterministic `source_set_sha256`
- derived source/record counts

Source identity is deterministic from cache schema version plus sorted logical source names, source kinds, and raw source SHA-256 values. Caller input order does not change the cache identity or logical rows.

## Rebuild / delete proof

Skillforge-owned fixture inputs contain one manifest object and two JSONL records. Rebuild creates 2 source rows / 3 derived records. Deleting the SQLite file through `delete_cache(...)` and rebuilding from the same inputs returns equal metadata and equal logical derived rows.

The build path is fail-safe:

1. source inputs are snapshotted and validated before cache replacement;
2. SQLite schema/data are written to a temporary file in the cache target directory;
3. inserts run transactionally;
4. SQLite integrity is checked and the file is fsynced;
5. `os.replace(...)` installs the completed cache atomically;
6. failures remove the temporary file and leave an existing cache/source inputs unchanged.

A simulated SQLite transaction failure proves the previous cache remains queryable and both source files retain byte-for-byte identity.

## Corrupt-source behavior

- truncated/corrupt JSONL is rejected through the Phase 1 JSONL helper and wrapped as `CacheSourceError`;
- duplicate-key/invalid/non-object manifest JSON is rejected fail closed;
- cache target aliasing a declared source is rejected;
- initialization refuses to overwrite an existing non-derived file;
- deletion refuses to remove an arbitrary/non-derived file;
- plain SQLite without derived metadata is rejected on open.

No corrupt source is silently accepted and no source bytes are changed by failed rebuilds.

## Tests and diagnostics

Final authoritative runs from project root:

- `python -m unittest skillforge.tests.test_cache_boundary -v` → PASS, 11/11, exit 0
- `python -m unittest discover -s skillforge/tests -v` → PASS, 81/81, exit 0
- `python -m skillforge --help` → PASS, exit 0
- Serena diagnostics for `skillforge/cache/boundary.py` → no diagnostics
- Serena diagnostics for `skillforge/tests/test_cache_boundary.py` → no diagnostics

During the parallel wave, earlier full-suite invocations observed transient W2-owned Judge Release failures while W2 was still writing its isolated files (first 4 errors, then 1 failure). W1 did not touch those files. The final full regression after W2 updates is the PASS result above.

One initial targeted invocation was launched outside the project root and failed import with `ModuleNotFoundError: skillforge`; it was immediately rerun from the canonical repo root and is not an implementation failure.

## Known limitations

- This is the Phase 1 boundary/interface, not a high-volume production cache or provider integration.
- Manifest inputs are intentionally generic but must have a strict JSON object root.
- Rebuild callers must provide the authoritative `CacheSource` set; the cache never becomes a source registry itself.
- Invalid/corrupted existing cache files are not silently overwritten or auto-deleted; the boundary fails closed to avoid destroying an arbitrary file.
- No Production data, Runner/Teremetry provider data, model call, Arena, Replay, Candidate Generation, Tournament, Promote, or Rollback is used.

## Protected-path audit

A before/after aggregate SHA-256 audit covered root files plus Station 01–09, `pipeline/**`, and `teremetry/**`:

- before: 4,392 files → `a2364c7c8a9d59fb5fee9695a96c835eb7ba4ce09c2507ff4ab3515b9658c0d2`
- after: 4,392 files → `a2364c7c8a9d59fb5fee9695a96c835eb7ba4ce09c2507ff4ab3515b9658c0d2`

Result: no protected-path mutation by W1.

`*.db` search under `skillforge/` after tests returned no files. SQLite was created only in test temporary directories; no cache database was checked into or left in the repo.

## Document-contract manual review

`python -m skillforge docs check` is still NOT_IMPLEMENTED per canonical state, so the closeout used the manual checklist required by `docs/document_contract.md`: no canonical design/plan/state owner was changed, no dependency version changed, no generated document was edited, and this new task report does not rewrite historical releases. Report registration/state reconciliation is intentionally left to the Conductor because those shared files are outside W1 scope.

## Model / token budget

- Model calls for Skillforge execution: none
- Token/model budget consumed by Task runtime: none
- Production runs: none

## Phase 1 Gate assessment

Gate commands themselves PASS:

- full Skillforge unittest discovery: 81/81, exit 0
- `python -m skillforge --help`: exit 0

However, **Phase 1 is NOT_READY for canonical closeout yet** because `skillforge/docs/invariants.md` has an additional Phase 1 deliverable: a machine-readable `Test ID/Rule ID → validator/test path/status` mapping. Verified search found no per-Test-ID mapping artifact; `skillforge/docs/rule_registry.json` contains rule ranges with owner/status only and does not provide validator/test paths. This is outside the W1 write scope and must be reconciled by the Conductor/shared-document owner rather than expanded here.

Therefore:

- T05 acceptance: COMPLETE
- Phase 1 runtime Gate commands: PASS
- Phase 1 canonical closeout: NOT_READY pending the invariant mapping obligation

## P3 readiness assessment

`skillforge/plan/phase-03.md` states early CAS/safety work starts from Phase 1 schemas and does not require the Runner/Teremetry provider contract. Both tasks are therefore provider-independent, but the canonical runway starts them **after the Phase 1 gate**.

Current verified assessment:

- `SF-P3-T01` — NOT READY while Phase 1 canonical closeout remains open; conditionally READY immediately after the invariant-mapping obligation is reconciled.
- `SF-P3-T02` — NOT READY while Phase 1 canonical closeout remains open; conditionally READY immediately after the invariant-mapping obligation is reconciled.

No P3 task was started.
