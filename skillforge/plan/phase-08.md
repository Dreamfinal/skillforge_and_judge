# Phase 8 — Candidate Generator & Overlay Compiler

**Document ID:** `SF-PLAN-PHASE-08`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 8

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 14–17, 21–22, 27 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ Phase 5–7 Case/Match views, feedback labels และ frozen Judge/scoring contract; mutation compiler อ่าน resource/overlay boundary จาก Phase 6; ใช้ development views ตามสิทธิ์ ไม่อ่าน hidden holdout
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

สร้าง Skill candidates หลายแนวจาก pattern ที่มีหลักฐาน โดยไม่ rewrite core skill แบบไร้ขอบเขต

## Tasks

<a id="sf-p8-t01"></a>
### SF-P8-T01 — Pattern analyzer

Input:

- Learning View
- defect frequencies
- owner/downstream annotations
- revision diffs
- subgroup trends

Output:

- recurring patterns
- one-off issues
- policy-change candidates
- unresolved/conflicting evidence

<a id="sf-p8-t02"></a>
### SF-P8-T02 — Feedback classifier

จำแนก:

- one-off correction
- recurring heuristic
- owner preference
- policy change
- workflow change

เฉพาะ recurring heuristic เข้า Candidate generation อัตโนมัติได้ ส่วน policy/workflow change ต้อง block รอ owner

<a id="sf-p8-t03"></a>
### SF-P8-T03 — Candidate hypothesis generator

สร้าง 3–5 Candidate profiles รวม Incumbent baseline และบังคับให้ทุกตัวมี hypothesis/evidence/risk

<a id="sf-p8-t04"></a>
### SF-P8-T04 — Overlay compiler

ตรวจ:

- line/token budget
- duplicate instructions
- contradictions
- forbidden rubric/policy mutations
- scope ต่อ station/role/locale/category
- parent version/hash

<a id="sf-p8-t05"></a>
### SF-P8-T05 — Candidate families

สร้างค่าเริ่มต้น:

- Conservative Repair
- Verification First
- Example Driven
- Minimalist/Wildcard

<a id="sf-p8-t06"></a>
### SF-P8-T06 — Skill diff report

รายงาน human-readable:

```text
เพิ่มอะไร
ลบอะไร
ย้ายลำดับอะไร
แก้ defect ใด
ใช้หลักฐานใด
เสี่ยงอะไร
คาด Cost/Time เท่าไร
```

## Gate Phase 8

- Candidate เปลี่ยนไม่เกิน mutation budget
- ไม่มี Candidate แก้ QC threshold
- Candidate ทุกตัวมี parent lineage
- Candidate Designer ไม่เห็น Golden Vault

---
