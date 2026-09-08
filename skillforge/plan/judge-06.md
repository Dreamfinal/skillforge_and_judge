## SF-J6 — Producer Tournament Integration

**Document ID:** `SF-PLAN-JUDGE-06`  
**Version:** `0.5.0`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J6

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 19, 21–24, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ J2/J3 scoped runner, J4 attribution, J5 certificate และ Phase 9/10 promotion evidence contracts; อ่าน judges/design_spec.md sections 9, 13, 20; frozen releases ต้องตรง Season
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-j6-t01"></a>
### SF-J6-T01 — Local Qualifier gate

ทุก Candidate ต้องผ่าน Local Chamber ก่อน

<a id="sf-j6-t02"></a>
### SF-J6-T02 — Downstream appeal

ทดสอบ fitness กับสถานีถัดไปเมื่อ contract รองรับ; อ่าน SF-JUDGE-025/028: downstream finding เป็น claim จน verify ด้วย evidence/rule/attempt; network/access failures ไม่ลงโทษเนื้อหา

<a id="sf-j6-t03"></a>
### SF-J6-T03 — High Council finalist review

รันเฉพาะ finalists/end-to-end subset เพื่อลดต้นทุน

<a id="sf-j6-t04"></a>
### SF-J6-T04 — Unified promotion evidence

รวม Local, downstream, High Council, attribution, reliability และ Cost–Time โดยห้ามถัวเฉลี่ยกลบ hard gate
**Additional dependency/acceptance:** J5 scoped certificate/verification/audit validity ตาม SF-JUDGE-025–028; report proxy conflict, pending reviews และ evidence limitations; Cost–Time delta ต้องมาจาก execution mode/test conditions ที่เทียบกันได้หรือแยกเป็น non-comparable stratum; concurrency change เพียงอย่างเดียวห้ามถูกอ้างเป็น efficiency/quality improvement; ไม่ออก full-quality recommendation จาก synthetic-only tests

**Gate J6:** Production Candidate อ้าง Judge Releases/hashes ครบและ Boss ratification ทำงานตาม policy
