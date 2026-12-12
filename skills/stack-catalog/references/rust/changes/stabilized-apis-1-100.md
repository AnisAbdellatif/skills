---
id: stabilized-apis-1-100
tech: rust
kind: added
since: 1.100
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.100.0-Stabilized-APIs
verified_on: 2026-12-06
---
Stabilized (47): the `Allocator` trait with `Global`/`System` and `Box/Vec::{new_in,with_capacity_in,from_raw_parts_in,allocator,...}`, `Box::{take,map}`, `Rc::map`, `Arc::map`, `Vec::from_fn`, `bool::toggle`, `str/[T]/Path::{trim_prefix,trim_suffix}`, `core::mem::DropGuard`, `UnsafeCell::{replace,as_ref_unchecked,as_mut_unchecked}`, `Default for Once`, `AsRef/AsMut<T> for !`, `Child::main_thread_handle`.
Names only from the release notes; signatures/semantics not verified, check docs.rs/std before use.
