# Scoring Workflow

Use this routine for every scoring job in this folder.

## Inputs

- New articles to score go in `งานทดสอบ/`.
- Scored articles go in `ทดสอบแล้ว/`.
- Main rubric: `News_Writing_Scorecard_AI_Ready_v3.xlsx`.
- Calibration reference: `calibration_notes.md`.

## Routine

1. Check `งานทดสอบ/` for new files.
2. Read the full article before scoring.
3. Apply the scorecard in this order:
   - Complete `Story Profile` first: Story Type, Core Claim, Evidence Burden, Source Map, Right of Reply, Quantitative Risk, and Forecast status.
   - A1-A6 Journalism Quality first.
   - B1-B9 Writing Quality second.
   - Gatekeepers G1-G7 after raw total; apply the strictest score cap and do not double-punish the same defect.
4. Use `calibration_notes.md` to keep scores aligned with prior user judgment.
5. Report:
   - Raw total
   - Gatekeeper applied
   - Final score
   - Grade
   - X-Factor
   - Criterion-level scores
   - Top strength
   - Biggest weakness
   - Priority fix
6. After scoring is complete, move the article from `งานทดสอบ/` to `ทดสอบแล้ว/`.

## Standing Calibration Rule

Do not over-reward careful but heavy writing. If a piece has disciplined reporting but a weak opening, unclear sentences, poor concision, little human detail, and low reader momentum, keep the final score in the low-to-mid 60s unless the reporting is genuinely exceptional.
## Broker Review Scoring Rule

If the article is a broker review, broker comparison, or review of a Forex, stocks, CFD, crypto exchange, crypto broker, trading platform, or investment app, use `Broker_Review_Scorecard_AI_Ready_v1.xlsx` as the main rubric instead of `News_Writing_Scorecard_AI_Ready_v3.xlsx`.

Broker-review jobs must be evaluated as financial-service accountability writing, not promotional content. Always check entity identity, license/product mapping, investor protection, custody/fund safety, fees/spreads, withdrawal risk, warning/enforcement history, testing method, affiliate/sponsor conflict, risk disclosure, and reader-safe verdict.

Use the strictest broker-review gatekeeper after raw total. Hidden affiliate/sponsor conflict, wrong license mapping, unverified entity, promotional overclaim, no real evidence, or missing risk disclosure can cap the final score even when the writing is smooth.

