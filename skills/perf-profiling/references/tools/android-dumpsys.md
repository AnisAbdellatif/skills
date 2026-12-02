# adb shell dumpsys / am / showmap / Battery Historian

`dumpsys` asks Android system services to dump their state: `gfxinfo` (frame stats), `meminfo` (per-process memory), `batterystats` (per-UID power attribution and history), `procstats` (process lifetime/PSS over time), `activity` (AMS: processes, OOM adj, start/exit history), `cpuinfo` (CPU use per process over recent windows). `am` (activity manager shell command) starts activities with timing (`-W`), dumps/profiles heaps, forces memory trim/compaction. `showmap` and `procrank` (userdebug) give per-mapping memory. Battery Historian (google/battery-historian) visualises a bugreport. All are part of AOSP, no install; run over `adb shell`.

Checked against: AOSP `frameworks/base` sources and developer.android.com `tools/dumpsys` (Dec 2026); flags taken from source/docs, NOT from a live device in this pass (output field order can differ between Android releases). Battery Historian repo is archived (last push 2019). Sources: https://developer.android.com/tools/dumpsys, https://developer.android.com/topic/performance/vitals/launch-time, https://android.googlesource.com/platform/frameworks/base/ (ActivityManagerShellCommand, ActivityManagerService, BatteryStatsService, ProcessStatsService, framestats FrameInfo), https://github.com/google/battery-historian

## How it works
- `dumpsys <service> [args]` is a binder call to the service's `dump(fd, args)`. Services are listed by `dumpsys -l`. Many support `--proto` (stable machine format) or `-c`/`--checkin` (machine-readable). `dumpsys -t SECS` sets the timeout; `--skip SERVICES` excludes some when dumping all.
- `gfxinfo` reads HWUI's per-process frame statistics (aggregates + a ring of ~120 recent frames with all timestamps). `meminfo` reads `/proc/<pid>/smaps` (PSS), ART heap stats and graphics memory; `batterystats` is the framework's cumulative accounting (kernel wakelocks, wakeups, per-UID CPU, radio, sensor, GPS...) plus history events; `procstats` samples PSS per process state for days.
- `am start -W` waits for the activity launch to complete and prints platform-measured launch times; `am dumpheap` triggers an hprof via ART in the target process.
- Cost: reading smaps/dumping heaps pauses the app briefly; do not time during a dump.

## Use it for / not for
- For: quick numbers without recording a trace: jank percentages (`gfxinfo`), memory by category (`meminfo`), launch time (`am start -W`), why a process was killed (`activity exit-info`), background process behaviour over time (`procstats`), power attribution by UID (`batterystats`), heap dumps for leak analysis.
- Not for: causality (use Perfetto), method-level CPU (simpleperf), precise energy (needs power rails/Power Profiler). `batterystats` is estimates based on power profile, except where ODPM data exists.

## Setup and permissions
- Shell (adb) is enough for almost all of these; some details need `adb root` or a userdebug device (e.g. `procrank`, `showmap` on other apps, `dumpsys meminfo` for non-debuggable app internals is allowed, but `smaps` for other apps needs root).
- `am dumpheap` on a non-debuggable app needs root or the app profileable/debuggable.
- Battery Historian: Docker, `docker run -p 9999:9999 gcr.io/android-battery-historian/stable:3.0 --port 9999`, then upload a bugreport at `http://localhost:9999`; supports Android 5.0 (API 21)+ bugreports. The project is archived (no updates since 2019); Perfetto's `android.power`/battery stats data sources and the Power Profiler are the maintained route.

## Core usage
```
adb shell dumpsys gfxinfo com.example.app framestats        # summary + per-frame timestamps; 'reset' clears counters
adb shell dumpsys meminfo com.example.app                   # PSS by category; add -d for dalvik detail
adb shell dumpsys batterystats --reset ; ... use app ... ; adb shell dumpsys batterystats com.example.app   # per-package power attribution
adb shell am start -W -n com.example.app/.MainActivity     # launch timing (TotalTime, WaitTime, LaunchState)
adb shell am dumpheap com.example.app /data/local/tmp/h.hprof && adb pull /data/local/tmp/h.hprof
adb shell dumpsys activity exit-info com.example.app        # why did my process die (LMK, ANR, crash, ...)
```

## Lesser-known features

