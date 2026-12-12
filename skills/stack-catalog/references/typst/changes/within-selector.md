---
id: within-selector
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
`selector.within(ancestor)` (or `.within(..)` on any selector) matches elements nested inside matches of an ancestor selector, e.g. `query(figure.where(kind: image).within(<appendix>))`; simplifies many introspection tricks.
`counter.display(at: <label>)` formats a counter at a location without `.at()` + `.display()`; auto-numbering choice improved.
Note: `within`, like `before`/`after`, is not usable in `show` rules (from older docs, assumed).
