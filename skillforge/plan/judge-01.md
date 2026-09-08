## SF-J1 — Constitution and Release Registry

**Document ID:** `SF-PLAN-JUDGE-01`  
**Version:** `0.4.1`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J1

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 21, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- อ่าน judges/design_spec.md sections 10–11, 18–20; SF-J1-T00 ใช้ judges/source/company-news-v1/source_manifest.json และ original XLSX/calibration/workflow ที่ manifest ชี้ พร้อม native S06 rubric; import/hash เดิม COMPLETE ห้าม import ซ้ำ; compiler T02 ค่อยใช้ Phase 1 schemas
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


<a id="sf-j1-t00"></a>
### SF-J1-T00 — Reconcile source semantics and label provenance

**Status:** NOT_STARTED
**Dependency:** Phase 0 source intake COMPLETE; compiler runtime waits Phase 1
**Read/Input:** company-news-v1 original XLSX, calibration_notes, scoring_workflow, manifest; native S06 rubric
**Writable files:** skillforge/judges/mappings/**, reports/judge-source-reconciliation.md, tests/fixtures/judge_sources/**; ห้ามแก้ judges/source/**
**Deliverables:** Source-cell/criterion version map; known A5→So What conflict proposal (v3 A5 Why/How; A6 significance), genre/B7 calibration review; owner_confirmed/adjudicated/ai_proposed label classification
**Acceptance/tests:** unresolved mapping excluded from active calibration; original hashes unchanged; mapping/threshold proposals remain pending approval; identity-valid but semantically wrong ID fixture must fail compiler
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-j1-t01"></a>
### SF-J1-T01 — Import Company News source package

**Status:** COMPLETE (immutable source import/hash only; no active release). ไม่ import ซ้ำหรือแก้ source snapshot จาก task ใหม่ SF-J1-T00

นำ Scorecard, workflow, calibration notes และ cases ที่บอสส่งมาไว้ใน `judges/source/company-news-v1/` พร้อม manifest/hash โดยแยก Broker Review และ persona notes ออกจาก scoring authority

<a id="sf-j1-t02"></a>
### SF-J1-T02 — Define Constitution schema/compiler

**Dependency:** Phase 1 schemas + SF-J1-T00; unresolved source meaning blocks affected compiled criteria/calibration, not unrelated skeleton work

Compile criterion IDs, weights, behavioral anchors, hard gates และ scoring order เป็น structured contract โดย source files ยังคงเป็นหลักฐานต้นฉบับ

**Additional Read/Input:** judges/design_spec.md section 21.1 / SF-JUDGE-024
**Deliverables/tests:** standards source map เก็บ scope/source hash/section, observable checks, worked examples, evidence requirement และ conflict rule; rejected fixtures สำหรับ unapproved book overriding native gate, conflicting source และ AI-extracted rule กลายเป็น authority เอง; ใช้ approved sources ที่มีได้ ไม่บังคับหาหนังสือใหม่ก่อนเริ่ม compiler

<a id="sf-j1-t03"></a>
### SF-J1-T03 — Define Judge Release schema

รวม Constitution, Calibration, Runner, Aggregator, source hashes, certification และ approval

<a id="sf-j1-t04"></a>
### SF-J1-T04 — Source drift detector

Local QC source hash เปลี่ยนต้องทำให้ Release เดิม `OUTDATED` และ block Producer Season ใหม่

**Gate J1:** totals/IDs/gates valid, release immutable และ active pointer ชี้ release ที่ตรวจแล้วเท่านั้น
