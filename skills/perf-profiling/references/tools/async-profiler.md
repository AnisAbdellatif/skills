# async-profiler
Low-overhead sampling profiler for HotSpot JVMs (and, via LD_PRELOAD/C API, for native processes). Runs as a JVMTI agent inside the target; the `asprof` launcher attaches it. Linux (x64, arm64; other ports x86/arm32/ppc64le/riscv64/loongarch64) and macOS (x64, arm64, user space only). Apache-2.0. Releases: https://github.com/async-profiler/async-profiler/releases ; Maven artifact `tools.profiler:async-profiler` (Java API); bundled in IntelliJ IDEA's profiler.
Checked against: v4.6 (released 2026-10-19), docs on master, Dec 2026. Not run locally (no Linux host here). Sources: https://github.com/async-profiler/async-profiler (README, docs/ProfilerOptions.md, ProfilingModes.md, CpuSamplingEngines.md, StackWalkingModes.md, AdvancedStacktraceFeatures.md, ConverterUsage.md, Heatmap.md, IntegratingAsyncProfiler.md, Troubleshooting.md, CHANGELOG.md), maintainer blog https://github.com/async-profiler/async-profiler/discussions/1497

## How it works
- **CPU (`-e cpu`)** on Linux: one `perf_event_open` descriptor per thread fires a signal every N ns of CPU time; the handler walks the stack from the signal context. It is the only engine that gets kernel stacks and hardware counters. If perf_events are unavailable it silently falls back to `ctimer` (timer_create-based, no kernel stacks, tick-limited resolution 4-10 ms). `itimer` (setitimer ITIMER_PROF) is the only one on macOS; it is unevenly distributed across threads.
- **Stack walking** (`--cstack`): since 4.2 the default on HotSpot is `vm` (walks Java frames from HotSpot VMStructs, crash-protected with setjmp/longjmp, shows Java + native + JVM stubs, no `AsyncGetCallTrace`). `vmx` interleaves Java and native frames fully; `fp` follows frame pointers (needs `-fno-omit-frame-pointer`); `dwarf` uses unwind tables for native code (CHANGELOG 4.4 says `dwarf` became an alias for `vm`; re-check the doc/behavior for native-only targets); `no` skips native stack. `-j N` caps depth (default 2048); `-j 200/40` truncates stacks deeper than 200 to the top 40.
- **Safepoint-bias free**: samples are taken asynchronously, inlined frames are resolved with debug info. Without `-XX:+UnlockDiagnosticVMOptions -XX:+DebugNonSafepoints` (not needed when loaded with `-agentpath` at startup) simple inlined frames may be missing when attached late.
- **Allocation** (`-e alloc`): hooks HotSpot TLAB callbacks (new-TLAB and outside-TLAB allocations), sampled every `--alloc N` bytes; counter is heap pressure. No bytecode instrumentation. **Lock** (`-e lock`): Java monitor and `ThreadPark` contention, counter = ns waited. **Wall** (`-e wall`): samples all threads regardless of state. **nativemem**: intercepts malloc/realloc/calloc/free.
- Output is aggregated in-process (collapsed/flamegraph/tree/text/otlp) or event-by-event in JFR format (`jdk.ExecutionSample` etc. plus custom `profiler.*` events).
- Overhead: default CPU interval is 10 ms (100 Hz); alloc, lock and `--trace` cost scales with event rate (tune `--alloc`, `--lock`, `--trace ...:threshold`). `--all` is "not recommended for production" per the docs. Measure on your workload.

## Use it for / not for
Use for: CPU hot spots incl. native, kernel and JIT/GC threads in one stack; wall-clock for "why is this slow though CPU is idle"; heap allocation sources; lock contention; leaks in native memory; time-to-safepoint; exact call counts/latency of chosen methods (`--trace`); PMU counters (cache misses, branch misses); continuous profiling with heatmaps/OTLP.
Not for: non-HotSpot JVMs (OpenJ9 and others without HotSpot VMStructs fail with "VMStructs unavailable"), Windows (not supported), fine GC/JIT event analysis (JFR is richer), pure microbenchmarks (JMH with `-prof async`).

