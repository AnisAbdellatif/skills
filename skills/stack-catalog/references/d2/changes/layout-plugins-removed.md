---
id: layout-plugins-removed
tech: d2
kind: removed
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
External `d2plugin-*` executables and postprocess plugins are no longer loaded; use a built-in engine (dagre, elk, tala).
Go packages `d2plugin` and `d2layouts/d2layoutfeatures` removed; drop the plugins arg to `d2cli.LayoutResolver`.
