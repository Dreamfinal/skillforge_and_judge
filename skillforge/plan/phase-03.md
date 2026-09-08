# Phase 3 — Object Store & Evidence Capsule

**Document ID:** `SF-PLAN-PHASE-03`  
**Version:** `0.4.0`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 3

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 9–14, 27–28, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- CAS/safety/receipts เริ่มจาก Phase 1 schemas; normalized binding/capsule ใช้ SF-P2-T00 consumer contract และ export fixture; อ่าน exchange contract และ design section 10.2; source receipt/capsule gate แยกกันตาม Task ไม่เพิ่ม full Phase 2 เป็น dependency ของ early CAS
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

แยกหลักฐานออกจาก Production อย่างประหยัดพื้นที่และตรวจความถูกต้องย้อนหลังได้

## Tasks

<a id="sf-p3-t01"></a>
### SF-P3-T01 — Content-addressed object store

พัฒนา:

- SHA-256 streaming hash
- atomic write
- deduplication
- metadata record
- verify object
- read-only retrieval

Path:

```text
skillforge/objects/sha256/<2-char-prefix>/<remaining-hash>
```

**Acceptance:** ไฟล์ซ้ำ 2 แหล่งสร้าง object เดียว และ verify mismatch ได้

<a id="sf-p3-t02"></a>
### SF-P3-T02 — Artifact safety filter

Capture artifact เป็นข้อมูลเท่านั้น:

- ไม่ execute
- ไม่ import Python จาก artifact
- ไม่เปิด macro
- ไม่ extract archive โดย default
- จำกัด file size/type ตาม policy
- log skipped artifact พร้อมเหตุผล

**Acceptance:** malicious fixture ไม่ถูก execute และถูกบันทึก warning

<a id="sf-p3-t00"></a>
### SF-P3-T00 — Per-job receipts and evidence-loss ledger

**Status:** NOT_STARTED
**Dependency:** Phase 1 + SF-P3-T01/T02; normalized binding ใช้ SF-P2-T00
**Read/Input:** SF-DESIGN section 10.2; TM-SF-EXPORT-CONTRACT
**Writable files:** skillforge/capture/receipts.py, schemas/**, tests/test_receipts.py
**Deliverables:** Atomic CAS receipts per selected artifact/revision, raw-unbound intake, stable-read, bounded retry, coverage/loss ledger; reusable capture API + manual capture entry point สำหรับให้ passive watcher เรียกภายหลัง
**Acceptance/tests:** simulate source overwrite/delete between discovery/copy; no false complete snapshot; idempotent receipts; receipt failure ไม่เปลี่ยน native verdict; เก็บ raw bytes ได้ก่อน normalization แต่ใช้ Arena ไม่ได้; receipt สำเร็จแล้ว source fixture ถูกลบแต่ object ยัง verify/read ได้
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p3-t03"></a>
### SF-P3-T03 — Capsule builder

สร้าง:

- `manifest.json`
- `run-index.jsonl`
- `case-index.jsonl`
- `log-index.jsonl`
- annotation directories
- capsule checksum

**Acceptance:** Capsule สร้างใน temp path แล้ว rename เมื่อ complete เท่านั้น

<a id="sf-p3-t04"></a>
### SF-P3-T04 — Metadata census and payload policy

- เก็บ metadata ทุก Work Unit
- payload เต็มตาม selection/critical policy
- สนับสนุน payload refs ด้วย hashes

**Acceptance:** 10,000-case synthetic fixture ไม่คัดลอก payload ครบ 10,000 ชุดโดย default

<a id="sf-p3-t05"></a>
### SF-P3-T05 — Capsule verifier

คำสั่ง:

```powershell
python -m skillforge verify capsule <capsule-id>
```

ตรวจ:

- schema
- object references
- hashes
- duplicate IDs
- sealed status
- version consistency

<a id="sf-p3-t06"></a>
### SF-P3-T06 — Passive Capture Watcher

**Status:** NOT_STARTED
**Dependency:** SF-P2-T02 + SF-P3-T00/T01/T02; Capsule closure T03 ไม่จำเป็นต่อการเริ่ม receipt watcher
**Writable files:** `skillforge/capture/watcher.py`, `skillforge/capture/**`, `skillforge/cli.py`, `skillforge/tests/**` เท่านั้น
**Deliverables:** passive deterministic watcher process, capture-session/trusted-boundary marker, cursor/receipt resume, gap/loss status และ CLI start/status contract; watcher เรียก reusable receipt API ไม่สร้าง Arena/learning
**Acceptance/tests:** pre-existing runs เป็น pre-boundary ไม่ auto-backfill trusted; new eligible source captured once; restart ไม่ duplicate; watcher-off window เป็น gap; source removal after receipt ยังอ่าน object ได้; source loss before receipt เป็น `EVIDENCE_LOST`; no model, no Production/pipeline write, no Station10 handshake; capture failure ไม่ทำ Production fail

## Gate Phase 3

- Object store deduplicate ได้
- Capsule immutable หลัง seal
- Production filesไม่ถูกแก้และ Production/Station 10 ไม่ต้องรอ capture
- receipt สำเร็จแล้ว Skillforge-owned evidence อยู่ได้แม้ source ต้นทางถูกลบ
- Partial capture/restart recover ได้โดย gap/loss ไม่ถูกแต่งเป็น complete

---
