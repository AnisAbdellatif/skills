---
id: par-first-line-indent-all
tech: typst
kind: added
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
`par.first-line-indent` takes a dict to indent all paragraphs, not just consecutive ones (the old behavior).
`#set par(first-line-indent: (amount: 1.5em, all: true))`  // plain `1.5em` = consecutive only
0.15 makes the property fold (partial dicts in different set rules merge); see par-first-line-indent-fold.
