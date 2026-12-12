---
id: cargo-build-dir-layout
tech: rust
kind: changed
since: 1.100
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.100.0-Cargo
verified_on: 2026-12-06
---
New directory layout for intermediate build artifacts. Tools must locate artifacts via Cargo's JSON messages instead of hard-coded paths.
