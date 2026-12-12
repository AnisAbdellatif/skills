---
id: pdf-embed-renamed-attach
tech: typst
kind: changed
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
`pdf.embed` renamed `pdf.attach` (old name deprecated alias in 0.14, removed in 0.15). Its `mime` is now syntax-checked (minor breaking).
`#pdf.attach("data.csv", relationship: "data", description: "raw data")`  // verified on 0.15.1
Gotcha: 0.14 notes mention a syntax-checked `mime` argument, but 0.15.1 rejects `mime:` (`unexpected argument: mime`, verified); drop it.
