---
id: pin-format-macro-temporary-lifetime
tech: rust
kind: changed
since: 1.92
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.92.0-Compatibility-Notes
verified_on: 2026-12-06
---
Temporary lifetime extension no longer applies to arguments of non-extended `pin!` and formatting macros; code that relied on the extension can fail to borrow-check.