### gfxinfo
- **Package vs all** — `dumpsys gfxinfo <pkg>` prints the summary (total frames, janky frames %, percentile frame times 50/90/95/99, slow UI thread, slow bitmap uploads, slow issue draw commands, missed vsync, high input latency, GPU deadline misses); without a package, all processes including framestats are dumped; `-a` forces everything. Counters accumulate from process start or the last `reset`: always `reset` before the scenario.
- **`framestats`** — adds a block between `---PROFILEDATA---` markers: CSV rows for ~120 recent frames. Columns (FrameInfoIndex order): `Flags, FrameTimelineVsyncId, IntendedVsync, Vsync, InputEventId, HandleInputStart, AnimationStart, PerformTraversalsStart, DrawStart, FrameDeadline, FrameStartTime, FrameInterval, SyncQueued, SyncStart, IssueDrawCommandsStart, SwapBuffers, FrameCompleted, DequeueBufferDuration, QueueBufferDuration, GpuCompleted, SwapBuffersCompleted, DisplayPresentTime, CommandSubmissionCompleted`. Timestamps in ns. Frame duration = `FrameCompleted - IntendedVsync`; a non-zero `Flags` means ignore that row.
- **Per-stage split** — input = `HandleInputStart - IntendedVsync`, animation = `PerformTraversalsStart - AnimationStart`, layout+measure = `DrawStart - PerformTraversalsStart`, sync = `SyncStart - SyncQueued`, draw issue = `IssueDrawCommandsStart..SwapBuffers`, GPU wait = `GpuCompleted - SwapBuffers` (when present). Jank attribution without Perfetto.
- **`dumpsys graphicsstats`** — historic per-package jank histograms (not verified here: flags not read).

### meminfo
- Options: `-a` (all), `-d` (extra dalvik/ART details), `-c` (compact checkin), `-s` (summary only), `-S` (also show SwapPss), `-p` (include PIDs), `--oom` (by OOM adj, system-wide), `--local` (in-process), `--package PKG` (all processes of a package), `--checkin`, `--proto`, `--logstats`, `--unreachable` (native unreachable-memory scan; slow).
- `-d` adds Dalvik subsections: `.Heap`, `.LOS`, `.GC`, `.JITCache`, `.Zygote`, `.NonMoving`, `.IndirectRef`; plus object counts (Views, ViewRootImpl, AppContexts, Activities, Assets, Local/Proxy Binders, Death recipients, WebViews): a leak canary without a heap dump (Activities count growing after navigation).
- **Total PSS vs RSS vs private** — PSS divides shared pages across sharers; the Studio memory graph counts private dirty + clean. Use `Private Dirty` for the app's own cost; `TOTAL PSS` for system accounting; `SwapPss` (`-S`) when zRAM is on.
- Rows: `Native Heap` (malloc), `Dalvik Heap` (ART app heap), `Graphics` (GL/EGL/gralloc), `Stack`, `Code` (.so/.dex/.art/.oat mmaps), `.so mmap`, `.apk mmap`, `Unknown`.
- Sample series: loop `adb shell dumpsys meminfo PKG | grep -E 'TOTAL|Native Heap|Dalvik Heap'` every N seconds to get a growth curve.

### batterystats
- Options: `--checkin`/`-c`, `--proto`, `--history`, `--history-start N`, `--charged` (since last charge), `--daily`, `--reset`, `--reset-all`, `--write`, `--new-daily`, `--read-daily`, `--settings`, `--cpu`, `--wakeups`, `--power-profile`, `--usage [--proto] [--model power-profile]`, `<pkg>`, `-h`. Commands: `enable|disable full-history|no-auto-reset|pretend-screen-off`.
- Typical measurement: `adb shell dumpsys batterystats --reset`, `adb shell dumpsys battery unplug` (fake unplug, `dumpsys battery reset` after), run the scenario, `adb bugreport out.zip` for Battery Historian or `dumpsys batterystats --checkin` for parsing. `--enable full-wake-history` makes wakelock names/timestamps available (Battery Historian README).
- `--checkin` output is CSV-like lines keyed by a section id (`vers, uid, apk, ua, bt, dc, lv, ...`); stable for scripts; human output is not.
- `--usage` prints per-UID estimated drain by component (CPU, wakelock, radio, GPS, sensors) with the power-profile model; `--power-profile` dumps the device's power profile values.
- Battery Historian: Docker run above, or `go run cmd/battery-historian/battery-historian.go --port 9999` after `go run setup.go`; analyse bugreports on Android 7.0+ via `adb bugreport bugreport.zip`. Local CLIs in the repo: `cmd/checkin-parse/local_checkin_parse.go --input=bugreport.txt`, `cmd/history-parse/local_history_parse.go --summary=totalTime --input=bugreport.txt`, `cmd/checkin-delta/local_checkin_delta.go --input=a.txt,b.txt` (diff two bugreports).

