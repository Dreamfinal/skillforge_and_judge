# Skill Forge — Machine-Testable Invariants

**Document ID:** `SF-INVARIANTS`  
**Status:** Active implementation contract  
**Version:** `0.4.0`  
**Updated:** 2026-09-07  
**Depends on:** `SF-DESIGN@0.5.0`, `SF-JUDGE-DESIGN@0.4.0`, `SF-CONTROL-CENTER-DESIGN@0.2.1`, `SF-DOC-CONTRACT@0.1.4`

เอกสารนี้ไม่สร้างกฎซ้ำจากเอกสารเจ้าของ แต่แปลงกฎเหล่านั้นเป็น test obligations สำหรับ Phase ต่อไป

## Core and production boundary

| Test ID | Contract | Automated evidence ที่ต้องมี |
|---|---|---|
| `INV-CORE-001` | Learning, Candidate Generation, Judge evaluation, Replay และ Tournament เกิดเฉพาะเมื่อคุณTopสั่ง; passive deterministic capture ไม่ถือเป็น Learning | command-path test; ไม่มี scheduler/daemon สำหรับ learning/model paths |
| `INV-CORE-002` | Deterministic Capture รวม passive watcher ไม่เรียกโมเดล ไม่แก้ Skill/verdict และเขียนเฉพาะ `skillforge/**` | no-LLM spy + protected-path no-mutation audit |
| `INV-CORE-003` | Skill Forge เขียนเฉพาะ `skillforge/**` ยกเว้น path integration ที่อนุมัติ | protected-path baseline/hash audit |
| `INV-CORE-004` | ไม่มี Active Overlay ต้องได้ Production behavior เดิม | backward-compatibility fixture |
| `INV-CORE-005` | Session log เป็น process evidence ไม่ใช่ quality ground truth | precedence/conflict fixture |

## Evidence and arena

| Test ID | Contract | Automated evidence ที่ต้องมี |
|---|---|---|
| `INV-DATA-001` | Work Unit ไม่เท่ากับ file count | multi-file-unit fixture |
| `INV-DATA-002` | Artifact hash mismatch ต้อง fail closed | corrupted-object fixture |
| `INV-DATA-003` | Sealed Capsule immutable; feedback ใหม่ append-only | mutation rejection test |
| `INV-DATA-004` | Arena Pack ต้องมี fail, borderline, clean และ exceptional ตาม policy | sampling quota test |
| `INV-DATA-005` | Match View ห้ามมี historical output, verdict, Golden label หรือ hidden evidence | leakage scanner |
| `INV-DATA-006` | Retry/Revision เป็น attempts ใน Run Group เดียว | multi-attempt fixture |
| `INV-DATA-010` | Trusted capture เริ่มจาก Skillforge capture boundary; pre-activation/missed-window data ไม่ auto-backfill เป็น trusted | activation-baseline + gap fixture |
| `INV-DATA-011` | receipt สำเร็จแล้ว selected bytes อยู่ใน Skillforge-owned store และ survive source deletion; source loss ก่อน receipt เป็น explicit `EVIDENCE_LOST` | source-removal-before/after receipt tests |

## Judge Council references

ใช้ความหมายตาม `skillforge/judges/design_spec.md` เท่านั้น:

| Rule IDs | Required evidence |
|---|---|
| `SF-JUDGE-001`–`SF-JUDGE-005` | Local/High Council authority, hard-gate precedence และ frozen Judge Release tests |
| `SF-JUDGE-006` | blind-score lock before lineage access |
| `SF-JUDGE-007`–`SF-JUDGE-009` | detector/origin/expected-catcher and producer-defect/QC-escape schemas |
| `SF-JUDGE-010`–`SF-JUDGE-012` | owner approval, case-specific default และ source-drift blocking |
| `SF-JUDGE-013` | Station 02/03 independent auditor gate |
| `SF-JUDGE-014` | Station 09 cannot be routed as Company High Council |
| `SF-JUDGE-015` | Judge Arena hidden-label benchmark and incumbent title match |
| `SF-JUDGE-029`–`SF-JUDGE-030` | Judge-owned vault survives source cleanup; missing pre-vault evidence stays explicit and cannot be reconstructed |

## Candidate, tournament and champion

| Test ID | Contract | Automated evidence ที่ต้องมี |
|---|---|---|
| `INV-ARENA-001` | Match เดียวกันใช้ Input/model/tools/budget/runtime เดียวกัน | frozen-profile equality test |
| `INV-ARENA-002` | Candidate ห้ามแก้ rubric, threshold, owner policy หรือ business rule | overlay forbidden-diff validator |
| `INV-ARENA-003` | Incumbent อยู่ใน Title Match เสมอ | season-manifest validator |
| `INV-ARENA-004` | Coins ห้าม override hard gates หรือ promotion evidence | comparator adversarial fixture |
| `INV-ARENA-005` | normal retirement เกิดได้หลัง minimum matches | coin/rating state-machine test |
| `INV-ARENA-006` | Tournament รองรับ `NO_PROMOTION` | all-challengers-worse fixture |
| `INV-CHAMPION-001` | `arena` ห้ามเปลี่ยน Active Champion | registry before/after hash test |
| `INV-CHAMPION-002` | Promote/Rollback เป็น explicit audited commands | command separation + audit test |
| `INV-CHAMPION-003` | Promote ต้องมี previous target และ hash validation | transaction rejection fixtures |
| `INV-CHAMPION-004` | Champion เป็น overlay ไม่ rewrite permanent Station Skill | protected-skill hash audit |

