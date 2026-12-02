# Rust binary size and build-time tools: cargo bloat, cargo llvm-lines, cargo build --timings, rustc self-profile (measureme)
Four complementary tools for "why is my binary big" and "why is my build slow". `cargo bloat` (RazrFalcon, MIT) attributes the `.text` section to functions and crates; `cargo llvm-lines` (dtolnay, MIT/Apache-2.0) counts LLVM IR lines and monomorphization copies per function; `cargo build --timings` (built into Cargo, stable) shows per-unit compile times and parallelism; `-Z self-profile` (rustc nightly) plus the `measureme` tools show where rustc itself spends time (queries, LLVM). Install: `cargo install --locked cargo-bloat cargo-llvm-lines`; measureme tools: `cargo install --git https://github.com/rust-lang/measureme --branch stable summarize crox flamegraph stack_collapse`.
Checked against: cargo-bloat 0.12.1, cargo-llvm-lines 0.4.48, cargo/rustc 1.99.1 (stable, installed locally; no nightly installed), measureme 12.0.3 (Jul 2025), Cargo nightly unstable docs (Dec 2026). Sources: https://github.com/RazrFalcon/cargo-bloat (README, src/main.rs HELP), https://github.com/dtolnay/cargo-llvm-lines (README, src/opts.rs), https://doc.rust-lang.org/cargo/reference/timings.html, https://doc.rust-lang.org/nightly/cargo/reference/unstable.html, https://github.com/rust-lang/measureme (README + per-tool READMEs), https://doc.rust-lang.org/nightly/unstable-book/compiler-flags/{self-profile,self-profile-events,macro-stats,dump-mono-stats}.html, https://rustc-dev-guide.rust-lang.org/profiling.html. Local `cargo build --help` confirmed `--timings` and `--unit-graph`; the rest comes from the sources.

## How it works
- cargo-bloat: builds (or reuses) the artifact, reads the symbols of the `.text` section (`--symbols-section` for ELF custom sections) with their sizes, demangles names, and attributes each symbol to a crate by its path prefix (heuristic: "numbers are guesswork"; `[Unknown]` = no crate info, e.g. C code or generic instantiations). With `--crates` it sums per crate. Sizes are of the final linked binary, so it reflects LTO/inlining/strip choices.
- cargo-llvm-lines: runs `cargo rustc -- --emit=llvm-ir` (unoptimized IR, one function = one `define`), counts IR lines and number of instantiations per function (all copies of a generic summed). It measures codegen work, a proxy for compile time, memory and binary size. Only the root crate (or `-p` one) is reported; generics are charged to the crate that instantiates them.
- `--timings`: Cargo records start/end and "codegen" time for each unit (one rustc/build-script invocation) and samples concurrency (active, waiting for CPU, waiting on dependencies); writes a static HTML report.
- Self-profile: rustc's `measureme` events (queries, generic activities, optional LLVM passes) written as a binary `.mm_profdata` (older toolchains: `.events` + `.string_data` + `.string_index` triple); measureme tools aggregate/diff/convert. It is per `rustc` invocation (per crate), nightly only.
- None of these profile runtime; for runtime use rust-bench or samply/perf (../native.md).

## Use it for / not for
- Binary size: bloat (which functions/crates), llvm-lines (generic bloat source), `nm`/`size` for sections.
- Compile time: `--timings` first (is it the critical path or parallelism?), then self-profile for the slow crate (frontend vs LLVM), llvm-lines/`-Zmacro-stats`/`-Zdump-mono-stats` for why (monomorphization, macros).
- Not for: runtime performance, or `.rlib`/debug-info size breakdown (use `cargo bloat` on release and `bloaty` for sections).

## Setup and permissions
- No privileges. cargo-bloat needs a buildable project; `-Z`/nightly flags need `cargo +nightly` (or `RUSTC_BOOTSTRAP=1` as a hack on stable; avoid in shipped builds).
- Profile with the profile you ship: release size analysis must use `[profile.release]` as shipped (check `strip`, `lto`, `panic`, `opt-level`, `debug`), or pass `--profile NAME`. cargo-bloat on an unstripped binary still reports `.text`; the "file size" shown includes debuginfo unless stripped.

## Core usage
- `cargo bloat --release -n 30`: top 30 functions by size.
- `cargo bloat --release --crates`: size per crate.
- `cargo llvm-lines --release | head -30`: most expensive functions by IR lines and copies.
- `cargo build --release --timings` (open `target/cargo-timings/cargo-timing.html`): per-crate build times and concurrency.
- `cargo +nightly rustc --release -- -Z self-profile` then `summarize summarize crate-PID.mm_profdata | head -40`.
- `cargo +nightly rustc -- -Z macro-stats` / `-Z dump-mono-stats`: macro code size, monomorphized items.

