# .NET diagnostics CLI (dotnet-trace, dotnet-counters, dotnet-gcdump, dotnet-dump, dotnet-stack, dotnet-monitor)

Cross-platform tools that talk to the runtime over the diagnostic port (IPC) and read EventPipe or core dumps. No profiler attach, no restart for the default case. Managed frames only (EventPipe); use perf/ETW for native and kernel.

Checked against: dotnet-trace 9.0.661903 / 10.0.750501, dotnet-counters 9.0.652701, dotnet-monitor 10.0.5 (Oct 2026), docs from dotnet/docs main, Dec 2026. Not run locally (no .NET SDK). Sources: learn.microsoft.com/dotnet/core/diagnostics/ (dotnet-trace, dotnet-counters, dotnet-gcdump, dotnet-dump, dotnet-stack, dotnet-monitor, eventpipe, diagnostic-port, collect-dumps-crash, well-known-event-providers), github.com/dotnet/dotnet-monitor/documentation.

## How it works
- Runtime hosts a diagnostic port: Unix socket `{TMPDIR|/tmp}/dotnet-diagnostic-{pid}-{key}-socket` (Windows: named pipe `dotnet-diagnostic-{pid}`). Tools send IPC commands: start EventPipe session, create dump, resume runtime.
- EventPipe is the in-process, cross-platform event pipeline (ETW/LTTng-free). Output is `.nettrace`. CPU sampling = `Microsoft-DotNETCore-SampleProfiler` provider, 1 ms managed stack snapshots at level Informational or higher.
- Tool and target must share `TMPDIR` and the same user (or root). Containers: share `/tmp` via a volume.
- Library for custom tools: `Microsoft.Diagnostics.NETCore.Client` (`DiagnosticsClient`, `EventPipeSession`).

## Use it for / not for
- Use: managed CPU hot paths (dotnet-trace), live counters (GC, threadpool, exceptions), heap type census (gcdump), post-mortem object graphs (dotnet-dump + SOS), hung-process thread stacks (dotnet-stack), production on-demand or rule-triggered capture (dotnet-monitor).
- Not for: native/kernel frames in the default path (use `collect-linux`, perf, or ETW), micro-benchmarks (BenchmarkDotNet), allocation call stacks at low overhead (use `gc-verbose` / `GCSampledObjectAllocationHigh` keyword and accept cost).

## Setup and permissions
- Install: `dotnet tool install --global dotnet-trace` (same for `dotnet-counters`, `dotnet-gcdump`, `dotnet-dump`, `dotnet-stack`, `dotnet-monitor`); or standalone binaries from aka.ms/dotnet-<tool>/<rid>. .NET 10 SDK: `dnx dotnet-counters ...` runs without installing.
- Same user as target, or root. `sudo` strips env on some setups: keep `TMPDIR` identical.
- `DOTNET_EnableDiagnostics=0` disables the port entirely and blocks all these tools (also debuggers).
- Containers: dumps need `--cap-add=SYS_PTRACE`; a dump can push a memory-limited container over its limit and get it OOM-killed.
- `collect-linux` (dotnet-trace): kernel 6.4+, root, .NET 10+.

## Core usage
```
dotnet-trace ps
dotnet-trace collect -p <pid> --duration 00:00:30 --format Speedscope      # CPU sampling default profile
dotnet-trace collect --profile gc-verbose -p <pid>                          # allocations + GC events
dotnet-trace collect -- dotnet MyApp.dll                                    # trace from startup
dotnet-counters monitor -p <pid> --counters System.Runtime
dotnet-counters collect -p <pid> --format json -o out --refresh-interval 1
dotnet-gcdump collect -p <pid> && dotnet-gcdump report -t heapstat <file>.gcdump
dotnet-dump collect -p <pid> --type Heap ; dotnet-dump analyze core -c "dumpheap -stat" -c exit
dotnet-stack report -p <pid>
```

## Lesser-known features

