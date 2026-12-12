---
id: pdf-multiple-standards
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
`--pdf-standard` can target several compatible standards at once (e.g. `ua-1,a-2a`). Labelled headings get named destinations even if unreferenced.
Error if UA-1 needs newer PDF features than the selected `--pdf-version`.
