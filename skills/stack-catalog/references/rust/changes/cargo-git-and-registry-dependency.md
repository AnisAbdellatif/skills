---
id: cargo-git-and-registry-dependency
tech: rust
kind: added
since: 1.96
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.96.0-Cargo
verified_on: 2026-12-06
---
A dependency may specify both `git` and an alternate `registry`: git is used locally, the registry version when published (same as crates.io).
