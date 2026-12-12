---
id: bundle-export
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
Experimental bundle target emits many files (HTML pages, PDFs, PNGs, SVGs, assets) from one project; `document(path:, format:)` makes individual documents, experimental `asset` element.
Needs `--features bundle` (feature list on 0.15.1: html, bundle, a11y-extras); `typst watch` serves it with Content-Type headers.
