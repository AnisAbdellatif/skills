---
id: type-str-compare-compat
tech: typst
kind: deprecated
since: 0.13
until: 0.14
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Comparing a type with a string (`int == "integer"`, the 0.8 compat behavior) warns in 0.13 and was removed in 0.14.
Compare types directly: `type(x) == int`.
