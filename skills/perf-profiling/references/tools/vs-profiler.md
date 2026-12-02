# Visual Studio Performance Profiler and VSDiagnostics.exe
The Visual Studio (VS) Performance Profiler (Debug > Performance Profiler, `Alt+F2`) is a GUI front end over the Diagnostics Hub: collection agents (CPU sampling via ETW, .NET allocation, counters, instrumentation, memory snapshots, database, file I/O, GPU) write a `.diagsession` file that VS renders with source-linked call trees, flame graphs and insights. `VSDiagnostics.exe` is the command-line collector from the same stack: it attaches or launches, records to `.diagsession`, and you open the file in VS (or PerfView, which can read `.diagsession` resources). Best for .NET and C++ developers already in VS who want source navigation; the CLI makes collection scriptable on machines without VS.
Checked against: Microsoft Learn Visual Studio profiling docs (VS 2022 17.x and the current "Visual Studio" moniker whose install path is `...\18\...`), Dec 2026. Not run locally (no Windows host; the Windows VM here was powered off and was left alone), so every command below comes from the docs. Sources: https://learn.microsoft.com/en-us/visualstudio/profiling/{profile-apps-from-command-line,cpu-usage,cpu-insights,instrumentation,vsinstr,instrument-native-component-and-collect-timing-data,choose-performance-tool,optimize-profiler-settings,use-multiple-profiler-tools-simultaneously,dotnet-alloc-tool,dotnet-counters-tool,events-viewer,analyze-database,memory-usage-without-debugging2,running-profiling-tools-with-or-without-the-debugger,troubleshoot-profiler-errors}.

## How it works
- Each tool is a **collection agent** (a DLL + COM CLSID) hosted by the Diagnostics Hub. Starting a session attaches the hub plus the chosen agents to a process; data is buffered in a scratch directory (default your temp dir) until you stop, then exported to a `.diagsession` and analysed.
- CPU Usage is a sampling profiler built on ETW: it reports CPU computation time, not wall-clock. **Instrumentation** (VS 2022 17.5+ for .NET, 17.6 Preview 2+ for C/C++) is dynamic probing: exact call counts and wall-clock time, so blocked time (locks, waits) shows up. Both give Total and Self columns, Caller/Callee, Call Tree, Modules, Functions and Flame graph views; double-click a function to see source with per-line time.
- External code (framework/system) is collapsed into `[External Code]` frames unless "Show Just My Code" is off; async methods appear as compiler state-machine children of `[External Code]`. Instrumentation (17.13 Preview 2+) stitches .NET async calls into one stack (`[Async Call]`, toggle **Stitch Async Stacks**, on by default).
- Tool matrix (docs): CPU Usage, Memory Usage, Instrumentation, File I/O, PerfTips, Events viewer for .NET, C/C++, UWP and ASP.NET; .NET Object Allocation and .NET Async for .NET/UWP/ASP.NET (not C++); .NET Counters and Database for .NET Core/5+ only; GPU Usage for Direct3D (not ASP.NET); Application Timeline for XAML. On Linux/WSL targets: CPU Usage, .NET Object Allocation, .NET Async, .NET Counters, BenchmarkDotNet, Events Viewer, Database.
- Multiple tools can run in one session (Flexible tab) and time filters apply across tools; some tools (e.g. .NET Object Allocation, per the docs because of overhead) cannot run with others and sit on the Standalone tab; if a tool is greyed out, clear the other checkboxes.

## Use it for / not for
- Use for: finding hot paths in your own .NET/C++ code with source navigation, instrumentation call counts, .NET allocation and GC (Collection view with pause duration, LOH/POH size), `.NET Counters` and `System.Diagnostics.Metrics` live charts, EF Core/ADO.NET query timing, GPU-bound vs CPU-bound checks, Events viewer for custom ETW events.
- Not for: system-wide, kernel-level, wait-chain/scheduler analysis (use WPR + WPA, `wpa.md`), cross-platform native on Linux/macOS (use `perf.md`, `samply.md`), unattended production traces on servers without VS (use VSDiagnostics.exe from Remote Tools, or `dotnet-trace`/`dotnet-monitor` and open the result in VS: the CPU Usage tool can open traces from those).
- Release builds give the most accurate numbers; the debugger distorts timing (intercepts exceptions and module loads). Debug-mode Diagnostic Tools window only shows events, process memory, CPU and counters.

