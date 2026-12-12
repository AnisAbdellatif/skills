---
id: cli-breaking-0-15
tech: typst
kind: changed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
CLI: `--timings` needs an explicit file name (no default `record-{n}.json`); fixed local-timezone leaks when `--creation-timestamp`/`SOURCE_DATE_EPOCH` set (reproducible builds); lazy font discovery; JSON deps format includes outputs.
Layout convergence failures now give detailed diagnostics instead of the generic "did not converge" warning.
