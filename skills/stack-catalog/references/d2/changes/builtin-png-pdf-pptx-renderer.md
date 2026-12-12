---
id: builtin-png-pdf-pptx-renderer
tech: d2
kind: added
since: 0.9.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.9.0
verified_on: 2026-12-09
---
PNG, GIF, PDF, PPTX render with the built-in renderer; no Chromium/Playwright download.
Older versions needed headless Chromium. 0.8.2 had prompted Chromium downloads for PNG. Markdown labels render as native SVG, not foreignObject. SVG is ~24% smaller.
