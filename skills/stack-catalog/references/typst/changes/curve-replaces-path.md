---
id: curve-replaces-path
tech: typst
kind: added
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
`curve` supersedes `path` for Bezier shapes (simpler, more flexible); `path` deprecated in 0.13, removed in 0.15.
`#curve(stroke: 1pt, curve.move((0pt, 0pt)), curve.line((20pt, 10pt)), curve.close())`
Components: `curve.move/line/quad/cubic/close`. 0.13.1 fixed curves with multiple non-closed components.