## Control Center references

ใช้ความหมายตาม `skillforge/control_center/design_spec.md` เท่านั้น:

| Rule IDs | Required evidence |
|---|---|
| `SF-CTRL-001`–`SF-CTRL-003` | single backend/registry, UI not source of truth, Core/CLI-first |
| `SF-CTRL-004`–`SF-CTRL-005` | read-only rollout and validated audited commands |
| `SF-CTRL-006`–`SF-CTRL-007` | blind Boss Review and case-specific feedback default |
| `SF-CTRL-008` | estimate/dry-run/confirmation for expensive or irreversible actions |
| `SF-CTRL-009`–`SF-CTRL-010` | CLI continuity and Rex Desktop Bridge frontend-only boundary |

## Documentation governance references

ใช้ความหมายตาม `skillforge/docs/document_contract.md` เท่านั้น:

| Rule IDs | Required evidence |
|---|---|
| `SF-DOC-001` | canonical owner uniqueness |
| `SF-DOC-002`–`SF-DOC-003` | generated/historical mutation guards |
| `SF-DOC-004`–`SF-DOC-005` | dependency stale detection and task close block |
| `SF-DOC-006` | Local QC source registry + source hashes |
| `SF-DOC-007` | README/AGENTS entry-point size/content check |

## Phase 1 deliverable

Phase 1 ต้องสร้าง machine-readable mapping จาก `Test ID/Rule ID → validator/test path/status` และห้ามประกาศ v1 จน production mutation, hidden-set leakage, Judge freeze, auto-promotion, audit และ rollback มี automated evidence ครบ


## Additional implementation obligations — design revision 2026-09-05

| ID | Canonical contract | Required automated evidence |
|---|---|---|
| INV-DATA-007 | SF-DATA-007: story-family splits/exposure | EN/TH/revision leakage, near-duplicate quarantine, exposed Golden reuse rejection |
| INV-DATA-008 | SF-DATA-008 + TM-SF-EXPORT-CONTRACT | provider/consumer fixtures, unbound rejection, idempotence, supersedes, missing payload |
| INV-DATA-009 | SF-DESIGN section 10.2 / P20–P21 | passive capture boundary, stable-read race, source loss before receipt, source removal after receipt, bounded retry, no Production/Station10 handshake |
| INV-ARENA-007 | SF-ARENA-007 | denied read/write/child/session access and frozen role receipts |
| INV-ARENA-008 | SF-ARENA-008 | all match outcomes, no coin on infra/insufficient, repeat budget, appeal compensation/dedup |
| INV-CHAMPION-005 | SF-DESIGN section 35 | activation blocked until approved role delivery/resume/replacement parity |
| INV-JUDGE-001 | SF-JUDGE-016 | A5/A6 semantic mismatch rejected; ai_proposed label not ground truth |
| INV-JUDGE-002 | SF-JUDGE-017 | raw/cap/grade/verdict separate, invalid evidence, comparator conflict |
| INV-JUDGE-003 | SF-JUDGE-018 | per-view leakage/forbidden read, score lock before lineage |
| INV-JUDGE-004 | SF-JUDGE-019 | failed metrics/out-of-scope certificate blocks Title Match; mocked run not accuracy certification |
| INV-JUDGE-005 | SF-JUDGE-020–021 | independent labels, inherited/integration cause, unknown origin, no duplicate penalties |
| INV-JUDGE-006 | SF-JUDGE-022–023 | coverage gaps, immutable amendment, symmetric rerun and active/outdated registry events |

Task owners map these obligations to tests; rows describe required evidence, not tests already implemented.

## Evidence-led Judge obligations — 2026-09-07

| Invariant | Canonical rules | Required negative/positive checks |
|---|---|---|
| INV-JUDGE-007 | SF-JUDGE-024 | approved source map; book/AI extracted criterion cannot override native gate; conflicting rules not silently activated |
| INV-JUDGE-008 | SF-JUDGE-025 | exact verified perturbation plus unchanged controls; network failure not defect; self/majority labels not certification truth |
| INV-JUDGE-009 | SF-JUDGE-026 | synthetic descendants share family; revealed labels retired; feedback exposure persists across releases/sessions |
| INV-JUDGE-010 | SF-JUDGE-027 | high-confidence pass/fail sampled; risk-only rate not population estimate; missing audit not approval; blind before AI suggestion |
| INV-JUDGE-011 | SF-JUDGE-028 | proxy gain with verified regression blocks promotion; human workload reduction cannot weaken coverage; no automatic activation |
| INV-JUDGE-012 | SF-JUDGE-029–030 | Judge vault materializes selected bytes/hash, survives source removal after receipt, and rejects/reports missing pre-vault evidence without reconstruction |
