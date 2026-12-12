---
id: board-glob-and-spread-semantics
tech: d2
kind: changed
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
Globs apply once per layer/scenario/step; map spreads apply in place, later wins.
In `scenarios`, `*.style.fill: red` fills each scenario background; use `**.style.fill: red` for its objects.
