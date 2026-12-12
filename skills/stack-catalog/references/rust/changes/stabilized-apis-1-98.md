---
id: stabilized-apis-1-98
tech: rust
kind: added
since: 1.98
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.98.0-Stabilized-APIs
verified_on: 2026-12-06
---
Stabilized (30): `str::substr_range`, `[T]::subslice_range`, `[T]/str::strip_circumfix`, `Option/Result::map_or_default`, `bool::{ok_or,ok_or_else}`, `String::from_utf16{le,be}[_lossy]`, float `algebraic_{add,sub,mul,div,rem}`, `<int>::format_into` with `core::fmt::NumBuffer`, `NonZero::from_str_radix`, `Box::{as_ptr,as_mut_ptr}`, `Path::is_empty`, `PathBuf::into_string`, `Atomic<T>::{from_mut,get_mut_slice,from_mut_slice}`.
Names only from the release notes; signatures/semantics not verified, check docs.rs/std before use.
