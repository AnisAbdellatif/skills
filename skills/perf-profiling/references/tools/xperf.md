# xperf (and tracelog / tracerpt)
`xperf.exe` is the original Windows Performance Toolkit command-line ETW controller plus text-report generator. It both starts/stops kernel and user ETW sessions and runs "actions" over an ETL to produce text reports. It ships with the WPT (Windows ADK/SDK) next to `wpr.exe`/`wpa.exe`; WPR is now the preferred recorder and WPA the preferred viewer, but xperf is still the most direct way to control the NT Kernel Logger, private loggers, flags WPR profiles do not expose, and scripted text dumps. `tracelog.exe` (WDK/SDK) and `tracerpt.exe`/`logman.exe` (built into Windows) are the other command-line ETW tools. Free, closed source, Windows only, elevated prompt required.
Checked against: Microsoft Learn WPT xperf reference as of Dec 2026 (not run locally, no Windows host; `xperf -help <topic>` on the target is authoritative for your build). Sources: https://learn.microsoft.com/en-us/windows-hardware/test/wpt/{start,stop,merge,stackwalk,providers-wpa,symbols,mark,xperf-actions,dumper,stack,cswitch,cpudisk,tracestats,using-xperf-profiles}, https://learn.microsoft.com/en-us/previous-versions/windows/desktop/xperf/wpa-providers, https://learn.microsoft.com/en-us/windows-hardware/drivers/devtest/{tracelog,tracelog-command-syntax,nt-kernel-logger-trace-session}

## How it works
- There is exactly one NT Kernel Logger session system-wide. `xperf -on <flags|groups>` configures it (kernel flags are bit masks in `EVENT_TRACE_PROPERTIES.EnableFlags`); `-start <Name> -on Provider:Flags:Level` creates a user-mode session for ordinary providers. `-stackwalk` makes the kernel capture a call stack at selected kernel events (the ETW stackwalk mechanism): `Profile` = CPU sampling stacks, `CSwitch`/`ReadyThread` = off-CPU analysis.
- Output: kernel and user sessions write separate ETLs; `xperf -d merged.etl` (or `-stop ... merged.etl`, `-merge a.etl b.etl merged.etl`) stops them and merges, adding image identification and manifest info required for safe symbol decoding. Always do this on the machine that recorded the trace (needed for symbols/PDB matching).
- Sees: kernel events (process/thread, image load, CSwitch, SampledProfile at default 1 ms, DPC/ISR, disk/file/registry, hard faults, pool/heap with extra flags), user providers by name/GUID, and stacks for those. Does not see inlined frames or JIT'd frames without runtime providers.
- Overhead scales with flags and stackwalks: PROC_THREAD+LOADER+PROFILE is light; CSwitch+ReadyThread stacks plus FILE_IO are heavy and can overflow buffers (events lost).

## Use it for / not for
- Use: scripted, minimal kernel traces; boot traces; heap/critsec private traces; text reports on a server with no GUI; kernel flags/stacks not in a WPR built-in; quick `-a dumper` extraction.
- Not for: ad-hoc GUI-less analysis of big traces beyond what actions give (use wpaexporter/TraceProcessor, see `wpa.md`); circular memory capture with profile-defined buffer budgets (WPR memory mode is simpler); managed code (PerfView).

## Setup and permissions
- Run elevated. Only one kernel logger: WPR/PerfView/UIforETW/an old xperf session may already own it. Clear with `xperf -stop` (kernel logger) or `xperf -stopall`; or `logman query -ets` to see sessions.
- Symbols for decoding: `xperf -i t.etl -symbols` (see below) with `_NT_SYMBOL_PATH` and `_NT_SYMCACHE_PATH` set.

## Core usage
```
xperf -on PROC_THREAD+LOADER+PROFILE+CSWITCH+DISPATCHER -stackwalk Profile+CSwitch+ReadyThread -f kernel.etl
xperf -d trace.etl                              # stop kernel logger (and any stopped user sessions) and merge
xperf -start U -on MyProvider:0xFF:5 -f user.etl   # user-mode session named U (Provider[:Flags[:Level]])
xperf -stop U -d merged.etl                     # stop user session U and the kernel logger, merge
xperf -i trace.etl -o out.txt -a dumper         # text dump of every event
xperf -i trace.etl -o out.txt -a cswitch -process   # CPU use per process from context switches
xperf -providers KF   /   -providers KG         # list kernel flags / groups
```

