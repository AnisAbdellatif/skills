---
id: const-item-interior-mutation-lint
tech: rust
kind: added
since: 1.93
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.93.0-Language
verified_on: 2026-12-06
---
New warn-by-default lints: `const_item_interior_mutations` (calls that mutate an interior-mutable `const` item mutate a temporary copy) and `function_casts_as_integer`.
