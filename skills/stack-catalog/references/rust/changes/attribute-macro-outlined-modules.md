---
id: attribute-macro-outlined-modules
tech: rust
kind: added
since: 1.99
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.99.0-Language
verified_on: 2026-12-06
---
`#[my_macro] mod foo;` works: outlined modules are allowed anywhere inside a custom attribute or derive macro body.
