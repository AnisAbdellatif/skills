---
id: cargo-cfg-debug-assertions-build-scripts
tech: rust
kind: changed
since: 1.93
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.93.0-Compatibility-Notes
verified_on: 2026-12-06
---
Cargo sets `CARGO_CFG_DEBUG_ASSERTIONS` in build scripts based on the profile (more cases than before); `static-init` 1.0.1-1.0.3 fails to compile with this.
