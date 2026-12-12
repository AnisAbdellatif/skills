---
id: unquoted-punctuation-syntax
tech: d2
kind: added
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
Unquoted labels like `cost $5`, `#oncall`, colors `#abc` and keys like `R&D` now parse; older D2 needed quotes.
Old traps (`#` comment, `$` substitution error) no longer apply from 0.10.0; keep quotes for portability to older installs. Unquoted HTTP(S) link `#fragments` kept in 0.10.1: put a space before `#` for a trailing comment. Verified `x: R&D`, `y: cost $5`, `#abc` compile on v0.10.1.
