# Phase 1 — Module Skeleton & Schemas

**Document ID:** `SF-PLAN-PHASE-01`  
**Version:** `0.4.2`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 1

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 5–7, 9, 11–12, 26–27, 29, 33–35 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- SF-P1-T01 skeleton: เริ่ม design sections 26–27 และกฎพื้นฐาน; T02 เพิ่ม section 9; T03 ค่อยเปิด data/Judge/Control schema contracts ที่เกี่ยวข้อง; T04/T05 ใช้ sections 11–12 และ append/cache boundary; T06 ใช้ `docs/invariants.md` Phase 1 deliverable + `docs/rule_registry.json` เพื่อปิด evidence-mapping gate โดยไม่ fabricate PASS
- Phase 0: ตรวจ gate จาก current_state; อ่าน docs/invariants.md และ docs/document_contract.md; T03 ที่สร้าง Judge/Control schemas อ่าน judges/design_spec.md sections 10, 20 และ control_center/design_spec.md sections 5, 8–9; ไม่อ่าน Phase 0 plan หรือ exit report ทั้งฉบับหาก checkpoint ไม่มีข้อขัดแย้ง
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

สร้างโครงแพ็กเกจและ schema ที่ส่วนอื่นใช้ร่วมกันโดยยังไม่อ่าน Production จริง

## Tasks

<a id="sf-p1-t01"></a>
### SF-P1-T01 — Create package skeleton

สร้างอย่างน้อย:

```text
skillforge/
├── __init__.py
├── __main__.py
├── cli.py
├── docs/
│   ├── generated/
│   └── decisions/
├── control_center/
│   ├── read_models/
│   └── adapters/
├── config/
├── schemas/
├── capture/
├── arena/
├── judges/
│   ├── constitutions/
│   ├── calibration/
│   ├── benchmarks/
│   ├── releases/
│   ├── registry/
│   └── reports/
├── registry/
├── objects/
├── capsules/
├── arena-packs/
├── vaults/
├── candidates/
├── champions/
├── seasons/
├── reports/
├── cache/
└── tests/
```

**Acceptance:** `python -m skillforge --help` exit 0

<a id="sf-p1-t02"></a>
### SF-P1-T02 — Define identifiers

สร้าง utility และ validation สำหรับ:

- `pipeline_run_id`
- `stage_attempt_id`
- `unit_id`
- `case_id`
- `capsule_id`
- `arena_pack_id`
- `season_id`
- `candidate_id`
- `champion_id`
- `judge_release_id`
- `constitution_id`
- `calibration_release_id`
- `attribution_id`
- `boss_review_id`
- `control_action_id`

**Acceptance:** ID deterministic เมื่อ input identity เดิม และชนกันไม่ได้ใน test fixtures

<a id="sf-p1-t03"></a>
### SF-P1-T03 — Define schemas

สร้าง schema version `v1` สำหรับ:

1. `case-record.v1`
2. `annotation.v1`
3. `capsule-manifest.v1`
4. `arena-pack.v1`
5. `candidate.v1`
6. `match-result.v1`
7. `season-manifest.v1`
8. `champion.v1`
9. `judge-release.v1`
10. `constitution-release.v1`
11. `calibration-release.v1`
12. `attribution.v1`
13. `boss-feedback.v1`
14. `control-action.v1`
15. `capture-policy.v1`
16. `promotion-policy.v1`

**Additional schema contract for SF-P1-T03:** อ่าน judges/design_spec.md section 21 (SF-JUDGE-024–028); เพิ่ม reference-label, verification/perturbation provenance, exposure และ audit selection/result records ที่ J5 ใช้ มี valid/invalid fixtures แยก ai_proposed กับ deterministic_verified และไม่ผูก approval เข้ากับ label_origin อัตโนมัติ; P1 สร้าง contract เท่านั้น ไม่รอ J5 runtime

**Required fields ทุก schema:**

- `schema_version`
- identity fields
- `created_at`
- source/version/hash fields
- status
- warnings/limitations เมื่อเกี่ยวข้อง

**Acceptance:** valid/invalid fixtures ครบ และ validator ปฏิเสธ missing critical fields

<a id="sf-p1-t04"></a>
### SF-P1-T04 — Build append-only JSONL helpers

รองรับ:

- append atomically
- read/iterate
- duplicate-key prevention
- corruption detection
- temp file + replace เมื่อต้อง compact

**Acceptance:** ทดสอบ process interruption แล้วไฟล์เดิมไม่เสีย

<a id="sf-p1-t05"></a>
### SF-P1-T05 — Establish cache boundary

สร้าง interface สำหรับ derived SQLite cache แต่ยังไม่จำเป็นต้องใช้จริง

**Acceptance:** ลบ cache แล้ว rebuild จาก manifests/JSONL ได้

<a id="sf-p1-t06"></a>
### SF-P1-T06 — Build invariant evidence registry

**Dependency:** SF-P1-T01–T05 COMPLETE; Phase 1 runtime gate commands PASS
**Read/Input:** `docs/invariants.md` Phase 1 deliverable, `docs/rule_registry.json`, tests/validators ที่มีจริง
**Writable files:** `skillforge/docs/invariant_evidence_registry.json`, `skillforge/tests/test_invariant_evidence_registry.py`, `skillforge/reports/phase-1-t06-invariant-evidence-registry.md`

สร้าง machine-readable mapping ราย `Test ID/Rule ID → validator/test path/status` โดยใช้ verified evidence เท่านั้น; ID ที่ยังไม่มี automation ต้องระบุ `NOT_IMPLEMENTED`/`PARTIAL` ตามจริงพร้อม empty/null evidence path แทนการ fabricate PASS. Registry ต้องครอบคลุม active IDs ที่ประกาศใน `docs/invariants.md` และ `docs/rule_registry.json`; status ที่อ้าง automated evidence ต้องชี้ path ที่มีจริงและตรวจได้

**Acceptance:** coverage ของ active Test/Rule IDs ครบ, stale/unknown/duplicate IDs ถูก reject, implemented evidence paths ต้องมีจริง, pending obligations ไม่ถูกยกระดับเป็น PASS และ Phase 1 gate commands ยัง exit 0

## Deliverables

- Package skeleton
- Schemas และ fixtures
- Core validators
- Unit tests
- Machine-readable invariant evidence registry

## Gate Phase 1

T06 evidence-registry acceptance ต้องผ่านก่อนรัน Gate สุดท้าย; status `NOT_IMPLEMENTED` ใน registry อนุญาตสำหรับ future-phase obligations แต่ห้ามอ้างเป็น automated PASS/v1 readiness

```powershell
python -m unittest discover -s skillforge/tests -v
python -m skillforge --help
```

ต้อง exit 0

---