## Lesser-known features
**Flags, groups, stacks**
- **Kernel groups** are named flag sets: `xperf -on DiagEasy` = PROC_THREAD, LOADER, DISK_IO, HARD_FAULTS, DPC, INTERRUPT, CSWITCH, PERF_COUNTER. Flags/groups are case-insensitive, joined by `+`; mixed use is the union: `-on DiagEasy+FILE_IO_INIT+REGISTRY`. List with `-providers KF`, `-providers KG`, or `-providers I R K` for installed/registered/kernel providers; `logman query providers` lists user providers.
- **`-stackwalk`** accepts names (`ThreadCreate+ProcessCreate`), repeated options, an `@file` of names (empty lines, `!` comments), or raw `0xmmnn` (event group mm, type nn) for flags with no name. Documented names include Profile, CSwitch, ReadyThread, ThreadCreate/Delete, ProcessCreate/Delete, ImageLoad/Unload, FileCreate/Read/Write/..., DiskReadInit/WriteInit/FlushInit, HardFault, Pagefault* variants, HeapAlloc/Create/Free/Realloc, PoolAlloc/Free, Alpc*, Cc* (cache manager), Kernel*/ExecutiveResource/CritSecCollision (lock contention), ThreadPool* (callback enqueue/start/stop), Registry*, ProfileSetInterval. Stack events are the cost driver: choose them deliberately.
- **`-setprofint <n> [cached]`** — sampled-profile interval in 100 ns units, range 1221..10000000, default 10000 (1 ms); `cached` re-applies it to every new kernel logger that has sampling. `-setprofint` without `-start` just sets it. Higher frequency = more samples per second and more overhead.
- **`-pooltag P1+P2+..`** — up to four pool-tag filters with `?` and `*` wildcards (with Pool flags): narrow pool allocation tracing to a driver.
- **`-seteresourcesample`** and **`-setspinlocksample`** (64-bit Win7+) — sampling rates for ERESOURCE release/contention and spinlock spin/acquire/contention, to keep lock-contention tracing affordable.
- **`-boottrace <flags|groups|off>`** — kernel trace from early boot (use `-f` for a file other than \Perf.etl); `-boottrace off` turns it off. WPR's `-boottrace -addboot` is the profile-based equivalent.

**Buffering / file modes**
- Size and count: `-buffersize <KB 4..1024, default 64> -minbuffers <default 64> -maxbuffers <default 320>`, `-maxfile <MB>`, `-flushtimer <s>`. Bigger buffers = fewer lost events and better disk IO; too small = lost events.
- **`-filemode Sequential|Circular|Append|NewFile`** (default Sequential); circular gives a bounded ring on disk. **`-buffering`** keeps the trace only in memory (a memory ring): nothing is saved on `-stop`; you must `xperf -flush <logger>` (kernel logger: `-flush`) and then stop. Typical "catch the hitch" use: start buffering, on the event do `-flush`/`-capturestate` then `-stop -d`.
- **`-capturestate <Logger> <flags>`** — capture provider state (rundown) into a buffering session before stop. **`-clocktype Cycle|PerfCounter|SystemTime`** (default PerfCounter): `SystemTime` correlates with wall-clock logs; `Cycle` uses CPU cycle counter timestamps.
- **`-update`** — change flags/level of a running logger without restarting. **`-realtime`** enables real-time delivery to a consumer.
- **`-m "text"`** — drop a mark into the running trace (visible in WPA Marks / `wpaexporter -marks` / `-a cpudisk -marks`).

**Private-process loggers**
- `-pids <pid...>` / **`-pidnewprocess "<cmdline>"`** (+ `-waitfornewprocess`) with **`-heap`** or **`-critsec`** trace heap or critical-section activity in specific processes (one of heap/critsec at a time; mutually exclusive): e.g. `xperf -start HeapSession -heap -pids 1234 -f heap.etl` then `xperf -stop -heap` (confirm exact form with `xperf -help start` / `-help stop`; `-stop` takes `-heap`/`-critsec`). Same idea as WPR's `-heaptracingconfig` but process-scoped.

**Profiles** (`-start perf!GeneralProfiles.InSequentialFile`) — xperf can run the same recording-profile model as WPR: `xperf -profiles perf!FileIOProfiles.InBuffer` describes a profile, `-profileloggers` shows status, `-stop <profile> merged.etl`, `-cancel <profile> [NoDelete]`, and options such as `-MaxBuffers 256` override per-session values. Ordinary users do better with WPR for this; use it when a script already speaks xperf.