## Setup and permissions
- Attach from same user/group as the JVM (root can switch). `jps`/`pgrep -a java` for PIDs; `asprof` also accepts the keyword `jps` (single JVM) or the app name from `jps`.
- Kernel stacks as non-root: `sysctl kernel.perf_event_paranoid=1` and `kernel.kptr_restrict=0` (ask before changing). Otherwise use `--all-user` or `-e ctimer`.
- Containers: from the host run as root with PID of the host namespace; it switches namespaces itself. `perf_event_open` is blocked by default Docker seccomp: loosen it (`--security-opt seccomp=unconfined`, maybe `--cap-add SYS_ADMIN`), or use `--fdtransfer`, or `-e ctimer`. `--libpath` points to the .so inside the container.
- `perf_event mmap failed`: raise `ulimit -l` / `kernel.perf_event_mlock_kb` (8 kB buffer per thread). Many threads can also exhaust `ulimit -n` in cpu mode (one fd per thread).
- Allocation profiling on JDK < 11 needs libjvm debug symbols; JDK 11+ does not.

## Core usage
- 30 s CPU flame graph: `asprof -d 30 -f /tmp/cpu.html <pid|jps>`
- Semi-manual: `asprof start -e cpu -f /tmp/p.jfr <pid>` ... `asprof status <pid>` ... `asprof stop <pid>`
- Wall clock per thread: `asprof -e wall -t -i 50ms -d 30 -f wall.html <pid>`
- Allocation: `asprof -e alloc --alloc 500k -d 30 -f alloc.html <pid>`; leaks only: add `--live`
- Locks: `asprof -e lock --lock 5ms -t -d 30 -f lock.html <pid>`
- At startup: `java -agentpath:/path/libasyncProfiler.so=start,event=cpu,file=profile.html -jar app.jar` (`.dylib` on macOS)
- Convert/compare JFR: `jfrconv --cpu rec.jfr cpu.html`, `jfrconv --cpu --diff base.jfr new.jfr diff.html`

## Lesser-known features

### Modes and events
- **Multi-event JFR**: `asprof -e cpu,alloc,lock -f p.jfr` or `-e cpu --alloc 2m --lock 10ms --wall 100ms -f p.jfr` (JFR is the only format that holds several events). Split later with `jfrconv --cpu|--wall|--alloc|--lock|--nativemem ...`. As an agent: `start,event=cpu,alloc=2m,lock=10ms,file=p.jfr`.
- **`--all`**: cpu + wall + alloc + live + lock + nativelock + nativemem + proc in one go; override pieces (`--all --alloc 2m --lock 10ms`, `--all -e cycles`). Development only.
- **Perf event menu** (Linux; `asprof list <pid>` to see what is available): software `cpu-clock page-faults context-switches`; hardware `cycles instructions cache-misses branch-misses ref-cycles bus-cycles L1-dcache-load-misses LLC-load-misses dTLB-load-misses`; raw PMU `-e r4d2` or `-e cpu/event=0xd2,umask=4/`; tracepoints `-e syscalls:sys_enter_open`; kprobes/uprobes `-e kprobe:do_sys_open`, `-e uprobe:/lib/libc.so.6+0x114790`; breakpoints/native function calls `-e strcmp`, `-e mem:<addr>[/len][:rwx]`. The `-i N` interval counts events (e.g. `-e cache-misses -i 1000`). `--target-cpu 3` only one CPU; `--record-cpu` store the CPU id per sample.
- **Interesting native functions to trace** (`-e <symbol>`): `G1CollectedHeap::humongous_obj_allocate`, `JVM_StartThread`, `Java_java_lang_ClassLoader_defineClass1`, `Java_java_lang_Throwable_fillInStackTrace`.
- **`--ttsp`**: only samples between a safepoint request and the start of the VM operation (time-to-safepoint). Generalized by `--begin <native fn>` / `--end <native fn>` (+ `--nostop`) to profile only a window delimited by JVM functions.
- **`nativemem`** (native leaks/churn): `asprof start -e nativemem -f app.jfr <pid>`, then `jfrconv --total --nativemem --leak app.jfr leak.html` (unfreed allocations; last 10% of the run ignored, change with `--tail 20%`) or without `--leak` for all allocations. Limit overhead with `nativemem=1m`; `--nofree` skips frees. Works for non-Java processes via `LD_PRELOAD=libasyncProfiler.so ASPROF_COMMAND=start,nativemem,total,loop=10m,cstack=dwarf,file=profile-%t.jfr ./app`.
- **`--nativelock TIME`**: contention on pthread mutex/rwlock (in native code Java lock profiling cannot see).
- **Java method tracing / latency** (4.2+): `--trace my.pkg.Cls.method:50ms` (repeatable, wildcards `*`, threshold `us/ms`, with signature for one overload); `interval=20` samples 1 of 20 calls. In JFR output you get one `jdk.MethodTrace` event per call (timestamp, duration, stack *including* the traced method with line/bci). `--total` makes flame graphs show total duration instead of count. Legacy `-e java.util.Properties.getProperty` counts callers only. First instrumentation after a late attach can deoptimize all compiled methods; attaching as agent avoids that. Nice one-liners: `-e java.lang.System.gc`, `-e 'java.lang.OutOfMemoryError.<init>' --cstack vmx`.
- **`--proc INTERVAL`** (JFR): periodic `profiler.ProcessSample` stats of other processes (default 30 s).
- **`-F features`**: `vtable` shows the receiver type behind megamorphic `vtable stub`/`itable stub` frames; `comptask` shows which Java method a C1/C2 thread is compiling (find runaway JIT); `pcaddr` adds instruction addresses (for perf-annotate-like analysis); `stats` logs stack-walk stats.

