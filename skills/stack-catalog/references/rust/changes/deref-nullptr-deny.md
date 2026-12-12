---
id: deref-nullptr-deny
tech: rust
kind: changed
since: 1.93
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.93.0-Compatibility-Notes
verified_on: 2026-12-06
---
`deref_nullptr` lint is deny-by-default (was warn): dereferencing a null pointer literal now fails the build.
