# Phase 12 — Pilot Season & Calibration

**Document ID:** `SF-PLAN-PHASE-12`  
**Version:** `0.4.1`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 12

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 16–24, 30–32, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- Mechanics ใช้ Phase 5–8 slices และ sanitized replayable fixture; dataset เตรียมหลัง Phase 4–5 ได้; live offline Season ใช้ Phase 9 approved match policy และ J5/J6 certificates/evidence; T07/T08 ค่อยอ่าน Phase 10–11 activation proof; offline gate ไม่รอ production branch
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

พิสูจน์ระบบ end-to-end ด้วย Station 06 โดยยังไม่รีบ Promote

## Tasks

<a id="sf-p12-t00"></a>
### SF-P12-T00 — Run one-case offline mechanics checkpoint

**Status:** NOT_STARTED
**Dependency:** Phase 5–8 core slices; model execution only when owner authorizes budget
**Read/Input:** Replay/Judge receipts and sanitized replayable fixture
**Writable files:** skillforge/seasons/**, reports/offline-mechanics-checkpoint.md, tests/**
**Deliverables:** Incumbent + one bounded challenger, role receipts, locked judgments, aggregator output; mocked mode explicitly mechanics-only
**Acceptance/tests:** no-production-write, correct received overlays, unchanged frozen QC, malformed/inconclusive results safe; checkpoint does not prove improvement or certify Judge
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p12-t01"></a>
### SF-P12-T01 — Build Pilot dataset

Prepare early หลัง Phase 4–5 ก่อน SF-P9-T01 Season seal; dataset นี้ใช้ family/exposure policy เดิม ไม่ resplit Golden หลังเห็นผล challenger

ใช้ Historical Capsule/Pack ที่ตรวจแล้ว แบ่ง:

- Learning
- Validation
- Golden
- Regression
- Hall of Failure/Fame

<a id="sf-p12-t02"></a>
### SF-P12-T02 — Run dry Season

Candidate population:

- G0 Current Champion
- G1 Numerical Relationship Guardian
- G2 Fidelity-First Preflight
- G3 Native News Naturalness
- G4 Compact Hybrid/Minimalist

<a id="sf-p12-t03"></a>
### SF-P12-T03 — Verify contamination controls

ตรวจว่า:

- Candidate generator ไม่เห็น Golden labels
- Judge ไม่เห็น Candidate identity
- Gladiator ไม่เห็น historical outputs

<a id="sf-p12-t04"></a>
### SF-P12-T04 — Calibrate coins and match margin

ก่อน live Season ให้ทำผ่าน SF-P9-T00 บน development/validation cases เท่านั้น; task นี้ audit frozen policy หลัง Pilot และเสนอรุ่นถัดไป ไม่ปรับกติกาจาก Golden เพื่อเปลี่ยนผู้ชนะ Season เดิม

ประเมิน:

- โอนเหรียญเร็วเกินไปหรือไม่
- draw threshold เหมาะสมหรือไม่
- minimum matches เพียงพอหรือไม่
- rating uncertainty ลดตามจำนวน Match หรือไม่

<a id="sf-p12-t05"></a>
### SF-P12-T05 — Calibrate Promotion Gate

เป็น adversarial validation ของ frozen policy ก่อน Title Match; หากแก้ threshold ต้อง policy version/approval ใหม่และ independent evaluation ไม่ใช้ Golden เดิมวนเลือกผล

ทดสอบกรณี:

- clear winner
- tied winner
- quality up, cost high
- cost down, quality slightly down
- target defect down, regression up
- all challengers worse

<a id="sf-p12-t06"></a>
### SF-P12-T06 — Owner review report

รายงานต้องมี:

- Arena composition
- Candidate hypotheses/diffs
- bracket และ coin movement
- Quality/Cost/Time
- regression findings
- Arena Champion vs Incumbent
- Local Judge Release และ High Council Release ที่ freeze
- downstream/attribution findings และ QC escapes
- Boss decisions หรือคิวที่ยังรอ
- promotion recommendation
- uncertainty/limitations
- SF-JUDGE-025–028: verified quality evidence แยกจาก score/coins, real/synthetic coverage, fresh audit/pending reviews และ human workload; proxy conflict หรือ scope gap ต้องสะท้อนใน recommendation

<a id="sf-p12-t07"></a>
### SF-P12-T07 — Optional manual promote

แยกจาก offline Phase 12 gate: ต้อง Phase 10–11 + SF-P11-T06 และ explicit promote approval

ทำเฉพาะเมื่อข้อมูลเพียงพอและคุณTopสั่ง Promote แยก

<a id="sf-p12-t08"></a>
### SF-P12-T08 — Production confirmation

เป็น post-activation gate เท่านั้น ไม่ block offline Phase 12 completion; full v1 ยังต้องบันทึก outcome จากงานใหม่ตาม policy

หลังเปิดใช้ Candidate ให้ Production รันตามปกติหลายรอบ ไม่แก้แบบ real-time แล้วประเมินใน Season ถัดไป

## Gate Phase 12

- End-to-end command สำเร็จ
- ไม่มี Production mutation ระหว่าง Arena
- Station 06 Local Judge Release มีสถานะอย่างน้อย `PROVISIONAL_CERTIFIED`
- Judge/Producer releases ถูก freeze และไม่เปลี่ยนกลาง Season
- High Council publication regression และ Boss Queue ทำงานตามขอบเขต Pilot
- Attribution แยก producer defect กับ QC escape ได้
- ผล `NO_PROMOTION` และ `PRODUCTION_CANDIDATE` ถูกต้อง
- Pilot report ตรวจย้อนกลับได้จาก hashes/releases
- Human guide และ current state สะท้อนคำสั่งที่ใช้งานได้จริง

---
