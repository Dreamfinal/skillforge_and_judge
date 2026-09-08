## SF-C3 — Boss Review UX

**Document ID:** `SF-PLAN-CONTROL-03`  
**Version:** `0.4.1`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / C3

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 14, 21, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ C0 validated actions, C1 read models และ J5 feedback schema/blind-view contract; อ่าน control_center/design_spec.md sections 3–5, 8–9, 12 และ judges/design_spec.md sections 7, 12, 15, 20
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-c3-t01"></a>
### SF-C3-T01 — Blind A/B presentation

**Read/Input:** control_center/design_spec.md section 4.6.1; SF-JUDGE-027 และ SF-J5-T01/T06 backend
**Acceptance:** random/risk queue แยก; first pass ซ่อน candidate identity และ AI verdict/rationale แต่เปิด admissible evidence; lock verdict/abstention ก่อน suggestion reveal
<a id="sf-c3-t02"></a>
### SF-C3-T02 — A/B/Draw/Both fail/Attribution wrong actions
<a id="sf-c3-t03"></a>
### SF-C3-T03 — Feedback-scope selector ค่าเริ่มต้น case-specific

**Acceptance:** explicit confirm/edit พร้อม criterion/evidence/rationale; AI prefill ไม่เป็น confirmed label อัตโนมัติ, pending/skipped ไม่ถูกนับเป็น completed audit; independent first-pass กับ assisted second-pass เก็บแยก
<a id="sf-c3-t04"></a>
### SF-C3-T04 — Lock verdict before identity reveal

**Gate C3:** Candidate identity ไม่รั่วก่อน verdict และ feedback ทุกชิ้นมี audit event
