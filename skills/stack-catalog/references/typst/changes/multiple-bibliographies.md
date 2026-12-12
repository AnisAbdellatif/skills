---
id: multiple-bibliographies
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
One document can hold several bibliographies: `bibliography(.., target: <selector-or-label>)` decides which citations it picks up, `group:` shares/resets numbering across them.
Also: numeric `month` in `.bib`, BibLaTeX name options, language-aware sorting (Hayagriva 0.10).
