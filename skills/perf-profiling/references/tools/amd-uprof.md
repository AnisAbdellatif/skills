# AMD uProf
AMD's CPU profiler and system-analysis suite for Zen processors: timer, event-based (PMC) and Instruction-Based Sampling (IBS) profiling, OS/function/MPI/OpenMP tracing, power/frequency timecharts, and the `AMDuProfPcm` system-metrics tool. GUI `AMDuProf`, CLI `AMDuProfCLI`.
Platforms: profiles AMD Zen CPUs/APUs (EPYC 7002 through 9006, Threadripper, Ryzen PRO, Ryzen 5000/7000/9000) and Instinct MI200/MI300 GPU kernels, with native C/C++/Fortran/asm, Java, .NET and (Linux, eBPF, Python 3.13/3.14) Python targets; hosts run Windows 11 / Server 2022/2025, Linux (Ubuntu 22.04+, RHEL 8.10+, SLES/openSUSE 15.6, Debian 12, Rocky 10.2, Alma 9.5) and FreeBSD 16 (CLI/Pcm); no macOS, Android, iOS or consoles.
Checked against: AMD uProf 6.0 user guide and release notes (docs.amd.com), read Dec 2026. Sources: https://docs.amd.com (AMD uProf User Guide and uProf Release Notes), AMDuProfCLI `--help`/`info` subcommands as documented there.

## How it works
- Three CPU sampling sources.
  - **TBP** (time-based, OS timer, default 1 ms): who is running.
  - **EBP** (event-based, PMC events like retired instructions/cache misses): subject to skid.
  - **IBS** (Fetch and Op sampling): hardware-tagged ops with precise IP, latency, data address, L3-miss, load/store info; the right tool for memory/cache and branch questions on Zen.
  - Custom profiles mix events via `-e`.
- Raw data: `.caperf` (Linux), `.prd` (Windows), `.pdata` (FreeBSD);
  - `report` translates it into a database/CSV.
  - `profile` = collect + report in one step.
  - Tracing (Linux) hooks OS runtime calls, user functions, memory, MPI, OpenMP and GPU.
- `AMDuProfPcm` is a separate system-level counters/metrics tool (L3, Data Fabric, memory, xGMI, PCIe), reading core, L3 and DF PMCs through perf (Linux default) or MSRs.
  - Tracy's manual notes Intel PEBS works better than AMD IBS for its own hardware-counter sampling; for AMD detail use uProf itself.

## Use it for / not for
- Use:
  - finding hotspots and call graphs on AMD CPUs, IBS-based cache/memory-latency and false-sharing analysis (`--config memory`), instruction mix (`--imix`), DRAM/L3/xGMI bandwidth (`AMDuProfPcm`), power/frequency over time (`timechart`), OpenMP/MPI/syscall tracing, MI200/MI300 kernel tracing, A/B session diffs.
- Not for:
  - Intel CPUs (use `vtune`), macOS/mobile, packed or obfuscated binaries, Windows with Hyper-V enabled (EBP/IBS disabled), Windows Store apps, Cygwin/mingw/msys2 targets, Zen1 IBS-Fetch (very few samples).

## Setup and permissions
- Linux: `kernel.perf_event_paranoid` governs access.
  - TBP/EBP of a specific process works at any value (-1..2); profiling kernel space needs <= 1; system-wide needs <= 0;
  - IBS needs <= 1 (attach and system-wide <= 0).
  - `echo 0 | sudo tee /proc/sys/kernel/perf_event_paranoid`.
  - The uProf kernel driver is not required for the perf path on recent kernels.
- Windows: admin needed for OS-level data; an AMDPowerProfiler driver ships in the installer.
  - Attaching to a process owned by another account (SYSTEM, other user) fails: run uProf as the same account.
  - Pcm with Hyper-V needs `bcdedit /set hypervisorperfmon system` plus reboot.
