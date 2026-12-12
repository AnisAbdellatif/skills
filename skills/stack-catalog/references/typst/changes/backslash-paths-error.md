---
id: backslash-paths-error
tech: typst
kind: removed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
File paths with backslashes are an error: `#image("a\b.png")` -> `error: path must not contain a backslash`. Use forward slashes.
CLI: non-Unicode input paths unsupported; Windows drive-letter and reserved names (COM1) in read paths now error explicitly.
