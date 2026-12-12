---
id: cargo-build-warnings-config
tech: rust
kind: added
since: 1.97
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.97.0-Cargo
verified_on: 2026-12-06
---
`build.warnings` config (stable) controls how lint warnings from local packages are treated; use it in CI instead of `RUSTFLAGS=-Dwarnings`.
