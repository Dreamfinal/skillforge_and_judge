# Company News Judge Source Package v1

**Status:** Imported source material — not an Active Judge  
**Received from:** คุณTop  
**Imported:** 2026-09-05  
**Source manifest:** `source_manifest.json`

โฟลเดอร์นี้เก็บวัตถุดิบที่บริษัทใช้ตรวจข่าว Final เพื่อสร้าง High Council Constitution และ Calibration Release ในภายหลัง

## Authority classification

### Policy / rubric source

- `original/News_Writing_Scorecard_AI_Ready_v3.xlsx`
- `scoring_workflow.md`

### Calibration source

- `calibration_notes.md`
- `calibration_cases/*.md`
- `original/baseline_article_01.docx`

### Context only — ไม่ใช่ scoring authority

- `original/source_AGENTS.md`
- `original/codex_persona_notes.md`

Persona และสไตล์การคุยกับผู้ใช้ห้ามถูก compile เป็นเกณฑ์คะแนนข่าว

## Files

```text
README.md
source_manifest.json
source_bundle.zip
scoring_workflow.md
calibration_notes.md
original/
├── News_Writing_Scorecard_AI_Ready_v3.xlsx
├── baseline_article_01.docx
├── source_AGENTS.md
└── codex_persona_notes.md
calibration_cases/
├── wcb_20260805_news6_TH.md
├── wcb_20260814_news4_TH.md
└── wcb_20260821_news1_AE.md
```

`source_bundle.zip` เป็น curated copy ที่ตัดไฟล์ temp/preview และ Broker Review rubric ออก ส่วน Broker Review ถูกแยกไปที่ `../broker-review-v1/`

## Activation gate

Source files ไม่ใช่ Active Judge โดยอัตโนมัติ ต้องผ่านตามลำดับ:

1. ตรวจ `source_manifest.json` และ hashes
2. compile เป็น structured Constitution โดยไม่เปลี่ยนน้ำหนัก/เกณฑ์
3. validate criterion IDs, totals, anchors และ G1–G7
4. สร้าง Calibration Release และ benchmark
5. ทดสอบ blind review, score aggregation และ gatekeeper behavior
6. รับรองเป็น `PROVISIONAL_CERTIFIED`
7. ได้รับ owner approval ก่อน activate

ห้ามแก้ source package รุ่นนี้เพื่อเปลี่ยนประวัติ หากบริษัทแก้เกณฑ์ให้สร้าง `company-news-v2` หรือ release ใหม่