# Exam Specification Sources

Status: research log (Phase 0). **Nothing here is encoded in software.** Exam formats are entered as
`ExamTemplate` data by a HEAD_TEACHER per academic year (see [`../DATABASE.md`](../DATABASE.md) §Exam).

## Rules
1. Only official publications of the responsible agency are authoritative. News articles are leads, not sources.
2. Every `ExamTemplate` stores `source_url`, `source_retrieved_at`, `verification_status` and `verified_by`.
3. The student UI may say "official format" only when `verification_status = VERIFIED_BY_HEAD_TEACHER`.
4. Official question papers or third-party question banks are **not** downloaded or copied into Ustozjon without
   written permission from the rights holder. Teachers write original items that follow the published specification.

## Findings (retrieved 2026-12-11)

| # | Source | Type | What it says | Status |
|---|---|---|---|---|
| S-1 | [gov.uz — IMA news 159907](https://gov.uz/oz/ima/news/view/159907) | Official agency announcement | Admission exam specifications for the **2026/2027 academic year** published 2026-05-04 as separate PDFs per school type and subject. Specifications define content areas, learning goals, skills, cognitive level and number of questions. | Official; PDFs not yet reviewed in detail |
| S-2 | [talimxabarlari.uz/71389](https://talimxabarlari.uz/71389/) | News summary of S-1 | Presidential Schools specifications cover **English, Mathematics and Thinking Skills**. | Secondary; consistent with S-1 |
| S-3 | [anhor.uz — admission procedure](https://anhor.uz/uzl/news/ixtisoslashtirilgan-maktablarga-hujjat-topshirish/) | News article | Describes eligibility (finished Grade 4, annual grades), online application, a two-stage exam (stage 1 mathematics; stage 2 mathematics/critical thinking and English) with question counts and a shortlist ratio. | **[UNVERIFIED]** — year of article and figures not confirmed against an official document |

## Open actions
- **OD-01**: Owner or HEAD_TEACHER reviews the official 2026/2027 PDFs for Presidential Schools and confirms the
  template (sections, counts, timing, scoring) before Phase 4 seeds the first `ExamTemplate`.
- **OD-02**: Confirm whether the 2027/2028 specification has been announced at the time Phase 4 starts.
- Confirm the language(s) in which the official exam is delivered (affects which locales mock exams need).
