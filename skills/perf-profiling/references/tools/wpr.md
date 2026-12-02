# WPR (Windows Performance Recorder)
Command-line and GUI (`wprui.exe`) front end to ETW that starts/stops tracing sessions from declarative recording profiles (.wprp XML). Built into Windows 10/11 as `wpr.exe` (System32, needs elevation); the newest build, `wprui`, the XSD and the Kits docs ship in the Windows Performance Toolkit (Windows ADK / SDK). Free, closed source. Output is an .etl read by WPA, PerfView, xperf, TraceProcessor.
Checked against: docs as of Dec 2026 (the `wpr -?` reference page was last updated Aug 2022, covers WPT for Windows 11 / Server 2022; the 2022 additions merge/exportprofile/shutdown are included). No Windows host here, so flags are from the docs, not a local `--help`. Sources: https://learn.microsoft.com/en-us/windows-hardware/test/wpt/wpr-command-line-options, .../authoring-recording-profiles, .../1-collector-definitions, .../2-system-and-event-provider-definitions, .../3-profile-definitions, .../inheritance, .../strict-providers, .../logging-mode, .../recording-for-heap-analysis, .../wpr-how-to-topics, .../whats-new-in-the-windows-performance-toolkit

## How it works
- WPR is a session manager, not a collector. A profile names collectors (ETW sessions: one `SystemCollector` = the NT Kernel Logger / system logger, N `EventCollector`s, one `HeapEventCollector`) and providers (kernel keywords + stacks, user-mode providers by name or GUID + keywords + level). `wpr -start X` creates those sessions with the buffer sizes in the profile.
- **Memory mode (default)**: circular in-memory buffers; old events are overwritten, trace size is bounded, so you can start early and save after a hitch. **File mode (`-filemode`)**: sequential file, unbounded, grows until disk is full. Pick file mode only for short, predictable runs; WPA struggles with very large files.
- `-stop file.etl` flushes, merges the kernel and user session files, injects machine info/image IDs (needed for symbol decoding), and generates .NET ngen/embedded PDBs (slow; see `-skipPdbGen`).
- **Light vs Verbose** detail level is a property of the profile: Light = less overhead, timing-focused; Verbose = analysis-grade (more stacks/events). Default is Verbose unless the profile only defines Light.
- Sees: everything the enabled providers emit: sampled CPU (default 1 ms), context switches + readying thread, disk/file/registry/network IO, hard faults, heap, pool, power, GPU, user-mode ETW events. Does not see: inlined frames, JIT/managed frames without the .NET provider/rundown (stop generates symbols for ngen'd/R2R, JIT'd code needs the runtime provider), anything not enabled in the profile. Not a tracer of your own code unless the code emits ETW events.
- Overhead: CPU sampling profile alone is low; adding CSwitch + stacks, FileIO, heap tracing raises it a lot. Lost events (see `wpr -status`) mean the data is incomplete: reduce profiles, add buffers, use NonPagedMemory, `-recordtempto` on a fast disk.

## Use it for / not for
- Use: system-wide CPU/off-CPU/IO/memory/boot/power traces with no code change, intermittent hitches (memory mode, stop after the event), boot/shutdown/standby traces, native heap allocation analysis.
- Not for: continuous-in-production profiling (use a ring buffer + trigger), per-request .NET allocation detail (PerfView is better), cross-platform work.

## Setup and permissions
- Elevated prompt required. Only one WPR-started recording at a time per instance name; starting another prompts to stop the first (GUI) or errors (CLI). WPR can only report status of sessions that WPR started (not xperf/PerfView ones).
- ETW sessions are global and limited; a crashed script leaves a session running: `wpr -cancel`, or `wpr -status collectors -details`.
- Symbols for WPA are separate: set `_NT_SYMBOL_PATH`, WPR does not need them.

