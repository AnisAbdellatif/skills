---
id: never-type-fallback-changed
tech: rust
kind: changed
since: 1.100
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.100.0-Compatibility-Notes
verified_on: 2026-12-06
---
Never type fallback is now `!` on all editions, and `Infallible` is a type alias to `!`. Inference that fell back to `()` can change.