### dotnet-trace collect
- Default profile (`dotnet-common` + `dotnet-sampled-thread-time`): runtime events plus sampled managed stacks. `dotnet-trace list-profiles` shows all: `gc-verbose`, `gc-collect` (low overhead GC only), `database`. The old `cpu-sampling` profile is gone from `collect` (still exists in `collect-linux`).
- `--providers Provider[:Flags[:Level[:KeyValueArgs]]]`, comma separated. Example: `Microsoft-Windows-DotNETRuntime:0x1:5,System.Net.Http`. Flags are hex keyword masks.
- `--clrevents gc+gchandle` and `--clreventlevel informational` pick runtime keywords by name instead of hex.
- `-- <cmd>` after the options launches the app with the port suspended, so startup is traced. `--show-child-io` prints its stdout.
- `--duration dd:hh:mm:ss`; `--buffersize` MB (default 256): raise if events drop. `10.0.750501` adds `--buffering-mode Drop|Block` (Block needs .NET 11+ runtime, lossless but can stall the app).
- `--stopping-event-provider-name / --stopping-event-event-name / --stopping-event-payload-filter`: stop the trace when a given event fires (capture only up to the incident).
- `--format NetTrace|Speedscope|Chromium`; `dotnet-trace convert x.nettrace --format Speedscope` later. Speedscope opens at speedscope.app; Chromium format opens in `chrome://tracing`/Perfetto.
- `--diagnostic-port <addr>` plus `DOTNET_DiagnosticPorts` on the target (tool listens, runtime connects; see below). `--dsrouter` wraps dotnet-dsrouter for mobile.
- `@args.rsp` response files for long provider lists.
- `dotnet-trace report <file> topN [-n 20] [--inclusive] [-v]`: top methods from a nettrace without opening a GUI (agent friendly).
- Stopping can take minutes on big apps: runtime sends method/type rundown at the end. Do not kill it.
- `DOTNET_EventPipeThreadSamplingRate` (ms, .NET 10.0.10+) changes the sampler interval for env-var started sessions.

### dotnet-trace collect-linux (.NET 10+)
- Uses Linux `perf_events` plus EventPipe: native frames, kernel frames, machine-wide capture. Profiles `cpu-sampling`, `thread-time`, `dotnet-common`. `--perf-events` adds raw events, `--probe` adds probes. Symbolicate native with `dotnet-symbol`. Needs root and kernel 6.4+.

### dotnet-counters
- `--counters` accepts `provider[:counter]` or `System.Runtime[dotnet.gc.collections,dotnet.process.cpu.time]`. Default is `System.Runtime`. .NET 9+ publishes it as a Meter (names like `dotnet.gc.collections`); .NET 8 and lower use EventCounters (`gc-heap-size`).
- `collect --format csv|json` for files; `monitor` for a live table. `--refresh-interval` in seconds. `ps` lists targets.
- Startup counters: use the diagnostic-port flow (below).

### dotnet-gcdump
- `collect -p <pid> [-t 30]`: forces a gen2 GC, then a heap graph walk. Output `YYYYMMDD_HHMMSS_<pid>.gcdump`. `report -t heapstat` gives type, count, size without a GUI. Opens in PerfView or Visual Studio.
- Types, counts, and retention only; no field values. For values use dotnet-dump. Can be incomplete on huge heaps (the event buffer can grow to 256 MB; blocking buffering on .NET 11+ avoids drops).

### dotnet-dump + SOS
- `collect --type Full|Heap|Mini|Triage`; `--diag` logs dump creation; `--crashreport` also writes JSON crash info.
- `analyze <file> -c "cmd" -c "cmd" -c exit` runs headless. Useful commands: `dumpheap -stat [-type X] [-min N] [-max N] [-mt addr]`, `gcroot <obj>`, `dumpobj`, `clrstack -all`, `syncblk` (lock owners), `threadpool`, `dumpasync` (async state machines), `parallelstacks` (grouped stacks), `analyzeoom`, `finalizequeue`, `gcheapstat`, `timerinfo`, `pathto`, `dumpgen`.

### Crash dumps without any tool (env vars on the target)
- `DOTNET_DbgEnableMiniDump=1`; `DOTNET_DbgMiniDumpType` 1 Mini, 2 Heap (default), 3 Triage (scrubbed), 4 Full; `DOTNET_DbgMiniDumpName=/dumps/%e.%p.%t.dmp` (specifiers `%p %e %h %t %%`); `DOTNET_CreateDumpDiagnostics=1`, `DOTNET_CreateDumpVerboseDiagnostics=1`, `DOTNET_CreateDumpLogToFile=path`.
- `DOTNET_EnableCrashReport=1` (not Windows) writes `<dump>.crashreport.json` with thread stacks: readable without a debugger.
- Single-file and NativeAOT apps support only Full dumps.

