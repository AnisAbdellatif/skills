---
id: pin-derefmut-downstream-blocked
tech: rust
kind: removed
since: 1.92
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.92.0-Compatibility-Notes
verified_on: 2026-12-06
---
Downstream crates can no longer `impl DerefMut for Pin<LocalType>`.
