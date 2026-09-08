# Broker Review Judge Source Package v1

**Status:** Imported source material — inactive Judge Family  
**Imported:** 2026-09-05  
**Source manifest:** `source_manifest.json`

โฟลเดอร์นี้เก็บ `Broker_Review_Scorecard_AI_Ready_v1.xlsx` ที่มากับ archive เดียวกับ Company News Judge แต่ไม่ใช่เกณฑ์สำหรับข่าวทั่วไปของ WCB Factory News

## Boundary

- ห้าม route งานข่าวทั่วไปมาที่ Judge Family นี้
- ห้ามรวมคะแนนหรือน้ำหนักกับ Company News Constitution
- เปิดใช้ได้เฉพาะเมื่อมีโปรเจกต์/งาน broker review, broker comparison, trading platform หรือ investment app ที่เจ้าของอนุมัติ
- ก่อน Active ต้องมี Constitution compiler, Calibration, benchmark, Judge Release และ owner approval ของตัวเอง

## Files

```text
original/Broker_Review_Scorecard_AI_Ready_v1.xlsx
source_bundle.zip
source_manifest.json
```

`source_bundle.zip` และไฟล์ใน `original/` เป็น historical source ห้ามแก้ทับ หากบริษัทแก้เกณฑ์ให้สร้าง source package รุ่นใหม่