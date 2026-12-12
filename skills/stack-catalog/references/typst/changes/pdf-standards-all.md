---
id: pdf-standards-all
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
All PDF/A standards (a-1b ... a-4e) plus PDF versions 1.4, 1.5, 1.6, 2.0 (1.7 default): `typst compile --pdf-standard a-2b --pdf-version 1.5`. Standard names are lowercase-dashed like `a-2b`, `ua-1`.
PDF/A-1/2 forbid attachments (`pdf.attach`); A-4 and UA-1 are mutually incompatible. 0.13 only had a-2b/a-3b. 0.15 allows several at once.