- Containers:
  - Docker on Linux needs `--cap-add=CAP_SYS_ADMIN` inside, or attach from the host via `--pid` and pass `--bin-path/--src-path` at report time.
  - VMs: KVM, Hyper-V, ESXi, Xen, AWS/Azure/GCP are supported with caveats (ESXi may over-count;
  - KVM may drop core PMC samples).
- Build with `-g -fno-omit-frame-pointer` for `-g` call graphs, or use `--call-graph dwarf:<bytes>` / `fpo`.
  - Do not install uProf under a non-ASCII path.
- `AMDuProfCLI info --system` and the AMDSystemCheck tool (JSON output in 6.0) validate the host.

## Core usage
- `AMDuProfCLI collect --config tbp -g -o /tmp/p -- ./app args` — timer profile with call graph.
- `AMDuProfCLI collect --config ibs -a -d 10 -o /tmp/p` — system-wide IBS for 10 s (`-a/--system-wide`).
- `AMDuProfCLI collect --config hotspots --call-graph dwarf:2048 -o /tmp/p -- ./app` — predefined hotspot set.
- `AMDuProfCLI report -i /tmp/p --detail --group-by thread --cutoff 20 --report-output /tmp/p/out.csv` — CSV report.
- `AMDuProfCLI profile --config tbp -o /tmp/p -- ./app` — collect + report.
- `AMDuProfCLI diff --baseline /tmp/a --with /tmp/b -o /tmp/d` — markdown diff.
- `AMDuProfCLI timechart -e power -d 30 -t 1000 -f csv -o /tmp/t` — power/frequency over time.
- Discover: `AMDuProfCLI info --list collect-configs`;
  - `info --collect-config <name>`;
  - `info --list predefined-events|pmu-events|trace-events|view-configs|gpu-events`;
  - `info --pmu-event pmcx76`.

## Lesser-known features
### Collection
- **Predefined `--config` names**
  - `overview`, `hotspots`, `threading` (Linux, Zen3/4/5), `tbp`, `assess`, `assess_ext`, `data_access`, `inst_access`, `branch`, `cpi`, `ibs`, `memory` (IBS Op, false cache-line sharing), plus `gpu`; 6.0 adds a Pipeline utilization config (Zen4+).
  - `--config` is repeatable.
  - The `overview` and `threading` configs are the heavy ones.
- **Raw events**
  - `-e event=pmcx76,interval=250000,user=1,os=0,cmask=0,inv=0,umask=0x0` or `event=ibs-op,ibsop-count-control=1,ibsop-l3miss=1` / `event=ibs-fetch,ibsfetch-l3miss=1`;
  - `timer` and `predefined` names too;
  - `-e ...,call-graph` per event;
  - `loadstore` (Windows IBS).
  - Check each event with `info --pmu-event`.
- **Simultaneous IBS + PMC** — new in 6.0; before that, combined PMC+timer runs could lose samples.
- **Delayed and paused start**
  - `--start-delay <s>`, `--start-paused`, `-d <s>`, `-b/--terminate` (stop the app at the end of `-d`), `--interval`, `-F/--frequency`, `--affinity <cores>`, `--no-inherit`, `-w <dir>`, `--env-var k=v:k2=v2`, `-p <pid[,..]>` (up to 512 pids), `--tid` (Linux), `-c <cpus>`.
- **Call-graph control**
  - `-g` (frame pointers), `--call-graph <fp|dwarf|fpo>:<bytes>` (Linux, 16-32768, default 1024), `--call-graph-depth` (Linux 2-1024, default 32), Windows form `--call-graph I:D:S:F`. 6.0 improves call stacks for attach.
- **Branch records**
  - `--branch-filter u,k,any,any_call,any_ret,ind_call,ind_jmp,cond,call` (LBR style, PMC events only) feeds "Taken Branch Analysis" in the CSV.
