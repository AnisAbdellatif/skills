# Rust benchmarks: criterion, divan, gungraun (formerly iai-callgrind)
Three benchmark harnesses with different measuring principles. **criterion** (criterion-rs, Apache-2.0/MIT): wall-clock, statistical (linear regression + bootstrap), baselines, HTML reports. **divan**: wall-clock, attribute-macro API (`#[divan::bench]`), cheap setup/inputs, counters (bytes/items), allocation counting, threads for contention. **gungraun** (renamed from `iai-callgrind` at 0.17.0): runs each benchmark once under Valgrind (Callgrind default; also Cachegrind, DHAT, Memcheck, Helgrind, DRD, Massif) or Linux `perf stat`, reporting instruction counts and estimated cycles: deterministic, good for CI. Wall-clock tools need a quiet machine; gungraun does not.
Checked against: criterion 0.8.2 (Feb 2026), divan 0.1.21 (Apr 2025), gungraun 0.20.1 (summary schema v7). Sources: https://github.com/criterion-rs/criterion.rs (book/src/user_guide/*.md, src/lib.rs CLI definition, CHANGELOG.md), https://github.com/nvzqz/divan (README, src/cli.rs, docs.rs/divan attr.bench, Bencher, AllocProfiler), https://github.com/gungraun/gungraun (docs/src/**, notably cli_and_env/basics.md = `gungraun-runner --help`, regressions.md, tools.md, perf.md, installation/*). None of these tools is installed locally; every flag is from those sources.

## How it works
- criterion: calibrates iteration counts during warm-up, takes `sample_size` samples (default 100) with increasing iteration counts, fits a regression of time vs iterations (the slope is the per-iteration time; R^2 shows sample quality), bootstraps confidence intervals, and compares to the previous run (or a named baseline) with a significance test (`--significance-level`, default 0.05) and a noise threshold (`--noise-threshold`). `iter` takes two timestamps around a loop of N calls, so overhead is ~0 for tiny functions. Outputs `target/criterion/<group>/<bench>/{new,base,change}/estimates.json, sample.json, raw.csv, tukey.json` plus HTML.
- divan: runs each benchmark for `sample_count` (default 100) samples of `sample_size` iterations; the sample size is auto-chosen from a timer-precision calibration; reports fastest/slowest/median/mean, samples, iters; optional `AllocProfiler` global allocator counts allocations/bytes per iteration (counting adds overhead to timing). `--timer tsc` uses the CPU timestamp counter, `os` the OS clock.
- gungraun: the bench binary re-launches itself under Valgrind (`gungraun-runner` orchestrates); Callgrind counts executed instructions only inside the benchmark function (setup/teardown excluded), simulates caches (default `--cache-sim=yes`) and derives L1/LL/RAM hits and Estimated Cycles (a model, not real cycles). One run per benchmark, deterministic, ASLR disabled by default. `perf` mode instead reads real hardware counters (`perf stat`, perf >= 5.9) at near-native speed but with wall-clock-like noise.

## Use it for / not for
- criterion/divan: "how long does this take" with statistical comparison on a quiet dedicated machine; throughput (MB/s, elem/s); contention benches (divan threads); allocation counts (divan).
- gungraun: regression gates in noisy/virtualized CI, tiny optimizations invisible in wall-clock noise, instruction/cache-level analysis with Callgrind flamegraphs, heap analysis with DHAT.
- Not for: whole-process end-to-end timing (hyperfine in ../native.md), finding hotspots in a big program (perf/samply), async runtime behavior (tokio-console), Windows (gungraun unsupported; macOS limited to what Valgrind supports).

## Setup and permissions
- All three: separate `benches/` target with `harness = false` in `Cargo.toml`. Benchmark a library crate's `pub` API; put benches in a separate workspace member (gungraun docs): in-crate benches inline across the boundary and show unrealistic speed. Criterion cannot bench non-`pub` functions or binary crates (known limitation).
- `[profile.bench] debug = true` and `strip = false` are required for gungraun (symbols); useful for all perf work.
- gungraun: `cargo add --dev gungraun@0.20.1` and `cargo install --version 0.20.1 gungraun-runner` (or `cargo binstall gungraun-runner@0.20.1`); library and runner versions must match exactly. Valgrind >= 3.20 tested (>= 3.22 for Cachegrind); `GUNGRAUN_RUNNER=/path` to use a non-PATH runner. CI: `uses: gungraun/setup-gungraun@v1` installs runner and Valgrind. Perf needs kernel permission for the events and real hardware (GitHub-hosted runners are virtualized: no instructions event).
- criterion plots: gnuplot if installed, else `--plotting-backend plotters`; `--noplot` in CI.
- Running a bench binary directly (e.g. under perf): criterion needs `--bench` (cargo adds it); without it benches run in test mode (prints "Success").