### procstats and cpuinfo
- `dumpsys procstats` — options: `--checkin`/`-c`, `--csv`, `--csv-screen`, `--csv-proc`, `--csv-mem`, `--details`, `--full-details`, `--current`, `--hours N`, `--last N`, `--max N`, `--active`, `--commit`, `--section proc|pkg-proc|pkg-svc|pkg-asc|pkg-all|all`, `--reset`, `--clear`, `--write`, `--read`, `--start-testing` / `--stop-testing` (frequent PSS sampling while you test), `--pretend-screen-on|off`, `-a`. Use `dumpsys procstats --hours 3 PKG` for min/avg/max PSS by process state over time, and `--start-testing` around a test for dense samples.
- `dumpsys cpuinfo` — recent CPU use per process (user/kernel split); quick "who burned CPU" without a trace. Not verified against source in this pass.

### activity (AMS)
- `dumpsys activity [-a] [-c] [-p PKG] <sub>` with subcommands `activities`, `recents`, `broadcasts [PKG] [history [-s]]`, `broadcast-stats`, `intents`, `processes`, `oom` (OOM adj/LMK ordering, thresholds), `providers`, `services`, `start-info [PKG]` (historical start records: type, timestamps), `exit-info [PKG]` (historical process exit reasons: LMK, ANR, crash, ...), `lmk` (low memory killer stats), `lru` (process LRU and states), `binder-proxies`, `settings`, `timers` (ANR timers), `package [PKG]`, `top`, `users`, `--proto`.
- `exit-info` is the quickest way to learn whether a "mysterious" process death was LMK vs crash vs ANR vs user stop.

### am: launch timing, heaps, memory
- **`am start -W`** — prints `Status`, `LaunchState` (COLD/WARM/HOT), `Activity`, `TotalTime`, `WaitTime` and `ThisTime`; `TotalTime` ~ TTID (time to initial display), `WaitTime` includes system overhead. `-S` force-stop before start (cold), `-R COUNT` repeat, `-D` wait for debugger, `-N` native debugging, `--user N`, `--windowingMode`, `--activityType`, `--display`. `reportFullyDrawn()` times (TTFD) appear in logcat as `Displayed`/`Fully drawn`, not in `-W`.
- **Built-in profiling on start** — `--start-profiler FILE` / `-P FILE` (profile until app stops), `--sampling INTERVAL_US`, `--clock-type wall|thread-cpu|dual`, `--streaming`, `--track-allocation`, `--attach-agent AGENT`, `--suspend`. `am profile start|stop PROC [FILE]` for method traces of a running process.
- **`am dumpheap`** — `am dumpheap [-n] [-g] [-b png|jpg|webp] [--user N] <PROC> <FILE>`: `-n` native heap dump (needs malloc debug), `-g` run GC first, `-b` bitmap format dump. Convert for non-Android tools with `hprof-conv in.hprof out.hprof`.
- **Watch heap** — `am set-watch-heap <PROC> <MEM-LIMIT>` auto-dumps when the process crosses the limit; `clear-watch-heap`.
- **Memory pressure experiments** — `am send-trim-memory <PROC> <LEVEL>` (e.g. `RUNNING_CRITICAL`, `COMPLETE`), `am memory-factor set|show|reset` (simulate system memory pressure), `am compact {some|full} <PROC>`, `am compact system`, `am compact native`, `am kill`, `am force-stop`, `am set-inactive`, `am package-importance`, `am get-isolated-pids`, `am set-bg-restriction-level`, `am idle-maintenance`, `am crash`, `am hang`.
- **`am trace-ipc start|stop [--dump-file FILE]`** — records Binder calls of the app with stacks: finds chatty IPC without Perfetto.
- **`am start-in-vsync`** — start the activity aligned to vsync (benchmarks).

