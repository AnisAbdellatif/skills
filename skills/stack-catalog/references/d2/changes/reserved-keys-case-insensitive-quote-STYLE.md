---
id: reserved-keys-case-insensitive-quote-STYLE
tech: d2
kind: gotcha
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
Unquoted reserved keys are case-insensitive: `LABEL` sets a label, `STYLE` is a keyword.
Quote shape names matching keywords: `service."STYLE": notes`, `api -> service."STYLE"`. Undirected edges need `--`. Earlier D2 treated `Link`/`Style` as shapes.
