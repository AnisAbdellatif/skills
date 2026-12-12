---
id: never-type-lints-deny
tech: rust
kind: changed
since: 1.92
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.92.0-Language
verified_on: 2026-12-06
---
`never_type_fallback_flowing_into_unsafe` and `dependency_on_unit_never_type_fallback` lints are deny-by-default: code relying on `()` fallback for diverging expressions now errors. See also the never-type changes in 1.100.
