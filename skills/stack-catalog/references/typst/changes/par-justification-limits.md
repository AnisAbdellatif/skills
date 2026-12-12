---
id: par-justification-limits
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
`par.justification-limits` enables character-level justification (spacing/tracking adjustment) on top of word spacing; big improvement for justified text.
`#set par(justify: true, justification-limits: (spacing: (min: 66.67%, max: 150%), tracking: (min: -0.01em, max: 0.01em)))`  // compiles on 0.15.1
