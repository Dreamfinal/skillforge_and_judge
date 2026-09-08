# SF-P1-T04 — Append-only JSONL Helpers

## Task / result
- Task: `SF-P1-T04 — Build append-only JSONL helpers`
- Result: COMPLETE
- Scope: task-owned JSONL helper, tests, and this report only

## Files changed
- `skillforge/jsonl.py`
- `skillforge/tests/test_jsonl.py`
- `skillforge/reports/phase-1-t04-jsonl.md`

## Verified behavior
- Logical append preserves all original bytes as a prefix and adds one canonical UTF-8 JSON object line.
- Read/iterate validates the complete snapshot before yielding records.
- Duplicate prevention uses an explicit non-empty string `key_field`; duplicate append is rejected without mutating original bytes.
- Existing truncated, malformed, blank-line, non-object, invalid UTF-8/strict-JSON, or duplicate-object-key content is rejected fail closed as applicable.
- Compaction validates the current source first, validates unique replacement keys, writes a sibling temp file, fsyncs it, then uses `os.replace`.
- JSON/JSONL remains source of truth; no SQLite dependency was added.

## Tests and exit codes
- `python -m unittest skillforge.tests.test_jsonl -v` → PASS, 11/11, exit 0
- `python -m unittest discover -s skillforge/tests -v` → PASS, 36/36, exit 0
- `python -m skillforge --help` → PASS, exit 0
- Serena diagnostics for `skillforge/jsonl.py` and `skillforge/tests/test_jsonl.py` → no diagnostics

## Interruption / atomicity evidence
- Append interruption test replaces `os.replace` with an immediate process exit (73); original bytes remain identical and parse as the original valid record set.
- Compaction interruption test exits immediately before replace (74); original bytes remain identical and parse as the original two-record set.
- Four concurrent Windows processes appended distinct IDs under the helper lock; all four exited 0 and no distinct append was lost.
- Corrupt-source compaction is rejected before replacement and leaves original corrupt bytes untouched.

## Known limitations
- Append validates and rewrites the complete snapshot through a temporary file, so append cost is O(file size); this Phase 1 helper is correctness-first, not a high-volume ledger optimization.
- Crash/forced-exit before replace can leave an orphan sibling `.tmp` file; the canonical target remains unchanged and this helper does not scavenge stale temp files.
- Multi-process concurrency was verified on the current Windows environment. The POSIX `flock` branch is implemented but was not independently exercised in this session.
- The lock coordinates cooperating helper users; no guarantee is claimed against external writers that bypass the lock file.
- On Windows, directory fsync is not attempted after `os.replace`; tests establish process-interruption atomicity, not a power-loss durability guarantee for directory metadata.

## Protected-path audit
- Baseline had pre-existing WIP throughout `skillforge/**` plus pre-existing root `wcb-news-uat.rdp`; none was cleaned or reverted.
- Final explicit status check for Station 01–09, `teremetry/**`, and `pipeline/**` returned no changes.
- `skillforge/current_state.md`, plan/routing files, Judge files, schemas, Production paths, and root files were not written by this worker.

## Budget
- Model/token budget for Arena/Replay/Candidate/Judge execution: none.
- No model call, Production run, Arena, Replay, Candidate Generation, Tournament, promotion, or Git history operation was performed.

## Next dependency assessment
- `SF-P1-T05` is READY: Phase 1 routing places it immediately after T04, T04 acceptance is verified, and T05's cache-boundary work has no Runner/Teremetry provider dependency.
- This worker did not start `SF-P1-T05` and did not update `skillforge/current_state.md`.
