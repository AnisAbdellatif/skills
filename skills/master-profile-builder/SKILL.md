---
name: master-profile-builder
description: Build or update the master profile (master-profile.md in the user's CV folder), the single source of truth every CV and cover letter is built from. Use when the user wants to create, rebuild, refresh, or add to their master profile. If no material is given, ask for a CV, LinkedIn profile, and any other info, then fill the profile automatically.
---

# Master Profile Builder

Produces `master-profile.md` in the user's CV folder (the working folder) from raw career material.
Never write it inside the plugin directory: plugin updates would erase it. `examples/sample-profile.md` in this skill's directory is a fictional example of a finished profile.
Every downstream skill (resume-tailor, job-eligibility-assessor, cover-letter-generator, cv-design) reads that file, so it must be complete, factual, and in the exact structure below.

## Step 1: Collect material

Check what the user already gave in the request (attached files, paths, pasted text, URLs).

If nothing was given, or something important is missing, ask in **one message** for:

1. **LinkedIn profile**: the profile URL (for the Identity section) plus the "Save to PDF" export from the profile page (LinkedIn blocks scraping, so a URL alone won't give the content), or pasted text
2. **Previous CVs / resumes**: every version they have (PDF, DOCX, or pasted text), even outdated or in another language. Older versions often hold bullets and metrics later dropped
3. **Diplomas / education**: each degree with school, field, dates, location, honours/GPA, thesis or major projects
4. **Certifications**: each with issuer, date obtained, expiry if any, credential ID/URL
5. **Club / associative activities**: volunteering, student clubs, associations, sports teams, community roles, with role, organisation, dates, and what they did or achieved
6. **Personal information** (each optional, used only where the target country's CV norms expect it):
   - age or date of birth
   - gender
   - country of residence and nationality(ies)
   - visa or work permit held (type, country, expiry), or whether sponsorship is needed
7. **Anything else**: GitHub/portfolio, awards, publications, side projects, numbers they're proud of, languages, location, target roles

Tell them that partial input is fine, any personal item can be skipped, and you'll ask only about the gaps.

Useful places to look before asking: `backup/` (old CVs, LinkedIn PDF) and `output/*/content_*.json` (past tailored content).

## Step 2: Extract

Read **every** source in full: PDFs with the Read tool (`pages` param for >10 pages), DOCX via the docx skill, web pages (GitHub, portfolio, saved LinkedIn HTML) via the `web-to-markdown` skill (repo names, descriptions, stars).

Merge across sources:
- Same job in several sources: combine bullets, dedupe, keep the most specific wording and every metric.
- Conflicting dates/titles: prefer the most recent source, and list the conflict in Step 3.
- Keep metrics verbatim. **Never invent or estimate numbers, tools, or responsibilities.**

## Step 3: Fill gaps (one round only)

After extraction, ask **one** short batch of questions, only for things that would change the profile:
- date/title conflicts between sources
- jobs with no bullets or no metrics ("Any numbers for X: volume, time saved, users, cost?")
- missing identity fields (location, permit, contact)
- certifications or diplomas missing dates/issuer, activities missing role/dates

If the user skips a question, leave the item out. Never put guesses in the profile.

## Step 4: Write the profile

**If `master-profile.md` does not exist yet:** create it.

**If `master-profile.md` exists already:** copy it to `master-profile.backup-YYYY-MM-DD.md` first. Then **merge**: keep existing facts, add the new ones, and only update a fact when a newer source contradicts it. Never silently drop content.

Write it with this structure. Omit a section only if there's truly nothing for it.

```markdown
# SKILL.md — {Full Name} — Master Profile

> This file is the single source of truth for all skills, experience, and knowledge.
> It is used as the base for tailoring CVs and motivation letters to specific job postings.

---

## Identity
- **Name:** / **Location:** / **Email:** / **Phone:** / **LinkedIn:** / **GitHub:** / **Total Experience:**

## Personal Information              (only fields the user gave)
- **Date of Birth / Age:** / **Gender:** / **Country of Residence:** / **Nationality:** / **Work Authorization:** (visa/permit type, country, expiry, sponsorship needed?)

## Programming Languages            (each with level + where used)
## {Core Domain Skills}             (e.g. Data Engineering & Big Data)
## Cloud Platforms                  (### per provider)
## Platforms & Tools                (### Databases, DevOps & CI/CD, Testing, BI, Project Mgmt…)
## Architecture & Design Patterns
## Domain Knowledge                 (### per industry/employer context)
## Leadership & Mentoring
## Soft Skills & Cross-Functional Abilities
## Content Creation & Communication (if any)
## Certifications                   (name | issuer | date | expiry | credential ID/URL)
## Education                        (degree, field, school, dates, location, honours, thesis)
## Associative & Club Activities    (role | organisation | dates | what was done/achieved)
## Languages                        (with CEFR level if known)
## Work Experience Timeline         (table: dates | title | company | location)

## Experience
### {Title} — {Employer} (mission: {Client})
**{Month YYYY} – {Month YYYY | Present} | {City, Country}**
- bullet (action verb + what + tech + measurable result when available)
---

## Open Source Projects             (### name — one-line pitch; URL, stars, tech, bullets)
## Key Quantified Achievements      (every metric found, **bolded numbers**)
## Technology Stack Summary (Quick Reference)  (**Category:** comma list)

## CV Design Guidelines
All design rules, font setup, colour palette, layout patterns, and ReportLab implementation details are defined in the `cv-design` skill. Read that skill before generating any CV PDF.

### Content Rules
- Only include skills and experience from this master profile
- Tailor bullet points to the job description keywords
- Never fabricate metrics or experiences
- Keep the professional summary to 3 lines maximum
```

Rules:
- Experience is in reverse chronological order, with **all** bullets kept. The master profile is exhaustive; tailoring trims later.
- Every tool in the Tech Stack Summary must appear somewhere in Experience or Projects, and the other way round.
- Keep the H1 format exact; downstream skills find the file by it.

## Step 5: Verify and report

1. Re-read the written file and check each job in the source CVs appears with matching dates.
2. Check that every metric in the sources is in Key Quantified Achievements.
3. Report to the user in a few lines: sections filled, number of jobs and metrics, gaps left empty, backup path if one was made.
