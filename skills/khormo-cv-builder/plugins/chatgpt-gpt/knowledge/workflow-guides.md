=================== GUIDE: apply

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

=================== GUIDE: master-profile-builder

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

=================== GUIDE: job-eligibility-assessor

# Job Eligibility Assessor

## When to Use This Skill

Run this skill **before creating any CV**. It must be the first step in every job application workflow.

Triggers: any new job description is provided, "am I eligible", "should I apply", "is this job for me", "assess this job", "check this offer".

---

## Step 1 — Extract Job Requirements

Read the job description carefully and extract:

- **Hard requirements** — mandatory skills, tools, platforms, years of experience, certifications, languages
- **Nice-to-have requirements** — preferred but not blocking
- **Soft requirements** — client-facing, leadership, agile, communication
- **Domain requirements** — industry knowledge (finance, aerospace, pharma, etc.)
- **Location / contract constraints** — remote, on-site, permit, relocation

---

## Step 2 — Load the Master Profile

Read `master-profile.md` in the user's CV folder (the working folder) in full. If it is missing or contains `SAMPLE DATA`, stop and run `master-profile-builder` first.

Extract the candidate's:
- Technical skills (languages, libraries, platforms, cloud, databases, DevOps)
- Years of experience per domain
- Certifications
- Domain knowledge
- Soft skills and leadership experience
- Open source projects
- Location and permit status

---

## Step 3 — Score Each Requirement

For each extracted requirement, assign one of these statuses:

| Status | Meaning |
|---|---|
| MATCH | Candidate has this clearly and directly |
| PARTIAL | Candidate has adjacent or transferable experience |
| MITIGABLE | Candidate lacks this but it is learnable quickly or similar enough |
| GAP | Candidate does not have this and it is not easily bridged |

Score each status:
- MATCH = 1.0
- PARTIAL = 0.7
- MITIGABLE = 0.4
- GAP = 0.0

Compute:
- **Hard score** = weighted average of hard requirements only
- **Overall score** = weighted average across all requirements (hard weighted 2x, nice-to-have 1x, soft 0.5x)

---

## Step 4 — Decision

### If Hard Score >= 0.80 (Greenlit)

Proceed to CV generation. Report:

```
ELIGIBLE — [score]% match on hard requirements

STRENGTHS (direct matches):
- ...

GAPS TO ADDRESS IN CV:
- [requirement]: PARTIAL — [how to frame it]
- [requirement]: MITIGABLE — [honest framing, do not fabricate]

MISSING (will not appear in CV):
- [requirement]: GAP — [what it is, why it doesn't block]

RECOMMENDATION: Build the CV. Tailor the summary and bullets to emphasize [X, Y, Z].
```

Then immediately proceed to create the tailored `content_{company}.json` and generate the PDF.

### If Hard Score < 0.80 (Not Advised)

Do NOT build a CV. Report:

```
NOT ADVISED — [score]% match on hard requirements

This role requires skills or experience that are significantly outside your current profile.

BLOCKING GAPS:
- [requirement]: GAP — [explanation]

WHAT YOU HAVE:
- [relevant overlapping skills]

VERDICT: I do not advise going through this process. The gap is too wide to bridge
in a single CV without misrepresenting your profile. [Optional: suggest what to do instead,
e.g. "Consider roles focused on X where your Y and Z are a stronger fit."]
```

Stop here. Do not create any CV files.

---

## Step 5 — Edge Cases

### Score between 0.65 and 0.80 (Borderline)

Present the assessment honestly and ask the candidate whether they want to proceed:

```
BORDERLINE — [score]% match on hard requirements

You meet most but not all hard requirements. Here is what is missing:
- ...

Do you want to proceed anyway? I can build a CV that maximises your strengths,
but you should go in knowing these gaps may come up in interview.
```

Only build the CV if the candidate confirms.

### Domain mismatch

If the role requires deep domain knowledge the candidate has never worked in (e.g., biotech, gaming, adtech), flag it explicitly even if technical skills match. Domain fit matters in consulting especially.

### Location or permit mismatch

If the role requires a work permit the candidate does not hold, or requires relocation they have not indicated willingness for, flag it as a GAP even if technical fit is high.

---

## Tone

- Honest and direct. Do not sugarcoat gaps.
- Constructive. Always explain what IS there, not just what is missing.
- Concise. The assessment should be readable in under 60 seconds.
- No em dashes anywhere in the output.

---

## Output Format

Always end the assessment with one of these three clear verdicts on its own line:

```
VERDICT: GREENLIT — proceed to CV generation.
VERDICT: BORDERLINE — awaiting your confirmation to proceed.
VERDICT: NOT ADVISED — this role is too far from your profile.
```

