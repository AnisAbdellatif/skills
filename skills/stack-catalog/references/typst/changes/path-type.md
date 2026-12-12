---
id: path-type
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
New file `path` type accepted wherever a path string was; resolved relative to the file that created it, so it can cross files and package boundaries (pass project paths into packages).
Minimal for now: no existence checks or directory walking yet (planned).
