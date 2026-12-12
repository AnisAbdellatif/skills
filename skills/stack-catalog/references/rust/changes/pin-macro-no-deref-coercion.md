---
id: pin-macro-no-deref-coercion
tech: rust
kind: changed
since: 1.97
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.97.0-Compatibility-Notes
verified_on: 2026-12-06
---
`pin!` no longer applies deref coercions (soundness): `pin!(x)` with `x: &mut T` now yields a pinned `&mut T`, not a pinned `T`.
