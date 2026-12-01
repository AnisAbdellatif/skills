---
name: resume-ats-optimizer
description: Post-tailor ATS keyword-coverage check comparing content_{company}.json against job_{company}.md. Use when auditing keyword matches, missing terms, and placement after resume-tailor before building the PDF.
---

# Resume ATS Optimizer

Performs a read-only, post-tailor keyword-coverage audit of `output/{company}/content_{company}.json` against `output/{company}/job_{company}.md`.

**Report only — do not rewrite or edit `content_{company}.json` here.** If gaps can be addressed truthfully from `master-profile.md`, hand back to `resume-tailor` to update the JSON.

## Inputs

- `output/{company}/content_{company}.json` (tailored CV content)
- `output/{company}/job_{company}.md` (job description)
- Optionally `master-profile.md` (to check whether missing keywords exist in the candidate's real history)

## Audit Steps

1. **Extract JD keywords** from `job_{company}.md`, grouped into:
   - **Critical (Must-Have):** required languages, frameworks, platforms, certifications, core responsibilities
   - **Important (Preferred / Domain):** nice-to-haves, methodologies, industry terms
2. **Scan `content_{company}.json`** across `headline`, `summary`, `experience[].title`, `experience[].bullets`, `projects`, `skills`, and `certifications`:
   - Count exact matches and near-synonyms (e.g. `"k8s"` vs `"Kubernetes"`).
   - Note where each matched keyword appears (`summary`, `skills`, `experience`).
3. **Compute coverage:**
   - `Coverage = (Matched Critical + Important Keywords / Total Extracted Keywords) * 100`
   - Target: **80%+** on critical keywords.
4. **Check structural ATS sanity** on the JSON:
   - Reverse-chronological dates in `experience`
   - Standard section data present (`summary`, `experience`, `education`, `skills`)
   - Unescaped `&` or `<` that would break ReportLab markup

## Output Format

```markdown
# ATS COVERAGE REPORT — {Company}

**Critical Match:** X/Y (Z%) | **Overall Coverage:** W%

## Matched Keywords
- `keyword` — found in: summary, skills, experience (Nx)

## Partial / Synonym Matches
- `JD term` — JSON uses `current term` (exact phrase recommended if truthful)

## Missing Keywords
- `keyword` (Critical/Important) — [in master-profile.md: yes/no]

## Verdict & Next Step
- PASS (≥80% critical coverage) → proceed to `cv-design` PDF build
- GAPS FOUND → pass the missing terms that exist in `master-profile.md` back to `resume-tailor`
```
