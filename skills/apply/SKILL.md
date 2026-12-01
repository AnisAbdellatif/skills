---
name: apply
description: Main entry point of Khormologia CV. Use when the user shares a job posting (URL, file, or pasted text) and wants to know if they fit and/or get a tailored one-page CV PDF, or says "assess this job", "make my CV for this offer", "apply to this job". Also use on first use to set up the user's master profile.
---

# Apply to a Job

Tailors a one-page CV to a job offer, using the user's master profile as the single source of truth. Never invent anything outside it.

## Files (all in the user's CV folder = the current working folder)

| Path | Purpose |
|---|---|
| `master-profile.md` | All career content. Built by `master-profile-builder` |
| `output/{company}/job_{company}.md` | The job posting converted to Markdown |
| `output/{company}/content_{company}.json` | Tailored CV content |
| `output/{company}/{First}_{Last}_{company}.pdf` | The final CV |

Never write user files inside the plugin directory: plugin updates erase it.

## Step 0: Profile check

If `master-profile.md` is missing or contains `SAMPLE DATA`, tell the user in one line that you'll build their profile first, then run `master-profile-builder`. No eligibility check, CV, or cover letter can be done without a real profile.

## Step 1: Read the job

Convert any URL or `.html` file with `web-to-markdown` (never read raw HTML). Pasted text: save it to `output/{company}/job_{company}.md` as is.

## Step 2: Eligibility

Run `job-eligibility-assessor`. Touch no CV file until it returns GREENLIT, or BORDERLINE and the user confirms.

## Step 3: Build the CV

1. Read `master-profile.md` and the `cv-design` skill.
2. Write `output/{company}/content_{company}.json`.
3. Run the builder as described in `cv-design`. Check it prints `1 page` with scale ≥ 0.86; if not, trim and rerun.
4. Give the user the PDF path. Offer a cover letter (`cover-letter-generator`).

Handle any technical step (installing Python packages, creating folders) yourself. The user should never need a terminal.
