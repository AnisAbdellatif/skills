---
id: animate-duration-transitions
tech: d2
kind: added
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
Set `animate-duration` (ms, default 0) to tween styles/grids between boards; `animate-interval` is the minimum time per board (alpha feature).
d2 --animate-duration 500 --animate-interval 1500 in.d2 out.svg
Also `vars: { d2-config: { animate-duration: 500 } }`. Both keys validate in d2-config on v0.10.1 (verified); old docs said animate-interval was CLI-only.
