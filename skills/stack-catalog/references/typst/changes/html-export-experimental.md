---
id: html-export-experimental
tech: typst
kind: added
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
HTML export started in 0.13, behind `--features html` (or `TYPST_FEATURES=html`); `typst compile --format html`, `typst watch` gets a live-reload server.
New: `html.elem(tag, attrs: ..)`, `html.frame` (embeds laid-out content as SVG), `target()` returning "paged" or "html".
Use `context if target() == "html" [..] else [..]` to branch. 0.15: `target()` no longer needs the feature flag.
