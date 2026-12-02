# UIforETW
UIforETW is Bruce Dawson's open-source (Apache-2.0) Windows GUI that records, manages and opens ETW traces by driving `xperf.exe`. It exists because `wprui` lacked options and tripped over ETW performance bugs. Its defaults encode a widely used ETW recipe: circular in-memory buffers you can leave running 24x7, call stacks on CPU samples and context switches, compressed merged traces, input events, and a WPA startup profile. It also ships the batch files and Python scripts that the GUI is built from, and those are usable alone, headless, in lab automation. Not an official Google project; last release v1.60 is from May 2025.
Checked against: UIforETW v1.60 (2025-05-22, latest release), Dec 2026. The `google/UIforETW` repo was archived 2025-05-29; development lives at `github.com/randomascii/UIforETW`. Not run locally (Windows only). Sources: https://github.com/randomascii/UIforETW (`bin/*.bat`, `bin/*.py`, `LabScripts/GeneralTracing/*`, `bin/readme.txt`), https://randomascii.wordpress.com/2015/04/14/uiforetw-windows-performance-made-easier/ (kept updated by the author), the repo README.

## How it works
- The GUI is a thin MFC wrapper: it builds and runs `xperf` command lines. Tick "Show commands" to see the exact commands and stage timings; that is the best documentation of what it does.
- Two ETW sessions run side by side: the `NT Kernel Logger` (kernel flags, stackwalk) and a user session (the batch files call it `circgamesession` for circular mode, `gamesession` for file mode) carrying user providers plus the custom `Multi-*` providers from `ETWProviders*.dll`.
- Circular mode = `xperf -on ... -buffering -minbuffers N -maxbuffers N -buffersize 1024` for both sessions. Saving = `-capturestate` (latch provider state), `-flush` each session to a temp ETL, `-merge kernel.etl user.etl out.etl [-compress]`, then the session keeps running.
- Merge adds the image/PDB identification and machine data WPA needs for symbols, so save/merge on the machine that recorded.
- Traces go to `%USERPROFILE%\Documents\etwtraces` by default (batch files: env var `etwtracedir`); names are `YYYY-MM-DD_HH-MM-SS_<user>[_label].etl` so they sort by time. Notes live in a `.txt` with the same basename.

## Use it for / not for
- Use for: retroactive profiling of "it just hung/stuttered" (circular buffers, save after the fact), interactive UI/latency work with input events in the timeline, trace library management with notes, quick setup of a known-good xperf recording without writing a WPR profile, Chrome/GPU/heap work.
- Not for: unattended CI/agent collection (use `wpr`/`xperf` or the batch files below), .NET-specific analysis (use `perfview.md`), custom collector sets (use .wprp, see `wpr.md`), non-Windows, or machines where you may not install tools.
- Needs a human at the desktop for the GUI. Everything it does is reproducible headless via the scripts in "Headless and agent use".

