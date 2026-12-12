---
id: invalid-runtime-symbol-lint
tech: rust
kind: added
since: 1.98
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.98.0-Language
verified_on: 2026-12-06
---
New deny-by-default `invalid_runtime_symbol_definitions` lint (and warn-by-default `suspicious_runtime_symbol_definitions`): defining core runtime symbols such as `memcmp`, `memset`, `strlen` yourself is an error. POSIX symbols were added in 1.99.