## Lesser-known features
### cargo-bloat
- `--filter <CRATE|REGEXP>`: only functions of one crate or matching a regex (regex needs the default `regex-filter` feature; install `--no-default-features` removes it). `cargo bloat --release --filter serde_json -n 0`.
- `--split-std`: break the lump `std` into `core`, `alloc`, `std`, so you see which part of the standard library you pay for.
- `-n 0` shows all; `-w/--wide` and `--full-fn` stop name trimming and keep hash suffixes (to tell apart generic copies); `--no-relative-size` hides the `File`/`.text` percentage columns.
- `--message-format json`: machine-readable output (`table` default) for scripts/CI size budgets.
- `--bin`, `--example`, `--test`, `--lib`, `-p`, `--features`, `--target`, `--profile`, `--target-dir`, `--frozen/--locked`, `-Z flags`: standard Cargo selection; `--symbols-section` for ELF custom sections (default `.text`).
- Reads sizes from the final binary: after changing `opt-level`, `lto` (try `lto = "fat"` with `codegen-units = 1`), `panic = "abort"`, `strip`, re-run and compare per-crate; use `--crates` diffs in CI.

### cargo-llvm-lines
- Columns: Lines (IR lines summed over copies, with % and cumulative %), Copies (instantiation count), name. Sort with `-s/--sort lines|copies|name`. `--filter REGEX`, `-p SPEC`, `--bin/--lib/--example/--test`, `-F FEATURES`, `--release`, `--profile`, `-Z`, and everything after `--` goes to rustc.
- Multi-crate view: because generics are charged to the instantiating crate, use `CARGO_PROFILE_RELEASE_LTO=fat cargo llvm-lines --release` to move all codegen into the root crate for a holistic picture; use `-p dep` for one dependency's contribution.
- `-f/--files a.ll b.ll`: analyze existing `.ll` files (e.g. from `RUSTFLAGS="--emit=llvm-ir"` or the compiler bootstrap, `-C save-temps` produces `*.no-opt.bc`).
- Typical fixes: make the generic body thin and delegate to a non-generic inner function, use `dyn` at cold boundaries, avoid `impl AsRef<Path>` wrappers on large functions, replace many tiny closures/iterator chains in huge generic APIs, move to concrete types.

### cargo build --timings
- The report has two tables and two graphs: unit graph (bars = unit duration; lines show which units a finished unit unblocks; `build.rs` units are orange) and concurrency graph (red Waiting for CPU, blue Inactive waiting on deps, green Active; background = CPU use). The last table lists total and codegen time per unit and enabled features. Hover a unit to highlight its dependents (critical path).
- A timestamped copy is kept next to `cargo-timing.html` for comparing runs. Use `cargo clean`-equivalent for a full rebuild measurement: `cargo clean -p <crate>` or fresh `--target-dir`, otherwise only rebuilt units are shown.
- Nightly extras: `-Zsection-timings` adds per-section (frontend, codegen) times to the report (`cargo +nightly -Zsection-timings build --timings`); `-Zmem-stats` adds a "Peak memory usage per unit" table (Unix/Windows). The old `--timings=html|json` format argument was removed in nightly 1.94; do not rely on a JSON timings file.
- `-Zbuild-analysis` (nightly; config `[unstable] build-analysis = true` and `[build.analysis] enabled = true`) logs each build as JSONL under `$CARGO_HOME/log/`; query with `cargo report sessions`, `cargo report timings` (HTML without rebuilding), `cargo report rebuilds` (why crates were rebuilt: useful for cache misses). Setting it on stable only warns.
- `cargo build --unit-graph -Z unstable-options` prints the unit graph as JSON (nightly): scriptable crate/feature duplication check. `cargo tree -d` shows duplicate versions.
- Fix patterns from the Cargo docs: remove/replace heavy deps, drop duplicate versions, split large crates, and if many crates wait on one, optimize that crate (proc-macros and build scripts block the critical path).

