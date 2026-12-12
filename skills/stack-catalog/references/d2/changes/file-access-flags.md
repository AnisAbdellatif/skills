---
id: file-access-flags
tech: d2
kind: changed
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
Exports validate images; `--allow-private-network` for internal images, `--allow-local-files=false` blocks local reads.
Go callers must set `CompileOptions.FS` to enable imports. Watch mode URL is authenticated (use the printed URL).
