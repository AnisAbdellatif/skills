---
id: paragraphs-vs-inline
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Proper paragraphs are now distinct from plain inline content: text in a container (block, box...) only becomes a `par` if the container has block-level content.
`show par` and `par.first-line-indent`/`hanging-indent` affect only proper paragraphs; `par[..]` with non-inline body warns.
Root-level text is always in paragraphs. Default show rules of lists, quotes etc. were adjusted accordingly.
