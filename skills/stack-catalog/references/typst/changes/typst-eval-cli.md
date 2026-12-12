---
id: typst-eval-cli
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
`typst eval '<expr>' [--in file.typ]` evaluates a Typst expression, optionally in a document's context (introspection); supersedes `typst query`.
`typst query` still exists in 0.15.1 but is deprecated (--help says "use eval instead"), not removed. 0.15.1: `eval` exits 1 when the expression fails.
Verified: `typst eval '1+1'` prints 2.
