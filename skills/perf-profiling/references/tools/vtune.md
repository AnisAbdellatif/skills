# Intel VTune Profiler
Intel's CPU/GPU/NPU performance profiler: hotspots, threading, microarchitecture (top-down), memory access, I/O, HPC and offload analyses, driven from a GUI or the `vtune` CLI. Free, ships in the oneAPI Base Toolkit or standalone.
Platforms: profiles 64-bit Linux and Windows targets (native C/C++/Fortran, Java, .NET, Python, DPC++/SYCL, OpenMP/MPI; GPU analysis on Intel GPUs with Linux kernel 4.11+ or Windows; remote Linux targets over SSH); hosts run Linux (RHEL 9/10, Ubuntu 22.04/24.04/25.04, SLES 15 SP7, Debian 12, Fedora 42/43, WSL2) and Windows 11 / Server 2022/2025 (Visual Studio 2022/2026 integration); FreeBSD support returned in 2026.4; macOS, Android, iOS and consoles are not in the supported OS list.
Checked against: VTune Profiler 2026.7 release notes (Nov 2026) and user guide 2026-1, read Dec 2026. Sources: https://www.intel.com/content/www/us/en/docs/vtune-profiler/user-guide/2026-1/ , https://www.intel.com/content/www/us/en/developer/articles/release-notes/vtune-profiler/current.html

## How it works
- Three collectors.
  - **User-mode sampling** (`sampling-mode=sw`): timer-driven, default 10 ms, about 5% overhead, per process/tree only, no driver needed.
  - **Hardware event-based sampling** (EBS, `sampling-mode=hw`): PMU counters, system-wide including kernel, low overhead, needs the Intel sampling driver or Linux perf ("driverless").
  - **Tracing/instrumentation**: ITT API tasks/frames, threading runtime hooks (TBB, OpenMP, MPI), GPU runtime (Level Zero, OpenCL).
- Results are a result directory (`r001hs`, `r002ue`...) holding raw data and a finalized database;
  - finalization resolves symbols/sources, and can be redone (`-finalize`) with better search dirs.
- EBS needs a genuine Intel CPU.
  - On AMD or other CPUs only user-mode sampling is promised (and instruction analysis may be off); use `amd-uprof` there.
  - PMU-based analyses also work in VMs that virtualize the PMU (VMware, KVM, Xen, Hyper-V, Parallels).
- Top-down microarchitecture metrics (Retiring, Bad Speculation, Front-End Bound, Back-End Bound, split into Memory/Core) come from `uarch-exploration` (formerly General Exploration).

## Use it for / not for
- Use:
  - which function/loop burns cycles (hotspots), why a core is stalled (uarch-exploration), cache/DRAM/NUMA bandwidth (memory-access), lock/wait/imbalance in threaded code (threading), GPU offload efficiency (xpu-offload), I/O and PCIe/DRAM traffic (io), before/after diffs, OpenMP/MPI HPC summary (hpc-performance).
- Not for:
  - AMD CPU microarchitecture (use `amd-uprof`), Apple/Android targets (use `instruments`, `simpleperf`), always-on production tracing, non-x86 targets, sub-10 ms user-mode sampling.

## Setup and permissions
- Linux install dirs: `/opt/intel/oneapi/vtune/latest` (root) or `$HOME/intel/oneapi`;
  - `source <install>/env/vars.sh` (or `setvars.sh`) to get `vtune` on PATH.
  - Windows: `C:\Program Files (x86)\Intel\oneAPI`, `vtune-vars.bat`/`setvars.bat`; the Windows sampling driver is installed via `sep-vars.cmd` / the installer.
- Linux kernel knobs for EBS and system-wide/uncore data:
  - `/proc/sys/kernel/perf_event_paranoid` = 0 (or the Intel driver);
  - ptrace scope (`kernel.yama.ptrace_scope`) can block attach;
  - for `uarch-exploration` raise the open-files limit in `/etc/security/limits.conf` to about 100 x logical CPUs (`nofile`).
- Driverless EBS via perf needs Linux kernel 4.18 to 6.11 and `/sys/bus/event_source/devices/cpu/format`;
  - remote driverless targets can use `-target-system=ssh:user@host[:port]` or `get-perf-cmd:<pmuName>` to print the perf command to run on the target.
- Build with `-g` and keep optimization (`-O2`/`-O3`), not stripped.
  - DPC++: `-gline-tables-only -fdebug-info-for-profiling`.
  - Java/.NET/Python are attributed through their runtimes; use `-mrte-mode`.
- Projects cannot be created from the CLI.
  - The GUI has a "Command Line..." button on the analysis configuration that prints the exact `vtune` command.

## Core usage
- Syntax: `vtune <-action> [-action-option] [-global-option] [--] <target> [target-options]`.
  - Actions: `collect`, `collect-with`, `report`, `import`, `finalize`, `command`, `archive`, `version`, `help`.
  - Words can be abbreviated (e.g.
  - `-opt-n`).