## Core usage
```
wpr -profiles                                  # list built-in profiles (add a .wprp path to list that file's)
wpr -start GeneralProfile -start CPU           # memory mode, verbose; up to 64 -start profiles
wpr -start CPU.light -filemode                 # <profile>.{light|verbose}; file mode
wpr -status collectors -details                # dropped events, buffers, enabled keywords/providers
wpr -marker "checkout-begin"                   # ETW marker visible in WPA Marks table / wpaexporter -marks
wpr -stop C:\tmp\t.etl "slow checkout" -skipPdbGen -compress   # description optional but recommended
wpr -cancel                                    # discard
```

## Lesser-known features
**Recording**
- **Custom profile from file**: `wpr -start myprofile.wprp!MyProfile.Verbose` (profile = `[file.wprp!]Name[.light|.verbose]`). Combine with built-ins in the same command: `wpr -start CPU -start my.wprp!Net`.
- **`-exportprofile`** — dump a built-in as a starting point: `wpr -exportprofile CPU+DiskIO cpu_disk.wprp -filemode` (profiles joined by `+`; add `-filemode` for the file variant). Then edit and re-run. `wpr -profiledetails CPU` prints collectors, buffer sizes and counts.
- **`-instancename <text>`** (last argument) — run several independent WPR sessions side by side (e.g. one per CI job). Every later `-status/-stop/-cancel` needs the same `-instancename` or WPR says "There are no trace profiles running" (error 0xc5583000).
- **`-recordtempto <dir>`** — put the temp ETLs on another (fast, non-system) drive; the main fix for lost events in file mode.
- **`-stop ... -skipPdbGen`** — skips ngen/embedded PDB generation for .NET modules; makes stop much faster, but managed stacks from precompiled code may stay unresolved. Managed symbol cache: `C:\ProgramData\WindowsPerformanceRecorder\NGenPdbs_Cache`; clear with `wpr -purgecache`.
- **`-stop -compress`** and **`wpr -merge a.etl b.etl out.etl [-compress] [-supresspii] [-mergeonly|-injectonly]`** — merge unmerged ETLs (like xperf -merge); `-supresspii` strips PII; `-injectonly` writes only machine/image-ID events (re-inject into an ETL captured elsewhere). Ctrl+C cancels a save in progress (WPT 2022).
- **`-marker <text> [-flush]`** — fire a marker into the system session; `-flush` also flushes the working set (for memory-footprint profiles). `-markerflush` is obsolete.
- **`-flush`** — flush sessions to disk without stopping.
- **`-capturestateondemand`** — snapshots state of providers configured with `<CaptureStateOnDemand>` in the profile while recording (e.g. Win32k provider state).

**Sampling interval and PMU counters** (hardware counter profiling; Windows 11 for `-pmcsessions`)
- `wpr -profint` shows the sampled-profile interval (units 100 ns; default 10000 = 1 ms). `wpr -setprofint 1221..10000000` sets it (0.12 ms to 1 s); `wpr -setprofint 100000` = 10 ms. Reset: `wpr -resetprofint [source]` (omit the name to reset all sources). Treat it as machine-wide and reset it afterwards.
- `wpr -pmcsources` lists PMU events with default/min/max interval counts (Timer, TotalIssues, BranchMispredictions, CacheMisses, LLCMisses, InstructionRetired, UnhaltedCoreCycles ... which ones exist depends on CPU/HAL). `wpr -setprofint LLCMisses 65536` makes sampling fire on N events of that source instead of on time; `wpr -pmcsessions` lists sessions using counters. Use with a profile whose SampledProfile source is that counter.

**Heap, pool, memory**
- **Native heap trace** (per process): `wpr -heaptracingconfig app.exe enable` (writes IFEO `TracingFlags=1` under `HKLM\...\Image File Execution Options\app.exe`; applies to new instances), `wpr -start Heap -filemode`, run, `wpr -stop h.etl`, then **always** `wpr -heaptracingconfig app.exe disable` (it taxes the process). Omit enable/disable to query. Store apps: pass `<process> <package full name> <package-relative app ID>` (full name, not family name).
- **Heap snapshots**: `wpr -snapshotconfig heap -name app.exe enable` (all new instances; or `-pid N`, immediate and lifetime-of-process; use the image name if bitness differs from the OS), then `wpr -singlesnapshot heap <pid>` for one on-demand snapshot or `wpr -enableperiodicsnapshot heap <seconds>=5+ <pid1> [..up to 8]` / `wpr -disableperiodicsnapshot heap`. Snapshots show live heap contents (leak hunting) vs. the alloc/free event stream of `Heap`. Disable config afterwards.
- Other resource profiles: pool, VirtualAlloc, ResidentSet, Handle, Registry, Network I/O (`wpr -profiles` for exact names).

