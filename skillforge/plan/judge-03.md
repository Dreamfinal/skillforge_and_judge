## SF-J3 — High Council Runtime

**Document ID:** `SF-PLAN-JUDGE-03`  
**Version:** `0.4.0`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J3

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 21–22, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ J1 reconciliation/source/compiler และอ่าน judges/design_spec.md sections 6–7, 9–11, 18, 20; J3-T00 capability map จำกัด article/image/package scope ก่อนรัน panel; ไม่โหลดแผน Judge ทั้งสาย
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-j3-t00"></a>
### SF-J3-T00 — Map publication capability to authoritative source

**Status:** NOT_STARTED
**Dependency:** SF-J1-T00 + Judge design section 20.7
**Read/Input:** Company News article rubric and native package rules read-only
**Writable files:** skillforge/judges/config/capability-map.json, reports/judge-coverage-map.md, tests/**
**Deliverables:** Criterion/rule/modality/genre/locale map; bounded S06 article regression scope; image/package gaps explicit
**Acceptance/tests:** no invented visual score weights; out-of-scope not PASS; upstream originality limitation not Translator mutation request; required scope gaps block full publication claim
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-j3-t01"></a>
### SF-J3-T01 — Company News Constitution v1

Compile จาก source package และตรวจ score totals, A/B criteria, Story Profile และ Gatekeepers

<a id="sf-j3-t02"></a>
### SF-J3-T02 — Evidence and company-style panels

**Dependency:** SF-J3-T00/T01; implement SF-JUDGE-017/018 role views, validated JudgmentRecord, independent panel lock, source-based deterministic aggregation; missing evidence/N/A/error/cap/veto tests mandatory

แยก evaluation ด้าน evidence/journalism กับ writing/company style แล้วใช้ deterministic aggregator คำนวณคะแนน/score caps; selection/scoring ต้องแยก pending/failed/missing/insufficient evidence จาก PASS อย่าง explicit และห้ามใช้ artifact/output existence เป็น QC/publication success

<a id="sf-j3-t03"></a>
### SF-J3-T03 — Blind pairwise review

รองรับ A/B/Draw พร้อม identity mapping ใน sealed manifest

<a id="sf-j3-t04"></a>
### SF-J3-T04 — Publication package review

ตรวจ article, image และ publishing fields ในฐานะ Final Publication โดยไม่แทน local technical QC

**Gate J3:** Candidate identity ไม่รั่ว, model ไม่คำนวณคะแนนสุดท้ายเอง และ hard-gate policy ทำงาน
