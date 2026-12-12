---
id: syntax-strictness-0-13
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Minor breaking syntax errors: unmatched top-level `]`; space between name and `(` in a set rule (`#set text (red)`); base-prefixed numbers with a unit (`0b100pt`).
`is` as an identifier warns (future keyword). A leading shebang `#!` line is ignored.
List-item-start markup (headings, lists) is now allowed at the start of a list item.