## Core usage
- `cargo bench --bench NAME -- FILTER [options]`: all three accept a name filter and extra args after `--` (criterion: regex; divan: substring/pattern with `--exact`/`--skip`; gungraun: wildcard).
- `cargo test --benches` (criterion/divan: `--test`): run each benchmark once as a smoke test; gungraun: test mode when not started by `cargo bench`.
- criterion: `cargo bench -- --save-baseline before`, change code, `cargo bench -- --baseline before`.
- divan: `cargo bench --bench example -- --sample-count 200 --min-time 2`.
- gungraun: `cargo bench --bench gungraun_benchmark -- --save-baseline=main`, then `-- --baseline=main` and `--callgrind-limits='ir=5%'`.

## Lesser-known features
### criterion
- Baselines: `--save-baseline NAME` (compare against NAME, then overwrite), `--baseline NAME` (compare, fail if any benchmark is missing from the baseline), `--baseline-lenient NAME` (same but tolerant: good for CI branch compare), `--load-baseline NAME` (use stored data as the new run; combine with `--baseline` to diff two stored sets with no re-run), `--discard-baseline`.
- `--profile-time SECONDS`: run each benchmark for about that long with no analysis, no saving: run it under perf/samply/Instruments so criterion code is absent from the profile (`perf record -- target/release/deps/bench-xxxx --bench --profile-time 10 NAME`). In-process profilers: implement `criterion::profiler::Profiler` (`start_profiling`/`stop_profiling`), `Criterion::default().with_profiler(...)` in `criterion_group!{ config = ...}`; hooks fire only in `--profile-time` mode.
- `--quick`: stops early when significance is reached (tasty-bench style model); lower statistical guarantees, for fast local checks.
- Other flags (from src/lib.rs): `--sample-size`, `--warm-up-time`, `--measurement-time`, `--nresamples`, `--noise-threshold`, `--confidence-level`, `--significance-level`, `--list`, `--exact`, `--output-format criterion|bencher` (bencher format is parseable by tools expecting libtest-style lines), `--plotting-backend`, `--color`, `--verbose`/`--quiet`, `CRITERION_HOME` (data dir; cargo-criterion sets it), `CRITERION_DEBUG` (debug output).
- Timing loops: `b.iter(..)` default; `iter_batched(setup, routine, BatchSize::SmallInput|LargeInput|PerIteration|NumBatches(n)|NumIterations(n))` and `iter_batched_ref` for inputs the routine mutates (PerIteration adds large overhead; avoid for sub-microsecond routines); `iter_with_large_drop` for returned values with expensive Drop; `iter_custom(|iters| -> Duration)` for external processes/thread pools (you do the timing). Async: `b.to_async(runtime).iter(..)` (tokio Runtime or Handle; async-std support dropped in 0.8.0).
- Groups: `c.benchmark_group("name")`; `.throughput(Throughput::Bytes(n)|Elements(n)|ElementsAndBytes)` (adds `thrpt:` lines); `.sample_size()`, `.sampling_mode(SamplingMode::Flat)` for benchmarks of milliseconds or more (Auto/Linear/Flat); `.plot_config(PlotConfiguration::default().summary_scale(AxisScale::Logarithmic))`; `BenchmarkId::new/from_parameter` with `bench_with_input`.
- Config at `criterion_group!{ name = benches; config = Criterion::default().sample_size(500).significance_level(0.1); targets = f }`.
- `cargo-criterion` (separate `cargo install cargo-criterion`): replaces `cargo bench`, `--message-format=json` emits one JSON object per line (`reason: "benchmark-complete"` with `iteration_count`, `measured_values`, `unit`, `throughput`, confidence intervals, `typical`), but it did not support baselines (docs). Good for agents/CI parsing.
- `std::hint::black_box` replaces `criterion::black_box` (changed in 0.6.0; criterion's now always uses std's). 0.8 added alloca-based memory-layout randomisation and `Throughput::ElementsAndBytes`.
- `raw.csv` per benchmark (iterations and time per sample) for your own analysis; `estimates.json` holds mean/median/slope/std_dev with CIs.

