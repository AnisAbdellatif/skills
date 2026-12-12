---
id: iter-repeat-last-count-panic
tech: rust
kind: changed
since: 1.92
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.92.0-Libraries
verified_on: 2026-12-06
---
`iter::Repeat::last` and `count` panic instead of looping forever.