### Span API: tie samples to requests
`one.profiler.Span`: `long s = Span.start(); try { handle(); } finally { Span.end(s, "GET /api/orders"); }` (`endIfProfiled` records only spans that contain a sample; `emit/emitIfProfiled` take explicit timestamps from `Recording.timestamp()`). No-op when the profiler is off. Spans become `profiler.Span` JFR events on the same clock. Then `jfrconv --latency 100 --tag 'http\..*' p.jfr slow-http.html` keeps only samples inside same-thread spans of at least 100 ms whose tag matches the regex (full-match Java regex; spans with null tag excluded).

### Filtering and shaping
- Threads: `-t` splits per thread; `--ithread 'http-*' --xthread '*gradle*'` restrict *wall* sampling by thread-name pattern (matched at start, thread start and dump; `*` only as prefix/suffix wildcard). `--sched` groups threads by Linux scheduling policy.
- Stacks: `-I 'Primes.*' -X '*Unsafe.park*'` include/exclude by frame pattern; in jfrconv they are regexes (`-I 'MyApp\.main' -X '.*pthread_cond_(wait|timedwait).*'`).
- Naming: `-s` simple names, `-g` signatures, `-n` normalize lambdas/hidden classes, `-l` prepend lib names, `-a` annotate frame type (`_[j]` JIT, `_[i]` inlined, `_[0]` interpreted, `_[1]` C1), `--dot`, `--total` (bytes/ns instead of samples).
- Rate/size control: `--memlimit 128m` caps call-trace storage; JFR `--ratelimit cpu:1000,alloc:200,span:100` (categories `cpu alloc lock wall nativemem nativelock trace span`, burst up to 2x; as agent separate with `;`); `--chunksize`/`--chunktime` rotate JFR chunks (100 MB / 1 h defaults); `--jfropts mem` keeps events in memory until flush; `--clock monotonic` aligns timestamps with other tools.
- `-f` placeholders: `%p` pid, `%t` timestamp, `%n{MAX}` sequence, `%{ENV}` environment value.

### Continuous and remote
- **`--loop 1h -f /var/log/prof-%t.jfr`** rolling files (also `hh:mm:ss` wall-clock boundary); include `%t` or files are overwritten.
- **Agent jar + JMX** (4.3+): `async-profiler.jar` as a Java agent, remote control through JMX. **Prometheus**: `asprof metrics <pid>`. **OTLP** (experimental): `-o otlp`, or send directly: `asprof --loop 60s -f http://localhost:4318/v1development/profiles <pid>` (needs libcurl; default path used when URL has none; embedded HTTP server was removed in 4.6).
- **Java API**: `AsyncProfiler.getInstance().execute("start,jfr,event=cpu,file=/tmp/%p.jfr")` then `execute("stop")`; `file` only once (in start for JFR, in stop for others). Non-Java: C API `asprof.h` (`asprof_init`, `asprof_execute`), no dynamic attach.
- **`--jfrsync profile`**: run a regular JFR recording (profile/default/.jfc, plus `+event#setting=value`) in sync with the profiler; execution samples come from async-profiler, everything else (GC, IO, ...) from JFR in one file. `asprof -e cpu --jfrsync profile -f combined.jfr <pid>`.

