---
id: no-mangle-generic-items-error
tech: rust
kind: removed
since: 1.99
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.99.0-Compatibility-Notes
verified_on: 2026-12-06
---
`no_mangle_generic_items` is now a hard error: `#[no_mangle]` on generic items no longer compiles.
