# Windows

Deep dives (`tools/<slug>.md`): `wpr`, `wpa`, `xperf`, `perfview`, `uiforetw`, `etw-basics`, `vs-profiler`, `dotnet-diagnostics`, `benchmarkdotnet`.

ETW (Event Tracing for Windows) underlies every serious Windows profiler: CPU sampling with stacks, context switches with the readying thread, disk and file IO, DPC/ISR, GPU, heap. Collect with WPR, xperf or PerfView; analyze in WPA or PerfView. Recording needs an elevated prompt: ask the user.

## Record
- **WPR** (built into Windows 10+): `wpr -start CPU -start DiskIO -start FileIO -filemode`, run the flow, `wpr -stop C:\tmp\trace.etl`. Profiles: `GeneralProfile`, `CPU`, `DiskIO`, `FileIO`, `Heap` (`wpr -start Heap -heaptracingconfig` per process), `GPU`, `Power`. `wpr -cancel` if something goes wrong. The GUI (`wprui`) does the same.
- **UIforETW** (Bruce Dawson): one-button circular-buffer ETW recording; good for catching an intermittent hitch after it happens.
- **xperf** (Windows Performance Toolkit): `xperf -on PROC_THREAD+LOADER+PROFILE+CSWITCH+DISPATCHER -stackwalk Profile+CSwitch+ReadyThread`, then `xperf -d trace.etl`.
- **PerfView**: `PerfView /NoGui /AcceptEULA /MaxCollectSec:30 collect trace.etl.zip`. Best for .NET (GC, JIT, allocations, managed stacks) and works for native too.

## Analyze
- **WPA** (Windows Performance Analyzer): load symbols (`_NT_SYMBOL_PATH=srv*C:\symbols*https://msdl.microsoft.com/download/symbols` plus your PDB dir), then:
  - CPU Usage (Sampled): where CPU goes, by process/thread/stack.
  - CPU Usage (Precise): context switches; "Ready Thread Stack" shows who woke a waiting thread and "Waits" how long it waited. The off-CPU view.
  - Disk Usage / File IO: who reads and writes what, service times.
  - Generic Events: your own TraceLogging/EventSource markers as flow boundaries.
- Headless: `wpaexporter -i trace.etl -profile export.wpaProfile -outputfolder out` exports tables to CSV for scripts. Don't paste full exports into context.
- **PerfView** views: CPU Stacks (grouping and folding to collapse framework noise), GC Stats, GC Heap Alloc Stacks, Thread Time (with blocked time).

## Other tools
- **Visual Studio Profiler** (Performance Profiler, Alt+F2): CPU Usage, .NET Object Allocation, Memory Usage, Database, Events Viewer; easiest for code in a VS solution.
- **Superluminal**: commercial sampling profiler with excellent native/.NET UI.
- **samply** works on Windows (ETW-based) and opens in the Firefox Profiler: the simplest cross-platform option for native code.
- **Resource Monitor / Process Explorer**: quick per-process CPU, handles, IO, threads. Handle counts that only grow mean a leak.
- **Performance Monitor / `Get-Counter`**: `Get-Counter '\Process(app)\Private Bytes','\Process(app)\% Processor Time' -SampleInterval 1 -MaxSamples 60` for trends over time.
- **.NET**: `dotnet-counters`, `dotnet-trace`, BenchmarkDotNet (see native.md).

## Windows-specific traps
- Default timer resolution is ~15.6 ms: `Sleep(1)` and short timers sleep up to ~16 ms unless the process raises resolution (`timeBeginPeriod`, which costs power) or uses high-resolution waitable timers.
- Antivirus and Defender scanning inflate file IO and process start: note it in the contract, exclude the build dir only with the user's consent.
- Process creation is expensive compared to Linux; spawning helpers per tick shows up quickly.
- ETW sessions are a global, limited resource: name your session uniquely and stop it on every exit path.
