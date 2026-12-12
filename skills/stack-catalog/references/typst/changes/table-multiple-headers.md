---
id: table-multiple-headers
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
`table` supports several headers and subheaders (`table.header(level: 2, ..)`); a header forces a row break and headers/footers no longer swallow non-header cells.
Before 0.14 only one header existed; `tablex` workarounds are unnecessary.