## Setup and permissions
- CLI location: `<Visual Studio installation folder>\<2022 or 18>\<SKU>\Team Tools\DiagnosticsHub\Collector\` (docs example: Enterprise). On a machine without VS install **Remote Tools for Visual Studio** (version must match your VS); the agent is then in `Program Files\Microsoft Visual Studio 17.0\Team Tools\DiagnosticsHub\Collector\`. Use a Developer Command Prompt or add the folder to `PATH`.
- Elevated command prompt required to profile apps that need elevation. ETW-based tools need admin or equivalent rights.
- Remote profiling from the VS GUI is separate; for CLI remote use, run `VSDiagnostics.exe` on the remote machine itself. Run the target app directly on the device, not through Remote Desktop, for representative data.
- Symbols: the profiler loads symbols for every module in the report regardless of the "automatic symbol loading" preference; symbol servers or `_NT_SYMBOL_PATH` make analysis slower. Turn symbol servers off and clear the cache if analysis crawls. Source info needs the same PDBs as at collection time.
- Keep traces under about five minutes; use **Start with collection paused** + Record to capture only the scenario.

## Core usage
GUI: set Release, `Alt+F2`, pick tools, **Start**, run the scenario, **Stop Collection**. `Alt+F2` after the first run relaunches with the previous settings. Save the report to reopen from Recently Opened Sessions.

CLI (all documented forms):
```
cd "<VS>\Team Tools\DiagnosticsHub\Collector"
VSDiagnostics.exe start <id> /attach:<pid>     /loadConfig:AgentConfigs\CPUUsageLow.json
VSDiagnostics.exe start <id> /launch:<exe>     /loadConfig:AgentConfigs\CPUUsageBase.json
VSDiagnostics.exe stop  <id> /output:C:\out\run.diagsession
```
- `<id>`: session number 1-255 (lets you run several sessions). `/attach:<pid>` or `/launch:<exe>`; `/loadConfig:<json>` selects the agent. All tools support `launch`; some do not support `attach` (Instrumentation, .NET Object Allocation).
- Agent configs ship in `...\DiagnosticsHub\Collector\AgentConfigs\`. CpuUsage Base/High/Low and DotNetObjectAlloc Base/Low map to the CPU Usage and .NET Object Allocation tools; Base/Low/High is the sampling rate (Low = 100 samples/s, High = 4000 samples/s). `PerfInstrumentation.json` is the instrumentation agent. A config is a JSON file naming at least the agent DLL and its COM CLSID, plus properly escaped agent options.
- Output opens in VS via File > Open, or in PerfView (supports `.diagsession` containing `.gcDump`, `.dmp` and Diagnostics Hub `.etl` resources).
- Native instrumentation from the CLI:
```
VSInstr /d:new ModuleToProfile.dll [/ExcludeSmallFuncs]
VSDiagnostics start 1 /launch:ModuleHost.exe /loadConfig:AgentConfigs\PerfInstrumentation.json
```
(`/d:new` is default from VS 17.11 Preview 3.) The instrumented binary writes timing to `.diagsession` when run.

## Lesser-known features
- **Run it without VS**: copy the Remote Tools, run `VSDiagnostics.exe` on the target (including servers and containers where installing VS is not allowed), copy the `.diagsession` back. This is the supported scripted path.
- **Low-overhead sampling rate presets**: `CPUUsageLow.json` (100/s) for production-like load, `High` (4000/s) for short spikes. The GUI exposes the same under the tool's gear icon; for the allocation tool the gear sets its sampling rate (lower it if the app slows).
- **CPU Usage collect-call-counts (.NET)** (gear icon): adds a Call count column to Functions view; only when the process is launched under the profiler (attach not supported).
- **Multi-process CPU Usage** (17.13+): "Collect data from multiple processes" in the CPU Usage settings; the timeline stacks per-process areas and a dropdown filters reports to selected processes. Useful for .NET Aspire style apps.
- **VSInstr control and marks** (native): `Include:`/`Exclude:` function specs, `DumpFuncs` (list functions, no instrumentation), `ExcludeSmallFuncs`, `Coverage`, `Mark:{Before|After|Top|Bottom},funcname,markid` (report range delimiters), `Start:`/`Suspend:`/`StartOnly:`/`StopOnly:`/`SuspendOnly:`/`ResumeOnly:` with `Control:{Thread|Process|Global}` to limit collection to a function. `OutputPath:` leaves the original untouched; without it the original is renamed with `Orig`. `@file` response files supported.
- **Hot Path and Insights**: the summary page's Top Insights flag patterns such as inefficient string concatenation and link to docs; **Expand Hot Path/Show Hot Path** walks the heaviest call path in Call Tree. Copilot "Ask Copilot" can explain hot paths if enabled.
- **Custom ETW events in the Events Viewer**: Events Viewer gear icon > Additional Providers: for native providers set the **Provider GUID**; for EventSource/managed use the **Provider Name** (converted to a GUID, same `*Name` hashing as `etw-basics.md`). Viewer shows 20,000 events at a time; Additional Properties pane shows payload and stacks when available.
- **Time filtering across tools**: select a range in one tool's graph (e.g. a CPU spike) and the other tools (Database query table, Events viewer) filter to it. For Database: sort by Duration, right-click > Go To Source File.
- **Collection scratch directory**: Diagnostic Tools window > Select Tools > Settings > General > Scratch Directory; move to a fast disk if you see dropped events or slow stop.
- **Allocation views**: Allocation (by type), Call Tree, Functions, Collection (GC id, generation, type, reason, Pause Duration, LOH/POH size, finalizable survivors, pinned objects, collected vs survived). Hidden columns Bytes and Average Size via right-click.
- **Diagnostics Hub logging** (for support): set `HKLM\Software\Microsoft\VisualStudio\DiagnosticsHub` values `LogLevel`=`All` and `LogDirectory` (REG_SZ, 32-bit registry view `/reg:32`), reproduce, collect, then delete the values.

## Reading the output
- Start at the summary: timeline graph, Top Insights, Top Functions (Total vs Self CPU), Hot Path. Open details for Caller/Callee, Call Tree, Modules, Functions, Flame graph. Sort by Total to find paths, by Self to find the function itself.
- CPU Usage Total CPU is time in a function plus callees in the selected range; the timeline's CPU Utilization compares to all available CPU, a different measure.
- Instrumentation numbers are wall clock and call counts: not comparable with CPU Usage self time.
- A "diagnostic events dropped" warning means the report may be inaccurate: reduce sampling rate, close disk/CPU-hungry programs, or move the scratch directory.

## Headless and agent use
- Only the VSDiagnostics.exe CLI is scriptable; the GUI is not. Wrap `start`/`stop` around a workload and pick a unique numeric id; always `stop` in a finally block so ETW resources are released.
- The `.diagsession` format is consumed by VS (and PerfView for contained resources). No documented text/CSV export was found: to get machine-readable output prefer `dotnet-trace`/`dotnet-counters` (`dotnet-diagnostics.md`) or WPR/xperf + `wpaexporter` (`wpa.md`).
- Other `VSDiagnostics.exe` subcommands or switches beyond `start`, `stop`, `/attach`, `/launch`, `/loadConfig`, `/output` were not verified; run `VSDiagnostics.exe` with no arguments or `/?` on the target for the list of your version.

## Gotchas
- `ETW resources have been exhausted`: the 64-session cap is hit; stop other tools or raise `EtwMaxLoggers` (see `etw-basics.md`).
- CPU Usage does not work in Windows ARM64 VMs (ETW sampling unsupported): use bare-metal ARM64 or the Instrumentation tool.
- Memory Usage cannot enumerate objects with Server GC on .NET 7 and .NET runtime 8.0.0-8.0.1 (ASP.NET Core defaults to Server GC): disable Server GC for the snapshot or use another runtime.
- `There is no data in the current set of filters`: clear the time selection, enable all threads, enable **Show Native Code** for native apps; traces under a second are often empty.
- `Source information not available`: PDBs changed since collection; re-collect after rebuilding.
- `Could not create a manifest file for this diagsession` (memory data processing failure): enable Hub logging as above and report it.
- CMake projects: for Instrumentation and GPU Usage set the startup target to Executable.
- Heavy tools perturb the app (allocation tracking, instrumentation): lower sample rate, use ExcludeSmallFuncs, profile a shorter window.
- Always profile Release builds; compare runs on the same machine and power state (see timer notes in `etw-basics.md`).

## Related
`dotnet-diagnostics.md` (dotnet-trace/counters/monitor), `benchmarkdotnet.md` (VS can visualise BenchmarkDotNet diagnoser data), `wpr.md`/`wpa.md`/`etw-basics.md` (the ETW layer underneath), `perfview.md` (reads `.diagsession` resources, GC analysis), `flamegraphs.md`.
