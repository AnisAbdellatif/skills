---
id: par-first-line-indent-fold
tech: typst
kind: changed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
`par.first-line-indent` folds: `#set par(first-line-indent: 1em)` then `#set par(first-line-indent: (all: true))` combine (amount kept). Also fixed `all: false` indenting at column starts.
