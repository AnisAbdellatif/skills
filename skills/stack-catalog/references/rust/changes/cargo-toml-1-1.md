---
id: cargo-toml-1-1
tech: rust
kind: changed
since: 1.94
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.94.0-Cargo
verified_on: 2026-12-06
---
Cargo parses TOML v1.1 in manifests and config. Using v1.1 syntax in `Cargo.toml` raises your development MSRV; the published manifest stays compatible.
