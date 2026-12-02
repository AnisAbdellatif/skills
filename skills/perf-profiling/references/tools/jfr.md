# Java Flight Recorder (JFR)
Event-based profiler and diagnostics recorder built into HotSpot (OpenJDK 11+, Oracle JDK, Corretto, Temurin; free, no agent to install). Driven by `java -XX:StartFlightRecording`, `jcmd <pid> JFR.*`, the `jfr` CLI (print/view/summary/configure/scrub/...), the `jdk.jfr` Java API (custom events, streaming) and JDK Mission Control (JMC, separate download, GUI).
Checked against: JDK 21.0.13 locally (all `jcmd`/`jfr` flags below marked "local" were run), plus JEP 509/518/520 (JDK 25) and Erik Gahlin's blog through JDK 27, Dec 2026. Sources: https://openjdk.org/jeps/518 , /509 , /520 , https://egahlin.github.io/ (posts 2021-2026), `jfr help *` and `jcmd <pid> help JFR.*` output, https://docs.oracle.com/en/java/javase/21/jfr/

## How it works
- The JVM writes typed, timestamped events into per-thread buffers, flushed to global buffers and then to chunk files in a disk repository (default under the temp dir, ~12 MB chunks). A recording is a view over chunks; `JFR.dump` copies them to a `.jfr` file. Multiple recordings can run at once, each with its own settings (the union of enabled events is what the JVM emits).
- Events are either **periodic** (e.g. `jdk.CPULoad`, `jdk.GCHeapSummary`, `jdk.ThreadDump`) or **instant/duration** with an optional `threshold` and optional `stackTrace`. Every event has a settings set: `enabled`, `threshold`, `period`, `stackTrace`, `throttle` (rate limit, JDK 16+ for sampled events such as `jdk.ObjectAllocationSample`).
- CPU sampling: `jdk.ExecutionSample` samples threads in Java code every `period` (10 ms in profile.jfc, 20 ms in default.jfc), `jdk.NativeMethodSample` threads in native. These are wall-time-ish samples of *running-in-Java* threads, not a CPU-time profile. Since JDK 25 (JEP 518) samples are taken cooperatively: the sampler records PC/SP, the target walks its own stack at the next safepoint and corrects for safepoint bias, so it is safer (esp. with ZGC) and scales better. Residual bias remains in some cases (JEP 518 "Future Work"); `jdk.CPUTimeSample.biased` flags it.
- Allocation profiling: `jdk.ObjectAllocationSample` (JDK 16+) is a weighted, throttled sample (default 300/s in profile.jfc, 150/s in default via `allocation-profiling=low`), weight = bytes since last sample. No instrumentation, no effect on escape analysis.
- Leaks: `jdk.OldObjectSample` tracks a sample of live objects at TLAB-allocation time; at dump it can compute path-to-gc-roots (stops the world).
- Overhead: `default.jfc` targets <1%; `profile.jfc` a few percent; modified settings (gc=all, `memory-leaks=gc-roots`, lower thresholds, `exceptions=all`) can exceed that.
- Sees: Java frames incl. inlined ones (via debug info), GC/safepoint/compile/class-loading/lock/IO/socket events, JVM and OS stats (CPU, container limits, native memory with NMT). Does not see: native C frames below a Java frame (except in `jdk.CPUTimeSample` attribution), kernel stacks, off-CPU *per stack* unless the thread hit a lock/park/IO/socket event with threshold. Samples only exist for threads JFR can walk; virtual threads are sampled when mounted.

## Use it for / not for
Use for: production-safe always-on profiling, GC/pause/safepoint analysis, allocation hot spots, lock contention, blocked I/O and socket latency, thread pinning of virtual threads, leak hunting (OldObjectSample), JIT/deopt analysis, container CPU throttling, startup timing (method timing).
Not for: native/kernel hot spots or mixed Java+C stacks (use async-profiler), exact per-method instruction costs, microbenchmarks (JMH), non-HotSpot JVMs (OpenJ9 has its own tooling).

## Setup and permissions
- Same OS user as the target JVM for `jcmd` (attach). No root needed. In containers `jcmd` must run in the container's PID namespace (or `kubectl exec`); the `.jfr` path is written by the JVM, so it must be writable *inside* the target.
- JDK 11+: free to use. `jfr` and `jcmd` ship in `$JAVA_HOME/bin`. JMC is separate (adoptium/oracle/Azul builds).
- `jdk.CPUTimeSample` (JEP 509): Linux only, JDK 25+, experimental, no `-XX:+UnlockExperimentalVMOptions` needed.

