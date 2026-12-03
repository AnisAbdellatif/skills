# Node.js built-in profiling

Everything shipped in `node` itself: V8 CPU and heap sampling to files, the older `--prof` tick log, the inspector protocol, heap snapshots, diagnostic reports, `perf_hooks`, `diagnostics_channel`, trace events, and JIT symbol maps for Linux `perf`. No install, works in containers.

Checked against: Node v26.14.0 (local `node --help`/`--v8-options`, tests run on macOS), docs from nodejs/node main (cli, v8, diagnostics_channel, tracing, report), Dec 2026. Not tested: Linux `perf` flags, inspector remote attach, `--heapsnapshot-signal`.

## How it works
- `--cpu-prof` / `--heap-prof` start the V8 CPU or sampling-heap profiler at startup and write a JSON file when the process exits normally (a hard kill is assumed to write nothing). Format: Chrome `.cpuprofile` (`nodes`, `samples`, `timeDeltas`; verified) and `.heapprofile` (sampled allocation tree).
- `--prof` uses V8's tick logger (`isolate-0x...-v8.log`, raw); `node --prof-process <log>` post-processes it into a text summary (ticks per function, bottom-up).
- Inspector: `--inspect` opens a WebSocket (default `127.0.0.1:9229`) speaking Chrome DevTools Protocol; DevTools, `chrome://inspect`, and the `node:inspector` module are all clients.
- `perf_hooks` and `diagnostics_channel` are in-process APIs for timings and structured events; trace events write Chrome-trace JSON.

## Use it for / not for
- Use: first-pass CPU hotspot and allocation sampling of a script or service without dependencies; leak hunting with snapshots; event loop health; Linux perf with JS names.
- Not for: native/C++ hot spots (use `--perf-basic-prof` + perf, see ../native.md); browser-side profiling (see ../web.md); long production traces (the profiler adds overhead and files grow).

## Setup and permissions
- None for file profilers. `--inspect` binds localhost by default: anyone who reaches the port can run arbitrary code. Never bind `0.0.0.0` unprotected; tunnel with SSH instead.
- `SIGUSR1` starts the inspector in a running process (documented in `--inspect` docs; disable with `--disable-sigusr1`, stable since v24.8/v22.20).
- Linux `perf` needs `perf_event_paranoid` low enough or root, and `perf-<pid>.map` is written to `/tmp` by default.

## Core usage
```
node --cpu-prof --cpu-prof-dir=./prof --cpu-prof-name='CPU.${pid}.cpuprofile' app.js
node --cpu-prof --cpu-prof-interval 500 app.js         # microseconds; default 1000 (v8 flag cpu-profiler-sampling-interval)
node --heap-prof --heap-prof-interval 65536 app.js     # bytes; default 512 KiB
node --prof app.js && node --prof-process isolate-*.log > ticks.txt
node --inspect-brk=127.0.0.1:9229 app.js               # attach DevTools, break at line 1
node --heapsnapshot-signal=SIGUSR2 app.js ; kill -USR2 <pid>
node --report-on-signal --report-uncaught-exception --report-on-fatalerror app.js
```
Default `--cpu-prof` file name: `CPU.${yyyymmdd}.${hhmmss}.${pid}.${tid}.${seq}.cpuprofile`; `--cpu-prof-name` supports `${pid}`. `--diagnostic-dir` sets one output dir for all diagnostic files.

## Lesser-known features

