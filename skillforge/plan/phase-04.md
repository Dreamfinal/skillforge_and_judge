# Phase 4 — Arena Pack Curator

**Document ID:** `SF-PLAN-PHASE-04`  
**Version:** `0.5.0`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 4

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 14–16, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- Phase 3: capsule manifest/verifier และ receipt/loss evidence; live seal ต้อง real fixtures จาก Phase 5; family/exposure policy อ่าน SF-DATA-007/008 และ snapshot capabilities; ไม่ต้องอ่านทุก Task ของ Capture
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

เปลี่ยน Capsule ขนาดใหญ่เป็นสนามตัวแทนที่สมดุลและมีเพดาน

## Tasks

<a id="sf-p4-t01"></a>
### SF-P4-T01 — Defect and outcome normalizer

รองรับสถานะกลาง:

- first-pass success
- revision success
- final fail
- dropped
- blocked
- downstream escape
- owner correction
- blind disagreement
- provisional

ห้ามเปลี่ยนความหมายของ native verdict; เก็บ native value คู่ normalized value

<a id="sf-p4-t00"></a>
### SF-P4-T00 — Case readiness, family splits and exposure ledger

**Status:** NOT_STARTED
**Dependency:** SF-P4-T01 + SF-P3-T03; real fixtures จาก Phase 5 ก่อน live pack seal
**Read/Input:** SF-DATA-007/008; story lineage และ export evidence; judges/design_spec.md section 21.3 / SF-JUDGE-026
**Writable files:** skillforge/capture/readiness.py, splits.py, exposure.py, schemas/**, tests/**
**Deliverables:** Capability records, explicit story families, split manifest, exposure/reuse policy; proposals ของ numeric reuse budget ไม่ใช่ active policy
**Acceptance/tests:** EN/TH/revisions/shared-source family ไม่ข้าม Learning/Golden; canonical units ที่ต่าง job/market/locale/revision/attempt ห้ามถูก merge เพราะชื่อไฟล์หรือชื่อข่าวคล้ายกัน; near duplicate unresolved ไม่เข้า holdout; exposed Golden ไม่กลับ hidden; repeat rows ไม่เพิ่ม family count; synthetic descendants inherit family, revealed labels มี retirement event, aggregate benchmark feedback มี exposure/reuse ledger; J5 ใช้ contract/helper เดียวกันไม่สร้าง hidden-split policy อีกชุด
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p4-t02"></a>
### SF-P4-T02 — Stratified sampler

**Additional dependency:** SF-P4-T00; sample หลัง family split และ seal เมื่อ readiness ผ่าน

แบ่งชั้นตาม:

- station
- locale
- category
- defect code
- severity
- skill version
- score range
- outcome class
- execution mode / measurement profile เมื่อ Pack จะใช้เปรียบเทียบ Cost/Time

ต้องรองรับ deterministic random seed จาก Capsule hash; Cost/Time cohort ที่ execution mode หรือเงื่อนไขทดสอบต่างกันต้อง stratify/mark non-comparable ไม่เฉลี่ยรวมอัตโนมัติ

<a id="sf-p4-t03"></a>
### SF-P4-T03 — Mandatory inclusion policy

เก็บ 100% ของ:

- critical
- owner-confirmed
- downstream escape
- disagreement
- new defect code

<a id="sf-p4-t04"></a>
### SF-P4-T04 — Balanced case quotas

กำหนด config เริ่มต้นสำหรับ:

- failure
- borderline
- clean success
- exceptional success
- rare group
- cost/time outlier

**Acceptance:** Pack ที่มี fail data เพียงพอยังคงมี clean/regression cases ตามขั้นต่ำ

<a id="sf-p4-t05"></a>
### SF-P4-T05 — Dataset views

สร้าง:

- `learning-view.jsonl`
- `match-view.jsonl`
- `judge-view.jsonl`

ตรวจว่า Match View ไม่มี historical answer, verdict หรือ hidden evidence

<a id="sf-p4-t06"></a>
### SF-P4-T06 — Arena Pack seal and verify

คำสั่ง:

```powershell
python -m skillforge arenas build --capsule <id>
python -m skillforge verify arena <arena-id>
```

## Gate Phase 4

- Sampling reproducible
- Pack ไม่เลือกแต่ Fail
- Hidden fields ไม่รั่วเข้า Match View
- Pack hash คงเดิมเมื่อ source/cfg เดิม

---
