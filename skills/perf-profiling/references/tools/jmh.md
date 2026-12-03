# JMH (Java Microbenchmark Harness)
OpenJDK harness for JVM microbenchmarks (Java, Kotlin, Scala, any JVM language via annotation processing). It forks fresh JVMs, handles warmup, dead-code/constant-folding countermeasures and statistics, and plugs in profilers. GPLv2+Classpath, https://github.com/openjdk/jmh ; Maven `org.openjdk.jmh:jmh-core` + `jmh-generator-annprocess` (shaded `benchmarks.jar` via the `jmh-java-benchmark-archetype`, or Gradle plugin `me.champeau.jmh`).
Checked against: JMH 1.37 (latest on Maven Central in Dec 2026; source on master of openjdk/jmh read directly: CommandLineOptions, profiler classes, samples). Not run locally (no JMH jar here). Sources: https://github.com/openjdk/jmh (`jmh-core/.../profile/*.java`, `runner/options/CommandLineOptions.java`, `jmh-samples/`), async-profiler docs (JMH integration).

## How it works
- The annotation processor generates, per `@Benchmark`, a loop-wrapper class (`*_jmhTest`) that calls your method inside a measured loop with timing around the loop (not around each call except in `SampleTime`). Your code stays untouched; JMH controls inlining of `Blackhole`/infrastructure via compiler hints (`CompilerHints`).
- Runner process (host) forks N benchmark JVMs (`-f`), each does `wi` warmup iterations of `w` time then `i` measurement iterations of `r` time per benchmark/param combination. Results are aggregated across forks (primary metric with confidence interval; the `Error` column is a 99.9% CI half-width).
- Profilers are of two kinds: *internal* (run inside the forked JVM: gc, stack, comp, cl, mempool, pauses, safepoints) and *external* (wrap the forked JVM command with JVM flags/process: perf, perfasm, perfnorm, async, jfr, xctrace, dtrace, xperf). They add extra secondary result columns and/or files.
- Trust model: JMH tells you the harness measured X; you must still verify the *benchmark* is measuring what you think (see "Reading the output").

## Use it for / not for
Use for: comparing implementations of small hot code (data structures, parsing, hashing, serialization, lock strategies), validating that an optimization helps with proper stats, allocation per op (`gc.alloc.rate.norm`), instruction/cycle/cache-miss per op with `perfnorm`, looking at JIT assembly with `perfasm`.
Not for: whole-service load (use load tests + JFR/async-profiler), anything with I/O variance, startup/cold-path timing (use `-bm ss` `SingleShotTime` with many forks, or method timing in JFR), GC tuning on real heaps.

## Setup and permissions
- Create the project from the archetype: `mvn archetype:generate -DinteractiveMode=false -DarchetypeGroupId=org.openjdk.jmh -DarchetypeArtifactId=jmh-java-benchmark-archetype -DarchetypeVersion=1.37 -DgroupId=org.sample -DartifactId=bench -Dversion=1.0`, then `mvn clean verify` and `java -jar target/benchmarks.jar`.
- Don't run benchmarks through the IDE or `mvn exec:java` (classpath/JIT noise); use the shaded jar. Quiet machine, fixed CPU frequency, no other builds.
- Profiler prerequisites (Linux `perf`, `hsdis` disassembler in the JDK lib dir, `perf_event_paranoid`, root for dtrace/xperf) are checked at start; run `-lprof` to see what the JMH build knows about, and the failure message explains what is missing (e.g. hsdis not found).
- Multiple JMH runs on one machine at once are blocked by a lock file `<java.io.tmpdir>/jmh.lock`; override with `-Djmh.ignoreLock=true` (source: Runner.java).

## Core usage
- List: `java -jar benchmarks.jar -l` (names), `-lp` (names and `@Param`s), `-lprof`, `-lrf` (result formats), `-h` (all options).
- Run a subset (regex on name): `java -jar benchmarks.jar 'MyBench.parse.*' -f 3 -wi 5 -i 5 -w 1s -r 1s`
- Machine-readable results: `-rf json -rff result.json` (formats listed by `-lrf`); human output to file: `-o out.txt`.
- Parameters: `-p size=100,1000 -p mode=a` (once per param; overrides `@Param`).
- Allocation per op: `-prof gc`.
- Mode/units: `-bm avgt -tu ns` (modes thrpt, avgt, sample, ss, all).
- Programmatic: `new Runner(new OptionsBuilder().include(MyBench.class.getSimpleName()).forks(2).addProfiler(GCProfiler.class).build()).run()`.

## Lesser-known features

