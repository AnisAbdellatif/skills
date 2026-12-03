# Native and language runtimes (Linux first; macOS/Windows notes inline)

Deep dives (`tools/<slug>.md`): `perf`, `samply`, `flamegraphs`, `bpf-tools`, `valgrind`, `heaptrack`, `hyperfine`, `rust-bench`, `rust-size-build`, `tokio-console`, `go-pprof`, `py-spy`, `scalene`, `memray`, `jfr`, `async-profiler`, `jmh`, `dotnet-diagnostics`, `benchmarkdotnet`.

## Whole-command timing
- **hyperfine**: statistical timing of commands, warmup, comparison, JSON export.
  `hyperfine --warmup 3 -r 20 'old/bin x' 'new/bin x' --export-json t.json`
  Use for CLIs, batch jobs, build steps. `--prepare 'sync; ...'` for cold runs.
- **`/usr/bin/time -v`** (Linux) / **`/usr/bin/time -l`** (macOS): wall, user, sys, max RSS, page faults, context switches. A quick "CPU-bound or waiting?" check: user+sys much below wall means waiting.

## CPU sampling
- **perf** (Linux): sampling profiler and hardware counters.
  - `perf stat -d ./prog`: cycles, instructions, IPC, cache and branch misses. Low IPC (<1) suggests memory stalls.
  - `perf record -F 999 -g --call-graph dwarf ./prog` (or `-p <pid> -- sleep 30`), then `perf report --stdio --no-children | head -60`. Use `--call-graph fp` when built with frame pointers (cheaper, smaller files).
  - `perf annotate <symbol>`: hot instructions in one function.
  - Needs `kernel.perf_event_paranoid` ≤ 1 for non-root (ask before changing). "lost samples" in the output means the capture is incomplete.
- **samply** (Linux, macOS, Windows): sampling profiler that opens the result in the Firefox Profiler (flame graph, call tree, per-thread timeline). `samply record ./prog args`; `samply record --save-only -o prof.json.gz ./prog` to keep it headless. The easiest cross-platform default for native code.
- **Flamegraphs**: `cargo flamegraph` (Rust; perf on Linux, dtrace on macOS needs sudo) or `perf script | stackcollapse-perf.pl | flamegraph.pl > fg.svg` (Brendan Gregg's FlameGraph scripts). `difffolded.pl a.folded b.folded | flamegraph.pl > diff.svg` for before/after.
- **Off-CPU / blocking**: BCC `offcputime -df -p <pid> 30` (folded stacks of time spent blocked) → flamegraph; `bpftrace` one-liners for syscalls and latency histograms; `perf trace -s -p <pid>` or `strace -c -f -p <pid>` for a syscall summary (strace slows the target a lot).
- **perf sched** / `perf sched latency`: scheduler delays, runqueue latency.

## Memory
- **heaptrack** (Linux): every allocation with stack; `heaptrack ./prog` then `heaptrack_print heaptrack.*.zst | head -80` or `heaptrack_gui`. Finds leaks, peak contributors and allocation churn (temporary allocations).
- **Valgrind**: `--tool=massif` (heap over time; `ms_print massif.out.*`), `--tool=dhat` (allocation lifetimes and access counts), `--tool=callgrind` (instruction-exact call graph; `callgrind_annotate`, KCachegrind), `--tool=cachegrind` (cache simulation). 20–50× slowdown: use for counts and structure, not wall time.
- **bytehound** (Linux): allocation timeline with leak detection, web UI.
- **jemalloc/mimalloc profiling** (`MALLOC_CONF=prof:true,...`) when the project already uses them.

## Rust
- Profile `--release` with symbols: `[profile.release] debug = "line-tables-only"` or `CARGO_PROFILE_RELEASE_DEBUG=true`; `RUSTFLAGS="-C force-frame-pointers=yes"` for cheap stacks.
- **criterion** / **divan**: statistical microbenchmarks. `cargo bench -- --save-baseline before`, change, `cargo bench -- --baseline before`. Use `std::hint::black_box` on inputs.
- **iai-callgrind**: instruction-count benchmarks, stable in CI.
- **dhat** crate (`dhat::Profiler`): heap profiling inside tests; can assert on allocation counts.
- **tokio-console**: live view of async tasks (poll times, wakers, tasks that never yield or block the executor). Needs `console-subscriber` and `--cfg tokio_unstable`.
- **cargo build --timings**: per-crate compile time HTML. **cargo bloat** (`--crates`, `-n 30`) and **cargo llvm-lines** (monomorphization copies) for binary size and compile time.

## Go
- Benchmarks: `go test -bench . -benchmem -count 10 > new.txt`, compare with `benchstat old.txt new.txt`.
- Profiles: `go test -bench X -cpuprofile cpu.out -memprofile mem.out`, or `net/http/pprof` in a service (`/debug/pprof/profile?seconds=30`). Read with `go tool pprof -top cpu.out`, `-list Func`, or `-http=:8080` for flamegraphs. Also `block`, `mutex` and `goroutine` profiles for waiting.
- `go tool trace trace.out` (from `-trace` or `runtime/trace`): scheduler, GC and goroutine timeline.

## Python
- **py-spy**: sampling, no code change, attaches to a PID. `py-spy record -o prof.svg -- python app.py`, `py-spy top --pid N`, `py-spy dump --pid N` (where is it stuck now). `--native` for C extensions, `--idle` to include waiting.
- **Scalene**: CPU (Python vs native split), memory and GPU per line.
- **cProfile** + `snakeviz`/`pstats`: deterministic, higher overhead, standard library.
- **memray**: allocation tracking with flamegraph and leak reports (`memray run`, `memray flamegraph`).
- **pyperf** / `pytest-benchmark` for benchmarks.

## JVM (server Java/Kotlin)
- **JFR**: low overhead, built in. `java -XX:StartFlightRecording=duration=60s,filename=rec.jfr ...` or `jcmd <pid> JFR.start duration=60s filename=rec.jfr`. Read with JDK Mission Control or `jfr print --events jdk.ExecutionSample rec.jfr | head`; `jfr summary rec.jfr`.
- **async-profiler**: CPU, allocation, lock and wall-clock profiles without safepoint bias. `asprof -d 30 -e cpu -f prof.html <pid>`; `-e alloc`, `-e lock`, `-e wall`.
- **JMH**: microbenchmarks with forks, warmup and blackholes. Hand-written timing loops on the JVM are not benchmarks.
- GC: `-Xlog:gc*:file=gc.log` and a GC log viewer for pause times.

## .NET
- `dotnet-counters monitor -p <pid>` (live CPU, GC, allocation rate, thread pool), `dotnet-trace collect -p <pid>` (→ `.nettrace`, open in PerfView, VS or speedscope with `--format speedscope`), `dotnet-gcdump collect` (heap), **BenchmarkDotNet** for benchmarks. Windows-wide view: windows.md.

## C/C++ extras
- **Tracy**: frame profiler with manual zones; good for games and real-time loops.
- **gprof** is obsolete; prefer perf/samply.
- Sanitizers find bugs, not speed; turn them off when profiling.