### Programmatic profilers (no CLI flags, start/stop around a region)
- `v8.startCpuProfile({sampleInterval, maxBufferSize})` returns a handle; `handle.stop()` returns the profile object (v24.12 / v25+). Supports `using`. `maxBufferSize` caps samples (older dropped), so a ring buffer.
- `v8.startHeapProfile({sampleInterval, stackDepth, forceGC, includeObjectsCollectedByMajorGC, includeObjectsCollectedByMinorGC})` (added v26.1.0; defaults 512 KiB, depth 16). Handle has `getSamples()`, `setSampleInterval()`, `stop()`. Including collected objects shows allocation churn, not just live memory.
- `v8.setHeapProfileNearHeapLimit(n)` (v26.9.0, experimental): writes `Heap.<date>.<pid>.<tid>.<seq>.heapprofile` when near the limit, but only if `startHeapProfile()` was called first. Pairs with `v8.setHeapSnapshotNearHeapLimit(n)`.
- `node:inspector` `Session` can drive `Profiler.start`/`Profiler.stop` and `HeapProfiler.*` in-process (classic way before the `v8.*` handles).

### Memory
- `--heapsnapshot-near-heap-limit=N` (no longer experimental since v25.4/v24.13.1): writes up to N `.heapsnapshot` files while approaching OOM; multiple snapshots from one crash can be diffed. Costs memory itself; the process may still be killed.
- `v8.writeHeapSnapshot([file])`, `v8.getHeapSnapshot()` (stream), `--heapsnapshot-signal=SIGUSR2`. Snapshots block the loop and need extra memory (docs: both V8 heap and native).
- `v8.getHeapStatistics()`, `getHeapSpaceStatistics()`, `getHeapCodeStatistics()`, `getCppHeapStatistics()` for cheap gauges. `v8.queryObjects(ctor)` counts or lists live instances of a class (leak check without a snapshot).
- `v8.GCProfiler` (`start()`/`stop()`) returns structured GC data; `--trace-gc` prints one line per GC, `--trace-gc-verbose` more (V8 options, verified in `--v8-options`).
- `--max-old-space-size-percentage=N` sets the heap limit as a percentage of available memory (container friendly).

### CPU tricks
- `--cpu-prof-interval` is in microseconds; very small values raise overhead (not measured).
- `--prof-sampling-interval` (us, default 1000) controls `--prof`. `--prof` on macOS attributed JS ticks correctly in my test but showed bogus C++ names (`Http2Session::DecrefHeaders`): treat the `[C++]` section as unreliable without matching symbols; trust `[JavaScript]` rows (`*` marks optimized code, `+` another tier; seen in my run).
- `node --v8-options` lists all V8 internals (verify flags there, they churn).
- `--enable-source-maps` makes stack traces in TS/bundled code map to sources (profile frames still show generated locations).

### Linux perf integration
- `--perf-basic-prof` writes `/tmp/perf-<pid>.map` (change dir with `--perf-basic-prof-path`; `--perf-basic-prof-only-functions` drops stubs). `perf record -g -p <pid>` then `perf script`/FlameGraph resolves JS names.
- `--interpreted-frames-native-stack` gives interpreted (Ignition) frames distinct native stack entries so perf sees them (needed for useful stacks of cold code).
- `--perf-prof` (experimental) writes `jit-<pid>.dump` (dir via `--perf-prof-path`, default `.`) for `perf inject --jit` and annotate; `--perf-prof-unwinding-info` adds unwinding data.

### Event loop and timing (`perf_hooks`)
- `monitorEventLoopDelay({resolution})` returns a histogram (`enable()`, `percentile(99)`, nanoseconds). Verified present; my 10 ms test with a busy loop reported 0 because the loop never yielded: call it from a server with real ticks.
- `performance.eventLoopUtilization()` (idle/active ratio, diff two samples), `performance.timerify(fn)` wraps a function and emits `function` entries via `PerformanceObserver`, `createHistogram()`, `createSlidingWindowHistogram()` (recent window, newer API).
- User timing (`performance.mark/measure`) shows up in trace events under `node.perf.usertiming`.