**Boot / on-off**
- **Boot trace**: `wpr -boottrace -addboot GeneralProfile -addboot CPU -filemode` writes AutoLogger/GlobalLogger registry entries; nothing records until the next boot. After boot: `wpr -boottrace -stopboot boot.etl "slow boot"`; `-cancelboot` removes the config. Same options as `-start`.
- **On/Off transitions**: `wpr -start GeneralProfile -onoffscenario Boot|FastStartup|Shutdown|RebootCycle|Standby|Hibernate -onoffresultspath C:\tr -onoffproblemdescription "..." -numiterations 3`. On/off recordings are file mode only. `wpr -profiledetails <p> -onoffscenario Boot` shows what will be enabled.
- **`-start ... -shutdown [KSR]`** — persist the session over a reboot (file mode) or over a kernel soft restart (KSR, memory mode); call `-stop` after the next boot to merge.

**Diagnostics**
- `wpr -providers` lists every registered/known ETW provider (names usable in .wprp). `wpr -log enabled|disabled|remove` writes WPR's own debug log to the Event Log (use when a start fails). `wpr -disablepagingexecutive on|off` (only matters for stack walking on Win7 x64 and earlier).
- `wpr -help start|stop|status|profiles|providers|tracing|boottrace|heap|hardwarecounter|advanced` has per-topic detail; `-help advanced` covers `-instancename`, `-container`.

**Authoring .wprp (the real power)**
- Skeleton order is enforced: collectors, then SystemProvider, EventProvider, HeapEventProvider, then Profiles. Validate with `WPRControlProfiles.xsd` (in the WPT install dir, add in Visual Studio -> XML -> Schemas) or by adding the file in the GUI (which validates).
- Profile `Id` must be `<Name>.<Detail>.<Mode>` (e.g. `MyProf.Verbose.Memory`); every .wprp needs both File and Memory versions of each profile; all profiles in a file share one `Name`.
- Sketch:
```xml
<WindowsPerformanceRecorder Version="1.0"><Profiles>
 <SystemCollector Id="SC" Name="NT Kernel Logger">
  <BufferSize Value="1024"/>
  <Buffers Value="3" PercentageOfTotalMemory="true"/>
 </SystemCollector>
 <EventCollector Id="EC" Name="My Collector">
  <BufferSize Value="128"/>
  <Buffers Value="64"/>
 </EventCollector>
 <SystemProvider Id="SP">
  <Keywords>
   <Keyword Value="ProcessThread"/><Keyword Value="Loader"/>
   <Keyword Value="SampledProfile"/><Keyword Value="CSwitch"/><Keyword Value="ReadyThread"/>
  </Keywords>
  <Stacks><Stack Value="SampledProfile"/><Stack Value="CSwitch"/><Stack Value="ReadyThread"/></Stacks>
 </SystemProvider>
 <EventProvider Id="EP" Name="MyCompany-MyApp" Level="5" Stack="false" NonPagedMemory="true" Strict="true">
  <Keywords><Keyword Value="0x3"/></Keywords>
 </EventProvider>
 <Profile Id="Mine.Verbose.File" Name="Mine" DetailLevel="Verbose" LoggingMode="File" Description="d">
  <Collectors>
   <SystemCollectorId Value="SC"><SystemProviderId Value="SP"/></SystemCollectorId>
   <EventCollectorId Value="EC"><EventProviderId Value="EP"/></EventCollectorId>
  </Collectors>
 </Profile>
 <Profile Id="Mine.Verbose.Memory" Base="Mine.Verbose.File" Name="Mine"
          DetailLevel="Verbose" LoggingMode="Memory" Description="d"/>
</Profiles></WindowsPerformanceRecorder>
```
- **System keywords** (documented list): CompactCSwitch (with CSwitch: much smaller, differentially compressed), CSwitch, ReadyThread, SampledProfile, ProcessThread, Loader, DiskIO, FileIO, FileIOInit, Filename, HardFaults, AllFaults, DPC, Interrupt, Memory, MemoryInfo, Pool, Registry, SystemCall, Power, IdleStates, Timer, ThreadPriority, KernelQueue, SpinLock, SplitIO, VirtualAllocation, FootPrint, Drivers, CpuConfig. **Stacks**: CSwitch, ReadyThread, SampledProfile, FileCreate/FileRead/FileWrite..., DiskReadInit, HardFault, PagefaultDemandZero..., HeapAllocation, PoolAllocation, ProcessCreate, ThreadCreate, ImageLoad, Registry*, Alpc*, Kernel* sync ops (a call stack at every one of those events). `<PoolTags><PoolTag Value="a*"/>` filters pool tags (stack events cost; pick deliberately).
- **Event provider attributes**: `Name` is a registered name or GUID (or special `PerfTrack`/`DotNetProvider`); `Stack`, `Level` (default 0xFF), `NonPagedMemory` (some providers, e.g. Win32k, require it), `CaptureStateOnly`, `SID`, `TSID`; no keywords = 0xFFFFFFFFFFFFFFFF.
- **`Strict="true"`** on a provider (or Keyword) rolls the whole start back if it cannot start (default false: starts what it can, which silently drops a provider). Use for CI.
- **Inheritance**: `Base="OtherId"` plus `Operation="Set|Add"` (default Set) on child lists lets you add a keyword to a built-in without copying it. Derive collectors from collectors or profiles from profiles only; never mix (undefined precedence). Reuse WPR's session names or base profiles, else the same provider can be enabled twice.
- **Buffers**: `Buffers Value=.. PercentageOfTotalMemory="true"`. Defaults 64 buffers x 128 KB. Guidance from docs: memory mode 1-5% (up to 10%) of RAM; file mode 10-50 MB; stack-heavy profiles need more; no min/max range (fixed count only).