### divan
- Attributes: `#[divan::bench(args = [..])]` (value cases; items `Debug`, args can be `const` arrays or fns), `consts = [..]` (const generics), `types = [A, B]` (generic types), `name`, `sample_count`, `sample_size`, `threads` (`true` = available parallelism, `0..=8`, `[1,4,8]`: measures contention on atomics/locks), `counters = [BytesCount::of_slice(x), ItemsCount::new(n)]` (adds throughput columns), `bytes_count/items_count/chars_count`, `min_time`, `max_time` (priority over min), `skip_ext_time`, `ignore`. Groups: `#[divan::bench_group(...)]` with the same options.
- `Bencher`: `bencher.with_inputs(|| input).bench_values(|v| ..)` (consumes), `.bench_refs(|v| ..)` (`&mut`), `.bench_local`, `.counter(..)`, `.input_counter(|input| ..)`, `.count_inputs_as::<BytesCount>()`. Input generation is excluded from timing and per-iteration inputs are generated in bulk.
- CLI/env (src/cli.rs): `--sample-count` (`DIVAN_SAMPLE_COUNT`), `--sample-size` (`DIVAN_SAMPLE_SIZE`), `--min-time`/`--max-time` seconds (`DIVAN_MIN_TIME`, `DIVAN_MAX_TIME`), `--skip-ext-time` (`DIVAN_SKIP_EXT_TIME`), `--threads` (`DIVAN_THREADS`), `--timer os|tsc` (`DIVAN_TIMER`), `--sort`/`--sortr` by attribute (`name`, `location`, `kind`; `DIVAN_SORT`, `DIVAN_SORTR`), `--items-count/--bytes-count/--chars-count/--cycles-count N` set a throughput for every benchmark (cycles shown as Hz), `--bytes-format decimal|binary`, `--skip PATTERN`, `--exact`, `--ignored`, `--include-ignored`, `--list [--format terse]` (nextest-compatible list), `--test`, `--color`.
- Allocations: `#[global_allocator] static ALLOC: divan::AllocProfiler = divan::AllocProfiler::system();` (or `AllocProfiler::new(MiMalloc)`) adds allocation/dealloc counts and bytes per benchmark to the output. It affects timing (counting happens inside the measured region), so use it for counts, not for the timings in the same run.
- `fn main() { divan::main(); }` and `harness = false`; `divan::black_box`, `black_box_drop`.

### gungraun
- Writing: `#[library_benchmark] #[bench::id(args)] #[benches::many(args = [..], setup = f)] fn bench(..)` then `library_benchmark_group!(name = g, benchmarks = bench)` and `main!(library_benchmark_groups = g)`. `setup` receives the `args` and its return value is passed to the bench fn (not counted); `teardown` takes the result. `compare_by_id = true` in the group compares benches with the same id across functions (`--show-only-comparison` hides the self-diffs). Config levels: `main!`, group, `#[library_benchmark(config=..)]`, `#[bench]`; environment is cleared by default (`--env-clear`, `--envs`); sandbox and fixtures supported (see docs); binary benchmarks (`binary_benchmark!`) measure whole executables.
- Valgrind defaults changed by gungraun: trace-children yes, fair-sched try, separate-threads yes, cache-sim yes. Switch cache simulation off for speed: `Callgrind::with_args(["--cache-sim=no"])`.
- Baselines: `--save-baseline[=NAME]`, `--baseline[=NAME]` (compare; creates it if absent), `--load-baseline[=NAME] --baseline=OLD` (compare two stored baselines without running). `--separate-targets` keeps outputs per target triple (`target/gungraun/<triple>/...`). Output home: `--home DIR` / `GUNGRAUN_HOME` (default `target/gungraun/$PACKAGE/$FILE/$GROUP/$FN.$ID`).
- Regression gating: `--callgrind-limits='ir=5%'` (soft, percent, `%` suffix) or `ir=10000` (hard absolute) or `ir=5%|10000`; groups with `@` (`@all=5%`); also `--cachegrind-limits`, `--dhat-limits`, `--perf-limits` (wildcards on perf metric names); `--regression-fail-fast`. Exit code 3 = regression, 2 = bad args, 1 = other.
- Metric selection: `--callgrind-metrics='ir,@all'`, `--cachegrind-metrics`, `--dhat-metrics` etc. (`@all`, `@default,@mr`). `--tolerance` hides tiny diffs.
- Tools: `--default-tool callgrind|cachegrind|dhat|memcheck|helgrind|drd|massif|exp-bbv|perf`; `--tools dhat,memcheck` runs additional tools; Memcheck/DRD/Helgrind use `--error-exitcode=201`. Feature `cachegrind` makes Cachegrind default (needs Valgrind >= 3.22 and client requests).
- Perf: `--tools=perf`, `--perf-events='instructions,cycles'` (each occurrence = a separate event set; default set is `instructions:u,cycles:u,task-clock,cpu-clock,faults,context-switches,branch-misses,cache-misses`), `--perf-record` (+ `--perf-record-args`), `--perf-run-mode direct|calibrate[=dur]`, `--perf-sampling[=dur|yes|no]` (default 2 s), `--perf-args`, `--perf-bin`.
- Flamegraphs: `Callgrind::default().flamegraph(FlamegraphConfig::default())` writes regular and differential SVGs next to the callgrind output (inclusive cost, default event Ir; multi-thread flamegraphs are total-only and experimental). `callgrind_annotate` and `kcachegrind` work on the output files; DHAT output opens in `dh_view.html`.
- Parallel runs: `--parallel[=N]` (default serial) to speed up suites. `--nocapture`, `--nosummary`, `--show-grid`, `--show-intermediate` (per-thread/subprocess parts).
- Machine output: `--output-format=json|pretty-json` prints one JSON summary per benchmark on stdout (other output on stderr): `cargo bench -- --output-format=json | jq -s`; `--save-summary[=json|pretty-json]` writes `summary.json` into each benchmark dir. Schema v7 (>= 0.20.0); inspect with `jq keys`, do not assume field paths. The `gungraun-summary` crate (major version 7) parses it.
- Env vars: every flag has `GUNGRAUN_<NAME>`; plus `GUNGRAUN_COLOR`, `GUNGRAUN_LOG` (default WARN), `GUNGRAUN_RUNNER`.
- Renamed from iai-callgrind in 0.17.0: crates `gungraun`, `gungraun-runner`, `gungraun-macros`; env prefix `IAI_CALLGRIND_*` becomes `GUNGRAUN_*`; output dir `target/iai` becomes `target/gungraun`; client requests moved to `valgrind-requests` at 0.18.2 (`VALGRIND_REQUESTS_VALGRIND_INCLUDE`).

