---
id: divider-element
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
`divider` element is a thematic break (Markdown `---`) that templates can style: `#divider()`, `#show divider: it => line(length: 100%, stroke: .5pt)`.
Compiles on 0.15.1; previously people wrote `line(length: 100%)` by hand.
