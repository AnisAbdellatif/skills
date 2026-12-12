---
id: closure-if-let-capture
tech: rust
kind: changed
since: 1.100
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.100.0-Compatibility-Notes
verified_on: 2026-12-06
---
Closures capture variables used in `if let` more precisely; may cause new borrow errors.
