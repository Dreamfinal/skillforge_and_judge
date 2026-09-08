# Phase 7 — Pilot Judge Council & Quality Scoring

**Document ID:** `SF-PLAN-PHASE-07`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 7

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 21–22, 30, 33, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- อ่าน Phase 5 evidence mapping และ Phase 6 replay/role receipts ที่ส่งมอบแล้ว; Judge inputs: J1 source reconciliation/compiler, J2 Local runner และ J3 capability map; design ของ Judge sections 3–10, 16, 18–20 เฉพาะ role ที่ทำ; SF-P7-T09 อ่าน certificate/metrics/policy จาก J5-T04 แยกจาก runner gate; ไม่อ่าน Phase 0–6 ทั้งชุด
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

สร้าง Judge Council รุ่น Pilot สำหรับ Station 06 โดยใช้ native QC เป็น Local Chamber, ใช้ High Council เป็น publication regression layer และสร้าง attribution contract ก่อนเปิดการแข่งขันจริง

## Dependencies

- Phase 5 Station 06 evidence mapping
- Phase 6 Replay Sandbox
- Judge Workstream `SF-J0`–`SF-J2`
- Document/Release contracts จาก Phase 0–1

## Tasks

<a id="sf-p7-t00"></a>
### SF-P7-T00 — Freeze Station 06 evaluation surface

**Status:** NOT_STARTED
**Dependency:** Phase 5 + SF-J1-T00 + SF-J3-T00
**Read/Input:** SF-JUDGE-016–022; native translator rules และ snapshot capabilities
**Writable files:** skillforge/judges/config/pilot-scope.json, tests/fixtures/judges/**, reports/**
**Deliverables:** Pilot scope: Local translation + bounded article publication regression; independent historical label classifications; required capabilities/rules
**Acceptance/tests:** upstream weak originality ไม่กลายเป็น Translator penalty; unsupported image criterion OUT_OF_SCOPE; native rules ไม่ถูกแก้; absent approved label ไม่เป็น certification ground truth
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p7-t01"></a>
### SF-P7-T01 — Register Station 06 Judge sources

สร้าง source registry ที่อ้างไฟล์ authoritative ของ Station 06 พร้อม SHA-256 โดยไม่คัดลอกกฎไปสร้าง manual duplicate

ต้องครอบคลุม:

- Team rules
- Editor QC agent/skill
- Translation QA standard
- deterministic frontmatter validator
- score weights และ critical-fail rules

**Acceptance:** source hash เปลี่ยนแล้ว Local Judge Release เดิมถูกระบุ `OUTDATED`

<a id="sf-p7-t02"></a>
### SF-P7-T02 — Build Station 06 Local Judge Release

สร้าง immutable bundle:

```text
LOCAL-S06-001
├── constitution version/hash
├── source hashes
├── runner/runtime version
├── deterministic aggregator version
├── certification evidence
└── status
```

ห้ามเปลี่ยนน้ำหนักหรือ threshold ของ Station 06

<a id="sf-p7-t03"></a>
### SF-P7-T03 — Deterministic gate runner

เริ่มจาก:

- frontmatter validation
- required files
- schema/package contract
- forbidden internal artifacts

Hard gate fail ต้องหยุดการ Promote ตาม policy และห้ามถูกคะแนนชั้นอื่นกลบ

<a id="sf-p7-t04"></a>
### SF-P7-T04 — Blind Local Judge interface

Judge เห็น Candidate เป็น A/B/C และคืน:

- Judge Release ID/hash
- hard-gate result
- native criterion scores
- evidence locations
- defect codes
- uncertainty / unverifiable fields
- final verdict

Mapping Candidate ID เก็บใน sealed manifest

<a id="sf-p7-t05"></a>
### SF-P7-T05 — High Council secondary regression contract

สำหรับ Pilot Station 06 ให้ High Council ตรวจเฉพาะว่า Final translation ยังคงอ่านเป็นข่าวที่พร้อมเผยแพร่ โดย:

- ห้ามลงโทษ Translator เรื่อง originality ที่ไม่มีอำนาจเปลี่ยน
- ห้ามใช้ Company News score กลบ translation fidelity hard gate
- ใช้ Boss review เมื่อ publication-quality finding อาจเปลี่ยน Champion

**Acceptance:** Local Translation Judge และ High Council findings แยก namespace/authority ชัดเจน

<a id="sf-p7-t06"></a>
### SF-P7-T06 — Attribution and QC-escape events

สร้าง contract แยก:

```text
PRODUCER_DEFECT
QC_ESCAPE
DETECTED_AT
ORIGIN_STATION / ROLE
EXPECTED_CATCHER
ATTRIBUTION_CONFIDENCE
```

confidence ต่ำกว่าค่า policy ต้องใช้ `undetermined` และห้ามหักเหรียญหรือสร้าง learning mutation อัตโนมัติ

<a id="sf-p7-t07"></a>
### SF-P7-T07 — Reliability and efficiency metrics

คำนวณ:

- mean / median / lower percentile / minimum
- variance และ repeat consistency
- critical-fail rate
- first-pass/rework projection
- locale/defect subgroup performance
- token/time/retries/tool calls ต่อ good unit
- incremental production cost จาก overlay size

<a id="sf-p7-t08"></a>
### SF-P7-T08 — Scoring and veto hierarchy

บังคับลำดับ:

```text
Local hard gates
→ Local artifact quality
→ Downstream compatibility / escape
→ High Council publication regression
→ Reliability
→ Cost / Time
→ Skill complexity
→ Boss ratification ตาม policy
```

**Acceptance:** Candidate ที่ถูกกว่าแต่ critical fail แพ้เสมอ และ Candidate ที่ Local ผ่านแต่ High Council publication blocker ยัง Promote ไม่ได้

<a id="sf-p7-t09"></a>
### SF-P7-T09 — Provisional certification

**Dependency:** SF-J5-T00/T02/T03; certificate ออกโดย SF-J5-T04 (เจ้าของ gate เดียว) งานนี้เชื่อม Local Pilot ไม่สร้างมาตรฐานรับรองชุดที่สอง

ทดสอบ Local Judge Release กับ historical approved/revised/critical fixtures แล้วออก certification report พร้อม coverage และข้อจำกัด

Producer Title Match ห้ามเริ่มจน Local Judge Release มีสถานะอย่างน้อย `PROVISIONAL_CERTIFIED`

## Gate Phase 7

- Local Judge source hashes และ release immutable
- Judge version/hash ถูก freeze
- Candidate identity ไม่รั่ว
- Native rubric totals ถูกต้อง
- High Council กับ Local authority ไม่ปนกัน
- Attribution แยก origin/detector/expected catcher
- Evidence ต่ำแสดง confidence ต่ำ
- Cost/Time ไม่ override Quality
- Producer/Judge evolution lock ผ่าน test

---
