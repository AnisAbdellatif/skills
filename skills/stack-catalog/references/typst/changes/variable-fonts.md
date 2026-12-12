---
id: variable-fonts
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
Variable fonts supported: axes `ital`, `slnt`, `wght`, `wdth`, `opsz` follow text `style`/`weight`/`stretch`/`size`; custom axes via `text(variations: (wght: 700))` (compiles on 0.15.1).
Minor breaking: omit "Variable"/"Var"/"VF" from family names (Typst trims them). `text.alternates` also takes an int; `text.features` tag names parsed strictly. `typst fonts --variants` shows paths and axes.