- **Pause/resume from code**
  - link `libAMDProfileController.a` / `AMDProfileController.lib` (header `AMDProfileController.h`), launch with `--start-paused`, call `amdProfileResume()` / `amdProfilePause()` (fast, slips a few instructions) or `amdProfileStrictResume()` / `amdProfileStrictPause()` (exact, slower).
  - Do not mix the two groups in one run.
  - Python: `amd_instrument.py` (`amd_profile_resume/pause/strict_*`, Python 3.7+, set `PYTHONPATH` to `lib/x64/python`).
- **Domain/task API**
  - `amdTaskBegin`/`amdTaskEnd` with domains name user code blocks, summed per (domain, task) per thread;
  - nested domains are not allowed. 6.0 adds ITT Task/Event on Windows/FreeBSD and the Frame API on all three OSes.
- **Guest profiling**
  - `--kvm-guest <pid>` with `--guest-kallsyms`, `--guest-modules`, `--guest-search-path` profiles a KVM guest from the host.
- **Ring buffer on Windows**
  - `--limit-data <MB>` with `--overwrite`;
  - `-m/--mmap-pages` (Linux) tunes perf buffers;
  - `--limit-size` may be deprecated.
- **Logging** — `--log-path` (env `AMDUPROF_LOGDIR`), `--enable-log`, `--enable-logts`.
### Tracing (Linux)
- `collect --trace osrt|func|memory|mpi|openmp|gpu` (combinable).
  - OS runtime: `--osrt-event syscall`, `--osrt-threshold syscall:1000000` (ns), `--osrt-funcs`; user functions: `--func <list>`, `--exclude-func`, `--func-size`; memory: `--memory-threshold`;
  - MPI: `--mpi-impl mpich|openmpi`, `--mpi-scope lwt|full`;
  - OpenMP: `--openmp-impl ompt|omplib`, `--openmp-scope full|basic`. 6.0: tracing overhead reduced, linked-module functions traceable, lock-contention analysis for GCC OpenMP (omplib).
  - OpenMP tracing cannot attach to a running process;
  - OpenMP tracing unsupported on RHEL 7.
- GPU (Instinct MI200/MI300):
  - `--trace gpu` and `--ip-block SQ`;
  - `info --list gpu-events`.
  - Importing GPU profile DB is not supported.
- Python profiling is eBPF-based (Linux, hotspots);
  - `info --bpf` shows readiness;
  - `report --python-show-all` includes non-user frames.
### Reporting
- **Views and sorts**
  - `--view <config>` (`info --list view-configs`), `-s event=<ev>,metric=cpu_time|total_cpu_time|self_time|total_time`, `--cutoff n` (default 10, 0 = all), `--show-percentage`, `--show-sample-count`, `--show-event-count`.
- **Time slicing**
  - `--time-filter T1:T2` and `--agg-interval <ms>` aggregate by time window;
  - handy for phase analysis.
- **Source and asm**
  - `--disasm`, `--disasm-style att|intel`, `--disasm-only`, `--disasm-full`, `--src-path`, `--bin-path`, `--symbol-path`, `--symbol-server`, `--show-sys-src`. 6.0 added relative paths for these.
  - `--inline` expands inlined frames (not on Windows, slower).
- **IMIX**
  - `--imix [--imix-group-by ...]` instruction-mix breakdown, IBS data and native binaries only;
  - unsupported ops show as BAD DASM.
- **Cache-line views**
  - `--show-all-cachelines`, `--limit-cacheinfo n` for the memory config's false-sharing report.
- **Housekeeping**
  - `--ignore-system-module`, `--stdout`, `--retranslate`, `--remove-raw-files`, `--export-session` (portable archive).
- **Diff eligibility**
  - `diff --baseline <s> --with <s>` needs same events, duration, data limit and `--inline` setting, and not system-wide;
  - one base, multiple non-base sessions;
  - output is markdown.
