---
id: dagre-elk-graph-limits
tech: d2
kind: gotcha
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
Dagre and ELK reject graphs above 1,024 objects or 1,024 edges per layout graph.
Flat inventory: `grid-columns: 32`. Connected diagrams: split into layers/scenarios/steps. LaTeX labels capped at 4 KiB.