### Making the benchmark honest (JMH samples are the real docs)
- **Dead-code elimination**: return the result from the `@Benchmark` method or sink it into the injected `Blackhole bh` (`bh.consume(x)`). Several values: `bh.consume` each. `Blackhole.consumeCPU(tokens)` burns calibrated CPU (sample 21) for simulated work. Experimental JIT-assisted blackholes: `-DcompilerBlackholesEnabled=true` (property read in Blackhole.java; needs a JDK that supports compiler blackholes).
- **Constant folding**: never feed `final`/static-final constants or literals; keep inputs in non-final `@State` fields (sample 10). Same for loop-invariant hoisting: put the loop outside the benchmark method (`@OperationsPerInvocation(N)` if you must loop, sample 11; never hand-write loops with `@Benchmark` for timing as the JIT unrolls and hoists).
- **State scopes**: `@State(Scope.Benchmark|Group|Thread)`; `@Setup/@TearDown` with `Level.Trial|Iteration|Invocation`. `Level.Invocation` adds timer overhead and defeats batching: JMH warns to use it only when the work is much longer than ~µs; combine with `@BatchSize` (`-bs`) when per-invocation setup is needed and mode `ss`/long ops (samples 7, 26, 38).
- **`@Param`** cross-product with `-p` overrides; `@AuxCounters` (sample 23) turns state-object counters (events, ops) into extra result rows (e.g. per-thread "work done", queue misses) with `Type.OPERATIONS` or `Type.EVENTS`.
- **Asymmetric / group benchmarks**: `@Group("g") @GroupThreads(n)` with several `@Benchmark` methods = producers/consumers in one run; override counts with `-tg 3,1` (thread-group distribution).
- **`-si` synchronize iterations** (on by default) so multi-threaded measured windows only begin when all workers run; turn it off only for specific reasons. `-t max|halfmax|N` threads.
- **Compiler control**: `@CompilerControl(Mode.DONT_INLINE|INLINE|EXCLUDE|BREAK|PRINT|...)` per method (sample 16); useful to keep a callee visible in profiles, or to test inlining effects. Applied via the compiler directives of the forked JVM.
- **Forking**: `-f 0` disables forking (noisy, profiler flags not applied); use `-wf` warmup forks to warm CodeCache/CDS state. `-jvmArgs`, `-jvmArgsAppend`, `-jvmArgsPrepend`, or `@Fork(value=3, jvmArgsAppend={"-Xmx2g","-XX:+UseParallelGC"})`; `-jvm /path/to/other/java` benchmarks another JDK.
- **Iteration controls**: `-gc true` force a GC between iterations (reduces noise for GC-heavy tests, may distort ergonomics), `-to` per-iteration timeout, `-foe true` fail on error (CI sanity runs `-wi 0 -i 1 -f 1 -foe true`), `-v EXTRA|SILENT`, `-wm BULK|BULK_INDI|INDI` and `-wmb` to warm with other benchmarks in bulk (sample 32), `-opi` override ops per invocation.

### Profilers (`-prof name[:opt=val;opt=val]`; options separated by `;`, check `-prof <name>:help`)
Built-in names (ProfilerFactory): `async cl comp gc jfr stack perf perfnorm perfasm mempool xperfasm dtraceasm xctraceasm xctracenorm pauses safepoints perfc2c`. Multiple `-prof` flags allowed.
- **`gc`**: `gc.alloc.rate` (MB/s), **`gc.alloc.rate.norm`** (bytes per op: the best "did I allocate less?" metric, deterministic), `gc.count`, `gc.time`, plus `gc.churn.<pool>` rates and `.norm` with `-prof gc:churn=true` (default on). `gc:alloc=false` disables allocation measurement.
- **`async`** (async-profiler, Linux/macOS): `-prof "async:libPath=/opt/asprof/lib/libasyncProfiler.so;output=flamegraph;event=cpu;dir=/tmp/prof"`. Options (JMH 1.37 source): `output` (text, collapsed, flamegraph, tree, jfr, otlp; comma list), `direction` (forward, reverse, both), `libPath`, `event` (cpu, alloc, lock, wall, itimer, a method name, a perf event), `alloc[=bytes]`, `lock[=duration]`, `nativemem`, `interval`, `jstackdepth`, `threads`, `simple`, `include/exclude`, `cstack` (fp, dwarf, lbr, vm, vmx, no), `traces`, `flat`, `title`, `minwidth`, `alluser/allkernel`, `verbose`, **`rawCommand`** (pass async-profiler options JMH does not know yet, e.g. `rawCommand=wall=50ms,nativelock=5ms`). Put profile files per benchmark/trial under `dir`. `output=jfr` allows secondary events (alloc/lock/nativemem). Add `-jvmArgsAppend '-XX:+UnlockDiagnosticVMOptions -XX:+DebugNonSafepoints'` if attaching late is involved (agent load via `libPath` avoids it).
- **`jfr`**: `-prof jfr` starts the recording at the first measurement iteration and stops it after the last (`JFR.start`/`JFR.stop` via jcmd); options `configName` (default `profile`), `debugNonSafePoints` (default true), `stackDepth`, `dir`, `postProcessor` (class implementing `PostProcessor`), `verbose`. Output `profile.jfr` per trial; read with `jfr view hot-methods profile.jfr`.
- **`perfnorm`** (Linux perf): hardware counters normalized per benchmark operation: cycles, instructions, branches, branch-misses, L1-dcache-loads/misses, LLC loads/misses, dTLB, stalled-cycles... and derived **CPI/IPC**. `-prof perfnorm:events=cycles,instructions,cache-misses`. Best way to show *why* a variant is faster (fewer instructions vs fewer stalls). `filter=true` drops infrastructure samples. Needs `perf` and counters available (not in most VMs/containers).
- **`perfasm`** (Linux; `xctraceasm` macOS; `xperfasm` Windows; `dtraceasm`): samples hottest JIT code regions, merges them with `-XX:+PrintAssembly` output and prints annotated assembly of the hot regions. Needs `hsdis` in the JDK (`lib/server/hsdis-*.so`). Options: `events` (default cycles; add `instructions`, `branch-misses`), `top`, `hotThreshold`, `mergeMargin`, `mergeMethods`, `intelSyntax`, `skipAsm`, `skipInterpreter`, `skipVMStubs`, `savePerf*`, `saveLog*`, `showCounts`, `drawIntraJumps`. Read the header "Hottest code regions", the percent per region, the `[Hottest Methods (after inlining)]` and `[Distribution by Source]` tables, then the annotated assembly.
- **`perfc2c`**: Linux `perf c2c` for false-sharing/cache-line contention. **`perf`**: raw `perf stat` of the forked JVM.
- **`stack`**: naive in-JVM thread stack sampler (`lines`, `top`, `period`, `detailLine`, `excludePackages`). Biased (safepoint-based); use only when nothing else is available.
- **`pauses`** (sleeps-and-checks JVM pause detector, `period` us, `threshold` us), **`safepoints`**, **`comp`** (JIT compilation time), **`cl`** (classloading), **`mempool`** (memory pool footprint via MBeans): diagnostics columns, not profiles.

