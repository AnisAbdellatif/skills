---
id: cargo-registry-pubtime
tech: rust
kind: added
since: 1.94
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.94.0-Cargo
verified_on: 2026-12-06
---
`pubtime` field in the registry index is stable: records when a crate version was published. Basis for time-based resolution (see the 1.100 minimum publish age).
