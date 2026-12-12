---
id: pattern-renamed-tiling
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
`pattern` renamed `tiling` (deprecated alias in 0.13-0.14, removed in 0.15).
`#rect(fill: tiling(size: (5pt, 5pt))[ ... ])`
0.15 adds `tiling.offset`. Version-gate polyfill (compiles on 0.15.1): `#let tile = if "tiling" in std { std.tiling } else { std.pattern }`