## Core usage
- Start at launch, dump on exit: `java -XX:StartFlightRecording:filename=rec.jfr,settings=profile,dumponexit=true -jar app.jar`
- Attach to a running JVM, fixed window: `jcmd <pid> JFR.start name=p settings=profile duration=60s filename=/tmp/rec.jfr` (local)
- Continuous ring buffer, dump on demand: `java -XX:StartFlightRecording:maxage=1h,maxsize=500M,disk=true,name=cont ...` then `jcmd <pid> JFR.dump name=cont begin=-15m filename=/tmp/last15.jfr` (local syntax)
- Quick text answer without a file: `jcmd <pid> JFR.view hot-methods` / `allocation-by-site` / `gc-pauses` (JDK 21+, local)
- Offline summaries: `jfr summary rec.jfr` (event counts), `jfr view <view> rec.jfr`, `jfr print --events jdk.GarbageCollection --stack-depth 20 rec.jfr`
- Flame graph / deep UI: open in JMC (Flame Graph, Method Profiling, Lock Instances, Automated Analysis), or convert with async-profiler's `jfrconv` (see async-profiler.md).

## Lesser-known features

### jfr view / JFR.view: the built-in report engine (JDK 21+)
- **70 predefined views** in three groups (JVM, Environment, Application). List: `jfr view all-views rec.jfr`; all event types in a file: `jfr view types rec.jfr`; any event name works as a view: `jfr view jdk.GarbageCollection rec.jfr` (local).
- **`--verbose` prints the underlying query** (SQL-like, experimental, not user-extensible): e.g. `hot-methods` is `SELECT stackTrace.topFrame AS T, COUNT(*), COUNT(*) FROM ExecutionSample GROUP BY T LIMIT 25`; `allocation-by-site` sums `weight` from `ObjectAllocationSample` (local). Use it to learn the event/field names, then reproduce with `jfr print --json`.
- Formatting flags: `--width N`, `--cell-height N` (rows per cell: raise it to see multi-frame stack traces), `--truncate beginning|end` (keep the tail of long class names/paths).
- Live: `jcmd <pid> JFR.view maxage=1h maxsize=2000M width=160 contention-by-site`. Default window is last 32 MB / 10 min; the doc marks impact "Medium".
- Useful views to know: `hot-methods`, `allocation-by-class|site|thread`, `contention-by-class|site|thread|address`, `gc`, `gc-pauses` (min/median/P90/P99/max summary), `gc-cpu-time`, `safepoints`, `vm-operations`, `pinned-threads` (virtual threads), `latencies-by-type`, `exception-by-site`, `file-reads-by-path`, `socket-reads-by-host`, `memory-leaks-by-site`, `deoptimizations-by-site`, `longest-compilations`, `native-memory-committed`, `container-cpu-throttling`, `thread-cpu-load`, `cpu-load`, `tlabs`.
- **`report-on-exit=<view>`** (JDK 25; from Gahlin's blog, not tested locally): `-XX:StartFlightRecording:report-on-exit=gc-pauses` prints the view when the JVM exits. Combine with `method-timing=::<clinit>,report-on-exit=method-timing` for a startup report, no file needed.

### Configuration without editing XML
- **`jfr configure`** builds a `.jfc` from options or a wizard (`--interactive`). Options in default/profile (local): `gc=off|normal|detailed|high|all`, `allocation-profiling=off|low|medium|high|maximum`, `compiler=`, `method-profiling=off|normal|high|max`, `thread-dump=off|once|60s|10s|1s`, `exceptions=off|errors|all`, `memory-leaks=off|types|stack-traces|gc-roots`, `locking-threshold=`, `file-threshold=`, `socket-threshold=`, `class-loading=true|false`.
- Same options and per-event settings work inline: `java -XX:StartFlightRecording:settings=profile,allocation-profiling=high,jdk.JavaMonitorEnter#threshold=1ms,jdk.SocketRead#enabled=true,jdk.SocketRead#threshold=0ms ...` and in `jcmd <pid> JFR.start gc=high method-profiling=high jdk.JavaMonitorEnter#threshold=1ms` (local help examples).
- Syntax: `<event>#<setting>=<value>`; prefix `+` to add a setting for a user-defined event not in the file (`+com.example.MyEvent#enabled=true`). `settings=none` starts with zero events: `settings=none,+jdk.SocketRead#enabled=true,+jdk.SocketRead#threshold=1ms`. Repeat `settings=` to layer files; later wins. Merge files: `jfr configure --input a.jfc,default.jfc --output merged.jfc`; `--input none` starts empty; `--verbose` shows what changed.
- **Event throttle**: `jdk.ObjectAllocationSample#throttle=150/s` (or `off` for everything, expensive). JDK 25 lets custom events use `@Throttle("300/s")` and `#throttle=off` override.
- **Thread dumps**: `thread-dump=10s` adds periodic `jdk.ThreadDump` events (cheap stuck-thread forensics inside the recording).

### Newer JDK profiling events (verify the JDK version first)
- **`jdk.CPUTimeSample`** (JDK 25, Linux, experimental): true CPU-time sampling via the kernel CPU timer, includes time in native code attributed to the calling Java frame. Enable: `-XX:StartFlightRecording:jdk.CPUTimeSample#enabled=true,filename=c.jfr`; rate: `jdk.CPUTimeSample#throttle=10ms` (per-thread CPU period) or `throttle=500/s` (total, default; 10ms in profile.jfc). Report: `jfr view cpu-time-hot-methods c.jfr`. Companion `jdk.CPUTimeSamplesLost` (check it: lost samples bias the profile). Can be enabled alongside `jdk.ExecutionSample`. Build a config: `jfr configure --input profile.jfc --output cpu.jfc jdk.CPUTimeSample#enabled=true jdk.CPUTimeSample#throttle=20ms`, then `jcmd <pid> JFR.start settings=cpu.jfc duration=4m`.
- **Method timing and tracing** (JEP 520, JDK 25): `-XX:StartFlightRecording:method-timing=<filter>` records per-method invocation count and min/avg/max wall time (`jdk.MethodTiming`, period events); `method-trace=<filter>` records every call with a stack trace (`jdk.MethodTrace`). Bytecode is injected at start. Filter grammar: targets separated by `;`: `pkg.Class` (all methods), `pkg.Class::method` (all overloads), `::method` (any class), `::<clinit>`, `::<init>`, `@pkg.Annotation` (annotated methods and all methods of annotated classes). Examples: `method-timing=::<clinit>` (find slow static initializers; `jfr view method-timing f.jfr`), `jcmd <pid> JFR.start method-timing=@jakarta.ws.rs.GET`, `method-trace=java.io.FileDescriptor::<init>;java.io.FileDescriptor::close` (fd leak pairing). Per-event: `jdk.MethodTrace#filter=...`, `#threshold`, `jdk.MethodTiming#period=10s`. For many methods put them in a `.jfc` `<setting name="filter">a::b;c::d</setting>` and layer `settings=timing.jfc,settings=default`. Duration includes callees. The trace stack starts at the *caller*, not the method. async-profiler's author reports `jdk.MethodTrace#threshold` had no effect (high-volume tracing unsuitable) and that `throw` instructions count as exits (double counting when caught in the same method); re-check on your JDK.
- **`jdk.SafepointLatency`** (JEP 518): time for a thread to reach a safepoint. `-XX:StartFlightRecording:jdk.SafepointLatency#enabled=true`.
- JDK 26: `jdk.ClassDefine.source`, `jdk.FinalFieldMutation`, `jdk.StringDeduplication`. JDK 27: `-XX:FlightRecorderOptions:help`, and JEP 536 in-process redaction (`redact-key`, `redact-argument`) of secrets in JVM args/env/props.

### Dump, slicing, repair, privacy
- **`jcmd JFR.dump`** time window and size cap: `begin=-30m end=-5m` (relative) or `begin=2026-12-02T09:00:00` (ISO/local time), `maxage=10m`, `maxsize=50M`, `name=<rec>` (omit = all recordings merged), `path-to-gc-roots=true` (pauses the app). `%p`/`%t` in filenames expand to PID/timestamp.
- **`JFR.stop name=x filename=f.jfr`** writes and stops; without filename the data is discarded.
- **`jfr scrub`** (JDK 21+; local): drop events/threads before sharing: `jfr scrub --exclude-events 'jdk.InitialEnvironmentVariable,jdk.InitialSystemProperty' rec.jfr clean.jfr`; also `--include-events/--exclude-categories/--include-threads/--exclude-threads` with comma lists and quoted globs. JDK 25 prints removed-event counts. Environment variables and system properties (secrets!) are recorded by default.
- **`jfr disassemble --max-chunks 5 rec.jfr`** splits a large file into chunk files; **`jfr assemble <repo-dir> out.jfr`** rebuilds a recording from leftover repository chunks after a crash. `JFR.configure preserve-repository=true` keeps the repository after exit; `repositorypath=` relocates it; `dumppath=` is where the crash dump goes.
- **Crash/ OOM safety**: `-XX:StartFlightRecording:dumponexit=true` and `-XX:FlightRecorderOptions:...` (`stackdepth=`, `memorysize=`, `maxchunksize=`, only before JFR initializes; default stackdepth 64 — raise it for deep frameworks/recursion, costs overhead).

### Output formats and filters for tooling
- `jfr print --json|--xml --events <filter> --categories <filter> --stack-depth N` (filters: comma list of simple/qualified names or quoted globs, e.g. `'jdk.*'`, `'GC,JVM,Java*'`). JSON is very verbose (full thread/type objects per event); prefer `jfr view` or narrow `--events`.
- `jfr print --exact` (JDK 25) prints full-precision times/sizes for run-to-run comparison.
- `jfr metadata [--events X] [file]` lists fields, labels and descriptions of events (from the JDK itself when no file is given): the way to discover what an event offers.
- `jfr summary` gives per-event-type counts and bytes: first look at what is actually in a file and what is missing.

### Streaming and in-process API (no files)
- `EventStream.openRepository()` (passive, in-process or `openRepository(Path)` to read another process's repository), `new RecordingStream()` (active: `enable("jdk.CPULoad").withPeriod(Duration.ofSeconds(1))`, `onEvent`, `start()`/`startAsync()`, `setMaxAge`, `setOrdered`), `RemoteRecordingStream(MBeanServerConnection)` for remote JVMs over JMX (JDK 16+). `onMetadata(MetadataEvent)` gives event types when streaming from another process. Data arrives about once per second.
- **Custom events**: subclass `jdk.jfr.Event` with `@Name @Label @Category @Threshold @StackTrace @Enabled @Throttle`; `if (e.shouldCommit()) {...; e.commit();}`. Disabled events cost nearly nothing (C2 usually removes them). Add a request-ID or span event with `@Contextual` fields (JDK 25) and tools show that context on events in the same thread. Good for correlating a business transaction with lock waits, GC and socket events.
- `-Xlog:jfr+event=trace` / `jfr+system+event` writes events to the JVM log for debugging events (dev only, high overhead).

## Reading the output
- `hot-methods`: top *frame* only, "Percent" is share of samples (a flat/self-time view); use JMC flame graph or `jfr print --events jdk.ExecutionSample --stack-depth 30` for call paths.
- Sample counts are per sampling period of running threads: threads blocked in locks/IO/sleep produce no `ExecutionSample`; look at `jdk.JavaMonitorEnter/Wait`, `jdk.ThreadPark`, `jdk.SocketRead`, `jdk.FileRead` durations instead.
- `allocation-by-site` percentages are allocation *pressure* (weighted bytes), not object counts. TLAB-based samples are biased toward sites that trigger new TLABs; use `allocation-profiling=high` for more detail.
- `gc-pauses` summary reports Total/Min/Median/P90/P95/P99/P99.9/Max; concurrent phases are not pauses (`gc-concurrent-phases`).
- `jdk.GCHeapSummary` rows tagged `Before GC`/`After GC`; `gc` view joins them by `gcId`.
- No events found for a view means that event type was not enabled or the window was empty, not that the metric is zero (`jfr summary` to check).

## Headless and agent use
```
jcmd <pid> JFR.start name=a settings=profile duration=60s filename=/tmp/a.jfr   # then wait 60s
jfr summary /tmp/a.jfr | head -30
for v in hot-methods allocation-by-site contention-by-site gc-pauses; do jfr view --width 140 $v /tmp/a.jfr | head -30; done
jfr print --events jdk.ExecutionSample --stack-depth 12 --json /tmp/a.jfr | python3 -c "..."   # only if views are not enough
```
`jfr view` output is already compact (default LIMIT 25 rows). Pipe through `head`. Local experience: a 6 s profile of a small program produced 379 KB; `jfr print --json` of just 2 frames is hundreds of lines per event, so never print JSON unfiltered.

## Gotchas
- `jfr view`, `cpu-time-hot-methods`, `report-on-exit`, `jdk.CPUTimeSample`, `method-timing` need the JDK in the table: view = 21+, report-on-exit/CPUTimeSample/method-* = 25+, `-XX:StartFlightRecording:help` = 24+ (JDK 21 answered "The .jfc option/setting 'help' doesn't exist", local). Use the `jfr` binary from the same JDK (or newer) as the one that wrote the recording.
- Running a short program with `java Foo.java` (source launcher) gave an empty/0 s recording in local tests; compile with `javac` and run the class instead.
- If the JVM is killed (SIGKILL/OOM kill) there is no dump; `dumponexit` only works on normal exit/SIGTERM. Use `maxage` ring buffer + periodic `JFR.dump`, or `jfr assemble` the repository.
- Default `thread-dump=once`, environment variables and JVM args are captured: scrub before sharing.
- `JFR.configure` memory/stackdepth settings only work before the first recording starts in that JVM.
- `memory-leaks=gc-roots` / `path-to-gc-roots=true` stop the world while sweeping the heap, potentially seconds.
- Recording file path is resolved by the target JVM (container filesystem), not the shell that ran `jcmd`.
- Sampling resolution of ExecutionSample is 10-20 ms: short methods and sub-10 ms stalls need events with thresholds, `method-trace`, or async-profiler.

## Related
async-profiler (native+Java mixed stacks, CPU-time/wall/alloc/lock in one tool, flame graphs; can write JFR), jmh (microbenchmarks, `-prof` JFR integration), dotnet-diagnostics (the .NET analog).
