# Phase 14 — Multi-Station Expansion

**Document ID:** `SF-PLAN-PHASE-14`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 14

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 8, 21, 30–33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ verified Pilot outcome, adapter template และ Local Judge template จาก J2; อ่าน authority เฉพาะสถานีที่จะเพิ่ม และ prototype/API/tests ที่ reuse; รักษา dependency ของแต่ละ station template
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

ขยายระบบโดยไม่คัดลอกตรรกะ Station 06 ไปใช้ผิดความหมาย

## ลำดับแนะนำ

1. Station 05 — News Factory
2. Station 09 — Content Fusion
3. Station 07 — Image Prompt Factory
4. Station 08 — Image Generation
5. Station 03 — Stakeholder & Verification
6. Station 04 — Brief Factory
7. Station 02 — Raw Data Harvester
8. Station 01 — Source Scout

ลำดับอาจเปลี่ยนตาม evidence readiness แต่แต่ละสถานีต้องมี adapter และ native rubric mapping ของตัวเอง

## Template tasks ต่อสถานี

<a id="sf-p14-sxx-t01"></a>
### SF-P14-SXX-T01 — Authority review

อ่าน `AGENTS.md`, current-state, README, QC rules, reports และ native gates

<a id="sf-p14-sxx-t02"></a>
### SF-P14-SXX-T02 — Work Unit contract

นิยาม Input/Output/Attempt/QC/Lineage

<a id="sf-p14-sxx-t03"></a>
### SF-P14-SXX-T03 — Capture adapter

สร้าง normalized Case Record โดยไม่ใช้ file count เป็น quality unit

<a id="sf-p14-sxx-t04"></a>
### SF-P14-SXX-T04 — Native Local Judge adapter and release

ใช้กฎของสถานีนั้น ไม่สร้าง score ใหม่ทับของเดิม พร้อม source hashes, Judge Release และ independence assessment

<a id="sf-p14-sxx-t04a"></a>
### SF-P14-SXX-T04A — Downstream appeal and attribution contract

ระบุว่าสถานีถัดไปพบ defect แบบใดได้, origin เทียบอย่างไร และ QC ใดเป็น expected catcher

<a id="sf-p14-sxx-t05"></a>
### SF-P14-SXX-T05 — Historical backfill

Dry-run → verify → execute

<a id="sf-p14-sxx-t06"></a>
### SF-P14-SXX-T06 — Replay feasibility

- สถานีเว็บ: ใช้ frozen evidence ไม่เปิดเว็บสดระหว่าง benchmark
- สถานีภาพ: freeze image model/settings และยอมรับ variance
- สถานีคัดกรอง: วัด false accept/false reject ไม่ใช้ acceptance rate เป็น Quality

<a id="sf-p14-sxx-t07"></a>
### SF-P14-SXX-T07 — Pilot Season

เริ่ม `promotion=review` เสมอ

---
