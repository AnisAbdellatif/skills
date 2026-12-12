---
id: stabilized-apis-1-95
tech: rust
kind: added
since: 1.95
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.95.0-Stabilized-APIs
verified_on: 2026-12-06
---
Stabilized (41): `cfg_select!`, `core::hint::cold_path`, `Vec::{push_mut,insert_mut}`, `VecDeque::{push_front_mut,push_back_mut,insert_mut}`, `LinkedList::{push_front_mut,push_back_mut}` (return a mutable ref to the inserted item), `Atomic{Bool,Ptr,Int}::{update,try_update}`, `core::range::{RangeInclusive,RangeInclusiveIter}`, `bool: TryFrom<{integer}>`, `ControlFlow::{is_break,is_continue}`, `Layout::{dangling_ptr,repeat,repeat_packed,extend_packed}`, `*const/*mut T::{as_ref_unchecked,as_mut_unchecked}`, `Cell<[T; N]>: AsRef<..>`, `MaybeUninit<[T; N]>` conversions.
Names only from the release notes; signatures/semantics not verified, check docs.rs/std before use.
