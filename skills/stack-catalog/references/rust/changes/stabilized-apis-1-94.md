---
id: stabilized-apis-1-94
tech: rust
kind: added
since: 1.94
until:
supersedes:
source: https://github.com/rust-lang/rust/blob/master/RELEASES.md#1.94.0-Stabilized-APIs
verified_on: 2026-12-06
---
Stabilized: `<[T]>::array_windows`, `<[T]>::element_offset`, `LazyCell`/`LazyLock` `{get,get_mut,force_mut}`, `TryFrom<char> for usize`, `Peekable::{next_if_map,next_if_map_mut}`, `EULER_GAMMA` and `GOLDEN_RATIO` consts for f32/f64, `f32/f64::mul_add` (const), avx512fp16 and AArch64 NEON fp16 intrinsics.
Names only from the release notes; signatures/semantics not verified, check docs.rs/std before use.
