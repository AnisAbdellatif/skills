---
id: stabilized-apis-1-92
tech: rust
kind: added
since: 1.92
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.92.0-Stabilized-APIs
verified_on: 2026-12-06
---
Stabilized (17): `NonZero<uN>::div_ceil`, `RwLockWriteGuard::downgrade`, `{Box,Rc,Arc}::{new_zeroed,new_zeroed_slice}`, `btree_map::{Entry,VacantEntry}::insert_entry`, `Location::file_as_c_str`, `<[_]>::{rotate_left,rotate_right}` (const), `Extend<Group|Literal|Punct|Ident> for proc_macro::TokenStream`.
Names only from the release notes; signatures/semantics not verified, check std docs before use.
