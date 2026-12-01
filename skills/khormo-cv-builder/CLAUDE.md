# CLAUDE.md — CV Builder

Tailors a one-page CV to each job offer, using the master profile as the single source of truth.

## Project Layout

| Path | Purpose |
|---|---|
| `.claude/skills/master-profile/SKILL.md` | All content. Never invent anything outside it |
| `.claude/skills/cv-design/SKILL.md` | Design and builder rules. **Read before any PDF work** |
| `cv_builder.py` | Renders content JSON to PDF. Never edit for content changes |
| `content_example.json` | Full example of the content schema |
| `output/{company}/` | One folder per application: content JSON + PDF |

Setup: `uv venv && uv pip install -r requirements.txt`. Run all Python with `uv run python ...`

## Reading Web Pages

Never read raw HTML. Convert any URL or saved `.html` file (job posting, LinkedIn, company site) with the `web-to-markdown` skill first: it cuts about 90% of the tokens.

## First Run: Set Up the Master Profile

Before any other task, check `.claude/skills/master-profile/SKILL.md`. If it is missing, empty, or still the shipped sample (it contains `SAMPLE DATA` / "Jordan Avery"), **run `master-profile-builder` first**. It asks the user for their CV, LinkedIn export, and other info, then fills the profile. No eligibility check, CV, or cover letter can be done on sample data.

## Workflow for Each New Job

1. **Run `job-eligibility-assessor` first.** Always. Touch no CV file until eligibility is confirmed.
2. If GREENLIT or confirmed BORDERLINE: read `master-profile` and `cv-design`.
3. Write `output/{company}/content_{company}.json`.
4. Run `uv run python cv_builder.py output/{company}/content_{company}.json` and check it prints `1 page` with scale ≥ 0.86.
