---
name: job-eligibility-assessor
description: Assess whether the candidate is eligible for a job before building a CV. Use when a job description is shared or the user asks if they fit; scores against master-profile.md and either greenlights the application or advises against it.
---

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
