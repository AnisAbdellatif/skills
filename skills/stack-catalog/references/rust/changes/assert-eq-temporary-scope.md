---
id: assert-eq-temporary-scope
tech: rust
kind: changed
since: 1.98
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.98.0-Compatibility-Notes
verified_on: 2026-12-06
---
`assert_eq!`/`assert_ne!` now have a temporary scope; temporaries in the arguments drop earlier.
