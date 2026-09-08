# Phase 11 — Root Pipeline Integration

**Document ID:** `SF-PLAN-PHASE-11`  
**Version:** `0.3.4`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / 11

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 10.2, 25–27, 35 (Evidence exchange) ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ Phase 10 registry/resolver contract และ offline data/replay proof; อ่าน Station 06 persisted role workflow กับ pipeline boundary เฉพาะที่เกี่ยวข้องแบบ read-only; external path approval แยกตาม Task; SF-P11-T06 ใช้ T01–T05 outputs
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


## เป้าหมาย

ให้ Production ใช้ Active Overlay โดยแตะ root integration เพียงจุดเดียวและไม่แก้โรงงาน 01–09

## Tasks

<a id="sf-p11-t00"></a>
### SF-P11-T00 — Plan production evidence retention handshake

**Status:** NOT_STARTED
**Dependency:** Offline data/replay proof; implementation outside skillforge requires explicit path approval
**Read/Input:** SF-DESIGN section 10.2; station cleanup and pipeline boundary read-only
**Writable files:** skillforge/reports/production-capture-integration-proposal.md, tests/fixtures/production_capture/**
**Deliverables:** Path-specific proposal: per-job/revision retention, receipt acknowledgment, bounded failure/loss policy; no hook/daemon by default
**Acceptance/tests:** fixture demonstrates delayed capture cannot recover overwritten revision; show where producer retention must change; unresolved external write approval blocks that integration only
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-p11-t01"></a>
### SF-P11-T01 — Overlay resolver library

Input:

- station ID
- role
- Champion Registry

Output:

- approved overlay content
- version/hash
- warnings

<a id="sf-p11-t02"></a>
### SF-P11-T02 — Fail-safe policy

กำหนดพฤติกรรมเมื่อ:

- registry หาย
- overlay หาย
- hash ไม่ตรง
- status ไม่ใช่ active
- overlay เกิน size limit

ค่าเริ่มต้นที่แนะนำ:

- ไม่มี active overlay → ใช้ Base Skill ตามเดิม
- มี registry แต่ integrity fail → block stage และรายงานชัด ห้ามใช้ไฟล์ไม่ผ่าน hash

<a id="sf-p11-t03"></a>
### SF-P11-T03 — Integrate with `pipeline/run.py`

เพิ่มเฉพาะจุดประกอบ prompt:

```text
Base production instruction
+ Active approved station/role overlay
```

<a id="sf-p11-t04"></a>
### SF-P11-T04 — Run provenance

Pipeline run event ต้องบันทึก:

- champion ID
- overlay hash
- base skill hash เมื่อหาได้
- resolver status

<a id="sf-p11-t05"></a>
### SF-P11-T05 — Backward compatibility tests

- ไม่มี registry/overlay: prompt และ behavior เดิม
- inactive candidate: ไม่ถูกโหลด
- active valid overlay: ถูกโหลดหนึ่งครั้ง
- corrupted overlay: ถูก block ตาม policy

<a id="sf-p11-t06"></a>
### SF-P11-T06 — Prove production role delivery and replacement parity

**Status:** NOT_STARTED
**Dependency:** SF-P11-T01–T05; external path edits only per approved scope
**Read/Input:** SF-ARENA-007; Station 06 persisted role/replacement workflow
**Writable files:** skillforge/tests/test_role_delivery.py, reports/role-delivery-parity.md; external changes require separate explicit path approval
**Deliverables:** Evidence producer base/overlay/composed hashes reach Translator; Analyst/QC frozen; resume/replacement keeps intended version; no overlay baseline preserved
**Acceptance/tests:** end-to-end authorized runner proof, not only root prompt unit assertion; incompatible task memory or missing propagation blocks activation; offline Arena can continue; synthetic fixture alone does not certify production parity
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

## Gate Phase 11

- โรงงาน 01–09 ไม่มีไฟล์เปลี่ยน
- Existing pipeline tests ผ่าน
- No-overlay path backward-compatible
- Active Champion trace ได้จาก run manifest

---
