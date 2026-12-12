---
id: hyphenated-names-underscore-deprecated
tech: d2
kind: deprecated
since: 0.10.1
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.1
verified_on: 2026-12-09
---
Use `sql-table`, `stored-data`, `primary-key`, `foreign-key`; underscore forms warn and go away in D2 1.0.
shape: sql-table; id: int {constraint: primary-key}
Verified: `d2 validate` warns [deprecated-shape-name] / [deprecated-constraint-name] on v0.10.1. Compiled JSON and d2target output now emit the hyphenated names. 0.10.0 notes mention `sequence_diagram` -> `sequence-diagram` consolidation coming in 1.0.
