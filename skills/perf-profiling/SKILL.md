---
name: perf-profiling
description: Catalogue and method for measuring and profiling app performance on every platform and stack - which tool fits which symptom, what it measures, the commands, how to read the output and the traps. Covers Linux/native (perf, samply, flamegraphs, heaptrack, valgrind, bpftrace), Rust, Go, Python, JVM, .NET, Node, web (Chrome DevTools MCP traces and heap snapshots, Lighthouse), Android (Perfetto, trace_processor SQL, Macrobenchmark, simpleperf, dumpsys), Apple (xctrace/Instruments, sample, leaks, MetricKit), Windows (WPR/WPA, PerfView, ETW) and servers (load generators, EXPLAIN, Pyroscope). Use when asked to profile, benchmark, find why something is slow, laggy, janky, hot, memory-hungry or battery-draining, compare before/after performance, or when a performance audit (audit-council --aim performance) needs measurements to confirm findings.
---

# Performance profiling

Measure first, then change one thing, then measure again under the same conditions. A performance claim without a number is a guess; a number without its capture conditions can't be compared.

`S` is this skill's directory. Read `S/references/method.md` before the first measurement, then only the tool file for the platform you profile.

## Pick the tool
Run `python3 S/scripts/detect.py <repo>`: it lists the stacks it recognises, the tools that fit them, the portable tools for any host, and which are installed. If the project ships to several platforms or uses a cross-platform framework (Flutter, React Native, Electron, Tauri), read `S/references/cross-platform.md` first: profile shared code with one portable tool everywhere, and only the platform-specific layer with native tools. Never install a tool, change kernel settings (`perf_event_paranoid`), or run `sudo` without asking.

| Symptom | First tool (cheap, broad) | Then (deep, narrow) | Reference |
|---|---|---|---|
| CLI or batch job slow | `hyperfine`, `/usr/bin/time` | sampling profiler + flamegraph | native.md |
| High CPU in a native process | `samply` / `perf record` / `xctrace` Time Profiler / WPR | `perf annotate`, differential flamegraph | native, apple, windows |
| Waiting, not burning CPU (locks, IO, sleeps) | off-CPU profile (`offcputime`, Instruments System Trace, WPA Wait Analysis) | `strace -c`, `perf trace`, Perfetto `thread_state` | native, android |
| Memory grows or OOM | RSS over time (`vmmap`, `dumpsys meminfo`, Task Manager) | heap profiler: heaptrack, DHAT, Allocations, heapprofd, heap snapshots | per platform |
| UI jank, dropped frames, hangs | frame stats (`dumpsys gfxinfo`, Animation Hitches, DevTools trace) | Perfetto / Instruments trace of the main and render threads | android, apple, web |
| Slow startup | `am start -W`, App Launch template, Lighthouse | Macrobenchmark `StartupTimingMetric`, startup trace | android, apple, web |
| Battery or wakeups | `dumpsys batterystats`, `powermetrics`, Energy Log | Perfetto power rails, wakelock audit | android, apple |
| Web page slow | Lighthouse / `performance_start_trace` | `performance_analyze_insight`, network waterfall | web.md |
| Server latency or throughput | load generator (`oha`, `k6`) with p50/p99 | CPU profile under load, `EXPLAIN ANALYZE`, continuous profiler | server.md |
| Binary or bundle too big | `cargo bloat`, bundle analyzer, APK Analyzer | `cargo llvm-lines`, R8 mapping | native, web, android |
| Build slow | `cargo build --timings`, Gradle `--scan`/`--profile` | — | native, android |

References: `native.md` (Linux, Rust, Go, Python, JVM, .NET, C/C++), `apple.md`, `android.md`, `windows.md`, `web.md` (browser and Node), `server.md` (load, databases, continuous profiling), `cross-platform.md` (support matrix, frameworks, GPU). Each platform file is the overview; the tool you actually run has a deep dive in `references/tools/<slug>.md` (how it works, lesser-known features, headless use, gotchas). Read the tool file before running the tool — the non-obvious features (off-CPU modes, diff views, SQL/query APIs, compact exports) are usually what makes the measurement conclusive.

## Workflow
1. **Pin the question.** One flow with a start and stop boundary ("cold start to first frame", "import a 50 MB backup"), not "the app".
2. **Write the capture contract** (method.md): commit, build type, device/OS, data set, cache state, tool and version, run count.
3. **Baseline.** Cheap, repeatable timing first (`hyperfine`, benchmark harness, frame stats). Several runs; report the median and spread.
4. **Profile** the bounded flow with the right tool (table above) on a release build with symbols.
5. **Locate.** Read exclusive time first, then walk up to the first frame the project owns. A hot library frame is usually caused by how often the app calls it.
6. **Change one cause.** Smallest fix that targets the measured cost.
7. **Verify** under the same contract, at least as many runs as the baseline. Report before/after with units, spread, and the contract.

## Rules
- **Release build, real data, real device** where the platform has one. Debug builds, the Simulator, empty databases and toy inputs move the hot spots.
- **Symbols or it didn't happen.** An unsymbolicated hot address is an evidence gap, not a finding. Fix symbols (debug info in release, dSYMs, mapping files) before drawing conclusions.
- **Never dump raw traces into context.** Traces, `.heapsnapshot`s and xctrace XML are huge. Query them: `trace_processor` SQL, `perf report --stdio` with limits, heap-snapshot MCP tools, `xctrace export --xpath`, `go tool pprof -top`. Pipe big output through `head` or a filter.
- **Check the capture is whole** before reading it: dropped events (Perfetto `stats`, perf "lost samples"), the right process (xctrace can profile an installed copy instead of your build), the window covers the slow part.
- **Don't trust one run.** Noise is often 5–20%. A difference smaller than the spread is not a result.
- **No load tests against shared or production systems** without the user's explicit permission. Local or dedicated targets only.
- **Leave no instrumentation behind** (signposts behind flags are fine; profiling agents, `debuggable` flips and tracing hooks are not).

## Reporting
For each result: the flow, the contract (one line), the numbers before/after with unit, run count and spread, the tool, the hot path (`file:line` or symbol), and the change. Label anything not measured as `static, unmeasured`.

## Use from audit-council
`audit-council --aim performance` uses this skill for its baseline and to confirm findings:
- The baseline step runs `detect.py` and the cheap tools for the stack (benchmarks, release build, one short profile of the main flow).
- A performance finding is `measured` (numbers per the Reporting format) or `static, unmeasured` (the reviewer's reasoning only). Severity `high` needs a measurement or a cost that is obvious from the code (unbounded growth, a blocking call on the UI thread).
- The verifier for a performance finding should state the measurement that would confirm it, using a tool from this skill.
