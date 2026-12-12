---
id: annotations
tech: d2
kind: added
since: 0.10.1
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.1
verified_on: 2026-12-09
---
Annotations draw marks or notes over shapes/connections without altering layout; `annotation` is now a reserved keyword.
a: A { annotation: { shape: circle } }   # shape marks: circle box underline brace cross highlight arrow trace lasso
annotation: "See [a](a)"                 # root caption
Connections accept only trace, cross, highlight, arrow (verified `circle` on an edge errors). Quote an existing shape named "annotation". Colors: `annotation.style.stroke`, `annotation.style.font-color`.
