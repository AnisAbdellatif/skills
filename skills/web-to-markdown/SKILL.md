---
name: web-to-markdown
description: Convert a web page (job posting, LinkedIn profile, company page, portfolio) or a saved .html file to compact Markdown before reading it, to cut tokens by ~90%. Use whenever a URL or HTML file must be read for CV work, instead of reading raw HTML.
---

# Web to Markdown

Raw HTML is mostly scripts, styles and navigation. Convert it first, then read only the Markdown.

## Usage

```bash
python3 "<this skill's directory>/scripts/to_markdown.py" <url-or-html-file> output/{company}/job_{company}.md
```

- If it fails with `No module named 'markdownify'`, run `python3 -m pip install --user markdownify` yourself and retry.
- Works with a URL **or** a local `.html` file.
- Prints a size report, e.g. `HTML 269,296 chars -> Markdown 20,908 chars (93% smaller)`.
- Removes scripts, styles, nav, header, footer, images and forms, keeps `<main>`/`<article>` when the page has one, and keeps link text but drops the URLs.
- Save job postings next to the application (`output/{company}/job_{company}.md`) so later steps reuse the file instead of fetching the page again.

Then Read the `.md` file. If it is still long, read only the relevant part (job description, experience section).

## Login walls (LinkedIn and others)

If the script prints `WARNING: login wall`, the content is partial. LinkedIn profiles and many job boards need a session. Ask the user for one of:

1. **Saved page:** open the page while logged in, press Cmd/Ctrl+S ("Webpage, HTML only"), and give the file path. The script converts it the same way.
2. **LinkedIn profile:** Profile → More → **Save to PDF**, then read the PDF directly.
3. **Pasted text** copied from the page.

Never ask for the user's password or try to log in on their behalf.

## Fallback

If the script fails (e.g. `markdownify` not installed and the user doesn't want to install it), use the built-in WebFetch tool, which also returns Markdown, with a prompt asking only for the needed section.