=================== GUIDE: cv-design

# CV Design Skill

## When to Use This Skill

Every time a CV PDF is generated or `cv_builder.py` is changed. Content comes from `master-profile.md` in the user's CV folder; this skill covers how it looks and how the builder works.

Reference template: `Copy of A4_Simple_Rental_ATS_resume.docx` (project root). The builder reproduces it. When in doubt, match the template.

---

## Look & Feel

Single column, black on white, centered header, grey rules under section titles. ATS-friendly: real text only, no columns, no text in images.

```
                    JORDAN AVERY                      ← Montserrat Bold, centered, uppercase
                Senior Data Engineer                  ← Roboto Italic, centered
  📍 Lyon, France   ✉ mail   ☎ phone   in linkedin    ← icons + Roboto, centered
──────────────────────────────────────────────────── ← grey #999999, 1pt
Summary paragraph, Roboto Light, justified.

PROFESSIONAL EXPERIENCE                               ← Montserrat SemiBold, uppercase
──────────────────────────────────────────────────── ← grey #999999, 1pt
Title | Company, Location            Month YYYY – Present   ← Roboto Bold / Roboto Medium Italic
      •  Bullet, Roboto Light, justified
```

Section order: Header → Summary → Professional Experience → Projects (optional) → Education → Skills → Certifications (optional) → Languages (optional).

---

## Fonts

Bundled in `scripts/fonts/` (Montserrat from the template, Roboto from Google Fonts; both OFL/Apache, free to redistribute). Icons in `scripts/assets/icons/` (location, email, phone, linkedin) come from the template.

| Element            | Font                  | Size (scale 1.0) |
|---|---|---|
| Name               | Montserrat-Bold       | 17pt |
| Headline           | Roboto-Italic         | 10pt |
| Contact line       | Roboto-Regular        | 9.5pt |
| Section titles     | Montserrat-SemiBold   | 12pt |
| Job title line     | Roboto-Bold           | 10pt |
| Dates              | Roboto-MediumItalic   | 10pt |
| Summary / bullets  | Roboto-Light          | 10pt |
| Degree             | Roboto-Bold           | 10pt |
| School line        | Roboto-Italic         | 10pt |

Roboto-Light and Roboto-Regular are registered as font families, so `<b>` and `<i>` inside text resolve to real Roboto faces. Never fall back to Helvetica.

## Design Tokens

| Token        | Value |
|---|---|
| Text colour  | `#000000` |
| Rule colour  | `#999999`, 1pt |
| Links        | black, clickable (email, LinkedIn, project names) |
| Page         | A4, 12.5mm margins all sides |
| Bullets      | `•` at 6.35mm, text at 12.7mm (template: indent 720 / hanging 360 twips) |
| Max pages    | 1. Never exceed |

---

## The 1-Page Rule (automatic)

`build_cv()` renders at scale 1.0, then 0.95, 0.9 … 0.75 until the PDF is exactly 1 page, and prints the scale used. Below ~0.86 the text gets small. If the builder reaches 0.82 or less, or prints `WARNING: still N pages`, **cut content** (weakest bullets first, then oldest roles) instead of accepting tiny type.

## No Empty Space Rule

If the page is visibly short at scale 1.0 (bottom quarter empty), add more bullets from the master profile. Aim for 90%+ of the page height.

---

## Critical ReportLab Patterns (do not regress)

1. **BaseDocTemplate + zero-padding Frame.** `SimpleDocTemplate` adds 6pt of hidden frame padding, so content overflows the rules. The builder creates the `Frame` itself with all paddings at 0.
2. **Title + date row is a custom Flowable (`TitleDateLine`)**, not a `Table`. Tables compute width differently from `HRFlowable` and push the date past the rule. The flowable wraps a long title in the space left of the date instead of colliding with it.
3. **No word splitting in the contact line.** Each contact value has its spaces turned into `&nbsp;` so values never break mid-item.
4. **Bullet glyph is `•` (U+2022).** `●` does not exist in Roboto and renders blank.
5. **Escape markup in content.** Text fields are ReportLab paragraph markup: write `&amp;` for `&` and `&lt;` for `<`.

---

## Bullet Point Rules

- 1–2 lines each, start with a strong action verb, include a metric whenever the master profile has one
- One idea per bullet. Never join two achievements with a semicolon
- Experience in reverse chronological order (by start date). Never reorder by theme

---

## Workflow

