---
id: native-go-engines-layout-shift
tech: d2
kind: added
since: 0.8.2
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.8.2
verified_on: 2026-12-09
---
Dagre, ELK, sketch and LaTeX were reimplemented natively in Go (much faster); stored layouts shift.
Dagre moved to Dagre 3.1.1 behavior, ELK to 0.12 (DisCo `--elk-algorithm` removed); coordinates, routes, sketch strokes change. Regenerate and review stored SVGs/snapshots. Suffix globs now match only the requested suffix.
