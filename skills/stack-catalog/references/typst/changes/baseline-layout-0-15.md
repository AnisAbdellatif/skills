---
id: baseline-layout-0-15
tech: typst
kind: changed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
Breaking: baselines are retained in more places. Text in a `box` with `inset` aligns with surrounding text; inline equations in a `box` keep their baseline; `block` inside equations keeps it; list/enum markers align to the first line baseline.
Remove manual `baseline:` hacks written for older versions. Centering inside a list uses the full available width.
