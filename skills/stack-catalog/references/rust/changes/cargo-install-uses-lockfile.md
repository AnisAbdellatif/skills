---
id: cargo-install-uses-lockfile
tech: rust
kind: changed
since: 1.100
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.100.0-Cargo
verified_on: 2026-12-06
---
`cargo install` uses the lockfile in the `.crate` tarball by default; `--locked` becomes a no-op.