- `vtune -collect hotspots -result-dir r001hs -- ./app args`
- `vtune -collect uarch-exploration -knob collect-memory-bandwidth=true -- ./app`
- `vtune -collect threading -- ./app` ;
  - `vtune -collect memory-access -knob analyze-mem-objects=true -- ./app`
- `vtune -report summary -r r001hs` ;
  - `vtune -report hotspots -r r001hs -group-by function -format csv -report-output hs.csv`
- Attach:
  - `vtune -collect hotspots -target-pid 1234 -duration 30` ;
  - system-wide EBS:
  - `vtune -collect hotspots -knob sampling-mode=hw -analyze-system -duration 20`.
- Help per analysis: `vtune -help collect threading`, `vtune -help report callstacks`.
- Analysis types for `-collect`:
  - `hotspots`, `threading`, `memory-consumption` (Linux), `hpc-performance`, `uarch-exploration`, `memory-access`, `io`, `system-overview`, `gpu-hotspots`, `xpu-offload` (replaced GPU Offload and NPU Exploration in 2026.1), `performance-snapshot`, plus preview `anomaly-detection`, `graphics-rendering`, and `fpga-interaction`.
  - Deprecated: `sgx-hotspots`, `tsx-*`, `cpugpu-concurrency`, `gpu-profiling`.