### showmap / procrank (userdebug/root)
- `showmap [-aqtv] [-f FILE] [-o raw|json|csv] PID` — per-mapping memory (virtual size, RSS, PSS, shared/private clean/dirty); `-o json|csv` for scripts. Sort by PSS to find big `.so`/.dex/ashmem mappings.
- `procrank [-W] [-v|-r|-p|-u|-s] [-R] [-c] [-C] [-k] [-w] [-o] [-d PID]` — system-wide ordering by Vss/Rss/Pss/Uss; `-d PID` shows per-process info; `-w` working set, `-c/-C` cached/clear stats. Root required.

### meminfo row glossary (from the official dumpsys page)
- Read only `Pss Total` and `Private Dirty` first; `Private Clean` and `Heap Alloc` sometimes help. PSS is additive across processes (shared pages split by sharers), so it is the right unit to compare apps and total RAM.
- **Private Dirty** is the expensive part: only your process, lives in RAM or zRAM (writeback to flash is rare and throttled), freed only when the process dies. Private Clean (file-backed, e.g. executed code) can be paged out earlier.
- **`Dalvik Heap`** — Java heap; `Pss Total` includes Zygote pages weighted by sharing, `Private Dirty` is your allocations plus Zygote pages you modified. `Heap Alloc` is allocator bookkeeping (> PSS because it counts Zygote-shared allocations). Newer Android has a separate `Dalvik Other` for JIT/GC bookkeeping.
- **`.so mmap` / `.dex mmap`** — code pages actually resident; `.so mmap` has large private dirty from relocation fix-ups. **`.oat mmap` / `.art mmap`** — shared boot image code/heap, independent of your app and not part of your heap size.
- **`-d` extras** — `.Heap` (app heap excl. image and large objects, incl. Zygote and non-moving), `.LOS` (large object space: primitive arrays over 12 KB), `.GC` (GC overhead, cannot be reduced), `.JITCache` (usually ~0 on AOT-compiled apps; non-zero means JIT is active, e.g. profile not installed), `.Zygote`, `.NonMoving` (fields/methods: fewer fields/methods shrinks it), `.IndirectRef` (JNI reference tables: reduce local/global JNI refs).
- **`Unknown`** — unclassified pages, mostly native allocations (ASLR prevents attribution); **`TOTAL`** = sum of PSS rows.
- **Leak counters** at the bottom: `ViewRootImpl` (active windows: leaked dialogs/windows), `AppContexts` and `Activities` (live Context/Activity objects: a rising count after navigating away is the cheapest leak signal), plus `Views`, `Assets`, `WebViews`, `Local/Proxy Binders`, `Death Recipients`, and SQLite `MEMORY_USED`, `PAGECACHE_OVERFLOW`, `MALLOC_SIZE`.

### Other services worth a quick look
- **`dumpsys input`** — event hub state (device list, classes, key layouts), input reader state (device calibration, touch axes), input dispatcher state (queues, focused window, `TouchStates`). Check: expected devices present, key layout files loaded, `BuiltInKeyboardId` is `-2` when no built-in keyboard, `TouchStates` names the window you are touching. Dump while reproducing an input-latency or ANR issue.
- **`dumpsys netstats [detail]`** — network usage since boot; sections for active interfaces, active UID interfaces, `Dev` and `Xt` stats, per-UID stats (rx/tx bytes and packets by set/tag): attribute data volume to an app without a VPN capture.
- **`dumpsys battery`** — fake states for tests: `dumpsys battery unplug|set level N|reset`.
- **Defaults** — `dumpsys -t` timeout defaults to 10 s; slow services (`activity`, `batterystats`) may need `-t 30`.
- **Discover options** — `adb shell dumpsys <svc> -h` is authoritative for that device's Android version (documented for `procstats`).

