---
id: html-paragraph-rules-0-15
tech: typst
kind: changed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
Breaking HTML export: `box`/`block` now bring block content inline / inline content to block level (as in paged export); paragraph grouping covers all phrasing content, `<div>` etc. are neutral.
`html.script`/`html.style` accept only strings; `html.elem` `attrs` fold. Package authors: wrap block-level HTML in `block` so adjacent inline text gets paragraphs consistently.
