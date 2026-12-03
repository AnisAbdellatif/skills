# simpleperf (Android CPU profiler)

simpleperf is AOSP's `perf`-like profiler for Android: `simpleperf stat` (counting), `record` (sampling to `perf.data`), `report` and `report-sample`, plus a Python script suite on the host (`app_profiler.py`, `report_html.py`, `inferno.sh`, `gecko_profile_generator.py`, `pprof_proto_generator.py`, `stackcollapse.py`). It samples CPU/PMU events and software events via `perf_event_open`, unwinds Java/Kotlin, native and kernel frames, and works on devices and for host Linux binaries. Part of the NDK (`$NDK/simpleperf/`) and AOSP `system/extras/simpleperf`; Apache-2.0. Android Studio's "Find CPU Hotspots (Callstack Sample)" uses it internally.

Checked against: AOSP `system/extras` main docs and `cmd_*.cpp` help text, Dec 2026 (no version number is published; ship the NDK/AOSP copy matching your date). Sources: https://android.googlesource.com/platform/system/extras/+/main/simpleperf/doc/ (README.md, android_application_profiling.md, executable_commands_reference.md, scripts_reference.md, android_platform_profiling.md, record_command_options in cmd_record.cpp), https://developer.android.com/ndk/guides/simpleperf

## How it works
- Kernel `perf_event_open` counters/sampling: PMU hardware events (cpu-cycles, instructions, cache-misses...) and software events (`cpu-clock`, `task-clock`, page faults, context switches), tracepoints (`-e sched:sched_switch`), kprobes/uprobes, ETM (CoreSight) on supported SoCs.
- Record on device into `perf.data`; symbolization and reports run on the host (script suite calls `simpleperf` in the NDK host build with `--symfs binary_cache`).
- Unwinding: `-g` = DWARF call graph (copy 64 KB of user stack per sample, unwind in userspace after the fact; needs unstripped/`.eh_frame` info), `--call-graph fp` = frame pointers (cheap, needs `-fno-omit-frame-pointer`; reliable on arm64 Java/ART). Callchain joiner stitches truncated DWARF stacks to avoid broken stacks.
- Java/Kotlin frames (ART interpreter, JIT, AOT) are symbolised on Android >= P (9); O needs `--compile_java_code`; N: AOT code only; <= M: none.
- Off-CPU: `--trace-offcpu` records `sched_switch` too so blocked time (locks, IO, sleep) shows up (requires `cpu-clock`/`task-clock` event).
- Overhead depends on frequency (`-f`, default 4000 Hz) and `-g dwarf` copying; high frequency + dwarf can lose samples (see Gotchas).

## Use it for / not for
- For: function-level CPU hotspots in native + Java + kernel; why a thread is on/off CPU; IPC, cache and branch behaviour (`stat`); one-app or system-wide; regressions in release/profileable builds; ETM instruction traces on supported hardware.
- Not for: timeline/scheduling context (Perfetto), memory allocation attribution (heapprofd), per-method exact Java timings (Studio method trace), simple wall-clock section timings (atrace).