## Lesser-known features
### Collection control
- **Pause/resume and marks**
  - start with `-start-paused`, then from another shell `vtune -command resume -r r001hs`;
  - also `pause`, `stop`, `status`, and `mark` (timestamped mark visible in the timeline).
  - Use `-resume-after <ms>` to skip startup.
  - In code, ITT `__itt_pause()`/`__itt_resume()` do the same (ittapi: https://github.com/intel/ittapi; specifics not re-verified here).
- **Ring buffer**
  - `-ring-buffer=<seconds>` keeps only the last N seconds of data so a long run that eventually misbehaves stays small;
  - with `-command stop` or app exit you get the tail.
  - `-data-limit <MB>` (default 500, `0` = unlimited) caps raw data.
- **Finalization modes** — `-finalization-mode=full|fast|deferred|none`;
  - `fast` is the default.
  - Use `none` or `deferred` on the target and `-finalize -r dir -search-dir /path/to/syms` on the workstation.
  - `-discard-raw-data` shrinks results but blocks re-finalization.
- **Per-process tracing strategy**
  - `-strategy "proc1:trace,proc2:notrace"` toggles tracing per process in a multi-process app (not for EBS).
  - `-follow-child` for spawned processes, `-trace-mpi` for rank traces.
- **Duration forms**
  - `-duration unlimited`;
  - `-return-app-exitcode` makes the wrapper exit with the app's code (CI-friendly);
  - `-quiet`, `-no-summary`.
- **Custom event sets**
  - `vtune -collect-with runsa -knob event-config=CPU_CLK_UNHALTED.THREAD:sa=2000003,INST_RETIRED.ANY:sa=2000003 -- ./app`;
  - `-knob sampling-interval=<ms>` (user-mode minimum 10 ms single CPU, 15 ms multi-core).
  - `-knob enable-stack-collection=false` and `-knob stack-size=<bytes>` trade stack quality for overhead.
- **Hotspots extras**
  - `-knob enable-characterization-insights=true` adds microarchitecture insights;
  - `-knob analyze-loops=true`, `-knob enable-context-switches=true` (wait/off-CPU view), `-knob enable-driverless-collection=true`, `-knob collecting-mode=hw-tracing` (precise tracing on supported CPUs).
- **Memory-access knobs**
  - `-knob analyze-mem-objects=true` (Linux, Haswell+;
  - attributes accesses to allocated objects), `-knob mem-object-size-min-thres=<bytes>`, `-knob dram-bandwidth-limits=true`, `-knob analyze-openmp=true`.
- **IO analysis knobs**
  - `collect-pcie-bandwidth`, `mmio`, `iommu`, `dpdk`, `spdk`, `kernel-stack`;
  - power/throttling:
  - `analyze-power-usage`, `analyze-throttling-reasons`.
- **ITT user tasks**
  - instrument domains/tasks/frames with the ITT API and enable `-knob enable-user-tasks=true` (for `uarch-exploration`) to get task-level metrics. 2026.1 added choosing the top ITT domain in GUI/CLI; 2026.3 made the ITT reference collector cross-platform.
### Reporting
- **Groupings and filters**
  - `-group-by <name>` (`group-by=?` prints valid values:
  - `function`, `function-only`, `module`, `process`, `thread`, `source-file`, `source-line`, `basic-block`, `callstack`), `-filter col=val` or `col!=val` repeatable (`filter=?` lists), `-sort-desc col` (up to 3), `-limit N`, `-column`, `-cumulative-threshold-percent`, `-time-filter start:end`.
- **Reports**
  - `summary`, `hotspots`, `callstacks`, `top-down`, `gprof-cc` (gprof-style callers/callees), `hw-events`, `timeline`, `affinity`, `platform-power-analysis`, `exec-query`, `vectspots`.
  - Formats: `-format csv|text|json`, `-csv-delimiter`, `-report-output file`, `-report-width`.
- **Source-level CLI**
  - `-report hotspots -source-object function=foo -group-by source-line` (kernel:
  - `-source-object computing-task=<kernel>`), `-inline-mode`, `-loop-mode`, `-source-search-dir`, `-call-stack-mode all|user-only|user-plus-one`.
- **Diff two runs**
  - `vtune -report hotspots -r r001hs -r r002hs` gives Result 1 / Result 2 / Difference columns;
  - positive difference = result 2 improved, negative = regression.
  - Same analysis type (or common metrics) only.
- **Descriptions in CSV**
  - `-report-knob show-descriptions=true` (2026.7) adds metric descriptions to grid CSV.
- **Perfetto out**
  - `vtune -report timeline -format json` writes a Perfetto-loadable JSON trace (2026.7) that opens in `ui.perfetto.dev` or Firefox Profiler-style viewers;
  - Perfetto JSON can be imported back into VTune.
### Import and cross-tool
- **Import perf data**
  - `perf record -o x.perf --call-graph dwarf -e cpu-cycles,instructions ./app`, then `vtune -import x.perf -result-dir r_imp`.
  - Also imports `.tb6/.tb7`, CSV (add to existing result with `-result-dir`), and SoC Watch `*.pwr`.
- **AI Assistant** (2026.4, Linux first)
  - agent plus MCP server in `<install-dir>/vtune-profiler-ai-assistant` (readme there);
  - lets an LLM drive collection and reports.
- **Cheat sheet PDF**
  - https://www.intel.com/content/dam/develop/external/us/en/documents/vtune-profiler-cheat-sheet.pdf (CLI syntax reference).

## Reading the output
- **Summary page** first:
  - Elapsed Time, CPU Time, Effective CPU Utilization, top hotspots, top tasks.
  - In `uarch-exploration`, read the top-down tree breadth first (Retiring high = good;
  - Back-End Bound > Memory Bound/Core Bound;
  - Front-End Bound > Latency/Bandwidth) and only drill into red/highlighted metrics.
  - Thresholds come from the tool, not rules of thumb.
- **CPU Time vs Elapsed**:
  - Idle/Spin/Overhead time classification in `threading`; "Effective Time" vs "Spin Time" separates useful work from busy-waiting.
- `[Unknown]` module/function frames mean unresolved symbols:
  - set `-search-dir`, rebuild with `-g`, and re-run `-finalize`.
- User-mode sampling attributes by wall-clock timer ticks, so it favors long-running functions;
  - EBS "skid" is smaller with precise events but still attributes to the next instruction.

## Headless and agent use
- Everything is scriptable:
  - run `vtune -collect ... -quiet -result-dir out`, then `vtune -report hotspots -r out -format csv -report-output hs.csv -limit 30` and parse CSV/JSON.
  - `-format json` is available for reports.
  - `collect` and `report` can't be combined in one command.
- If `-r` is omitted, the latest result is used.
  - Use explicit `-result-dir` for reproducible paths in CI.
- Remote:
  - `-target-system=ssh:user@host` collects on a Linux target and finalizes locally;
  - or run collection on the target and copy the result dir plus `-search-dir`.
- Web/GUI-less viewing:
  - the GUI can open the result later;
  - the 2026.4 AI Assistant (MCP) is the agent-native route.
- Diff in CI: two `-report hotspots` with both `-r` give machine-readable regressions.

## Gotchas
- Analysis availability depends on CPU generation:
  - many analyses need recent Intel Xeon/Core (EBS-based microarchitecture views are not available on AMD, Arm).
  - The tool tells you at `vtune -help collect <type>` / in the GUI which hardware events are missing.
- `sampling-mode=sw` cannot profile system-wide or the kernel and has a 10 ms fixed interval;
  - use `hw` for short functions.
- GPU analyses require Linux kernel 4.11+ or Windows, and the Intel graphics driver instrumentation;
  - not for NVIDIA/AMD GPUs.
- Multiplexing noise on EBS when many events are requested (`uarch-exploration`):
  - short runs have unreliable numbers;
  - run longer or narrow metrics.
- Result directories can be GBs; use `-data-limit` and `-ring-buffer`.
- `-target-duration-type` is deprecated; use `-knob sampling-interval`.
  - Check `vtune -help` of the installed version; knob names have changed across releases (General Exploration became `uarch-exploration`).

## Related
`amd-uprof` (AMD CPUs), `perf` (Linux perf: driverless VTune uses it, and VTune imports its data), `perfetto-recording` / `trace-processor` (timeline JSON), `tracy` (instrumentation), `gpu-profilers` (non-Intel GPUs), `flamegraphs`.
