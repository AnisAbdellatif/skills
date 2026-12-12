---
id: glob-endpoint-filters
tech: d2
kind: added
since: 0.7.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.7.0
verified_on: 2026-12-09
---
Globs can filter edges on endpoint node properties (`&src.style.fill: blue`) and by `&level`.
```d2
(* -> *)[*]: { &src.style.fill: blue; style.stroke: red }
**: { &level: 2; style.fill: yellow }
```
From release notes (#2395, #2473); snippet shape from memory, check with `d2 validate`.