## Setup and permissions
- Debuggable apps work on any device; release apps need `<profileable android:shell="true"/>` (Android Q+; the host script then runs the system-image simpleperf for the app), `android:debuggable` + a `wrap.sh` (O+) or a rooted device. System-wide `-a` and kernel samples need root (`adb root`) or a userdebug build; non-root shell can only see `u` (user) events of profileable/debuggable apps.
- NDK: `ndk/<ver>/simpleperf/` has `app_profiler.py`, `report_html.py`, `bin/android/<abi>/simpleperf`. Run scripts with python3 from that dir.
- Unstripped native libs: `-lib <dir>` (the script scans for `.so` matching the app's build ids; `binary_cache_builder.py -lib DIR --every`). Stripped libs give `unknown` symbols and broken stacks.
- Kernel symbols on non-root: need `kptr_restrict`/`perf_event_paranoid` settings (root); `--vmlinux`/`--kallsyms` at report time.

## Core usage
```
python3 app_profiler.py -p com.example.app -a .MainActivity -r "-e cpu-clock -f 1000 --duration 10 --call-graph fp" -lib ./app/build  # record, pull, symbols
python3 report_html.py                                   # interactive HTML (charts, flamegraph, source/disassembly)
simpleperf stat -p $(pidof com.example.app) --duration 10 --per-thread --csv -o stat.csv       # on device: counters
simpleperf record -p PID -g -e cpu-clock -f 2000 --duration 10 -o /data/local/tmp/perf.data   # on device: manual record
simpleperf report -i perf.data --sort comm,dso,symbol -n --percent-limit 1                      # text report
./inferno.sh -sc                                        # flamegraph HTML (-sc = start collecting)
```
`app_profiler.py` flags: `-p PKG` app (starts it when `-a ACT` is given, else waits for you to launch), `-np PROCESS` native process, `--pid`, `-cmd "CMD"` run a command and profile it, `-r "<record opts>"`, `-lib`, `--compile_java_code`, `-o perf.data`, `-nb` (no binary cache).

## Lesser-known features

### Event and target selection
- **Which events exist** — `simpleperf list [hw|sw|cache|raw|tracepoint|pmu|cs-etm] [--show-features]`; features include `dwarf-based-call-graph` and `trace-offcpu`. Check before assuming.
- **Event modifiers** — `-e cpu-cycles:u` (user only), `:k` (kernel only), `:uk`; `-e instructions:u`. `--group e1,e2` records events together so ratios (IPC) are exact; `--add-counter e1,e2` adds counters read on every sample.
- **Multiple events/targets** — `-p pid1,pid2`, `-p 'regex'` (process name regex), `-t tid`, `-a` (system-wide), `--cpu 0,1`. `--app PKG` selects an app by package name.
- **Probes and tracepoints** — `--kprobe`, `--uprobe` (see `record --help` for the probe syntax), `-e sched:sched_switch` (root).
- **Time windows** — `--delay SECS` (skip startup), `--duration SECS`, `--stdio-controls-profiling` / `--start_profiling_fd` (external start/stop from a controlling process), `--exit-with-parent`, `--use-cmd-exit-code`.

### Sampling quality
- **Frequency vs period** — `-f HZ` (default 4000) or `-c COUNT` (every N events); cap with `--cpu-percent` (default 25) limits how much CPU simpleperf itself may use.
- **Buffers** — `-m PAGES` kernel mmap buffer per CPU and `--user-buffer-size SIZE` (e.g. `1G`) for the userspace buffer; raise both and/or lower `-f` when the end of `record` says lost samples.
- **Post/no unwind** — `--post-unwind` unwind DWARF after recording (less overhead during capture), `--no-unwind`, `--keep-failed-unwinding-result`, `--keep-failed-unwinding-debug-info` (feed `debug-unwind`), `--no-callchain-joiner`, `--callchain-joiner-min-matching-nodes N`.
- **Branch stack** — `-b`/`-j any,u` (LBR-like branch sampling on supporting CPUs); `report --sort dso_from,symbol_from,dso_to,symbol_to`.
- **Inheritance and threads** — `--no-inherit` (do not follow child threads), `--clockid monotonic|...` to align with other tools.
- **Compression/size** — `-z[=level]` zstd compress `perf.data`, `--size-limit SIZE` stop at size, `--no-cut-samples`, `--exclude-perf`.
- **`--no-dump-symbols`, `--no-dump-build-id`, `--add-meta-info k=v`** — control embedded symbol/meta data.
- **Filtering during record** — `--tp-filter` filters tracepoint events. Record-time sample filters (by pid/comm/dso) exist in newer builds but their flags were not verified: check `simpleperf record --help`.

### Reports and converters
- **`simpleperf report`** — `-g [callee|caller]` call graphs, `--children` (inclusive), `--full-callgraph`, `--max-stack N`, `--sort pid,tid,comm,dso,symbol,vaddr_in_file`, `--comms`, `--dsos`, `--pids`, `--tids`, `--symbols` filters, `--print-event-count`, `--raw-period`, `--csv` with `--csv-separator`, `--symfs DIR`, `--symdir DIR`, `--vmlinux`, `--kallsyms`, `--no-demangle`, `--percent-limit`.
- **`report-sample`** — dumps every sample as text (`--show-callchain`) or protobuf (`--protobuf`, default `report_sample.trace`) that Android Studio's profiler opens; `--proguard-mapping-file MAP` deobfuscates; `--show-art-frames`, `--show-execution-type` (interpreted/JIT/native), `--remove-unknown-kernel-symbols`, `--remove-gaps 3`, `--dump-protobuf-report FILE`.
- **`report_html.py`** — `-i perf1.data,perf2.data` merges runs; `--add_source_code --source_dirs DIR --add_disassembly [--binary_filter name]`; `--trace-offcpu on-cpu|off-cpu|on-off-cpu|mixed-on-off-cpu` selects which timeline of an off-cpu recording to display; `--proguard-mapping-file`; output `report.html` (open in any browser).
- **Perfetto / Firefox Profiler** — `gecko_profile_generator.py -i perf.data | gzip > t.json.gz` opens in https://ui.perfetto.dev or profiler.firefox.com with a CPU timeline. For pprof: `pprof_proto_generator.py [--comm NAME] [--proguard-mapping-file MAP]`.
- **FlameGraph / differential** — `stackcollapse.py --kernel --jit -i perf.data` writes folded stacks for Brendan Gregg's `flamegraph.pl` and `difffolded.pl` (before/after comparison). `report_sample.py --symfs binary_cache > out.perf` is the perf-script style for `stackcollapse-perf.pl`.
- **Sample filtering** — `sample_filter.py --split-time-range N -o prefix` splits a recording into N windows to see phases; `report_html.py` and others take `--filter-file FILE` with commands `CLOCK`, `GLOBAL_BEGIN/END`, `PROCESS_BEGIN/END`, `THREAD_BEGIN/END` to keep only given time ranges.
- **Merging** — `simpleperf merge -i a.data,b.data -o out.data` combines recordings.
- **`ipc.py`** — IPC (instructions per cycle) per function from a record with both events.

### Symbols and runtimes
- **JIT/non-ART JIT code** — write `perf-<pid>.map` files with lines `<hex addr> <hex size> <name>` into `/data/data/<pkg>/perf-123.map` or `/data/local/tmp/perf-123.map` and simpleperf will symbolise runtime-generated code (Chrome/V8-style runtimes, custom JITs).
- **Native debug info on device** — put unstripped libs in `/data/local/tmp/native_libs` (flat dir, no subdirs) and record with `--symfs /data/local/tmp/native_libs`; reports on-device show symbols without a host step.
- **Android system symbols** — `binary_cache_builder.py` pulls system libs from the device.

### In-app and no-USB recording
- **App API** — `api_profiler.py prepare -p PKG [--days N]` (Android 13+ lets the permission last N days; otherwise reset on reboot) then link the app_api code from the `demo/` projects (CppApi/JavaApi demos) so the app starts/pauses/stops recording itself around the code of interest; `api_profiler.py collect -p PKG` pulls the files. Needs debuggable or profileableFromShell.
- **No USB** — `run_simpleperf_without_usb_connection.py start|stop` (record while the device is unplugged, e.g. battery and thermal scenarios).
- **On-device only** — `run_simpleperf_on_device.py [cmd args]` runs simpleperf over adb without the Python app profiler; `simpleperf monitor` (system-wide only), `simpleperf boot-record --enable "record opts"` / `--disable` (userdebug/eng; data under `/data/simpleperf_boot_data`) for boot profiles.
- **`debug-unwind`** — `--unwind-sample`, `--generate-report FILE`, `--generate-test-file`, `--sample-time` to diagnose why a sample unwound wrongly and to produce a regression test file.

### ETM and hardware counters
- **`stat` knobs** — `--per-thread`, `--per-core`, `--cpu 0-3`, `--interval MS`, `--interval-only-values`, `--csv`, `--sort count|count_per_thread|cpu|pid|tid|comm`, `--monitor-new-thread`, `--print-hw-counter`, `--use-devfreq-counters` (Qualcomm), `--verbose`, `-o FILE`.
- **ETM (CoreSight)** — `-e cs-etm` plus `--addr-filter`, `--aux-buffer-size`, `--decode-etm`, `--binary`, `--record-timestamp`, `--record-cycles`, `--cycle-threshold`, `--etm-flush-interval`; `report_etm.py`; `simpleperf inject` converts ETM data to branch lists. Only on SoCs that expose it; check `simpleperf list cs-etm`.

### Recipes (from the official docs)
Profile from launch (start recording, then the activity starts; or omit `-a` and launch the app by hand while it waits):
```
./app_profiler.py -p simpleperf.example.cpp -a .MainActivity
```
DWARF call graphs vs frame-pointer call graphs, 10 s:
```
./app_profiler.py -p PKG -r "-e task-clock:u -f 1000 --duration 10 -g" -lib path_of_project
./app_profiler.py -p PKG -r "-e task-clock:u -f 1000 --duration 10 --call-graph fp" -lib path_of_project
./report.py -g          # call graphs in stdio;  ./report.py -g --gui : python Tk viewer
```
CPU plus off-CPU time (check `list --show-features` shows `trace-offcpu`; `-g` DWARF is typical here):
```
./run_simpleperf_on_device.py list --show-features
./app_profiler.py -p PKG -a .SleepActivity -r "-g -e task-clock:u -f 1000 --duration 10 --trace-offcpu" -lib path_of_project
./report_html.py --add_disassembly --add_source_code --source_dirs path_of_project
```
Open in Android Studio (host-side conversion gives better symbols with `--symdir`):
```
simpleperf report-sample --protobuf --show-callchain -i perf.data -o perf.trace
```
Perl FlameGraph route:
```
./report_sample.py --symfs binary_cache > out.perf
FlameGraph/stackcollapse-perf.pl out.perf > out.folded && FlameGraph/flamegraph.pl out.folded > a.svg
```
Deobfuscate Java (R8/ProGuard): `./report_html.py --proguard-mapping-file mapping.txt`.
Release build via wrap.sh (Android O+, only when you cannot use profileable): mark the app debuggable and ship `lib/<abi>/wrap.sh` containing `#!/system/bin/sh` then `$@` so ART is started without debug flags.

### Option cheat sheet (what to pick)
- Java-heavy app, arm64: `-e cpu-clock -f 1000 --call-graph fp` (cheap, Java frames symbolised on P+); add `-g` only if native frames are truncated.
- Native C++ with unstripped libs: `-g` (DWARF), `-f 1000-2000`, `--post-unwind` if capture overhead distorts timing.
- App feels slow but CPU is low (locks, IO, binder): `--trace-offcpu` with `-g`, then `report_html.py --trace-offcpu off-cpu`.
- Hardware question (memory bound?): `stat -e instructions,cpu-cycles,cache-misses --per-thread` or `record --group` the same events.
- Short event (one click, 300 ms): high `-f` (up to 4000), `--delay`/`--duration` tight, or the app API to bracket the region.
- Long session: lower `-f`, `-z` compression, `--size-limit`, and split later with `sample_filter.py --split-time-range`.
- Several runs for stability: record 3+ times, `report_html.py -i a.data,b.data,c.data`.
- Always record the command, device, build and options; simpleperf has no built-in version stamp of the target app.

## Reading the output
- Columns: `Overhead` (self %), `Children` (inclusive %, with `--children`), `Command`/`Pid`/`Tid`, `Shared Object`, `Symbol`. `cpu-clock` samples are on-CPU time at the sampling rate; `Event count` converts to time (ns for clock events).
- With `--trace-offcpu`, each sample's period is the time since the last event: off-CPU samples carry the block duration; separate with report_html's off-cpu views.
- Callee-based (`-g callee`) shows what a function calls; caller-based (`-g caller`) shows who called it. Use `--children` plus caller graph to find the entry point whose subtree burns CPU.
- `[unknown]`, `libart.so` frames inside Java stacks mean missing symbols / interpreter frames; add `--show-art-frames`, `-lib`, or JIT maps.
- Kernel frames (`[kernel.kallsyms]`) need root or kptr_restrict settings; otherwise addresses only.
- IPC < ~1 on big cores with high cache-miss ratio = memory-bound; high branch-miss share = unpredictable branches.

## Headless and agent use
- Entirely CLI: `app_profiler.py -r "..."` then textual `simpleperf report --csv` (host binary from the NDK). For compact input: `simpleperf report -i perf.data --sort symbol --percent-limit 2 -n --csv | head -50`.
- Flame summaries: `stackcollapse.py` -> awk/sort on folded stacks (`awk '{n=$NF; $NF=""; a[$0]+=n} END{for(k in a) print a[k], k}' | sort -rn | head`).
- Before/after: record twice with identical options and compare `report --csv` outputs by symbol, or use differential flamegraphs.
- For a pprof: `pprof_proto_generator.py` and `go tool pprof -top profile.proto`.
- Avoid dumping `report_sample` text of full recordings into context; filter by `--comms`/`--dsos` or time window.

## Gotchas
- Release app without profileable/debuggable: "need debuggable or profileable" errors; not a simpleperf bug.
- `--trace-offcpu` only with `cpu-clock`/`task-clock`; combined with `-a` and DWARF it can produce very large files.
- `-g` DWARF 64 KB stack limit truncates deep stacks; `--call-graph dwarf,32768` changes the size; `fp` is more robust on arm64 when frame pointers exist.
- Lost samples at the end of `record` output: raise `--user-buffer-size`, `-m`, lower `-f`.
- Unstripped libs in nested dirs under `--symfs` are not found; keep a flat directory.
- Emulators/VMs usually lack PMU events; use `cpu-clock`.
- After reinstalling an app rebuild `binary_cache` (build-ids must match the profiled binaries).
- Android < N kernels cannot do DWARF unwinding; Android <= M cannot symbolise Java frames.
- No official version number: record the NDK or AOSP revision in reports.
- Different flags exist on-device vs host build; run `simpleperf <cmd> --help` on the binary you actually use.

## Related
- perfetto-recording: `linux.perf` data source for in-trace callstack sampling (Android 15+) and `cpu_profile` helper.
- android-studio-profiler: GUI for the same simpleperf callstack sampling; opens `report-sample --protobuf` output.
- trace-processor: `convert profile --perf` and analysis of perf data in SQL.
- android-benchmark: `profiling.mode=StackSampling` runs simpleperf inside benchmarks.