## Reading the output
- criterion: `time: [low est high]` is a 95% CI of the per-iteration time; `change:` is the CI of the difference vs baseline plus a p-value; "No change in performance detected" / "Change within noise threshold" / "Performance has improved/regressed" only when significant. Outliers (Tukey) are reported; many outliers or R^2 << 0.99 means a noisy run. A "regression" on identical code usually means noise or frequency scaling: rerun, quiet the machine.
- divan: median is the robust column; mean/fastest/slowest show spread; `samples`/`iters` show total runs. Throughput columns appear only with counters.
- gungraun: `Instructions`, `L1/LL/RAM Hits`, `Total read+write`, `Estimated Cycles` as `new|old (change)`; cycles are a model derived from the hit levels, not wall time. Instruction counts are the reliable signal; deltas of 0.01% are real, because it is deterministic. Different machines/Valgrind versions/libc can change absolute counts a little; compare on the same environment.

## Headless and agent use
```
# criterion: no plots, bencher-style lines, then compare
cargo bench --bench b -- --noplot --output-format bencher --save-baseline new 2>&1 | tail -30
jq '.mean.point_estimate, .slope.point_estimate' target/criterion/<group>/<bench>/new/estimates.json
# divan: text table only, short runs
cargo bench --bench b -- --sample-count 30 --min-time 0.5 2>&1 | tail -40
# gungraun: JSON lines, one per benchmark
cargo bench --bench g -- --output-format=json | jq -s '.' | head
cargo bench --bench g -- --callgrind-limits='ir=2%' --regression-fail-fast ; echo exit=$?
```
- Inspect `jq 'keys'` of a summary/estimates file before relying on field names.
- Always run on release/bench profile (cargo bench does), same machine, same load; for wall-clock tools run each comparison twice.

## Gotchas
- Dead-code elimination: wrap inputs and outputs in `std::hint::black_box`; criterion/divan return values from the closure; gungraun benches return a value from a `black_box(call(black_box(arg)))` body.
- Setup inside the timed region ruins results: criterion `iter_batched`, divan `with_inputs`, gungraun `setup`.
- criterion `cargo bench -- --flag` "unrecognized option" errors come from other test targets receiving the flag; use `cargo bench --bench NAME -- ...` (FAQ).
- gungraun: runner/library version mismatch errors; missing debug symbols give missing function data; `strip = true` in profile.bench breaks it; Linux only (Windows unsupported); virtualized hosts are fine for Callgrind but not for perf events.
- Wall-clock benches: pin CPU frequency/governor, close other work, disable turbo if you can; compare many runs.
- Do not compare numbers between tools; compare within one tool and one machine.

## Related
rust-size-build (compile/size), samply/perf/heaptrack in ../native.md (profile what a benchmark found), hyperfine for CLI timing, tokio-console for async stalls.
