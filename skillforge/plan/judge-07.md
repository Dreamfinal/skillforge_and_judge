## SF-J7 — Judge Arena (Deferred)

**Document ID:** `SF-PLAN-JUDGE-07`  
**Version:** `0.4.1`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J7

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 21, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ verified reference labels, J5 certification/audit/vault และ incumbent Judge release; อ่าน judges/design_spec.md sections 13–14, 20–22; deferred จน labels/gates พร้อมตาม Task
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


เริ่มเมื่อ eligible verified labels และ fresh audit เพียงพอตาม scoped policy ใน judges/design_spec.md section 21; deterministic/synthetic tests ไม่แทน editorial certification และ J7 ยัง deferred จน prerequisites พร้อม

<a id="sf-j7-t01"></a>
### SF-J7-T01 — Judge Candidate generation

**Dependency:** SF-J1 approved release + SF-J5-T02 teaching corpus + SF-J5-T04 certificate ของ incumbent; authorized run/budget
**Read/Input/Acceptance:** SF-JUDGE-024–028; rubric/books/worked answers ใช้สอนใน development view ได้; hidden labels/benchmark feedback ที่ policy ห้ามไม่ถึง generator; generation ไม่เปลี่ยน active release
<a id="sf-j7-t02"></a>
### SF-J7-T02 — Frozen-output benchmark

**Dependency:** SF-J7-T01 + SF-J5-T07 sealed Judge vault + J5 verified independent benchmark/audit policy
**Acceptance:** freeze outputs/labels/runtime/source/policy from Judge-owned vault; no Production/Capsule read required after seal; test-family/perturbation leakage, reversed A/B, length bias, known-error/control และ exposure limits; report real/synthetic/criterion/subgroup แยกกัน
<a id="sf-j7-t03"></a>
### SF-J7-T03 — Incumbent Judge title match

**Dependency:** SF-J7-T02 + SF-J5-T03/T06 fresh evidence ตาม approved scope
**Acceptance:** critical/nonregression/coverage/audit gates มาก่อน aggregate alignment; score-only gains กับ verified defects ที่แย่ลง block recommendation; insufficient evidence = INCONCLUSIVE/NO_PROMOTION; human-review reduction ไม่ทำให้ scope เกิน certificate
<a id="sf-j7-t04"></a>
### SF-J7-T04 — Manual Judge activate/rollback

**Dependency:** SF-J7-T03 valid recommendation + explicit owner approval
**Acceptance:** frozen policy/expiry/rollback/audit events; no auto-activate จากคะแนนหรือการที่มนุษย์ไม่ตอบ

**Gate J7:** Judge Candidate ชนะ Incumbent ตาม verified reference/approved editorial alignment และ critical accuracy โดยไม่เพิ่ม subgroup regression; fresh audit/coverage ผ่าน frozen policy และไม่ auto-activate

---
