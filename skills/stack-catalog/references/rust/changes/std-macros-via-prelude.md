---
id: std-macros-via-prelude
tech: rust
kind: changed
since: 1.94
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.94.0-Compatibility-Notes
verified_on: 2026-12-06
---
Standard library macros are imported via the prelude, not injected `#[macro_use]`; name collisions with local macros can resolve differently.
