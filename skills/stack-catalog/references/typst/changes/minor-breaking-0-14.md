---
id: minor-breaking-0-14
tech: typst
kind: changed
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
Minor breaking: `link("")` errors; `enum.item(number: auto)` replaces `none` for automatic numbering; empty labels (`<>`) not allowed; empty `text.font` list not allowed.
Counters/numberings use 64-bit ints. Variable fonts only produced a warning in 0.14 (supported in 0.15).
