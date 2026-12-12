---
id: outline-entry-rework
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
`outline` reworked: entries are blocks (block spacing applies), `auto` indent aligns numbers/titles outline-wide, hanging indent for wrapped titles, link spans the whole entry.
`fill` moved from `outline` to `outline.entry`: `#show outline.entry: set ... ` / `outline.entry(fill: ..)` via show-set.
Removed `body`/`page` fields on entries and booleans/content for `outline.indent`; new entry methods `indented`, `prefix`, `inner`, `body`, `page` for show rules.
