# Phase 5 — Station 06 Capture Adapter

**Document ID:** `SF-PLAN-PHASE-05`  
**Version:** `0.4.0`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 5

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 8–12, 30, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- Phase 2–3: validated ingestion, CAS และ capsule builder APIs/fixtures; อ่าน ../teremetry/docs/skillforge-export-contract.md และ authority ของ 06-translator เพื่อ map payload roles; ไม่รอ Phase 4 seal และไม่สร้าง native resolver ซ้ำ
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

เชื่อมระบบกับข้อมูลจริงของ Station 06 โดยไม่เปลี่ยน Translator factory

## Tasks

<a id="sf-p5-t01"></a>
### SF-P5-T01 — Map Station 06 contract

**Dependency:** Phase 2–3 ingestion/CAS/capsule builder; ไม่ขึ้นกับ Phase 4 pack seal เพื่อหลีกเลี่ยง dependency cycle

**Ownership:** Teremetry owns native identity/QC/revision normalization. Task นี้ map input/output/resources/payload roles/readiness กับ normalized records; การอ่าน raw QC เพื่อ diagnostics ต้องไม่ออก normalized verdict ชุดที่สอง

อ่าน authority files ของ Station 06 และระบุ:

- Input package
- source article
- brief
- target country/locale
- provider-declared job/stage-attempt/revision lineage และ final-join binding ที่เกี่ยวข้อง
- first draft/revisions/final
- QC report/status โดยแยก artifact existence ออกจาก QC disposition
- score categories
- critical fail
- frontmatter validator result
- runtime/token/time evidence พร้อม execution mode และ elapsed/active/waiting semantics เมื่อ provider contract รองรับ
- Skill/QC/Rubric versions

**Deliverable:** `skillforge/capture/stations/station06_contract.md` หรือ config/schema ที่ตรวจด้วย test

<a id="sf-p5-t02"></a>
### SF-P5-T02 — Implement Station 06 adapter

Output เป็น normalized Case Records พร้อม native evidence refs

**Acceptance:** งาน UAT EN/TH ทั้ง 8 งานถูกจับคู่ Input–Output–QC ได้โดยไม่ใช้ file count เป็น work-unit count; งานชื่อคล้ายกันหรือ artifact path คล้ายกันไม่ bind กันเอง; canonical jobs ที่ต่าง market/locale/revision/attempt ไม่ถูกปนกัน

<a id="sf-p5-t03"></a>
### SF-P5-T03 — Parse revisions

Consume normalized revision metadata จาก export และ bind available payload hashes; raw report parsing ใช้ตรวจ payload availability เท่านั้น ไม่เดา missing attempts/scores ถ้า producer ขาด field ให้ส่ง gap กลับ Teremetry

แยก:

- first attempt
- correction list
- revised attempt
- final approved
- number of revisions

**Acceptance:** งานที่แก้ 1 รอบไม่ถูกนับเป็นงานใหม่; stage retry กับ unit revision ไม่ถูก conflated และ binding ต้องคง job/market/locale/revision scope ตาม provider lineage

<a id="sf-p5-t04"></a>
### SF-P5-T04 — Parse native quality score

Consume/validate native score + rubric provenance จาก export; ห้าม recalculate historical authoritative verdict หากไม่ตรงต้นทางให้ quarantine/report provider gap

เก็บคะแนน 7 หมวดเดิมและ final score โดยไม่สร้าง rubric ใหม่

**Acceptance:** คะแนนรวมตรวจย้อนกับ QC report ได้; การมี output/final artifact ไม่สร้าง native PASS เอง—pending/failed/missing QC ต้องคงสถานะตาม export และ evidence

<a id="sf-p5-t05"></a>
### SF-P5-T05 — Capture deterministic gate evidence

Historical gate result อ้าง export evidence; replay gate result เป็น Judge event ใหม่ ไม่ใช้ผลรัน gate วันนี้เขียนทับ historical PASS/FAIL

เก็บ command/exit code ของ frontmatter validator เมื่อมีหลักฐาน

<a id="sf-p5-t06"></a>
### SF-P5-T06 — Historical backfill dry run

คำสั่งเป้าหมาย:

```powershell
python -m skillforge capture --station 6 --backfill --dry-run
```

รายงาน:

- discovered jobs
- complete/incomplete evidence
- selected payload
- estimated disk use
- warnings

<a id="sf-p5-t07"></a>
### SF-P5-T07 — Historical backfill execute

สร้าง Pilot Capsule และ case inventory แรกโดยไม่แก้ Station 06; sealed Arena Pack เป็น deliverable ของ SF-P4-T06 หลัง readiness/family checks ไม่เป็น prerequisite ของ Phase 5

## Gate Phase 5

- Adapter tests ใช้ fixtures และข้อมูลจริงแบบ read-only
- Missing evidence แสดงเป็น unavailable ไม่เดา
- Skill/Rubric unknown ถูกลด confidence
- Backfill idempotent

---
