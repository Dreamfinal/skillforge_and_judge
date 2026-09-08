# Historical checkpoint — before indexed plan migration

บันทึกสถานะก่อนย้ายเอกสาร 2026-09-05 เพื่อการตรวจย้อนหลังเท่านั้น ไม่ใช่ resume authority และไม่ต้องอ่านทุก session; สถานะจริงใช้ ../current_state.md

# Skill Forge — Current State

**Document ID:** `SF-CURRENT-STATE`  
**Version:** `0.3.1`  
**อัปเดต:** 2026-09-05  
**Depends on:** `SF-PLAN@0.3.1`

## สถานะรวม

**สถานะ:** `PHASE_0_COMPLETE / PHASE_1_READY`

ชุดสถาปัตยกรรมและแผนสำหรับ Skill Forge, Judge Council, Control Center และ Documentation Governance พร้อมให้ Agent คนถัดไปเริ่ม implementation แล้ว แต่ยังไม่มี Python runtime, CLI, registries, Arena engine หรือ GUI ที่ใช้งานจริง

## Design revision / จุดรับงานปัจจุบัน — 2026-09-05

Design/plan revision COMPLETE ในระดับเอกสารเท่านั้น: SF-DESIGN@0.3.0, SF-PLAN@0.3.1, SF-JUDGE-DESIGN@0.2.0
**Next Task ยัง SF-P1-T01**; runtime/CLI/schema/consumer/Judge ยัง NOT_STARTED และไม่เปิด Arena จากการอนุมัติแก้เอกสารนี้
Cross-module dependency: TM-P14-T01 schema/fixtures หลัง Teremetry Phase 2R → SF-P2-T00 ingestion; ขณะรอทำ skeleton, CAS/receipt fixtures และ Judge mapping ที่พร้อมได้
Arena เก็บงานจริงไว้ทดลอง offline; เหรียญอยู่ใน Pilot; Production propagation เป็น activation gate ภายหลัง ไม่ขวางการสร้างสนาม

### Judge checkpoint

- Source import/hash: COMPLETE เดิม; source snapshots/manifests ไม่ถูกแก้
- Next Judge task: **SF-J1-T00 — Reconcile source semantics and label provenance** (พร้อมทำ proposal จาก source เดิม; compiler รอ Phase 1)
- Known pending mapping: calibration A5 So What vs rubric v3 A5 Why/How และ A6 Significance; mapping proposal ต้อง review/approve ก่อนใช้ ไม่แก้ source เดิม
- SF-J3-T00 กำหนด coverage ของ text Pilot และมิติ image/package ที่ยัง pending
- SF-J5-T00 ต้องเสนอ certification policy ก่อน benchmark; numerical thresholds ยังไม่ approved
- SF-P9-T00 ต้อง freeze Match policy ก่อน live Title Match; synthetic tests ไม่ใช่หลักฐาน Judge accuracy
- ไม่มี compiled/active/certified Judge, no runtime test suite; Company News source package ไม่เท่ากับ Local S06 release

