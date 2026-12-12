---
id: repr-transparent-stricter
tech: rust
kind: changed
since: 1.98
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.98.0-Compatibility-Notes
verified_on: 2026-12-06
---
`repr(transparent)` is stricter about which fields count as trivially laid out (e.g. `repr(C)` types, private fields no longer ignorable). May break existing types.