### Result handling
- `-rf` formats: text (default), csv, scsv, json, latex (see `-lrf`). `-rff` target file. JSON feeds jmh-visualizer, JMH Gradle plugin reports, and CI regression scripts (read `primaryMetric.score`, `scoreError`, `rawData`, `secondaryMetrics`).
- Compare runs: keep JSON files from baseline and candidate and compare with a script; `scoreError` intervals that overlap mean "no proven difference". Run baseline and candidate in the *same session*, interleaved (`-f` per variant), not days apart.
- `SampleTime` mode (`-bm sample`) produces percentiles (p0.50 ... p1.00) and histograms of per-call time; use it for latency distributions, but timer overhead is included per call.

## Reading the output
- `Score ± Error` is a mean with CI across all forks and iterations; large Error relative to Score means noisy benchmark, not a close race. Look at per-fork and per-iteration lines: drifting warmup iterations mean insufficient warmup or a JIT/GC phase change; fork-to-fork bimodality means layout/inlining differences (run more forks, not more iterations per fork).
- Modes: `thrpt` ops per time unit (higher better), `avgt` time per op (lower better), `sample` percentiles, `ss` single cold execution.
- Suspiciously constant or too-fast scores (sub-ns per op, scaling perfectly with threads) indicate dead-code elimination or constant folding.
- `gc.alloc.rate.norm` of 0 B/op means escape analysis removed the allocation (maybe also your whole benchmark); compare with `-XX:-DoEscapeAnalysis` if you suspect that.
- Profiler rows are attached to the benchmark result as `·gc.alloc.rate.norm`, `·cpi` etc., averaged over iterations.

## Headless and agent use
```
java -jar target/benchmarks.jar 'Parse.*' -f 2 -wi 3 -i 5 -w 1s -r 1s -rf json -rff /tmp/r.json -prof gc -o /tmp/r.txt
python3 -I -c "import json;[print(b['benchmark'],b.get('params',''),round(b['primaryMetric']['score'],2),round(b['primaryMetric']['scoreError'],2),b['primaryMetric']['scoreUnit'],round(b['secondaryMetrics'].get('·gc.alloc.rate.norm',{}).get('score',0),1)) for b in json.load(open('/tmp/r.json'))]"
```
Quick smoke (fast, inaccurate, only to see it runs): `-wi 0 -i 1 -f 1 -r 100ms -foe true`. Do not use smoke results to draw conclusions.

## Gotchas
- Forgetting `Blackhole`/returning the value; benchmarking constants; benchmarking in the IDE; running with `-f 0`; too few forks (JIT profile pollution makes results bimodal); measuring different JVM flags between baseline and candidate.
- `jmh.lock` stale file blocks runs (a JMH lock error): delete or `-Djmh.ignoreLock=true`.
- `perfasm`/`perfnorm` print "not available" errors on VMs/containers without perf counters or without hsdis; fall back to `-prof async` or `-prof jfr`.
- Profiling attaches only to the forked JVM; with `-f 0` profilers that need JVM flags (perfasm, async agent) will not work.
- `@Setup(Level.Invocation)` costs are included unless you understand the timing model; use bigger batches.
- Running on laptops: thermal/turbo drift; pin governor, disable turbo if you need <5% resolution.
- `-prof stack` is safepoint-biased and `async:cstack=lbr` was removed from async-profiler 4.4 (JMH enum still lists it).
- `-lprof` in JMH 1.37 lists only profilers usable on this OS/JVM.

## Related
async-profiler and jfr (deeper profile of a single benchmark's hot path), benchmarkdotnet (the .NET equivalent), native.md for Rust/C++ criterion and perf.
