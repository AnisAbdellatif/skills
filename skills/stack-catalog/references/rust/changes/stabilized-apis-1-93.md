---
id: stabilized-apis-1-93
tech: rust
kind: added
since: 1.93
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.93.0-Stabilized-APIs
verified_on: 2026-12-06
---
Stabilized: `MaybeUninit<[T]>::{assume_init_drop,assume_init_ref,assume_init_mut,write_copy_of_slice,write_clone_of_slice}`, `String::into_raw_parts`, `Vec::into_raw_parts`, `unchecked_neg/shl/shr` on ints, `<[T]>::as_array`/`as_mut_array`, `VecDeque::{pop_front_if,pop_back_if}`, `Duration::from_nanos_u128`, `char::{MAX_LEN_UTF8,MAX_LEN_UTF16}`, `std::fmt::from_fn`/`FromFn`.
Names only from the release notes; signatures/semantics not verified, check docs.rs/std before use.