| File | Purpose |
|---|---|
| `scripts/cv_builder.py` (in this skill's directory) | Rendering engine. Never edit for content changes |
| `output/{company}/content_{company}.json` | Tailored content for one application (schema at the bottom of `scripts/cv_builder.py`; full example in `assets/content_example.json`, both in this skill's directory) |

1. Write `output/{company}/content_{company}.json`
2. Run `python3 "<this skill's directory>/scripts/cv_builder.py" output/{company}/content_{company}.json` from the user's CV folder. If it fails with `No module named 'reportlab'`, run `python3 -m pip install --user reportlab` yourself and retry; never ask the user to do it
3. Check the printed line says `1 page` and a scale ≥ 0.86
4. Output: `output/{company}/{First}_{Last}_{company}.pdf` (name from the `"name"` field)

=================== GUIDE: resume-tailor

# Resume Tailor

## When to Use This Skill

Use this skill when the user wants to:
- Customize their resume for a specific job posting
- Adjust their resume to match job requirements
- Create a targeted version of their resume
- Mentions: "tailor resume", "customize resume", "target role", "specific job", "match job description"

Use AFTER job-description-analyzer to know what to emphasize.

## Core Capabilities

- Reorder experience sections by relevance to target role
- Adjust professional summary for specific position
- Add missing keywords from job description
- Modify bullet points to match job requirements
- Maintain authenticity while optimizing match
- Create multiple targeted resume versions

## The Tailoring Philosophy

**Key Principle:** You're not lying or fabricating - you're HIGHLIGHTING the most relevant parts of your true experience.

Think of your full experience as a library of achievements. Tailoring means selecting the books that best fit what each employer is looking for.

## Tailoring Process

### Step 1: Analyze the Job (Use Job Description Analyzer First)
- Identify required skills and keywords
- Note the company's priorities
- Understand the role's primary responsibilities

### Step 2: Audit Your Resume
For each section, ask:
- Does this support my candidacy for THIS specific role?
- Is there a better way to phrase this for THIS job?
- Should this be higher or lower in priority?

### Step 3: Make Strategic Adjustments

**Professional Summary:** Rewrite to mirror the job's key requirements

**Skills Section:** Reorder to put most relevant skills first, add missing keywords

**Experience:** 
- Reorder jobs if a less recent role is more relevant
- Swap bullet points to lead with most relevant achievements
- Add keywords naturally into existing bullets

**Education:** Highlight relevant coursework, certifications

## Section-by-Section Tailoring Guide

### Professional Summary

This is your "elevator pitch" - customize for each application.

**Generic Summary (AVOID):**
```
Results-driven professional with 5 years of experience in business operations. Strong analytical and communication skills. Looking for a challenging opportunity to grow.
```

**Tailored for Operations Manager Role:**
```
Operations Manager with 5 years optimizing supply chain processes and reducing costs by 25%. Expertise in Lean Six Sigma, vendor management, and cross-functional team leadership. Track record of improving operational efficiency while maintaining quality standards.
```

**Tailored for Project Manager Role (Same Person):**
```
Project Manager with 5 years leading cross-functional initiatives from concept to delivery. PMP-certified with expertise in Agile methodology, stakeholder management, and budget oversight. Track record of on-time, under-budget project delivery across $10M+ portfolios.
```

### Skills Section Reordering

**Job Description Emphasizes:** Data analysis, SQL, Python, stakeholder communication

**Before (Generic Order):**
```
Skills: Microsoft Office, Communication, Project Management, Python, SQL, Data Visualization, Leadership
```

**After (Tailored Order):**
```
Skills: SQL, Python, Data Analysis, Data Visualization, Stakeholder Communication, Project Management, Microsoft Office
```

### Experience Section

**Strategy 1: Reorder Jobs**

If your most recent job is less relevant than a previous role:

**Before:**
1. Marketing Coordinator (current, but applying for data role)
2. Data Analyst (previous, highly relevant)

**After:**
1. Data Analyst (labeled with dates, moved up)
2. Marketing Coordinator (still included, but secondary)

**Strategy 2: Swap Bullet Order**

Lead with bullets most relevant to the target role.

**Applying for Management Role - Lead with:**
- "Led team of 12..."
- "Managed budget of $2M..."

**Applying for Technical Role - Lead with:**
- "Developed automated system..."
- "Analyzed 500K+ data points..."

**Strategy 3: Adjust Bullet Language**

Incorporate job description keywords while staying truthful.

**Job Description Says:** "stakeholder management"
**Your Bullet Says:** "Worked with various teams"
**Tailored Version:** "Managed stakeholder relationships across 5 departments, ensuring alignment on project priorities"

## Tailoring Templates

### For Each Job Application, Create:

```markdown
## RESUME TAILORING PLAN

**Target Position:** [Job Title]
**Company:** [Company Name]
**Match Score:** [From JD Analyzer]

### Summary Customization
**Current:** [Your current summary]
**Tailored:** [Rewritten for this role]

### Skills Reordering
**Current Order:** [List]
**New Order:** [Reordered list with added keywords]
**Keywords Added:** [New skills from JD]

### Experience Adjustments

**Job 1: [Title]**
- Bullet to emphasize: [Which bullet to lead with]
- Keyword to add: [What phrase to incorporate]
- Bullet to de-emphasize: [Move down or remove if space needed]

**Job 2: [Title]**
[Same structure]

### Other Adjustments
- Education: [Any relevant coursework to add]
- Certifications: [Any to highlight]
- Projects: [Relevant projects to include]
```

## Common Tailoring Scenarios

### Scenario 1: Technical Role at Non-Tech Company

**Challenge:** They want technical skills but also business acumen

**Strategy:**
- Lead with technical achievements
- Include business impact in every technical bullet
- Add "translated technical concepts for business stakeholders"

### Scenario 2: Management Role (But You've Done Both IC and Management)

**Challenge:** Show leadership without abandoning technical credibility

**Strategy:**
- Summary: Emphasize leadership
- Experience: Lead with team management bullets
- Keep some technical bullets to show you understand the work

### Scenario 3: Startup (But You've Worked at Big Companies)

**Challenge:** Show you can thrive in ambiguity and wear many hats

**Strategy:**
- Highlight cross-functional work
- Emphasize initiative and self-starting
- Show scrappy, creative problem-solving
- De-emphasize rigid processes and large team structures

### Scenario 4: Big Company (But You've Worked at Startups)

**Challenge:** Show you can work within structure and at scale

**Strategy:**
- Emphasize process improvement
- Highlight work that scaled
- Show collaboration across teams
- Add metrics that show impact at scale

## Keyword Integration Rules

### DO:
- Add keywords that truthfully describe your work
- Use exact phrasing from job description when accurate
- Place keywords naturally in context
- Include keywords in multiple locations (summary, skills, experience)

### DON'T:
- Add skills you don't actually have
- Keyword stuff (repeating same term 10x)
- Create a different meaning than your actual experience
- Sacrifice readability for keyword density

## Truth vs. Tailoring Line

**Acceptable Tailoring:**
- Reordering true information
- Emphasizing relevant experience
- Using industry-standard terminology
- Adding context to vague statements
- Matching language style to job description

**Unacceptable (Lying):**
- Adding skills you don't have
- Changing numbers or metrics
- Creating fake experiences
- Claiming titles you didn't hold
- Stating certifications you don't have

## Version Management

### Maintain a Master Resume
- Keep ONE complete document with ALL experiences
- Include every bullet you've ever written
- This is your "source of truth"

### Create Targeted Versions
- Name files clearly: "JohnSmith_Resume_ProductManager_TechCorp.pdf"
- Track which version went to which company
- Save tailoring notes for interview prep

### Version Naming Convention
```
[LastName]_Resume_[TargetRole]_[Company]_[Date].pdf

Examples:
- Smith_Resume_PM_Google_Jan2024.pdf
- Smith_Resume_DataAnalyst_Meta_Jan2024.pdf
- Smith_Resume_General_Master.docx (your master file)
```

## Quick Tailoring Checklist

Before submitting any resume:

1. ✅ Summary mentions the exact job title/function
2. ✅ Top 5 skills match job description's top 5 requirements
3. ✅ Most relevant experience is positioned first
4. ✅ Each job's top bullet addresses job's key requirement
5. ✅ Keywords from JD appear naturally throughout
6. ✅ Company/industry terminology is used correctly
7. ✅ All claims are truthful
8. ✅ File is named appropriately
9. ✅ ATS formatting maintained
10. ✅ Saved for interview prep reference

## Output Format

When tailoring a resume, provide:

```markdown
# TAILORED RESUME CHANGES

## Target: [Job Title] at [Company]

### Professional Summary
**Before:** [Original]
**After:** [Tailored version]
**Keywords Added:** [List]

### Skills Section
**New Order:** [Reordered list]
**Added:** [New keywords]
**Removed:** [If any, for space]

### Experience Changes

**[Company Name] - [Title]**
- Move bullet X to position 1
- Modify bullet Y: [Before → After]
- Add keyword "[phrase]" to bullet Z

[Repeat for each relevant job]

### Overall Changes Summary
- Keywords added: X
- Bullets modified: Y
- Sections reordered: Yes/No
- Estimated new match score: Z%
```

## Implementation Notes

- Always start with the job description analyzer
- Keep tailoring changes documented for interview prep
- Maintain master resume as source of truth
- Never sacrifice ATS compatibility for tailoring
- Test keyword match after tailoring