### `diagnostics_channel` (structured, zero-cost-unless-subscribed events)
- `channel(name).subscribe(fn)`, `hasSubscribers`, `tracingChannel(name)` with `start|end|asyncStart|asyncEnd|error` events and `traceSync/tracePromise/traceCallback`; `boundedChannel` and `bindStore`/`runStores` tie `AsyncLocalStorage` to events.
- Built-in channels: `http.client.request.start`, `http.server.request.start`, `http.server.response.finish`, `http2.*`, `net.client.socket`, `net.server.socket`, `tracing:net.server.listen:*`, `udp.socket`, `child_process`, `process.execve`, `tracing:module.require:*`, `tracing:module.import:*`, `console.log/info/warn/error/debug` (experimental). APM tools (OpenTelemetry, undici) use them: you can time HTTP per request without patching.

### Trace events and reports
- `--trace-event-categories v8,node,node.perf,node.fs.sync,node.http,node.threadpoolwork.sync,...` writes `node_trace.N.log` (Chrome trace JSON; open in `chrome://tracing`/Perfetto). Defaults `node,node.async_hooks,v8`. `node.fs.sync` finds sync fs on the loop; `node.dns.native`, `node.net.native`, `node.promises.rejections`.
- Diagnostic report: `process.report.writeReport(path)`, or `--report-on-signal` (default SIGUSR2; not Windows), `--report-uncaught-exception`, `--report-on-fatalerror`, `--report-on-process-timeout`, `--report-compact` (single-line JSON), `--report-exclude-env` (redact), `--report-dir`, `--report-filename`. Contains JS+native stacks, heap stats, libuv handles, so a hung process can be diagnosed without a debugger.
- `--experimental-network-inspection` (v22.6+) shows `fetch`/http traffic in DevTools Network panel.

## Reading the output
- `.cpuprofile`: open in Chrome DevTools Performance ("Load profile"), speedscope, or process it with a script: `samples[i]` is a node id, `timeDeltas[i]` microseconds; self time = sum of deltas per node, `hitCount` also per node. `(idle)`, `(program)`, `(garbage collector)` are pseudo frames: high `(garbage collector)` means allocation pressure, high `(idle)` means the problem is waiting, not CPU.
- `.heapprofile`: sampling allocation tree (`selfSize` bytes per call frame); biggest self sizes are the allocation sites. It estimates live allocation unless GC-collected objects are included.
- `--prof-process` text: sections `[JavaScript]`, `[C++]`, `[Summary]`, `[Bottom up (heavy) profile]`; `GC` ticks are shown in the summary.
- `.heapsnapshot`: DevTools Memory tab; compare two snapshots, look at retainers (use Chrome DevTools MCP `take_heapsnapshot`/`compare_heapsnapshots` instead of reading raw).

## Headless and agent use
- All flags are non-interactive and write files; follow with a small script over the JSON (self-time by function from `.cpuprofile`) rather than opening a GUI.
- For a server: start with `--cpu-prof`, apply load, then `kill -INT <pid>` (graceful exit writes the profile; `SIGKILL` writes nothing). Or call `v8.startCpuProfile()` from an admin endpoint and return the stopped profile.
- Chrome DevTools MCP can attach to a Node `--inspect` target for traces and heap snapshots (see ../web.md).

## Gotchas
- Profile is written at normal exit; a crash or SIGKILL writes none.
- `--cpu-prof` includes startup and module loading; filter by time or call `startCpuProfile` after warmup.
- Sampling profile of async code shows where CPU ran, not where time was spent waiting: pair with event-loop metrics or `clinic bubbleprof`.
- Heap snapshots pause the process and may need large memory; do not run on a memory-starved container.
- Inspector exposes RCE: never public. In containers publish the port only on localhost or via tunnel.
- Flag availability depends on Node version: `v8.startCpuProfile` needs v24.12/v25+, `v8.startHeapProfile` v26.1+, `--cpu-prof` stable since v22.4/v20.16.

## Related
- node-flame-tools.md (0x, clinic.js; consume `.cpuprofile`), ../web.md, ../native.md (perf, flame graphs), speedscope.
