---
name: resume-bullet-writer
description: Write and strengthen CV bullets and organize resume sections using master-profile.md facts. Use when drafting or tightening experience bullets, adding verified metrics, or structuring CV sections for a target role.
---

# Resume Bullet Writer

Transforms career facts from `master-profile.md` into concise, achievement-led CV bullets and orders sections to match `cv-design`.

## Core Rules

- **Source of truth:** Every metric, tool, scope, and outcome must come from `master-profile.md` or explicit user answers. **NEVER invent or estimate numbers, percentages, or ranges.**
- **Missing metrics:** If a bullet lacks a number, ask the user (scale, time saved, volume, before/after, team size, budget). If the user has no number, keep the bullet qualitative and honest.
- **Length:** 1–2 lines max per bullet. One idea per bullet; never join two achievements with a semicolon.
- **Voice:** Start with a strong active verb. Avoid passive phrasing ("Responsible for", "Helped with", "Assisted in", "Worked on").

## Bullet Formulas

- **X-Y-Z:** Accomplished **[X]** as measured by **[Y]** by doing **[Z]**.
  - *Weak:* "Managed ETL pipelines"
  - *Strong:* "Cut maintenance-history pipeline runtime from 14h to 2h by tuning PySpark jobs and adopting Polars"
- **CAR / STAR (condensed):** Challenge/Context → Action → Measurable Result.

## Power Verbs

- **Leadership:** Led, Directed, Spearheaded, Orchestrated, Mentored, Coordinated
- **Delivery & Creation:** Built, Designed, Architected, Launched, Implemented, Deployed
- **Optimization:** Streamlined, Automated, Reduced, Accelerated, Optimized, Consolidated
- **Analysis & Problem-Solving:** Analyzed, Audited, Diagnosed, Resolved, Mitigated

## Finding Metrics (Ask, Never Guess)

When a bullet in `master-profile.md` has no numbers, ask targeted questions across these categories:
1. **Scale / Volume:** users, requests, rows, datasets, clients, team size, concurrent projects
2. **Time / Speed:** latency, runtime before/after, hours saved per week, cycle time
3. **Money:** cost reduction, compute spend saved, budget, revenue
4. **Quality:** error rate, uptime, test coverage, accuracy, SLA adherence

If the user supplies a verified number, add it to `master-profile.md` (or note it for the CV) verbatim. Never round up or fabricate baselines.

## Section Ordering & Content Rules

Match the `cv-design` layout order:
1. **Header** — Name, target headline, contact line (location, email, phone, LinkedIn)
2. **Summary** — Max 3 lines: `[Title/Identity] + [Years] + [Core Skills] + [Value]`. Skip clichés ("results-driven", "hard-working") and third-person phrasing.
3. **Professional Experience** — Always reverse chronological order (by start date); never reorder by theme. Lead each role with the 3–6 bullets most relevant to the target job.
4. **Projects** *(optional)* — Include for technical roles, career changers, or entry-level candidates when repos/projects add signal.
5. **Education** — Degree, school, dates; include honours/thesis only when recent or relevant.
6. **Skills** — Categorized (`label` + `value` groups matching `cv-design`), ordered by relevance to the target role. Exclude assumed basics (e.g., Microsoft Office) and unverified soft-skill lists.
7. **Certifications** *(optional)* — Relevant, current credentials with issuer/year.
8. **Languages** *(optional)* — Only if relevant or standard for the target market, with CEFR/proficiency level.

## Output Format (Standalone Use)

When called outside `resume-tailor`, present:
- **Rewritten bullets** (Original → Improved, citing which `master-profile.md` facts were used)
- **Metric questions** (any bullets still missing numbers, with specific questions for the user)
- **Section recommendations** (what to include, trim, or prioritize for the target role)
