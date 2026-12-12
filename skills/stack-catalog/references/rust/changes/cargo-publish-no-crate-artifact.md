---
id: cargo-publish-no-crate-artifact
tech: rust
kind: changed
since: 1.93
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.93.0-Compatibility-Notes
verified_on: 2026-12-06
---
`cargo publish` no longer leaves the `.crate` file as a user-accessible artifact when `build.build-dir` is unset.
