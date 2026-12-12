---
id: multiple-bounds-same-assoc-item
tech: rust
kind: added
since: 1.92
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.92.0-Language
verified_on: 2026-12-06
---
Multiple bounds for the same associated item are allowed (not in trait objects), e.g. `T: Trait<Assoc: A + B, Assoc: C>` style repetition. Exact syntax not verified.
