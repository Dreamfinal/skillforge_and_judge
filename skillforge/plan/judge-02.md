## SF-J2 — Local Station Chambers

**Document ID:** `SF-PLAN-JUDGE-02`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J2

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 21–22, 30, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ J1 source/compiler/release outputs และ native authority ของสถานีที่ทำ; อ่าน judges/design_spec.md sections 3–5, 9–10, 16, 20; S06 runner ทำร่วมกับ P7-T01–T04 และไม่รอ J5 certificate/P7-T09
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-j2-t01"></a>
### SF-J2-T01 — Station 06 Local Chamber Pilot

ทำ source registry, native rubric adapter และ deterministic gates ร่วมกับ SF-P7-T01–T04; SF-J2-T01 ปิดที่ runner/contract tests โดยไม่รอ SF-P7-T09 หรือ J5 certificate

Actual provisional certification เป็นของ SF-J5-T04 และ SF-P7-T09 เชื่อม certificate กลับ Pilot จึงไม่มี dependency cycle

<a id="sf-j2-t02"></a>
### SF-J2-T02 — Station 02 independent Arena Auditor

ใช้กฎ Gate 1–3/reconciliation เดิมแบบ read-only และวัด false accept/false reject

<a id="sf-j2-t03"></a>
### SF-J2-T03 — Station 03 independent Arena Auditor

ใช้ Data Verification contract เดิมแบบ fresh context และแยก Producer output จาก Auditor verdict

<a id="sf-j2-t04"></a>
### SF-J2-T04 — Local Judge adapter template

สร้าง template สำหรับ Station 01–09 ที่รักษา native verdict, score, evidence และ unavailable status

**Gate J2:** Local Judge ไม่เขียนโรงงาน, native rules ไม่ถูกแก้ และ evidence refs ตรวจย้อนกลับได้
