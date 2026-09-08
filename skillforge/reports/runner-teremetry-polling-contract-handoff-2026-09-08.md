# Skillforge/Judge → Runner/Teremetry Polling Contract Handoff

**Date:** 2026-09-08  
**Shared contract:** `teremetry/docs/skillforge-export-contract.md`  
**Primary writer/owner:** Runner/Teremetry team  
**Skillforge role:** read-only consumer requirements; do not edit provider contract concurrently

## Request

Please version the shared export contract when the polling architecture semantics are stable. Skillforge will not assume field names or create a competing provider schema before that version exists.

The successor contract must make it possible for a consumer to distinguish runner session, batch/launch scope, logical job, stage attempt, work unit, and revision semantics without deriving identity from paths, filenames, timing coincidence, or file counts.

It must also make final Station 09 binding authoritative enough to prevent cross-job, cross-market/locale, or cross-revision fusion when multiple branches are active concurrently.

## Required semantic evidence

- Durable event identity sufficient for idempotent replay and duplicate suppression.
- A way to detect/report missing event/evidence gaps without reconstructing history from final output.
- Partial/out-of-order evidence with explicit pending/available/terminal meaning.
- Closure/disposition scope that cannot make one terminal job close an unrelated concurrent job or whole runner batch.
- Stage retry distinct from unit revision; bounded retry and restart recovery remain observable.
- Native QC disposition must remain independent of artifact existence; output present + QC pending/failed/missing must be representable.
- Runtime evidence must distinguish elapsed/wall-clock, active execution, and waiting/blocked time when those values are available.
- Execution mode/test condition must be observable so sequential and polling measurements are not compared automatically.
- Sequential mode must remain testable as a compatibility baseline when the new contract is introduced.

## Provider fixture requested

One sanitized compatibility fixture should contain at least two jobs active inside the same runner scope. Job A should have a retry or revision on one stage while Job B progresses independently; the downstream 05→06 and 07→08 branches should overlap. Include a repeated durable event, an intentional evidence/event gap, a restart/recovery boundary, and a state where an output exists before QC is terminal.

The fixture should then show Station 09 closing only the correct job/market-locale/revision lineage. A second fixture should exercise the retained sequential mode using equivalent semantic work so Skillforge/Judge can test compatibility and explicitly mark performance results comparable or non-comparable according to execution conditions.

This describes required semantics only. Field names, enum names, IDs, envelope layout, and hash rules remain provider-owned until the versioned contract is published.

## Consumer acceptance after contract freeze

Skillforge SF-P2-T00 will validate version/hash, duplicate replay, missing/out-of-order evidence, superseding snapshots, unbound quarantine, concurrent closure isolation, final join binding, and sequential/polling fixtures. SF-P4/P5 will then test family/market/locale/revision/attempt isolation and QC binding. Judge J3/J5/J6 will test pending/failed/missing separation and mode-aware timing/performance comparisons.

Until that contract/fixture exists, exact ingestion/schema changes are BLOCKED, but unrelated Skillforge Core and Judge compiler groundwork may continue.