**Actions** (`xperf -i in.etl -o out.txt -a <action> [options]`; time args are microseconds)
- `dumper [-range T1 T2] [-stacktimeshifting] [-exc_dpcisr] [-provider GUID...] [-add_rawdata] [-add_inline]` — full text dump; `-provider` narrows to your own provider GUIDs; `-stacktimeshifting` glues user+kernel stack fragments after the trigger event.
- `stack [-butterfly [n]] [-range] [-export <fmt>] [-pid N] [-tid N] [-process RegEx] [-symbol RegEx] [-event RegEx]` — stack summary with a caller/callee **butterfly** view and ATL-regex filters (needs symbols).
- `cswitch [-avail [n]] [-util [n]] [-process] [-thread] [-exc_dpcisr]` — CPU availability/utilisation per interval, or per process/thread from context switches. `cpudisk [-thread] [-pids ..] [-exes ..] [-marks ..] [-times T1 T2]` — CPU and disk per process, sliced by marks.
- `process [-thread|-image|-vm|-tree] [-withsids] [-withcmdline]`, `registry [-counts n|-tree]`, `diskio [-summary|-counts|-detail|-overlap|-util n]`, `hardfault [-file] [-bytes]`, `dpcisr [-dpc|-isr] [-summary] [-interval n] [-bucket n]`, `tracestats [-timespan [actual]] [-detail [stack]] [-timezone utc|local]` (what providers/events/lost events are in the file), `bootprefetch` (On/Off traces).
- **`-symbols [cacheonly] [verbose]`** — enable symbol decoding for actions (`xperf -i t.etl -o r.txt -symbols verbose -a stack -butterfly`); `cacheonly` speeds traces with many images lacking PDBs after the useful PDBs have been transcoded. Requires the kernel trace to have PROC_THREAD+LOADER and to have been merged on the recording machine.

**tracelog.exe** (WDK/SDK; elevated or Performance Log Users) — full ETW controller: `tracelog -start <Name> -f out.etl -guid #<GUID> -level 5 -matchanykw 0x3 [-b <KB> -min N -max N] [-cir <MB>|-seq <MB>|-newfile <MB> (log name needs %d)] [-rt] [-buffering]`, `-flush`, `-stop`, `-enumguid` (providers enabled in a session), `-l` (list sessions), kernel: `tracelog -start "NT Kernel Logger" -f k.etl -eflag <flags> -stackwalk <events>`; `-eflag Help` lists kernel events; filters `-EventIdFilter -in|-out n id...`, `-PidFilter`, `-StackWalkFilter`; `-heap`/`-critsec` with `-pids`. Flags are superseded by keywords (`-matchanykw`) except for WPP.

**tracerpt.exe / logman.exe** (built in) — `tracerpt trace.etl -o out.csv -of CSV -summary sum.txt -report rep.html` and `logman query -ets` / `logman stop <name> -ets` for inspection and cleanup (see `etw-basics.md`).

## Reading the output
- Text actions print per-process/thread aggregates with microsecond times; `cswitch` "CPU Availability" is time a CPU was usable, "Utilization" busy time. `stack` shows inclusive/exclusive hit counts. Counts of samples times the interval (1 ms default) approximate CPU time. A kernel trace with no `-stackwalk` has no call stacks in any view.
- `tracestats -detail` is the first check for "which providers and event IDs does this file contain, and were events lost".

## Headless and agent use
```
xperf -i t.etl -o stats.txt -a tracestats -detail
xperf -i t.etl -o cs.txt -a cswitch -process -thread
xperf -i t.etl -o d.txt -a dumper -provider {GUID1} {GUID2}        # only your provider
head -40 cs.txt; grep -c . d.txt; grep "MyEvent" d.txt | head
```
Prefer filtering at the source (`-provider`, `-pid`, `-range`, `-process RegEx`) over dumping everything; for repeatable numeric analysis use `wpaexporter` or TraceProcessor.

## Gotchas
- `-stop` on a `-buffering` trace saves nothing; `-flush` first.
- Kernel flags are case-insensitive but kernel logger is global: another tool's session makes `-on` fail (stop it first).
- A trace not merged on the capture machine cannot be symbolicated reliably: always `-d`/`-merge` there.
- Windows 7 x64 needs `DisablePagingExecutive` set + reboot for stackwalk (not needed Win8+).
- Long CSwitch+stack traces overflow buffers: raise `-buffersize`/`-maxbuffers`, use `-filemode Circular`, trim flags.
- Old `Kernel Trace Control API` profiles are obsolete; build .wprp profiles for WPR.
- `-mf` (mark + working-set flush) is documented as internal use only.

## Related
`wpr.md` (preferred recorder), `wpa.md` (analysis/export), `etw-basics.md` (sessions, logman, limits), `perfview.md`.
