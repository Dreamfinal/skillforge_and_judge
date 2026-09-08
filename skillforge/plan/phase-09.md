# Phase 9 — Gladiator Tournament Engine

**Document ID:** `SF-PLAN-PHASE-09`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 9

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 18–24, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ Phase 7 structured judgments + Phase 8 immutable candidates; SF-P9-T00 ใช้ development cases และ J5 proposed policy; live Title Match ต้อง approved policy และ J5-T04 scoped certificate; อ่าน Judge design sections 9, 13, 20 เฉพาะ aggregation/certification
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

รันการแข่งขันแบบคุมงบและไม่ให้ Match เดียวตัดสินผู้เก่งผิดตัว

## Tasks

<a id="sf-p9-t00"></a>
### SF-P9-T00 — Calibrate and freeze Match decision policy

**Status:** NOT_STARTED
**Dependency:** Phase 7 scoring + SF-J5-T00 policy proposal; live gate ต้อง J5-T04 และ approved policy
**Read/Input:** SF-ARENA-008; Judge structured output contract; development cases only
**Writable files:** skillforge/arena/policy.py, config/match-policies/**, tests/test_match_policy.py, reports/**
**Deliverables:** Versioned proposal/approved status; all outcome enums, practical margins, independent family minimums, reruns/cost bounds, error classification, coin event idempotence
**Acceptance/tests:** simulations: lucky early win, strong candidate early loss, draw, all worse, both critical, infrastructure failure, budget exhausted, repeated same family; no Golden tuning/no penalty duplication; unapproved policy blocks Title Match
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p9-t01"></a>
### SF-P9-T01 — Season manifest

**Dependency:** SF-P9-T00; live Title Match ต้อง SF-J5-T04 และ approved decision policy ตาม certificate scope

Freeze:

- Arena Pack IDs/hashes
- dataset split
- runtime profile
- candidate IDs/hashes
- Local Judge Release IDs/hashes
- High Council/Calibration/Attribution policy versions เมื่อใช้
- Constitution/rubric hashes
- Producer/Judge season type และ evolution lock
- random seed
- token/cost/time budget

<a id="sf-p9-t02"></a>
### SF-P9-T02 — Qualifier scheduler

- เคสน้อยแต่หลากหลาย
- deterministic gates ก่อน LLM judge
- successive halving

<a id="sf-p9-t03"></a>
### SF-P9-T03 — Coin engine

กติกา v0.1:

- 5 coins ต่อ Challenger
- minimum 3 matches ก่อน normal retirement
- clear win: -1/+1
- draw: no transfer
- critical regression: -2/+1/treasury +1
- both critical: -1/-1

<a id="sf-p9-t04"></a>
### SF-P9-T04 — Rating engine

เก็บ strength + uncertainty + subgroup evidence แยกจาก Coins

<a id="sf-p9-t05"></a>
### SF-P9-T05 — Match comparator

Pair candidates บน Case Pack เดียวกันและตัดสิน clear win/draw จาก confidence/margin policy

<a id="sf-p9-t06"></a>
### SF-P9-T06 — League/Semi-final

คัดเหลือ Arena Champion โดยไม่ใช้ coin count เพียงตัวเดียว

<a id="sf-p9-t07"></a>
### SF-P9-T07 — Title Match

Arena Champion แข่งกับ Incumbent บน:

- Golden Vault
- Regression Vault
- Hall of Failure

<a id="sf-p9-t08"></a>
### SF-P9-T08 — Budget guard

หยุดเมื่อถึง:

- max tokens
- max cost
- max wall time
- max generations
- max retries

ต้องสรุป partial result โดยไม่ Promote

## Gate Phase 9

- Season reproducible จาก manifest
- Candidate แพ้ Match เดียวไม่ถูก retire ก่อนขั้นต่ำ
- Coins ไม่ override hard gates
- Title Match มี Incumbent เสมอ
- `NO_PROMOTION` ทำงานได้

---
