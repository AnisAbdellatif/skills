---
id: sub-super-opentype
tech: typst
kind: changed
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
`sub`/`super` use the OpenType `subs`/`sups` features instead of Unicode sub/superscript characters (fixes sizing/positioning); fonts lacking them get synthesized scripts.
0.14.1 fixed a regression that synthesized scripts even when the font had them.
