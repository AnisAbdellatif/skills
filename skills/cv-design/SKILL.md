---
name: cv-design
description: Design and implementation rules for generating CV PDFs with cv_builder.py (ReportLab), styled after the "Simple Rental ATS" A4 template. Use whenever creating or updating a CV PDF to keep typography, layout, alignment, and the 1-page limit consistent.
---

# CV Design Skill

## When to Use This Skill

Every time a CV PDF is generated or `cv_builder.py` is changed. Content comes from `master-profile.md` in the user's CV folder; this skill covers how it looks and how the builder works.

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
2. Run `python3 "<this skill's directory>/scripts/cv_builder.py" --check output/{company}/content_{company}.json` from the user's CV folder (omit `--check` to skip verification). If it fails with `No module named 'reportlab'`, run `python3 -m pip install --user reportlab` yourself and retry; never ask the user to do it
3. Check the printed line says `1 page` and a scale ≥ 0.86
4. Verify ATS extractability and layout (run automatically by `--check`, or run manually on `out.pdf`):
   - `pdftotext -layout out.pdf -` — confirm text is extractable, in reading order, and no section is missing
   - `pdftoppm -png -r 80 out.pdf page` — inspect the rendered PNG to confirm nothing overflows past margins or rules
5. Output: `output/{company}/{First}_{Last}_{company}.pdf` (name from the `"name"` field)

---

## Adding a Second Layout

The default "Simple Rental ATS" layout lives directly in `scripts/cv_builder.py` (design tokens, `make_styles()`, and `_story()`). To add another layout without breaking existing builds, copy `scripts/cv_builder.py` to `scripts/cv_builder_<layout>.py`, keep the same content JSON schema and `scripts/fonts/` + `scripts/assets/icons/` assets (add any new fonts to `scripts/fonts/`), and modify the tokens, `make_styles()`, and `_story()` in the new file.
