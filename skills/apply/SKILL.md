---
name: apply
description: Main entry point of Khormologia CV. Use when the user shares a job posting to assess fit, tailor a one-page CV PDF, or set up their master profile.
---

# Apply to a Job

Orchestrates the end-to-end job application pipeline using `master-profile.md` as the single source of truth. Never invent anything outside it.

## Files (all in the user's CV folder = the current working folder)

| Path | Purpose |
|---|---|
| `master-profile.md` | All career content. Built by `master-profile-builder` |
| `output/{company}/job_{company}.md` | The job posting converted to Markdown |
| `output/{company}/content_{company}.json` | Tailored CV content (`resume-tailor`) |
| `output/{company}/{First}_{Last}_{company}.pdf` | The final CV (`cv-design`) |

Never write user files inside the plugin directory: plugin updates erase it.

## Helper Skills

`master-profile-builder`, `web-to-markdown`, `job-eligibility-assessor`, `resume-tailor`, `resume-bullet-writer`, `resume-ats-optimizer`, `cv-design`, `cover-letter-generator`, `linkedin-profile-optimizer`.

## Pipeline & Hand-off Contract

### Step 0: Profile check
If `master-profile.md` is missing or contains `SAMPLE DATA`, tell the user in one line that you'll build their profile first, then run `master-profile-builder`. No eligibility check, CV, or cover letter can run without a real profile.

### Step 1: Read the job
Convert any URL or `.html` file with `web-to-markdown` (never read raw HTML) and save to `output/{company}/job_{company}.md`. For pasted text, save it to `output/{company}/job_{company}.md` as is.

### Step 2: Eligibility (`job-eligibility-assessor`)
Run `job-eligibility-assessor` against `master-profile.md` and `output/{company}/job_{company}.md`:
- **GREENLIT:** proceed to Step 3.
- **BORDERLINE:** present the gaps and wait for user confirmation before continuing.
- **NOT ADVISED:** stop immediately and do not create any CV files; ask the user whether they want to override and proceed anyway.

### Step 3: Tailor (`resume-tailor`)
Run `resume-tailor` (applying `resume-bullet-writer` rules for verb-led, metric-backed bullets) to write `output/{company}/content_{company}.json` in the exact `cv-design` schema.

### Step 4: ATS check (`resume-ats-optimizer`)
Run `resume-ats-optimizer` on `output/{company}/content_{company}.json` vs `output/{company}/job_{company}.md` (report only). If critical keywords present in `master-profile.md` were missed, have `resume-tailor` update `content_{company}.json` before rendering.

### Step 5: Build CV (`cv-design`)
Run `cv_builder.py` per `cv-design` on `output/{company}/content_{company}.json`. Verify it prints `1 page` with scale ≥ 0.86; if not, trim weakest bullets via `resume-tailor` and rerun. Give the user the PDF path.

### Step 6: Cover letter (`cover-letter-generator`)
Offer to generate a cover letter with `cover-letter-generator`, reading `master-profile.md` and `output/{company}/job_{company}.md` (never inventing facts outside `master-profile.md`).

Handle any technical step (installing Python packages, creating folders) yourself. The user should never need a terminal.
