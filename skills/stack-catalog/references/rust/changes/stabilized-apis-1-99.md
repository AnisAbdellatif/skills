---
id: stabilized-apis-1-99
tech: rust
kind: added
since: 1.99
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.99.0-Stabilized-APIs
verified_on: 2026-12-06
---
Stabilized (18): `IntoIterator` for `Box<[T; N]>` (+ `&`, `&mut`), `VecDeque::retain_back`, `Box::{into_non_null,from_non_null}`, `Vec::{into_parts,from_parts}`, `size_of_val_raw`, `align_of_val_raw`, `Layout::for_value_raw`, `String::from_utf8_lossy_owned`, `FromUtf8Error::into_utf8_lossy`, `FusedIterator for StepBy`, `fs::{set_times,set_times_nofollow}`, `LocalKey<Cell<T>>::update`, `core::ffi::VaList`.
Names only from the release notes; signatures/semantics not verified, check docs.rs/std before use.
