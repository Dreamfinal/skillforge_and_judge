## SF-C1 — Read Models and CLI Parity

**Document ID:** `SF-PLAN-CONTROL-01`  
**Version:** `0.4.1`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / C1

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 26, 29, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ C0 query/action contracts และ canonical manifests ของ registry ที่แสดง; อ่าน control_center/design_spec.md sections 4–6, 8, 11–12
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-c1-t01"></a>
### SF-C1-T01 — Build read models

สร้าง generated views สำหรับ Overview, Judge Registry, Champion Board, Arena Packs, Seasons และ warnings
**Read/Input/Acceptance:** control_center/design_spec.md section 4.6.1 / SF-JUDGE-027–028; J5 backend metrics/queue records เป็น authority ของ verified errors, sampling coverage, pending reviews, workload และ certificate scope; CLI/UI parity และ secret labels/AI recommendation ไม่รั่วเข้า blind view

<a id="sf-c1-t02"></a>
### SF-C1-T02 — CLI query parity

ทุกข้อมูลที่จะขึ้น UI ต้องอ่านได้ผ่าน CLI/query API ก่อน

<a id="sf-c1-t03"></a>
### SF-C1-T03 — Read-only safety tests

การเปิดดูหน้า/refresh ห้ามเขียน registry หรือ artifact

**Gate C1:** read models rebuild ได้จาก canonical manifests และไม่มี UI-only state