## Setup and permissions
- Download `etwpackage.zip` from the releases page of `randomascii/UIforETW`; run `etwpackage\bin\UIforETW.exe`. On first run it offers to install the needed Windows Performance Toolkit (WPT 8.1/10) pieces; elevation is required to record.
- It registers the `Multi*` providers (`etwregister.bat`), sets `DisablePagingExecutive=1` (64-bit stack walking; registry write, effective after reboot), and copies the WPA startup profile to `%USERPROFILE%\Documents\WPA Files\Startup.wpaProfile` if none exists.
- Settings dialog: "Copy startup profile" (re-copy after upgrades: shipped profiles are updated occasionally, separate for WPT 8.1 and WPT 10), "Copy symbol DLLs" (known-good `symsrv.dll`/`dbghelp.dll` next to xperf; fixes failed or ~150x slow symbol loads), "Chrome developer" (adds Chrome symbol server and Chrome-specific processing).
- `_NT_SYMBOL_PATH` default set by the scripts when unset: `SRV*c:\symbols*http://msdl.microsoft.com/download/symbols;SRV*c:\symbols*https://chromium-browser-symsrv.commondatastorage.googleapis.com`.
- UIforETW has not been tested on 32-bit Windows (author's own caveat).

## Core usage
GUI controls (from the author's docs):
| Control | Effect |
|---|---|
| Start Tracing | Starts circular-buffer tracing (default tracing type). |
| Save Trace Buffers / `Ctrl+Win+C` | Writes the buffers to disk; tracing continues. Covers roughly the last 5-500 s depending on activity. |
| Stop Tracing | Stops sessions. |
| Tracing types | Circular buffer; Tracing to file (arbitrarily long, can get huge); Heap tracing to file (every heap allocation of the named processes, started after tracing begins; very high data rate, short runs only). |
| Compress trace | `-compress` on merge: 5-10x smaller, but unloadable on Windows 7 and below. Context menu can compress existing traces later. |
| Context switch call stacks | `CSWITCH+READYTHREAD` stacks. Leave on; needed for wait analysis. Uncheck only with 100k+ switches/s. |
| CPU sampling call stacks | `PROFILE` stacks on every CPU at each sample. Leave on. |
| Fast sampling | 8 kHz instead of the 1 kHz default (about 133 vs 17 samples per 60 Hz frame). Bigger traces / shorter circular window. |
| GPU tracing | GPU data; view under Video in WPA, deeper in GPUView (`Ctrl+G`). |
| Input tracing | Off / Private (letters recorded as `A`, digits as `0`) / Full (real keys). Mouse moves, clicks and keys become ETW events in Generic Events. |
| Show commands | Print each xperf command and timing. |
Trace list shortcuts: `F2` rename (date part excluded; `Shift+F2` renames all), `Ctrl+E` or double-click opens WPA, `Ctrl+Shift+C` copy file name, context menu has copy full path, delete (to recycle bin with its notes), browse folder, compress one/all, strip Chrome symbols.

## Lesser-known features
- **Retroactive profiling is the point.** Leave circular tracing on; after the glitch hit `Ctrl+Win+C`. Buffers in the scripts: kernel 600 x 1024 KB, user 100 x 1024 KB (about 700 MB RAM; `etwcirc.bat` variables `kCircBuffers`, `uCircBuffers`, `CircBufSize`). Tune down on small machines.
- **Same recipe headless**: `etwcirc.bat` starts it; `etwcirc.bat out.etl` saves (and opens WPA); `etwcirc.bat out.etl stop` saves and stops; `etwcirc.bat stop`; `etwcirc.bat nostacks` drops stackwalk for a lower data rate. Kernel groups used: `Latency+POWER+DISPATCHER+FILE_IO+FILE_IO_INIT` with `-stackwalk PROFILE+CSWITCH+READYTHREAD` (`Latency` = `PROC_THREAD+LOADER+DISK_IO+HARD_FAULTS+DPC+INTERRUPT+CSWITCH+PROFILE`).
- **`-capturestate` after start is required** for some user providers: the scripts run `xperf -capturestate <session> <providers>` because e.g. `Microsoft-Windows-Win32k` otherwise records window focus only if it changes during the trace. Applies to your own hand-rolled xperf sessions too.
- **Profile the profiler** (`metatrace.bat`): when save/merge is slow, run it. It starts a second kernel logger named `Circular Kernel Context Logger` (the only way to have two kernel loggers at once besides `NT Kernel Logger`) with `Latency+POWER+DISPATCHER+FILE_IO+FILE_IO_INIT` and `-stackwalk PROFILE+CSWITCH+READYTHREAD`, then you do the slow save/merge and stop it. The same trick lets the long-term scripts run in parallel with UIforETW.
- **Amcache.hve merge stall**: `xperf -merge` can spend about six minutes doing uncached reads of `C:\Windows\AppCompat\Programs\Amcache.hve`. UIforETW and `etwcirc.bat` rename it to `Amcache_temp.hve` around the merge and rename back. If you merge by hand and it hangs, do the same (elevated), and rename back even on failure.
- **Chrome symbols**: `StripChromeSymbols.py` downloads and strips Chrome PDBs and converts them to WPA `.symcache` before WPA opens, avoiding ~25 min `msdia120.dll` stalls on huge PDBs. No-op unless the Chrome symbol server is in `_NT_SYMBOL_PATH`. Same technique helps any huge PDB. `IdentifyChromeProcesses.py` labels Chrome process types in the trace notes.
- **Low-data-rate long-term traces** (run for hours): `etw_cpuusage_longterm.bat` uses `Circular Kernel Context Logger` with `-on PROC_THREAD+LOADER+DPC+INTERRUPT+CSWITCH -buffersize 1024 -minbuffers 60 -maxbuffers 60` and no stacks; open with `wpa <etl> -profile CPUUsageByProcess.wpaProfile`. `etw_handles_longterm.bat` adds `OB_HANDLE` with `-stackwalk HandleCreate+HandleDuplicate` (view in WPA Graph Explorer > Memory > Handles > Outstanding Count by Process). `etw_gdi_longterm.bat` and `etw_processes_longterm.bat` are siblings. Using the second kernel logger leaves the NT Kernel Logger free for UIforETW.
- **Timer-resolution audit**: `trace_timer_intervals.bat` starts `NT Kernel Logger` (`PROC_THREAD+LOADER`) plus a user session on `Microsoft-Windows-Kernel-Power:0x4000000000000004::'stack'` (stack on events), runs `-capturestate`, merges, then `summarize_timer_intervals.py` reports per process which ones raised the system timer frequency, to what, how often and for how long; stacks show the caller. `-f=ProcessName` filters. Uses `timer_intervals.wpaProfile`.
- **Sampling-rate switches**: `etwsamplefast.bat` sets `xperf -setprofint 1221 cached` (about 8190 samples/s); `etwsamplenormal.bat` (`-setprofint 10000`, 1 ms, 1 kHz) and `etwsampleslow.bat` (`-setprofint 40000`, 4 ms, 250/s) restore other rates. Units are 100 ns, so 1221 = 0.1221 ms; `cached` stores it for later sessions.
- **PMC counters per context switch**: `etwpmc_record.bat` uses `tracelog.exe -start pmc_counters -f temp.etl -eflag CSWITCH+PROC_THREAD+LOADER -PMC InstructionRetired,TotalCycles,CacheMisses,LLCMisses:CSWITCH`, then `xperf -i ... -o dump.txt` and `etwpmc_parser.py dump.txt [processfilter]`. `tracelog -profilesources Help` lists counters on your CPU. Counters can be bound to `PROFILE` instead but the parser must change. Needs `tracelog.exe` from the Windows Kits.
- **Heap snapshots (leaks)**: `etwheapsnapshot.bat <pid|exe path>` enables `wpr -snapshotconfig heap -pid <pid> enable`, then each Enter does `wpr -start heapsnapshot -filemode`, `wpr -singlesnapshot heap <pid>`, `wpr -stop`, merges with `-compress` into `...heapsnapshot <pid>.etl`; `q` disables. Starting the process through the script (elevated) misses early allocations: launch with `DelayedCreateProcess.exe` and pass the PID instead. `etwheap.bat <file> <exe>` is the older full heap tracing flow via the `TracingFlags` Image File Execution Options registry value (kernel `VIRT_ALLOC`, `-stackwalk HeapCreate+HeapDestroy+HeapAlloc+HeapRealloc`, no stacks on `HeapFree` by design). Analyse with `HeapSnapshot.wpaProfile` / `HeapAnalysis.wpaProfile`.
- **Virtual memory**: `VIRT_ALLOC` kernel flag + `-stackwalk VirtualAlloc` is on in `etwrecord.bat`; setting "VirtualAlloc stacks always" is recommended since it is cheap. `VirtualFreeStacks.py` summarizes which stacks freed the most memory (needs `-stackwalk VirtualAlloc+VirtualFree`; WPA cannot show free stacks), useful when a process frees at shutdown.
- **Working-set and power monitors**: Settings > "WS monitored processes" records working sets once a second (the "Expensive" option adds PSS and private WS and costs 100-200 ms CPU each sample; Win8+ has a cheaper built-in provider). Battery percent/rate and, if Intel Power Gadget is installed, power/frequency/temperature are recorded; actual CPU frequency is recorded too (spot thermal throttling).
- **Lab regression flow** (`LabScripts/GeneralTracing`): `start_tracing.bat [detailed]` runs `xperf -capturestate` and `xperf -m LabScriptsStarting`; `stop_tracing.bat <outdir>` marks `LabScriptsStopping`, merges, then `CreateExporterConfig.py` reads marks via `xperf -i trace.etl -a marks` and writes a **wpaexporter JSON config** (`TraceNames` + `Profiles` each with a `TimeRange` Start/End) so one `wpaexporter -exporterconfig cfg.json -outputfolder out` call exports every `.wpaProfile` over just the marked window (much faster than one wpaexporter run per profile); `SummarizeData.py` turns the CSVs into `results.json`. `detailed` adds `CSWITCH+DISK_IO+HARD_FAULTS+DPC+INTERRUPT+PROFILE+DISPATCHER+DISK_IO_INIT+FILE_IO+FILE_IO_INIT+VIRT_ALLOC+MEMINFO` and `-stackwalk Profile+CSwitch+ReadyThread`, which distorts timings. Add analyses by recording the data and dropping in another `.wpaProfile`. Script was written for Python 2 (`print` statements); port before running on Python 3.
- **Flame graph export**: `xperf_to_collapsedstacks.py` converts the CSV from `wpaexporter trace.etl [-range 1.0s 2.0s] -profile ExportCPUUsageSampled.wpaProfile -symbols` into collapsed stacks as read by `flamegraph.pl` (see `flamegraphs.md`).
- **WPA profiles shipped in `bin/`**: `startup10.wpaProfile` (the default WPA layout; look for graphs with "Randomascii" in the name), `CPUUsageByProcess`, `CPUUsageByCommandLine`, `ExportCPUUsageSampled`, `UserMarks`, `TransientProcessTree`, `XperfProcessParentage`, `timer_intervals`, `HeapSnapshot`, `HeapAnalysis`. `chrome_regions_of_interest.xml` is a ready-made Regions of Interest file for Chrome.
- **Emitting your own events**: `ETWProviders` (the `Multi-MAIN`, `Multi-FrameRate`, `Multi-Input`, `Multi-Worker` providers), `ETWEventDemo` and `include/ETWProviders` show manifest-based events; TraceLogging and EventSource providers are supported using the `*Name` naming convention (EventSource names match automatically). See `etw-basics.md`.

## Reading the output
- Opens in WPA with the startup profile: input events and window-in-focus up top, CPU Usage (Precise) for waits, CPU Usage (Sampled) with stacks visible. Notes pane shows what you wrote before.
- Check the Generic Events graph for input events to find the second the user acted, then zoom and apply `wpa.md` recipes (select region, Load Symbols, CPU Precise > ReadyThreadStack).
- GPU: Video graphs in WPA or GPUView.

## Headless and agent use
- The GUI has no confirmed scripting interface; script the `.bat`/`.py` files instead (all take explicit paths and are non-interactive except `pause` prompts, which you replace with a wait/sleep and a stop step).
- Everything needs an elevated prompt. `etwcirc.bat StartSilent` starts without printing instructions.
- A scripted collection should: ensure no stale sessions (`xperf -stop <session> -stop`), start, `-capturestate`, run workload bracketed by `xperf -m` marks, stop/merge `-compress`, then export with `wpaexporter -exporterconfig`. Parse the CSVs, not the GUI.
- Output is an `.etl`; agents read it via `wpaexporter` CSVs or the TraceProcessor API (see `wpa.md`).

## Gotchas
- Only one NT Kernel Logger exists: UIforETW, `wpr`, PerfView and other tools collide. Use `Circular Kernel Context Logger` for a second kernel session, or stop the other tool. Error `-2147023892` (invalid flags) from `xperf -on` in the scripts usually means custom providers are not registered (`etwregister.bat`); `-2147024891` is access denied (not elevated).
- "file already exists" start failures: `xperf -stop <session> -stop` to clear leftover state, then retry.
- Compressed traces do not load on Windows 7 or earlier.
- WPT 10 xperf failed to record dbgid on Windows 7 (UIforETW calls the WPT 8.1 xperf there); WPT 8.1 xperf cannot change the sampling rate on Windows 10 (it calls the WPT 10 xperf). Mixed WPT versions matter.
- Circular saves have been seen to make xperf do millions of 1 MB cached reads and hang for minutes; the author's only workaround is tracing to file.
- Heap tracing only sees processes started after tracing begins and generates enormous data.
- Full input tracing records real keystrokes (passwords): use Private unless needed and scrub traces before sharing. Traces also contain process names, command lines and paths.
- Chrome ETW events need Chrome 46+ and `--trace-export-events-to-etw`.
- `google/UIforETW` is read-only and archived: fetch releases and file issues at `randomascii/UIforETW`.

## Related
`xperf.md` (the commands underneath), `wpr.md` (alternative recorder, heap snapshot commands), `wpa.md` (analysis, wpaexporter), `etw-basics.md` (sessions, providers, limits), `perfview.md`, `flamegraphs.md`.