### AMDuProfPcm (system metrics)
- `AMDuProfPcm -m ipc,l3 -a -d 10 -O /tmp/pcm -- ./app`;
  - options:
  - `-m <metric>` (`ipc`, `memory`, `l3`, `xgmi`, `pcie`, `dma`, `ccm_bw`...), `-A system|package|ccx|core`, `-C` cumulative, `-I <ms>` logging interval (min 1000), `-t <ms>` multiplex interval, `-O <dir>`, `--html` (Zen3+;
  - also JSON/CSV), `top` live console mode, `-c core=0`, `-p <pid>`.
- Two modes:
  - perf (Linux default, shareable, process tracking only with `-A system`) and `--msr` (root, or after `AMDPcmSetCapability.sh`;
  - `modprobe msr`, disable the NMI watchdog `echo 0 > /proc/sys/kernel/nmi_watchdog`).
  - Windows/FreeBSD default to MSR-style.
  - Data Fabric metrics on Zen4+ need kernel 6.0+.
- Multiplex interval in perf mode:
  - write ms to `/sys/devices/cpu/perf_event_mux_interval_ms` (core), `/sys/devices/amd_l3/...` (L3), `/sys/devices/amd_df/...` (DF).
- Roofline:
  - `AMDuProfModelling.py` (needs python3 and matplotlib).
  - Zen2 lacks the HTML report;
  - roofline works on Zen2-5.

## Reading the output
- CSV report sections:
  - EXECUTION, PROFILE DETAILS, MONITORED EVENTS, 10 HOTTEST FUNCTIONS, TAKEN BRANCH ANALYSIS SUMMARY, 10 HOTTEST PROCESSES/MODULES/THREADS;
  - with `--detail`:
  - PROFILE REPORT FOR PROCESS (THREAD/MODULE/FUNCTION SUMMARY, LAST BRANCH RECORD, Function Detail Data, CALLGRAPH).
  - Parse by section header, not line number.
- Sample counts are not time: multiply by the sampling interval;
  - EBP skid means line-level attribution is blurry, use IBS for line/instruction-exact data.
  - IBS-Op counts ops, not cycles.
- uProf can estimate profiling overhead in the GUI (5.1+); use it when a config is heavy.
- Timechart CSVs hold per-core frequency, power, thermals per interval (min 10 ms, default 1000).

## Headless and agent use
- The CLI is the whole story: `collect`/`report` in two steps, or `profile`, output CSV for scripts.
  - `--report-output` ending in `.csv` writes a file, otherwise a directory.
  - `--stdout` prints the report to the terminal.
- CI loop: `AMDuProfCLI collect --config tbp -g -o $D -d 30 -- ./bench;
  - AMDuProfCLI report -i $D --detail --cutoff 0 --report-output $D/r.csv;
  - AMDuProfCLI diff --baseline $BASE --with $D -o $D/diff`.
  - `AMDuProfPcm ... --html/--json` gives a machine-readable metric set.
- Attach to running services with `-p <pid>` and `-d`, finish with `report --bin-path`/`--src-path` pointing at the build output when profiling from the host.

## Gotchas
- Binaries must not be packed/obfuscated;
  - stripped binaries lose symbols (set `--symbol-path` / `--bin-path`).
- A combined PMC + timer run may lose samples; keep IBS and MPI profiling separate (huge datasets).
- The first-generation EPYC B1 stepping exposes one PMC;
  - ESXi guests can over-count;
  - Java runs over an hour may mis-attribute;
  - Zen6 may miss some IBS-FETCH samples when IBS-FETCH and IBS-OP are configured together;
  - RHEL 8.2 IBS and cache analysis throws NMI errors.
- CPU profiling on Windows is off while Hyper-V is on.
  - FreeBSD 16 only;
  - for older FreeBSD use v5.3.
  - Pressing Ctrl-C during report with `--symbol-server` may crash.
- Importing a session in the GUI with `--category cpu` and thread timeline may crash the GUI.

## Related
`vtune` (Intel), `perf` (Linux perf; uProf's perf path), `tracy`, `flamegraphs`, `bpf-tools` (eBPF Python profiling), `gpu-profilers`, `windows` reference for ETW/WPA side.
