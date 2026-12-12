---
id: crate-self-import-rejected
tech: rust
kind: removed
since: 1.95
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.95.0-Compatibility-Notes
verified_on: 2026-12-06
---
`use $crate::{self};` without renaming is no longer permitted (stricter `self` import checking).