### Converters (`jfrconv`, or `java -jar jfr-converter.jar`, runs on JRE or as a native image)
- Outputs: `html` (flame graph), `collapsed`, `pprof`/`pb.gz`, `heatmap`, `otlp`. Inputs: jfr (all), html/collapsed (to html/collapsed only). Output format inferred from extension.
- **Differential flame graph** (4.4+): `jfrconv --cpu --diff base.jfr new.jfr diff.html`. Red = more samples than baseline, blue = fewer, yellow = new. Shape follows the *new* profile: swap inputs to see frames that disappeared.
- **Heatmap**: `jfrconv --cpu -o heatmap p.jfr heat.html`. Timeline of samples (20 ms to 5 min cells), serverless HTML, 1 GB JFR becomes about 10-15 MB. Click/drag to get a flame graph for that interval, Ctrl+drag for a baseline interval (differential), Ctrl+F regex search, Ctrl+Shift+F filter. Best for intermittent spikes.
- Time slicing: `--from`/`--to` (epoch ms, `hh:mm:ss`, `yyyy-MM-dd'T'hh:mm:ss`, offset from start, negative offset from end); `-s r` thread state filter (runnable/sleeping); `--classify`, `--lines`, `--bci`, `--cpu-time` (from JDK 25 `CPUTimeSample` events), `--trace` (MethodTrace events only), `--highlight REGEX`, `--grain`, `--skip N`, `--tree`.

## Reading the output
- Flame graph: width is share of samples (or `--total` value) for that frame and everything called by it; x order is alphabetical, not time. Click to zoom, `Invert` button switches views, dark mode toggle (4.4+), Ctrl/Alt+click removes a stack. Colors encode frame type (Java/JIT, inlined, native, kernel, interpreted).
- Counter meaning per mode: cpu = CPU ns per sample interval; alloc = bytes of TLAB/outside-TLAB (top frame is the allocated class); lock = ns waited (top frame is the lock class); wall = wall ns per sample; nativemem = bytes or call counts.
- `-e wall` without `-t` mixes idle threads (`Unsafe.park`, `epoll_wait`) into the picture: filter with `-s r`, `--ithread`, `-X '*park*'`, or `-t`.
- A frame missing from sampled output does not mean it never ran; use `--trace` for exact calls.
- Text output (no `-o`, no extension) prints `--- Execution profile ---`, top call traces and a `ns percent samples top` table: usable directly by agents.

## Headless and agent use
```
asprof -d 30 -o flat=30,traces=10 -e cpu <pid>        # text report on stdout, no files
asprof -d 30 -o collapsed -f /tmp/c.txt <pid>
sort -t' ' -k2 -n -r /tmp/c.txt | head                 # collapsed: "a;b;c COUNT"
asprof -d 60 -f /tmp/p.jfr -e cpu --alloc 1m <pid>; jfrconv --cpu /tmp/p.jfr /tmp/p.collapsed
```
`-o flat=N,traces=M` (also combine with `-I/-X`, `-s`, `-g`) gives a compact top-N report. Read collapsed files with grep/awk instead of opening HTML.

## Gotchas
- Output file is written by the *target JVM*; the path must be valid and writable in its filesystem/user context.
- `Could not start attach mechanism`: `/tmp/.java_pidNNN` socket removed by tmp cleaners, `-XX:+DisableAttachMechanism`, container `/tmp` mismatch, or JVM stuck before safepoint. `Failed to change credentials`: not same user as JVM.
- Perf events unavailable (paranoid >= 2, seccomp, hypervisor without PMU, WSL): use `-e ctimer` or `--fdtransfer` via root.
- Kernel perf call-stack depth limit is 127 frames (`kernel.perf_event_max_stack`). `perf_event` mode sees no non-Java frames *preceding* the Java entry unless `--cstack vmx`.
- A too-short interval can keep interrupting heavy syscalls like `clone()` so they never complete (issue #97): increase the interval.
- No Java stacks if `-XX:MaxJavaStackTraceDepth <= 0` (except `--cstack vm`).
- macOS: user space only, no `cpu` via perf (itimer), no hardware events.
- Removed/renamed: `check` command removed (4.4), `safemode` and `cstack=lbr` removed (4.4), `filter` option takes no argument (4.6), `ithread`/`xthread` name-based thread filters (4.6), embedded HTTP server removed (4.6). Older blog posts show these.
- `jfrsync` requires a JFR-capable JDK; multiple wall profilers in one process interfere (fixed in 4.2).

## Related
jfr (richer JVM events, always-on), jmh (`-prof async:libPath=...;output=flamegraph`), perf/samply for non-JVM native code (native.md), node-profiling for the JS equivalent.