**อ่านต่อ:** [Worker resume ใน plan](plan.md#worker-resume) → section 5/11 → Next Task ของ Core หรือ Judge ตาม checkpoint ด้านบน; ข้อกำหนดการปรับทั้งสองระบบอยู่ใน plan กลาง ไม่ต้องเปิดรายงานส่งต่อแยก
คำอธิบาย human workflow อยู่ [README](README.md) และ [Judge README](judges/README.md)

## เอกสาร authoritative

- `AGENTS.md` — entry point, write scope และกฎการทำงานของ Agent
- `README.md` — คู่มือสำหรับมนุษย์
- `design_spec.md` — สถาปัตยกรรมรวม
- `judges/design_spec.md` — Local Judges, High Council และ Attribution Tribunal
- `control_center/design_spec.md` — UX/UI, Core/CLI boundary และ Rex Desktop Bridge
- `docs/document_contract.md` — One Fact, One Home, version/dependency และ stale-document gate
- `docs/invariants.md` — test obligations ที่ Phase implementation ต้องบังคับ
- `docs/document_registry.json` — document ownership/dependency registry รุ่นเริ่มต้น
- `docs/rule_registry.json` — Rule ID ownership registry รุ่นเริ่มต้น
- `plan.md` — Phase 0–14 และ workstreams `SF-J*`, `SF-C*`, `SF-D*`
- ไฟล์นี้ — verified snapshot และ resume pointer

## สิ่งที่เสร็จแล้ว

### Core design

- Offline/manual learning เท่านั้น
- deterministic Capture แยกจาก Learning/Arena
- Evidence Capsule แยกจาก Arena Pack
- 10 Closed Run Groups ร่วมกับ hybrid capture thresholds
- content-addressed object store
- Champion–Challenger, Coins, Rating และ hidden Title Match
- `NO_PROMOTION`, manual Promote และ Rollback
- Station 06 Translator เป็น Pilot แรก

### Judge Council

- แยก Local Judge 01–09, High Council และ Attribution Tribunal
- Local hard gates มีอำนาจก่อนคะแนนปลายน้ำ
- High Council ตรวจ Fitness for Publication ไม่แทน Station QC
- final score ต้อง blind ก่อนเปิด lineage
- defect แยก `introduced_by`, `expected_catcher`, `detected_at`
- Producer Season และ Judge Season แยกกัน
- Station 02/03 ต้องมี independent read-only Arena Auditor ก่อนการแข่งขันจริง
- Station 09 เป็น Final Integration Judge ไม่ใช่ Company High Council
- Boss feedback ค่าเริ่มต้นเป็น case-specific และเปลี่ยนกฎแบบ versioned release

### Control Center

- Control Center เดียวสำหรับ Judges และ Gladiators
- Core Engine/CLI มาก่อน GUI
- read-only UI มาก่อน write actions
- Rex Desktop Bridge เป็น frontend adapter เท่านั้น
- Boss Review เป็น blind A/B
- Promote, Rollback, Judge activation และ GC เป็น explicit audited actions
- UI ไม่ใช่ source of truth และ GUI ล่มแล้ว CLI ต้องทำงานต่อได้

### Judge source intake

- `SF-J1-T01` source import/hash: COMPLETE ในระดับ immutable source snapshot
- Company News และ Broker Review ถูกแยกเป็นคนละ Judge Family
- มี curated bundles และ SHA-256 manifests; ยังไม่มี compiled/active Judge Release

### Documentation governance

- One Fact, One Home
- canonical/generated/historical/entry-point split
- Document ID, Version, ownership และ dependency registry เริ่มต้น
- Rule ID ownership แยกตาม canonical owner
- stale-document review contract
- human guides สำหรับระบบรวมและ Judge Council
- Phase 0 exit review: `reports/phase-0-contract-freeze-review.md`

## Phase 0 result

```text
SF-P0-T01 Review design contract: COMPLETE
SF-P0-T02 Canonical naming/paths: COMPLETE
SF-P0-T03 Invariant contract: COMPLETE
SF-P0-T04 Judge Council contract: COMPLETE
SF-P0-T05 Control Center/document contracts: COMPLETE
SF-D0-T01 Document IDs/versions: COMPLETE (manual registry)
SF-D0-T02 Rule ID registry: COMPLETE (initial registry)
SF-D0-T03 Dependencies/owners: COMPLETE (initial registry)
```

หลักฐาน: `reports/phase-0-contract-freeze-review.md`

## Verified Evidence ล่าสุด

```text
manual document/source consistency validator: exit 0
- 29 files
- 20 Markdown
- 4 JSON
- 5 binary source artifacts
- 155 unique Task IDs
- 9 unique Document IDs
- source manifests/hash integrity: PASS

python -m unittest discover -s teremetry/tests -v
- 16 tests ณ Phase 0 closeout เดิม (historical evidence ไม่ใช่จำนวนล่าสุด)
- exit 0
```

Skill Forge runtime test suite ยังไม่มี เพราะ Phase 1 package/tests ยังไม่เริ่ม

## สิ่งที่ยังไม่ได้ทำ

- ยังไม่มี `skillforge` Python package หรือ `python -m skillforge`
- ยังไม่มี schemas/validators/ID utilities/append-only helpers
- ยังไม่มี automated `docs impact`, `docs build` หรือ `docs check`
- ยังไม่มี Teremetry export ingestion
- ยังไม่มี Capture Ledger, Object Store, Capsule หรือ Arena Pack runtime
- ยังไม่มี Station 06 adapter หรือ historical backfill
- ยังไม่มี Replay Sandbox
- ยังไม่มี Local Judge Release, High Council Release หรือ Judge Registry
- ยังไม่มี Candidate Generator, Tournament, Coins/Rating runtime
- ยังไม่มี Champion Registry, Promote/Rollback implementation
- ยังไม่มี Control Center runtime หรือ Rex Desktop Bridge frontend
- ยังไม่ได้แก้ `pipeline/run.py`
- ยังไม่เคยเรียกโมเดลหรือเปิด Arena Season

## Active Phase

```text
Phase 1 — Module Skeleton & Schemas
สถานะ: READY / NOT_STARTED
```

## Next Task

```text
SF-P1-T01 — Create package skeleton
```

ลำดับแนะนำหลังจากนั้น:

1. `SF-P1-T02` identifiers
2. `SF-P1-T03` schemas รวม Judge/Control/Audit contracts
3. `SF-P1-T04` append-only helpers
4. `SF-P1-T05` cache boundary
5. เริ่ม `SF-D1-T01`–`T03` สร้าง docs impact/build/check บน schema ที่นิ่ง

งานที่ทำขนานได้โดยไม่ชนไฟล์:

- `SF-J1-T00` ทำ source reconciliation proposal ก่อน `SF-J1-T02` compiler; unresolved mappings exclude จาก active calibration
- `SF-C0-T01` ร่าง read-query contract หลัง core identifiers/schema เริ่มนิ่ง

## Company News source package

นำ source จาก archive ที่คุณTopส่งมาเข้าแล้วที่:

```text
judges/source/company-news-v1/
```

มี XLSX scorecard, DOCX baseline article, workflow, calibration notes, calibration cases, curated `source_bundle.zip` และ `source_manifest.json` พร้อม hashes แล้ว Broker Review rubric ถูกแยกไป `judges/source/broker-review-v1/` และยัง inactive

`SF-J1-T01` ส่วน import/hash ถือว่าเสร็จในระดับ source snapshot แต่ package ยังไม่ใช่ Active Judge ต้องทำ Constitution compiler, Calibration, benchmark และ provisional certification ใน `SF-J1`–`SF-J5` ต่อ ห้ามกล่าวว่า Judge Release พร้อมจน compiled contract ผ่าน gate

## Blockers และ Owner Decisions

- ไม่มี blocker สำหรับ `SF-P1-T01` หรือ source reconciliation proposal
- SF-P2-T00 รอ provider TM-P14-T01 fixture; ไม่ fallback เป็น normalized resolver อีกชุด
- Mapping/certification/match-policy approvals block เฉพาะ live use ที่เกี่ยวข้อง ไม่ block skeleton/proposal/mock tests
- การเปิด Arena, Replay จริง หรือใช้ model/token budget ต้องมีคำสั่งจากคุณTop
- การ Activate Judge/Champion และ Promote/Rollback ต้องเป็นคำสั่งแยก
- `pipeline/run.py` ยังไม่ได้รับอนุมัติและแก้ได้เฉพาะ `SF-P11-T03` หลัง prerequisite ผ่าน
- Control Center write actions ยังห้ามทำก่อน Core/CLI/registries/state machines มี tests

## ขอบเขตการเขียน

ค่าเริ่มต้นเขียนได้เฉพาะ:

```text
skillforge/**
```

สถานี 01–09, `teremetry/**`, ไฟล์ระดับ root และ `pipeline/**` เป็น read-only ยกเว้น path ที่คุณTopอนุมัติชัดเจนตาม Task

## Baseline ก่อนเริ่ม Phase 1

```powershell
git status --short
```

บันทึก WIP เดิมก่อนแก้ และรัน tests ตาม Phase Gate เมื่อ package/tests ถูกสร้าง ห้าม cleanup/revert งานนอก scope

## Verification ของ design revision

- Resume routing correction 2026-09-05: ข้อกำหนด/ดัชนี Task อยู่ต้น plan; AGENTS และ state ชี้ตรงไป Worker resume; ลบรายงานสรุป design ที่สร้างใน revision นี้แล้ว โดยคง historical implementation reports
- ตรวจ correction ด้วย one-off document/routing checks: PASS; 10 registered documents / 254 Task definitions, links/versions/dependencies และ Next Task ตรงกัน, ไม่เหลือ reference ไป report ที่ลบ; snapshot diff มีเฉพาะเอกสารที่ตั้งใจแก้ 10 ไฟล์และลบรายงานนั้น 1 ไฟล์
- รอบ correction นี้ไม่แก้ runtime และไม่รัน runtime tests ซ้ำ; ผล 112 tests ด้านล่างเป็นหลักฐานจาก revision ก่อนหน้า

- ผลตรวจ revision ก่อนหน้า 2026-09-05: one-off document validator exit 0; ตรวจ UTF-8/fences/links, 10 registered documents, document versions/dependencies/ownership, Rule IDs และ 254 Task definitions พร้อม resume pointers; ไม่ใช่คำสั่ง `python -m skillforge docs check` ซึ่งยังไม่มี
- Dependency review ก่อนหน้า: provider → consumer → capsule → pack → replay → Judge certificate → coins → recommendation → activation; แก้ dependency วน P4/P5 และ J2/P7 แล้ว
- ผล regression ก่อนหน้า: `python -B -m unittest discover -s teremetry/tests -q` จาก repo root ผ่าน 112 tests (1.912s), exit 0; ครั้งแรกเรียกจาก cwd ผิดแล้วแก้ invocation โดยไม่แก้ runtime
- Scope audit ก่อนหน้า: 3,180 files นอกโมดูล unchanged; runtime/schema/test code, source packages และ historical reports เดิมในโมดูล unchanged; ไม่ commit/push
- Existing Teremetry regression จาก repo root: 112 tests, exit 0; ไม่ใช่ test ของ runtime ใหม่ใน Skillforge/Judge
- Hash audit: protected production/root WIP, runtime code และ historical/source evidence ไม่เปลี่ยน
- New tasks/contract schema/receipts/export/Judge execution: ยัง NOT_STARTED ตาม plan; design approval ไม่ใช่ runtime completion

## วิธี Resume ใน Session ใหม่

1. อ่าน root `AGENTS.md` และ `CURRENT_STATE.md`
2. อ่าน `skillforge/AGENTS.md`
3. อ่านไฟล์นี้
4. อ่าน Worker resume และ execution order ใน `skillforge/plan.md`
5. อ่าน canonical design/inputs ที่ Task เกี่ยวข้อง; README ใช้เมื่อต้องการภาพรวมมนุษย์
6. เปิด Worker resume ใน `plan.md` แล้วเปิด Next Task จาก checkpoint ปัจจุบัน (ณ revision นี้ Core คือ SF-P1-T01; Judge คือ SF-J1-T00)
7. ตรวจ working tree และ writable paths
8. ทำ acceptance criteria/tests
9. อัปเดตไฟล์นี้ด้วย verified truth ก่อนจบ session

ห้ามสร้าง `STATUS.md`; ใช้ไฟล์นี้เป็น externalized checkpoint เพียงตัวเดียว
