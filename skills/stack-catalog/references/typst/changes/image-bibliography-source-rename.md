---
id: image-bibliography-source-rename
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Minor breaking: the `path` field/argument of `image` is renamed `source`; of `bibliography` is renamed `sources`.
Positional use (`image("a.png")`, `bibliography("r.bib")`) is unaffected; only `.path` field access or named `path:` breaks.
