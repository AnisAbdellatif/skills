---
name: resume-tailor
description: Tailor master-profile.md to a job posting and write content_{company}.json for cv-design. Use when creating a targeted CV JSON from master-profile.md and job_{company}.md before ATS checking and PDF rendering.
---

# Resume Tailor

Reads `master-profile.md` and `output/{company}/job_{company}.md`, then writes `output/{company}/content_{company}.json` in the exact schema expected by `cv-design`.

## Inputs & Outputs

- **Read:** `master-profile.md` (single source of truth) and `output/{company}/job_{company}.md`
- **Write:** `output/{company}/content_{company}.json`
- **Reference:** `cv-design/assets/content_example.json` and `cv-design/scripts/cv_builder.py`

## Hard Rules

1. **Never fabricate:** Only include skills, tools, titles, dates, certifications, projects, and metrics present in `master-profile.md`. Never invent or estimate numbers.
2. **Reverse chronological order:** Keep `experience` ordered most recent first by start date. Never reorder jobs by theme.
3. **ReportLab markup escaping:** In all JSON string fields, escape literal `&` as `&amp;` and `<` as `&lt;`. Inline `<b>`, `<i>`, `<a>` tags are allowed.
4. **1-page budget:** Select and tighten content so `cv-design` fits on 1 page at scale ≥ 0.86 (typically 3–5 bullets for recent roles, 2–3 for older roles, 3-line max summary).
5. **Bullet quality:** Follow `resume-bullet-writer` rules — active verb first, 1–2 lines max, one idea per bullet, verbatim metrics from `master-profile.md`.

## Tailoring Process

1. **Extract target priorities** from `job_{company}.md`: role title, must-have skills, domain terms, and phrasing.
2. **Headline & Summary:** Set `headline` to match the target role truthfully. Write a 2–3 line `summary` mirroring the job's core requirements using only verified facts.
3. **Experience:** Keep roles in reverse chronological order. Within each role, reorder and select bullets so the most relevant achievements lead, and align terminology with the job description without changing meaning.
4. **Skills:** Group into `{ "label": "...", "value": "..." }` categories ordered by relevance to the job, putting matched keywords first.
5. **Optional sections (`projects`, `certifications`, `languages`):** Include only items from `master-profile.md` that strengthen the application and fit the 1-page budget.
6. **Write JSON:** Save to `output/{company}/content_{company}.json`.

## Target JSON Schema (`cv-design`)

```json
{
  "company": "CompanyName",
  "name": "First Last",
  "headline": "Target Role Title",
  "contact": {
    "location": "City, Country",
    "email": "email@example.com",
    "phone": "+00 0 00 00 00 00",
    "linkedin": "linkedin.com/in/handle"
  },
  "summary": "3-line max summary...",
  "experience": [
    {
      "title": "Job Title",
      "company": "Company (mission: Client)",
      "location": "City, Country",
      "dates": "Month YYYY – Present",
      "bullets": ["Verb-led bullet with verbatim metric..."]
    }
  ],
  "projects": [
    {
      "name": "repo-name",
      "url": "https://github.com/...",
      "description": "One-line description."
    }
  ],
  "education": [
    {
      "degree": "Degree Name",
      "school": "School, City",
      "dates": "YYYY – YYYY",
      "details": "optional bullet"
    }
  ],
  "skills": [
    { "label": "Category", "value": "Comma, Separated, Skills" }
  ],
  "certifications": ["Certification Name – Issuer"],
  "languages": "Lang1 (level) · Lang2 (level)"
}
```

Any key inside `contact`, as well as `projects`, `education[].details`, `certifications`, and `languages`, may be omitted if empty or trimmed for space.
