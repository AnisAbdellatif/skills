---
id: newly-locatable-elements
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
These can now be found with `query`/`locate` without a label: `par`, `table`, `enum`, `list`, `terms`, `title`, `figure.caption`, `footnote.entry`, `outline.entry`, `image`, `emph`, `strong`, `link`, `cite`, `raw`, `underline`, `overline`, `strike`, `highlight`.
Also fixed introspection position of inline elements at paragraph start; performance of context-heavy docs improved.
