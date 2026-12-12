---
id: unused-must-use-uninhabited
tech: rust
kind: changed
since: 1.92
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.92.0-Language
verified_on: 2026-12-06
---
`unused_must_use` no longer warns on `Result<(), !>`-like (uninhabited error) or `ControlFlow<Uninhabited, ()>` values: no need to check an error that can't happen.
