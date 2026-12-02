# WPA (Windows Performance Analyzer) and headless ETL analysis
GUI analyzer for ETL traces from WPR/xperf/PerfView (graphs + pivot tables over ETW events), plus its headless siblings: `wpaexporter.exe` (CSV export), the .NET TraceProcessor library (the same data layer as WPA/xperf), and the 2026 ETW MCP server. WPA and wpaexporter ship in the Windows Performance Toolkit (Windows ADK/SDK; WPA also in the Microsoft Store as "Windows Performance Analyzer"). Free, closed source; TraceProcessor/ETW MCP are NuGet packages. Windows only; the SDK-based WPA can also load Linux/Android data through plugins.
Checked against: Microsoft Learn WPT docs as of Dec 2026; TraceProcessor 1.x docs and the v2-preview migration guide; ETW MCP announcement (devblogs, 2026). Not run locally (no Windows host). Sources: https://learn.microsoft.com/en-us/windows-hardware/test/wpt/{exporter,regions-of-interest,creating-a-regions-of-interest-file,stack-tags,comparative-analysis-views,loading-symbols,cpu-analysis,whats-new-in-the-windows-performance-toolkit}, https://learn.microsoft.com/en-us/windows/apps/trace-processing/tutorial, https://github.com/microsoft/eventtracing-processing-samples, https://devblogs.microsoft.com/performance-diagnostics/etw-mcp-intro/, https://devblogs.microsoft.com/performance-diagnostics/wpa-table-graph-configurations-part-1/

## How it works
- An ETL is a stream of timestamped events from ETW providers. WPA does not re-run anything: a data layer (TraceProcessor) decodes the kernel events (CSwitch, SampledProfile, ReadyThread, DiskIO, FileIO, ...) plus manifest/TraceLogging/classic/WPP events into typed tables; graphs are views over those tables.
- Stacks are stored as raw addresses; module!function names appear only after symbol loading (PDB -> SymCache). WPA does not load symbols automatically; **Trace > Load Symbols** does it (can appear hung, it continues). Stack-dependent columns (Stack Tag, Frame Tag) can go stale if you interact before symbols are loaded: load first.
- Current WPA is a self-contained .NET app on the Performance Toolkit SDK (since the WPT for Server 2022) and loads plugins for non-ETL data sources (e.g. the Linux/Android tools repo microsoft/Microsoft-Performance-Tools-Linux-Android adds Linux/Android data sources).
- Sampled CPU is statistical (default 1 ms interval, see `wpr.md -setprofint`); context-switch data is exact. Combine both.

## Use it for / not for
- Use: where CPU goes (sampled stacks), why a thread did not run (Ready/Wait + readying stack), IO (disk/file/registry), memory (heap, resident set), power/GPU, boot, and scenario timing via Regions of Interest.
- Not for: tiny captures you only need a number from (use wpaexporter/ETW MCP), .NET GC/allocation detail (use PerfView), cross-process distributed traces.

