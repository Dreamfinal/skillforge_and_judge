## SF-J5 — Calibration and Certification

**Document ID:** `SF-PLAN-JUDGE-05`  
**Version:** `0.7.0`  
**Depends on:** `SF-PLAN@0.5.2`  
**Owner:** SF-PLAN / J5

[แผนและลำดับงาน](../plan.md#worker-resume) · [สถานะล่าสุด](../current_state.md)

## Read/Input และงานเก่าที่จำเป็น

- อ่าน [design_spec](../design_spec.md) เฉพาะ sections 14–15, 21–22, 33 ที่ Task ใช้; กฎพื้นฐานอ่านตาม [AGENTS](../AGENTS.md#context-budget) และเปิด contract เพิ่มเมื่อ Task อ้าง
- ใช้ J1 source reconciliation, J3 capability map และ J2/J3 runner ที่จะประเมิน; อ่าน judges/design_spec.md sections 10, 12, 16, 20–22 โดยเฉพาะ certification/verification/audit/vault; T00 ใช้ development labels, T04 ใช้ approved policy + independent held-out corpus/metrics; ไม่รอ P7-T09
- dependency คือเงื่อนไขความพร้อม: ตรวจ checkpoint/ผลส่งมอบก่อน เปิดแผน Task เก่าเฉพาะเมื่อ contract หรือ gate ยังไม่ชัด ไม่ไล่อ่านเฟสก่อนหน้าทั้งหมด
- อ่าน Task ปัจจุบันพร้อม dependency, input, writable files, acceptance และ Gate ในไฟล์นี้; รายละเอียด Read/Input ภายใน Task มีผลร่วมกับรายการนี้
- ผลส่งมอบที่ยังไม่มีเป็น planned input: ตรวจ readiness ของ slice ก่อนเริ่ม หากจำเป็นแต่ยังขาดให้บันทึก blocker; ห้ามสร้างข้อมูลหรือประกาศ gate ผ่านแทน dependency
- อ่าน [กติกา/เกณฑ์ร่วม](reference.md#shared-rules) และ [ข้อกำหนด revision](reference.md#revision-requirements) เฉพาะหัวข้อ/แถวที่เกี่ยวข้อง; path ใน code spans/body ใช้ฐาน module หรือ project ตาม prefix เดิม ไม่ใช่ฐานโฟลเดอร์ plan


**Execution order:** T01 schema → T05 label verifier → T02 corpus → T07 Judge vault → T00 policy → T06 audit → T03 metrics → T04 certificate; core fixtures ทำก่อน live corpus/audit ได้แต่ไม่ปิด live acceptance ด้วย mocks
อ่าน judges/design_spec.md sections 21–22 ร่วมกับ Task นี้; กฎตำรา/labels/audit/vault เป็น prerequisites ในแผนนี้ ไม่ต้องโหลดรายงานแยก

<a id="sf-j5-t05"></a>
### SF-J5-T05 — Evidence-backed label verifier and perturbation fixtures

**Status:** NOT_STARTED
**Dependency:** SF-P1-T03 + SF-J1-T02 + SF-J3-T00; fixture implementation ไม่รอ live capture
**Read/Input:** judges/design_spec.md section 21.2 / SF-JUDGE-025; approved criterion/source contracts; real intake ใช้ normalized export/immutable artifacts เมื่อพร้อม
**Writable files:** skillforge/judges/verification/**, schemas/**, tests/**; synthetic artifacts ใต้ skillforge/tests/fixtures/** เท่านั้น
**Deliverables:** ReferenceLabel validator/append-only verification records, versioned deterministic verifier, perturbation manifest และ real/synthetic coverage; unresolved downstream feedback เป็น claim ไม่เป็น label ที่ผ่านเอง
**Acceptance/tests:** numeric mutation verified against exact source; unchanged/meaning-preserving control ไม่ถูกตัดสินผิดเพราะเป็น synthetic; unsupported original/ambiguous mutation ถูก reject; targeted label ไม่ขยายเป็น article-wide verdict; network error ไม่เป็น content defect; candidate self-label/majority-only label ไม่ certify; hashes/production unchanged
**Closeout:** บันทึก actual tests/exit และ Next Task ใน current_state; AI-assisted proposed fixtures ไม่เป็น verified truth จน verifier/independent review ผ่าน

<a id="sf-j5-t06"></a>
### SF-J5-T06 — Stratified human audit and renewal evidence

**Status:** NOT_STARTED
**Dependency:** SF-J5-T01/T02 + SF-J5-T00 policy; implement/test ด้วย proposed fixture policy ได้, actual audit/renewal gate ต้อง approved version
**Read/Input:** judges/design_spec.md section 21.4 / SF-JUDGE-027; frozen population frame และ immutable judgments; ไม่รอ Control Center GUI
**Writable files:** skillforge/judges/audit/**, judges/metrics/**, schemas/**, cli.py, tests/**
**Deliverables:** deterministic sampled queue/CLI, risk queue แยก, inclusion probabilities/seeds/strata, completion/pending/missingness ledger; rate/uncertainty หรือ explicit unavailable; renewal/drift evidence และ human-review workload
**Acceptance/tests:** high-confidence PASS และ FAIL อยู่ใน eligible random frame; missing human response ไม่ auto-approve; no convenient replacement; risk-only denominator ไม่อ้าง population error; audit quota ขาด block dependent renewal/expansion; fresh drift trigger ทำตาม frozen policy; UI ไม่ใช่ prerequisite
**Closeout:** บันทึก actual coverage/budget/pending decisions/Next Task; ไม่มี completed audit ให้แสดง pending ไม่สร้าง human findings จำลองเป็นผลจริง

<a id="sf-j5-t00"></a>
### SF-J5-T00 — Freeze scoped Judge certification acceptance policy

**Status:** NOT_STARTED
**Dependency:** SF-J1-T00 + SF-J3-T00; labels/corpus from SF-J5-T01/T02 ก่อน numerical calibration
**Read/Input:** SF-JUDGE-019 และ SF-JUDGE-025–028; development labels only; T06 audit configuration ไม่ใช่ prerequisite ของการออก policy นี้
**Writable files:** skillforge/judges/config/certification-policies/**, reports/judge-certification-policy.md, tests/**
**Deliverables:** Versioned proposed policy with thresholds, minimum independent families/subgroups, abstention/error treatment, certificate allowed_actions and scope; audit sampling/renewal/expiry/drift thresholds แยก proof-only/editorial scope, benchmark reuse/refresh, real/synthetic coverage และ workload guardrails; approval reference required for activation; no silent numeric defaults
**Acceptance/tests:** inaccurate but reproducible Judge fails; all-abstain cannot pass by low false-pass count; out-of-scope blocks Title Match; AI-proposed labels cannot certify same Judge; no numeric policy silently approved
**Closeout:** บันทึก actual tests/exit, evidence gaps, protected-path audit และ Next Task ใน current_state; ห้ามอ้าง acceptance ที่ยังไม่ได้รัน

<a id="sf-j5-t01"></a>
### SF-J5-T01 — Boss feedback schema/inbox

**Status:** NOT_STARTED
**Dependency:** SF-P1-T03
**Read/Input:** judges/design_spec.md sections 12, 20.3, 20.8, 21.2, 21.4; control_center/design_spec.md section 4.6.1; existing `boss-feedback.v1` schema, deterministic identifiers และ append-only JSONL helper
**Writable files:** `skillforge/judges/feedback/**`, `skillforge/schemas/boss-feedback.v1.json`, `skillforge/schemas/validator.py`, `skillforge/tests/**`, `skillforge/docs/invariant_evidence_registry.json`, `skillforge/docs/document_registry.json`, `skillforge/reports/judge-j5-t01-boss-feedback-inbox.md`, `skillforge/current_state.md`, `skillforge/README.md`, `skillforge/judges/README.md` เฉพาะ dependent status/dependency review ที่ Document Contract บังคับ, และ Task contract ไฟล์นี้ตาม owner approval 2026-09-08
**Deliverables:** deterministic Boss Review session + append-only inbox; 4 feedback scopes โดย omitted scope default `case_specific`; immutable first-pass verdict/abstention lock ก่อน AI recommendation reveal; criterion/evidence/rationale provenance; explicit confirmation state และ version/supersedes history; AI prefill คง `ai_proposed` provenance จนมี owner confirmation จริง
**Acceptance/tests:** reveal AI ก่อน first-pass lock ต้อง fail closed; verdict กับ abstention lock ต้อง mutually exclusive; default scope เป็น `case_specific` และอีก 3 scopes ต้อง explicit; AI prefill/pending record ห้ามเป็น `owner_confirmed`; explicit confirmation ต้องมี actor + criterion/evidence/rationale; attribution correction ต้อง bind target attribution; amendment append version ใหม่โดยไม่ rewrite record เดิม; duplicate case/version fail closed; schema forgery ที่ข้าม lock/confirmation ถูก reject; no model/Production/Teremetry call หรือ policy/rubric mutation
**Closeout:** targeted + full regression, CLI/routing/self-test, protected-path audit และ manual Document Contract review; อัปเดต evidence registry/report/current_state ด้วย verified truth แล้วชี้ `SF-J5-T05` เฉพาะเมื่อ T01 acceptance ผ่านจริง; ห้ามเริ่ม T05 ใน session เดียวกัน

<a id="sf-j5-t02"></a>
### SF-J5-T02 — Calibration corpus

**Dependency:** SF-P1-T03 + SF-J5-T01 + SF-J5-T05
สร้าง learning/validation/hidden/regression splits จาก eligible ReferenceLabels ตาม SF-JUDGE-025/026; ใช้ P4 family/exposure contract (reusable helper เมื่อพร้อม) ไม่รอ real Producer pack เพื่อทดสอบ Judge fixtures
**Acceptance:** worked examples เปิดเฉลยใน learning ได้; book/AI proposal ไม่ใช่ hidden truth; synthetic descendants ไม่ข้าม family; revealed/adaptively reused cases ติด exposure; real/synthetic/provenance แยก; amendment invalidates affected benchmark snapshot ตาม policy ไม่ rewrite เฉลย

<a id="sf-j5-t07"></a>
### SF-J5-T07 — Judge-owned Evidence Vault

**Status:** NOT_STARTED
**Dependency:** SF-P3-T01 + SF-J5-T02; source case ต้องมี verified hash/eligibility ตาม T05 เมื่อเป็น certification evidence
**Read/Input:** judges/design_spec.md section 22 / SF-JUDGE-029–030
**Writable files:** `skillforge/judges/vault/**`, `skillforge/judges/datasets/**`, `skillforge/tests/**` เท่านั้น
**Deliverables:** Judge-owned content-addressed vault + sealed dataset manifests/receipts สำหรับ learning/hidden/regression/certification sets; retention refs แยกจาก generic Skillforge Capsule/object lifecycle
**Acceptance/tests:** materialize selected bytes/hash; delete source Capsule/object fixture หลัง receipt แล้ว Judge dataset ยัง verify/read ได้; source หายก่อน receipt = missing/ineligible ไม่ reconstruct; active Judge manifest กัน generic cleanup; no Production read required after seal; no model call ใน vault materialization

<a id="sf-j5-t03"></a>
### SF-J5-T03 — Judge health metrics

**Dependency:** SF-J5-T02 + SF-J5-T00/T06 records สำหรับ audit/renewal metrics; metric functions ทดสอบก่อน live review ได้
วัด critical accuracy, false pass/fail, pairwise agreement, score bias, consistency, subgroup coverage และ drift ตาม SF-JUDGE-027/028
**Acceptance:** แยก real/synthetic, verification provenance, source fidelity/editorial quality, random/risk samples; มี denominators/uncertainty/abstention; pending/failed/missing evidence ไม่ถูกกลบด้วย completed outputs; runtime metrics แยก elapsed/active/waiting ตาม provider semantics และห้ามบวกเวลาของงานขนานเป็น elapsed รวม; performance/cost comparisons ต้อง condition/stratify ตาม execution mode และ test conditions หรือระบุ non-comparable; confidence/coins/clicks ไม่ใช่ truth; score เพิ่มแต่ verified fresh audit แย่ลง flag proxy conflict; human-review minutes/queue/backlog มี status ไม่เดาค่าที่ไม่มี

<a id="sf-j5-t04"></a>
### SF-J5-T04 — Provisional certification

**Dependency:** SF-J5-T00 approved policy + T05 verified labels + T02 independent held-out corpus + T07 sealed Judge vault + T06 audit coverage ตาม scope + T03 metrics + relevant J2/J3 evaluated runner. SF-P7-T09 consumes this certificate; no circular dependency on that task

**Acceptance:** threshold/coverage/scoped-action checks, A/B swap/repeat/error tests, immutable certificate/source bundle and activation state separate; mocked fixtures prove mechanics only, authorized model benchmark proves accuracy. No actual benchmark yet = NOT_CERTIFIED

ออก certification report และข้อจำกัดก่อน Judge Release ใช้ตัดสิน Title Match

**Gate J5:** benchmark reproducible, hidden labels ไม่รั่ว, T05 proof provenance, T07 Judge-owned vault และ T06 independent audit/renewal checks ผ่าน; sealed dataset ยัง verify ได้หลัง source fixture ถูกลบ; certificate แสดง real/synthetic/scope limitations; deterministic-only capability ไม่รับรอง full editorial quality; pending evidence/approval แสดงตามจริง