### EventPipe from environment variables (no tool attach)
- `DOTNET_EnableEventPipe=1`, `DOTNET_EventPipeOutputPath=trace.{pid}.nettrace`, `DOTNET_EventPipeConfig=Microsoft-Windows-DotNETRuntime:4c14fccbd:5,Microsoft-DotNETCore-SampleProfiler:0:5` (the defaults when unset), `DOTNET_EventPipeCircularMB` (hex; 400 = 1024 MB), `DOTNET_EventPipeOutputStreaming=1` (write continuously, needed to keep data if the process dies), `DOTNET_EventPipeProcNumbers=1`. Works for startup or short-lived processes.

### Diagnostic port modes
- `DOTNET_DiagnosticPorts=/path/tool.sock[,listen|connect][,suspend|nosuspend]` (`;` separated). Runtime connects out to the tool, retries forever. Default is `suspend`: runtime waits for a resume, so startup is captured. `nosuspend` to not block.
- `dotnet-counters monitor --diagnostic-port /tmp/c.sock --counters System.Runtime` then start app with `DOTNET_DiagnosticPorts=/tmp/c.sock`. Fixed address survives pid changes and firewalls.
- `DOTNET_DefaultDiagnosticPortSuspend=1` suspends the default port at startup.
- Security: connect mode trusts whoever owns the endpoint; no authentication.

### dotnet-stack
- `report -p|-n` prints managed stacks of all threads as `Module!Method`, `[Native Frames]` for transitions. Quick hang triage.
- `symbolicate <file> [-d dirs] [-o out | -c]` turns `token 0x6000002+0x6` frames (from release builds, mobile) into file:line using pdbs.

### dotnet-monitor (sidecar service)
- `dotnet-monitor collect`: REST on `https://localhost:52323` (`--urls`), Prometheus `/metrics` on `http://localhost:52325` (`--metricUrls`, `-m false` disables). `--diagnostic-port <path>` = listen mode (apps connect; required for collection rules), `--temp-apikey`, `--no-auth` (avoid in prod), `--no-http-egress` (force egress providers).
- Endpoints: `/processes`, `/dump`, `/gcdump`, `/trace`, `/logs`, `/livemetrics`, `/metrics`, `/stacks`, `/exceptions`, `/parameters` (8.0+, captures method args per call), `/collectionrules`, `/operations`, `/info`. 
- Collection rules (Listen mode only): Filters + Trigger + Actions + Limits. Triggers: `Startup`, `AspNetRequestCount`, `AspNetRequestDuration`, `AspNetResponseStatus`, `EventCounter`, `EventMeter`; shortcuts `CPUUsage`, `GCHeapSize`, `ThreadpoolQueueLength`. Actions: `CollectDump`, `CollectGCDump`, `CollectTrace`, `CollectLogs`, `CollectLiveMetrics`, `CollectStacks`, `CollectExceptions`, `Execute`, `LoadProfiler`, `Set/GetEnvironmentVariable`. Chain outputs: `$(Actions.A.EgressPath)`.
- `config show --level Full|Redacted --show-sources`: where each setting came from. `generatekey -o MachineJson -e 7.00:00:00` makes an API key and its hash.
- Docker image `mcr.microsoft.com/dotnet/monitor`; egress to Azure Blob or file system.

## Reading the output
- `.nettrace`: PerfView, Visual Studio, or `dotnet-trace report`/`convert`. Speedscope: sample-weighted flame view, "Left Heavy" to aggregate.
- Counters CSV/JSON: one row per interval per counter; rates (e.g. `dotnet.gc.collections`) are per interval, not cumulative.
- gcdump heapstat: sort by size; retained size is not shown (use gcroot in dump).

## Headless and agent use
- All tools are non-interactive with explicit `-p`, `--duration`, `-o`. dotnet-dump analyze via `-c` repeated. Prefer `dotnet-trace report ... topN` and `heapstat` over opening GUIs. Parse `ps` output for pids.
- dotnet-monitor exposes everything over HTTP with `curl -H "Authorization: Bearer <token>"`.

## Gotchas
- Different `TMPDIR` or user between tool and app: "Unable to connect", empty process list.
- Trace stop is slow; interrupting loses the file.
- Default profile does not capture allocation events; use `gc-verbose` and expect overhead.
- gcdump forces a full blocking GC: do not run on a latency-critical prod instance without warning.
- Dump of a large process pauses it for seconds to minutes and needs disk about equal to RSS (Full).
- EventPipe sees no native frames; JIT/ReadyToRun frames show as method names, inlined methods vanish.

## Related
- BenchmarkDotNet (`EventPipeProfiler` diagnoser wraps the same EventPipe): benchmarkdotnet.md.
- Linux perf for native stacks: ../native.md. Speedscope as viewer: ../web.md.