### rustc self-profile and measureme
- `cargo +nightly rustc --release -- -Z self-profile` (one crate at a time; pass `-Z self-profile=DIR` to choose the output dir); `-Z self-profile-events=default,args` (`args` = query-keys + function-args: see which items; bigger files) or `all`/`none`. Event types: `query-provider`, `generic-activity`, `query-cache-hit` (large), `query-blocked`, `incr-cache-load`, `query-keys`, `function-args`, `llvm` (LLVM passes, large).
- `summarize summarize FILE.mm_profdata`: table of events: Self time, % of total, Item count, Cache hits, Blocked time, Incremental load time; sorted by self time. `summarize diff before.mm_profdata after.mm_profdata`: per-event deltas, sorted by absolute self-time change (use for before/after of a refactor).
- `crox FILE` writes `chrome_profiler.json` for Chrome DevTools/Perfetto; `stack_collapse FILE` + `flamegraph.pl` or the `flamegraph` tool writes `rustc.svg`; `mmview` prints raw events; `mmedit truncate` shrinks files. Rows to look for: `LLVM_module_passes`/`LLVM_emit_obj` dominate (reduce codegen: fewer generics, `opt-level`, `codegen-units`), `typeck`/`evaluate_obligation` dominate (heavy trait solving, huge expressions), `expand`/proc-macro time.
- Compat: the `summarize` tool must not be older than the measureme version in the compiler; old toolchains emit 3 files (`.events`, `.string_data`, `.string_index`) and need `summarize` 0.7.1. Unstable book still documents the 3-file form and `inferno`; current measureme docs use a single `.mm_profdata`.

### Other nightly compiler flags worth knowing
- `-Z macro-stats`: table of every macro, use count, and generated lines/bytes (perma-unstable); then `cargo expand` the offender.
- `-Z dump-mono-stats[=DIR]` (+ `-Z dump-mono-stats-format=...`, `-Z print-mono-items`): monomorphized items aggregated by definition with size estimates. Complements llvm-lines.
- `-Z emit-stack-sizes`: ELF stack size metadata per function (embedded stacks).
- `cargo rustc --print` and `--crate-type` flags pass compiler info; `RUSTFLAGS="-C save-temps"` keeps IR/bitcode.

## Reading the output
- bloat: `File` % of whole file, `.text` % of text section, `Size`, `Crate`, `Name`. The last two lines are "And N smaller methods" and the `.text` section total versus file size (file includes debuginfo/symbols). Large `std` means formatting/panic/backtrace machinery; large generated-by-macro crate names show your own monomorphizations under your crate.
- llvm-lines: the `(TOTAL)` row is the denominator. A function with Copies in the dozens and many Lines is the target; one with 1 copy and big lines is simply a big function. Lines correlate with codegen time and size, not directly with runtime speed.
- timings: wide bar = slow unit; a long thin chain on the critical path = parallelism limited; red "Waiting" high = too few cores/jobs; blue high = dependency-bound.
- self-profile: `Self time` excludes child events, so sum by phase mentally; `Cache hits` high with low time is fine.

## Headless and agent use
```
cargo bloat --release --crates -n 0 --message-format json > bloat-crates.json
cargo bloat --release -n 25 --message-format json | jq 'keys'            # inspect the schema first
cargo llvm-lines --release -s copies | head -25
cargo build --release --timings 2>&1 | tail -3 ; ls target/cargo-timings/
cargo +nightly rustc --release -- -Z self-profile && summarize summarize *.mm_profdata | head -30
```
- Parse the HTML timing report only with a script (it embeds a `UNIT_DATA` JS array); or prefer `cargo report timings` (nightly build-analysis). Do not paste HTML.
- Record `ls -l target/release/<bin>` and `cargo bloat --crates` before/after each change.

## Gotchas
- `cargo bloat` JSON field names: inspect with `jq 'keys'` first; I did not verify the schema.
- bloat uses the binary you build; `--release` is mandatory for size questions (debug builds are meaningless). Changing `[profile.release]` strip/lto between runs changes everything; keep flags constant.
- llvm-lines counts unoptimized IR: inlining and LTO later change final size; use it for relative comparison of generic bloat, not absolute bytes.
- `--timings` of an incremental/cached build only shows rebuilt units; use a clean target dir for a full picture. Timings are noisy on shared CI (compare several runs).
- Any `-Z` flag needs nightly; a `rust-toolchain.toml` pin does not stop `cargo +nightly` from overriding it.
- self-profile files appear in the cwd of the rustc invocation (the package dir for `cargo rustc`); one profile per crate, so profile the crate that `--timings` showed as slow.
- Binary size also depends on linker flags (`-C link-arg=-Wl,--gc-sections`, default on most targets), `opt-level = "s"|"z"`, `panic = "abort"`, `codegen-units = 1`, `strip`, and avoiding `fmt`/panic paths; verify each with bloat rather than assuming.

## Related
rust-bench (runtime cost of what you changed), tokio-console (async runtime issues), ../native.md (perf/samply/heaptrack for runtime and memory), go-pprof is unrelated.
