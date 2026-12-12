---
id: if-let-guards
tech: rust
kind: added
since: 1.95
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.95.0-Language
verified_on: 2026-12-06
---
`if let` guards on match arms are stable: `Some(x) if let Ok(y) = f(x) => ...`. (Let chains in `if`/`while` came earlier, edition 2024.)