## Reading the output
`wpr -status` prints "Dropped event : 0" and "Logging mode"; non-zero dropped events invalidate quantitative analysis. `-status collectors -details` lists buffer size/events lost per collector plus the enabled system keywords, stack types and providers (check that your keyword is really on). The ETL is analyzed in WPA/PerfView/xperf; see `wpa.md`.

## Headless and agent use
- Entire flow scriptable: `wpr -start X -filemode` / run workload / `wpr -stop out.etl "desc" -skipPdbGen`. Wrap in try/finally with `wpr -cancel` so a failed run never leaves a session (a leaked session breaks the next run). Add `-instancename ci-<job>` for parallel jobs.
- Query the result without opening WPA: `wpaexporter` (CSV), TraceProcessor, ETW MCP (see `wpa.md`); never dump the ETL or full CSVs into context.
- Markers from the harness: `wpr -marker "phase:warm"` then `wpaexporter -marks`/`tracerpt`-style slicing aligns analysis with your workload phases.

## Gotchas
- Default memory mode drops old data silently when the buffer wraps; stop soon after the event.
- Starting while another tool owns the NT Kernel Logger (xperf, PerfView, UIforETW) conflicts: only one kernel session exists. `xperf -stop` / `logman stop "NT Kernel Logger" -ets` clears it.
- Forgetting `wpr -heaptracingconfig ... disable` leaves heap tracing on in every future start of that process.
- `-instancename` must be last and repeated on every command.
- `-setprofint` is machine-wide (assume it affects other tools) until `-resetprofint`.
- `.NET` stacks unresolved: stop used `-skipPdbGen`, or process exited before stop without NGen rundown.
- Profiles with only File or only Memory variant, or non-matching `Name`, fail validation.
- The Kernel Trace Control API (old xperf profile format) is obsolete; use .wprp.

## Related
`wpa.md` (analysis), `xperf.md` (lower-level control, boot flags, private loggers), `etw-basics.md` (providers, sessions, limits), `perfview.md` (.NET/GC), `uiforetw.md` (circular-buffer GUI built on the same ETW).
