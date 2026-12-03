# Method: measuring so the numbers mean something

## Capture contract
Write this down before the first capture and keep it identical for every run you compare. If any field differs, the comparison is void: re-capture both sides.

```
flow:        <start event> -> <stop event>
commit:      <sha> (+ dirty?)        build: <release|profile, flags, LTO, symbols>
target:      <device model / CPU, OS build, power source, thermal state>
data:        <dataset, size, cache state: cold|warm>
tool:        <name version, mode/template, sampling rate>
runs:        <N measured, W warmup>
```

## Benchmarks (timing)
- **Warm up**, then measure N runs (≥10 for anything under a second, ≥5 otherwise). Report median and p95 or min/max, not the mean of a skewed distribution.
- **Compare with a statistic, not by eye.** `hyperfine` prints mean ± σ and relative speed; `criterion` and `benchstat` report change with a confidence interval or p-value; Macrobenchmark reports min/median/max. If the intervals overlap, there is no result.
- **Control noise:** plug in laptops, close heavy apps, fixed CPU governor on Linux (`cpupower frequency-set -g performance`, ask first), let devices cool between Android runs, disable turbo only if comparing tiny differences. Note anything you couldn't control in the contract.
- **Cold vs warm** are different questions. Cold: drop caches or reboot/force-stop (`echo 3 > /proc/sys/vm/drop_caches` needs root, ask; `adb shell am force-stop`). Warm: run once before measuring.
- **Instruction counts** (`iai-callgrind`, `perf stat -e instructions`) are stable in noisy CI where wall time isn't. They miss cache and IO effects; use them for regression gates, not for user-visible claims.
- **Micro vs macro.** A microbenchmark can't show a user-visible win unless the profiled flow spends meaningful time there. Check the share in a profile first (Amdahl: 50% faster in 4% of the time is 2%).

## Reading profiles
- **Sampling profilers** take stacks at a fixed rate. Results are statistical: a function with 3 samples is noise. Capture long enough for a few thousand samples in the hot flow.
- **Inclusive (total)** time = the function plus everything it calls; finds expensive entry paths. **Exclusive (self)** time = time in the function's own code; finds where work actually happens. Start from high self time in project code, then go up.
- **Flamegraphs:** x-axis is share of samples (not time order), y is stack depth, colours are random unless differential. Look for wide plateaus: a wide frame with nothing above it is self time. An icicle/inverted graph groups by leaf and answers "who calls the hot function".
- **Flame charts** (DevTools, Perfetto, Firefox Profiler) have time on the x-axis: use them for "what happened during this 300 ms hitch".
- **Differential flamegraphs:** red = more time after, blue = less. Only valid between captures under the same contract.
- **On-CPU vs off-CPU.** A CPU profile shows only running threads. Latency dominated by waiting (locks, IO, binder, sleeps, GC pauses on another thread) needs an off-CPU or thread-state view: `offcputime`, Perfetto `thread_state`, Instruments System Trace, WPA CPU Usage (Precise) with ready-thread/wait analysis.
- **Follow the waker upstream.** When a thread is blocked, find who woke it and when that other party started stalling. Causes often start hundreds of ms before the visible symptom, in another process.
- **Multi-thread totals** sum thread time; they are not wall-clock latency.
- **Memory:** distinguish growth (leak, unbounded cache) from churn (many short-lived allocations, GC or allocator pressure). Leaks: compare snapshots taken after repeating the action several times; look at retained size and the retaining path. Churn: allocation count per operation, not live bytes.

## Common traps
- Profiling the debug build, or a release build without symbols.
- Profiling a different binary than you built (installed copy, stale APK).
- A window that misses the slow part, or a trace that dropped events.
- Timer and clock assumptions: Windows default timer resolution is ~15.6 ms, so `sleep(1ms)` sleeps ~15 ms.
- Measuring first-run effects (JIT, disk cache, DNS, shader compile) as steady state, or the reverse.
- The observer effect: heavy instrumentation (tracing every function, Valgrind at 20–50× slowdown) changes timings; use it for counts and structure, not for absolute time.
- Optimizing the widest parent frame instead of the self time inside it.
- Calling a 3% change a win from one run.