## Setup and permissions
- Symbols: `_NT_SYMBOL_PATH=srv*C:\symbols*https://msdl.microsoft.com/download/symbols` (+ your build's PDB dir with `;`). `_NT_SYMCACHE_PATH` selects the SymCache dir. Both accept relative/absolute/UNC paths and embedded env vars; WPA expands them once at startup, so changing env outside a running WPA does nothing for that instance.
- SymCache is derived from PDBs and safe to delete; set it to a fast local disk (default: a `SymCache` folder at the root of the drive holding the WPA exe). Chain folders with `*`: `C:\SymCache*\\share\SymCache` copies hits from the share into the first folder; leave the first slot empty (`*\\share\SymCache`) to read without writing/copying.
- Managed symbols: if the trace was recorded with WPR, WPR puts a PDB folder next to the ETL and WPA adds it to the symbol path automatically (move the ETL together with that folder). JavaScript (IE/WWAHost) symbols are decoded when the providers were on.
- Large traces need 64-bit and lots of RAM; WPA struggles with huge file-mode traces (use memory mode/short captures).

## Core usage
```
wpa trace.etl                                   # GUI; then Trace > Configure Symbol Paths, Load Symbols
wpaexporter -i trace.etl -profile p.wpaProfile -outputfolder out -symbols
wpaexporter trace.etl -profile p.wpaProfile -regionsxml r.xml -region "Checkout" -outputfolder out
```
Typical WPA flow: Graph Explorer -> double-click CPU Usage (Sampled) -> preset "Utilization by Process, Stack" (use the **Pivot/Gold bar** to regroup columns) -> select a time range -> right-click **Zoom** / **Filter to Selection** -> expand the stack.

## Lesser-known features
**CPU Usage (Precise) and wait analysis** (documented column set)
- One row per context switch-in of the *new* thread; also records *NewPrev* (previous switch-in), *Readying* thread and *Old* thread. Key columns: `Waits (s)` = ReadyTime - LastSwitchOutTime (time the thread was blocked), `Ready (s)` = SwitchInTime - ReadyTime (runnable but not scheduled: CPU contention), `CPU Usage (ms)` = NewInSwitchTime (running), `NewWaitReason`/`NewWaitMode`, `NewThreadStack` (where it resumed), **`ReadyThreadStack`** (the stack of the thread that woke it: the "who unblocked me"), `PrevCState` (non-zero means the CPU was idle-sleeping before the switch-in: wake latency).
- **Critical path recipe** (from the docs): zoom to the activity, add CPU Usage (Precise) "Utilization by Process, Thread", add `ReadyThreadStack` and `CPU Usage (ms)`, drop the `[Max]` columns, sort by CPU Usage (ms) / Ready Sum / Waits Sum, expand the thread with the most time, expand `ReadyThreadStack`. Stacks starting at `KiDispatchInterrupt` are not another thread: `IopfCompleteRequest` = waiting on IO completion, `KiTimerExpiration` = waiting on a timer. Work backwards from the thread that completed the activity: running -> CPU, ready -> contention, waiting -> IO/timer/other thread; each readier is the next link.
- Dropping down a level: `NewThreadStack` + `Waits` explains the blocking call; `Ready` large means preemption by higher-priority/other threads (check `NewInPri`, `OldProcess`).

**Regions of Interest (ROI)** — named time intervals from start/stop events; a regions XML turns your own ETW events into zoomable regions and into `wpaexporter` ranges.
```xml
<InstrumentationManifest><Instrumentation><Regions>
 <RegionRoot Guid="{EFA7A927-BAE3-48F6-92E1-000000000000}" Name="MyApp" FriendlyName="MyApp">
  <Region Guid="{d8d639a0-cf4c-45fb-976a-000111000100}" Name="MyApp-Checkout" FriendlyName="Checkout">
   <Start><Event Provider="{dbe9b383-...}" Id="301" Version="0"/></Start>
   <Stop><Event Provider="{331c3b3a-...}" Id="22" Version="0"/>
         <PayloadIdentifier FieldName="StartOrStop" FieldValue="Stop"/></Stop>
  </Region>
 </RegionRoot>
</Regions></Instrumentation></InstrumentationManifest>
```
  Features: **PayloadIdentifier** filters on a payload field; **Duration** (`Duration="FieldName" Multiplier="1000000"`, default converts ms to ns) builds a region from a single stop event that carries its own duration; regions can start/stop on other regions (`<Region RegionGuid=.../>`), nest, and support regex. Apply it to an open trace in WPA (docs section "Applying a Regions of Interest file to an open trace") or pass `wpaexporter -regionsxml`. Without `-region` the whole Regions table is exported. Emit your own start/stop with TraceLogging/EventSource (see `etw-basics.md`) and the region file is ~10 lines. The ETW MCP can score ROIs across many traces.

**Stack tags** (`.stacktags` XML) — label call stacks by module!function so the "Stack Tag" column reads "RPC\wbemcore.dll\..." instead of raw frames. Two views of the same column: *Stack Tag* (one tag for the whole stack, the bottom-most mapped frame unless priorities say otherwise) and *Stack (Frame Tags)* (each frame replaced by its tag). **HintTag** with `HintOperator="Callee|Caller"` rolls up everything below (or above) an entry point: `<HintTag Name="RPC" HintOperator="Callee"><Entrypoint Module="rpcrt4.dll" Method="Invoke"/></HintTag>`; attributes `Priority`, `OnlyShowModule`. Add via Trace > Trace Properties > Stack Tags Definition > Add; reload after editing. Use it to collapse framework noise (GC, serialization, logging) into named buckets.

**Comparative analysis view** — Window > New Comparative Analysis View with two open traces (baseline vs comparison): a table of comparison - baseline, positive = more in the comparison. Only two traces at a time. Not exportable via wpaexporter (documented limitation); for automated A/B use TraceProcessor or the ETW MCP.

**Profiles and presets** — a `.wpaProfile` is the saved set of open graphs, tables, column layout, aggregations, filters; wpaexporter exports exactly the tables the profile contains, so build one profile interactively (File > Save Profile, or Quick save) and reuse it headlessly. Each column can have aggregation (Sum, Avg, Count, Max, Min, Unique Count, Weighted Avg), sort (Ctrl-click = absolute value) and format (ns/us/ms/s, hex/decimal, bytes/KB/MB/GB); the **Analysis Assistant** pane explains each graph/preset. WPA also supports multiple traces per session and recovering a profile after a crash.

**wpaexporter flags** (documented): `[-i] trace.etl -profile p.wpaProfile [-delimiter <char>] [-prefix <p>] [-outputfolder <dir>] [-range <start> <end>] [-marks <M1> <M2>] [-regionsxml <manifest>...] [-region <name>] [-symbols] [-tti]`. Range units: ns default, or `s`, `ms`, `us` (e.g. `-range 1s 2500ms`). `-marks` takes two named markers (`wpr -marker`/xperf `-m`). `-tti` processes traces with time inversions. `-symbols` is required for stack/module!function columns; without it they are raw. Output files are named from table + preset (plus optional prefix). **Batching:** `wpaexporter -exporterconfig cfg.json -outputfolder out` runs many profiles in one pass; the JSON (format seen in UIforETW's `CreateExporterConfig.py`) is `{"TraceNames":[{"Key":"trace1","Value":"C:\\t.etl"}],"Profiles":[{"Name":"C:\\p.wpaProfile","Traces":[{"Name":"trace1","TimeRange":{"Start":"1.2s","End":"3.4s"}}]}]}`. Get mark times with `xperf -i t.etl -a marks` (columns: Mark Type, TimeStamp in us, Label).

**Generic Events / Marks tables** — your TraceLogging/EventSource/manifest events appear in Generic Events (the table needs the provider manifest to decode payload fields; TraceLogging is self-describing). Marks table lists `wpr -marker`/`xperf -m` markers.

**TraceProcessor (.NET)** — what you use to script real analysis. Package `Microsoft.Windows.EventTracing.Processing.All` (v1.x, API frozen by semver since 1.0, e.g. 1.12/1.13) or the new `Microsoft.Windows.EventTracing` (2.0-preview, netstandard2.1+, builder API). Pattern: declare data first, process once, read results.
```cs
using var trace = TraceProcessor.Create(path);                 // v2: new TraceProcessorBuilder().WithSettings(new TraceProcessorSettings{AllowTimeInversion=true}).Build(path)
var sym = trace.UseSymbols(); var cpu = trace.UseCpuSamplingData();
trace.Process();                                                // one pass; only declared sources are decoded
sym.Result.LoadSymbolsForConsoleAsync(SymCachePath.Automatic, SymbolPath.Automatic).GetAwaiter().GetResult();
var pat = AnalyzerThreadStackPattern.Parse("myapp.dll!Parse");
foreach (var s in cpu.Result.Samples) if (s.Stack != null && s.Stack.Matches(pat)) { /* s.Weight, s.Process.CommandLine */ }
```
  Data sources (`trace.Use...`): CpuSamplingData, CpuSchedulingData (context switches/ready), DiskIOData, FileIOData, Processes, Threads, Stacks/StackEvents, GenericEvents, ClassicEvents, Marks, RegionsOfInterest, StackTags, Symbols, HeapSnapshots, PoolAllocations, HardFaults, Registry, Syscalls, MemoryUtilization, ProcessorFrequency/IdleStates/Throttling, PowerConfiguration, WindowInFocus, Services, ScheduledTasks, TraceStatistics, Metadata and more. Run as 64-bit; use PackageReference. v2 changes: process/thread IDs are `uint` (max = invalid), `Timestamp/Duration/TimeRange` replace TraceTimestamp/Duration/TimeRange, `ITraceTimestampContext` removed (use `ITraceMetadata.GetWallClock`), `UnparsedEventCallback` replaces `TraceEventCallback`. Samples: github.com/microsoft/eventtracing-processing-samples (CountProcesses, GetCpuSampleDuration, BootTimeDiff, CheckForAppCrash). A Python wrapper was not verified: from Python either shell out to a small .NET console app that prints JSON, or to `wpaexporter` CSVs.

**ETW MCP server (new, preview)** — `Microsoft.Windows.EventTracing.MCP` on NuGet: a local STDIO MCP server giving an LLM bounded, read-only tools over an ETL (process a trace, list data sources, query CPU, filter/aggregate, compare two traces, symbol-aware module!function, Critical Path Analysis, ROI scoring). Config (needs .NET 10 SDK for `dnx`):
```json
{"servers":{"ETW":{"type":"stdio","command":"dnx","args":["Microsoft.Windows.EventTracing.MCP","--yes"]}}}
```
  Add `"--source","https://api.nuget.org/v3/index.json"` to args if a private NuGet feed breaks `dnx` restore; run from a folder without an older `global.json`. A companion "WPA MCP" runs inside WPA (mentioned in the same announcement; details not verified). Treat output as evidence from TraceProcessor, not LLM inference; results go to whichever AI service your client uses.

## Reading the output
- Sampled CPU: `Weight`/count x interval = estimated CPU time; with a 1 ms interval and 8 cores a fully busy second is ~8000 samples. Idle process "Idle" samples are not work. Percentages are of the visible time range (zooming changes them).
- Exclusive vs inclusive: stack trees show inclusive on the node, exclusive on the leaf; "[Root]" frames with `KiDispatchInterrupt` in ReadyThreadStack = no readier thread.
- `Waits` includes voluntary waits (sleep, idle worker pools) that are not problems: only waits on the critical path of your activity matter. A thread parked in a pool waiting for work shows huge Waits and zero impact.
- `Ready` > a few ms repeatedly = CPU oversubscription or priority inversion, not slow code.

## Headless and agent use
```
wpaexporter -i t.etl -profile cpu.wpaProfile -symbols -outputfolder out -region "Checkout" -regionsxml r.xml
python -I -c "import csv,glob; f=glob.glob('out/*Stack*.csv')[0]; r=list(csv.DictReader(open(f))); print(f, list(r[0])); [print(x) for x in r[:20]]"
```
(File and column names follow the profile/preset, so list `out` first.) Keep profiles small (one table each) and pre-sort/aggregate in the profile; export per region to compare phases; never paste whole CSVs. For multiple traces or A/B, use TraceProcessor or the ETW MCP.

## Gotchas
- Raw hex stacks: forgot Load Symbols/`-symbols`, wrong `_NT_SYMBOL_PATH`, or PDBs not matching the binary build (check the Images table).
- wpaexporter cannot export comparative views; it works on a single trace + profile.
- Lost events (see `wpr.md`) show as gaps; analysis on such traces is unreliable.
- WPA symbol loading blocks on slow symbol servers; use a local SymCache and `srv*C:\symbols*URL` cache chaining.
- Time inversions in multi-session traces need `-tti` / `AllowTimeInversion`.

## Related
`wpr.md`/`xperf.md` (record), `perfview.md` (.NET/GC, can also open ETLs), `etw-basics.md` (markers, providers), `vs-profiler.md` (VS-solution workflows).