### Scenario recipes
Jank run (scroll a list):
```
adb shell dumpsys gfxinfo PKG reset
adb shell input swipe 500 1500 500 400 300      # repeat N times
adb shell dumpsys gfxinfo PKG framestats > gfx.txt
```
Cold-start comparison (10 runs, median by hand or with sort):
```
for i in $(seq 10); do adb shell am force-stop PKG; adb shell am start -W -n PKG/.Main | grep -E 'TotalTime|LaunchState'; done
```
Leak signal after navigating away and back 5 times:
```
adb shell dumpsys meminfo -d PKG | grep -E 'Activities|ViewRootImpl|AppContexts|TOTAL'
adb shell am dumpheap -g PKG /data/local/tmp/h.hprof ; adb pull /data/local/tmp/h.hprof ; hprof-conv h.hprof h2.hprof
```
Battery attribution for one scenario:
```
adb shell dumpsys batterystats --reset && adb shell dumpsys battery unplug
# run the scenario for several minutes
adb shell dumpsys batterystats --checkin > bs.txt ; adb shell dumpsys battery reset
adb bugreport bug.zip                           # then upload to Battery Historian (docker, port 9999)
```
Why did my process die:
```
adb shell dumpsys activity exit-info PKG ; adb shell dumpsys activity lmk
```
Simulate low memory then check recovery:
```
adb shell am send-trim-memory PKG RUNNING_CRITICAL ; adb shell am memory-factor set LEVEL ; adb shell am memory-factor reset
```
(Memory-factor LEVEL names were not verified; run `am memory-factor` for usage on your device.)

## Reading the output
- gfxinfo "Janky frames" counts frames above their deadline (or the 16.67 ms default), including the slow-phase counters below it; histogram percentile lines are ms. "Missed Vsync" and "High input latency" show scheduling; "Slow UI thread" = main thread work; "Slow bitmap uploads"; "Slow issue draw commands" = Skia/GL submission. Frame-level truth is the timeline in Perfetto.
- meminfo PSS totals of different apps are not additive with RSS; compare PSS to PSS, private dirty to private dirty.
- `am start -W` on warm start measures activity transitions only; cold start includes zygote fork (check `LaunchState`).
- batterystats numbers are estimates; "Estimated power use (mAh)" ranks apps, not exact joules. Computed drain attributions rely on the device's power profile.
- procstats rows: process states (`Top`, `Imp Fg`, `Service`, `Cached`...) with min-avg-max PSS/USS and time share.

## Headless and agent use
- Everything is text over adb; trim with `grep`/`awk` before reading: `adb shell dumpsys gfxinfo PKG | grep -E 'Total frames|Janky|percentile|Number'`, `adb shell dumpsys meminfo PKG | sed -n '/App Summary/,/TOTAL/p'`.
- Parse framestats into CSV: `adb shell dumpsys gfxinfo PKG framestats | sed -n '/---PROFILEDATA---/,/---PROFILEDATA---/p' | awk -F, 'NR>2 && $1==0 {printf "%.2f\n", ($17-$3)/1e6}'` (FrameCompleted is column 17, IntendedVsync column 3).
- Prefer `--proto` or `--checkin` outputs for stable parsing where supported (`meminfo --proto`, `batterystats --proto|--checkin`, `activity --proto`).
- Repeat measurement N times in a shell loop (`for i in $(seq 10); do am force-stop; am start -W ...; done`) and report median; single runs are noise.
- Use `dumpsys -l` to discover services; `dumpsys <svc> -h` to list its options on the device (authoritative for your Android version).

## Gotchas
- Counters are cumulative: always `reset` (`gfxinfo ... reset`, `batterystats --reset`, `procstats --clear`) before the scenario.
- `gfxinfo` with a package name hides framestats unless you add `framestats`; package must be running.
- `am start -W` numbers include system server work and compile status effects: compare under the same compilation state (see android-benchmark `CompilationMode`).
- Different Android versions rename or reorder meminfo rows/fields; match by label, not column position.
- `--unreachable`, `procstats --start-testing`, `am dumpheap` change timing: do not measure latency while they run.
- `dumpsys` output can be megabytes (`activity`, `batterystats`): always filter.
- Battery Historian requires bugreports with `batterystats` enabled and is unmaintained; large bugreports upload slowly.
- Not verified on a live device here: output line formats, `dumpsys graphicsstats` and `cpuinfo` details.

## Related
- perfetto-recording: causal view for any gfxinfo/jank or launch finding; power rails, frame timeline.
- trace-processor: query the traces from a repro.
- android-studio-profiler: GUI heap dump/analyzer for `am dumpheap` output.
- android-benchmark: statistically sound startup/jank numbers.
- simpleperf: CPU attribution when `cpuinfo`/`batterystats` points at your app.
