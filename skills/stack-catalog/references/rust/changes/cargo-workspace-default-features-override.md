---
id: cargo-workspace-default-features-override
tech: rust
kind: changed
since: 1.99
until: 
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.99.0-Cargo
verified_on: 2026-12-06
---
Edition 2024+ workspace members can override an inherited dependency's `default-features`: `serde = { workspace = true, default-features = false }`.
