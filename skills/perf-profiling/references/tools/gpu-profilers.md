# GPU profilers
Map of the GPU profiling tools and which question each one answers: RenderDoc (frame capture and debugging), NVIDIA Nsight Systems / Nsight Graphics / Nsight Compute, Microsoft PIX, Apple Xcode Metal tools, Android GPU Inspector (and its successor), and Perfetto GPU data sources. Pick by GPU vendor and API first, then by question (timeline, per-draw cost, per-kernel hardware counters).
Platforms: RenderDoc captures Vulkan, D3D11, D3D12, OpenGL, OpenGL ES on Windows, Linux, Android and Nintendo Switch; Nsight Systems/Compute/Graphics profile NVIDIA GPUs on Windows and Linux (Linux Arm64 and Jetson/QNX variants in places); PIX is Windows only (D3D12, Xbox via GDK not verified here); Xcode Metal tools target Apple GPUs on macOS, iOS, iPadOS, tvOS, visionOS (hosted on macOS only); AGI / Android Performance Analyzer target Android GPUs (Adreno, Mali, PowerVR); Perfetto GPU sources collect on Android and Linux, viewed in a browser anywhere. No console tooling here beyond RenderDoc on Switch.
Checked against: RenderDoc v1.47 (Oct 2026) docs, Nsight Systems 2026.6 user guide, Nsight Compute 2026.4 CLI guide, Nsight Graphics product page, PIX on Windows blog docs (accessed Dec 2026), Perfetto GPU docs, AGI landing page (Sep 2026). Apple Xcode docs could not be fetched (JS-rendered), so that section is unverified. Sources: https://renderdoc.org/docs/, https://docs.nvidia.com/nsight-systems/UserGuide/index.html, https://docs.nvidia.com/nsight-compute/NsightComputeCli/index.html, https://developer.nvidia.com/nsight-graphics, https://devblogs.microsoft.com/pix/documentation/, https://perfetto.dev/docs/data-sources/gpu, https://developer.android.com/agi

## How it works
- Three layers of GPU data.
  - (1) **Timelines**: CPU API calls, queue submissions, kernel/draw ranges, memcpy, sync (Nsight Systems, PIX timing capture, Metal System Trace, AGI system profile, Perfetto render stages).
  - (2) **Per-workload hardware counters/metrics**: replay a kernel or draw many times to collect SM/cache/memory counters (Nsight Compute, Nsight Graphics GPU Trace, PIX GPU capture, Xcode GPU counters).
  - (3) **Frame capture/inspection**: record all API calls of one frame, replay and inspect state/resources/shaders (RenderDoc, PIX GPU capture, Nsight Graphics Frame Debugger, Xcode GPU capture).
- Hardware counters are vendor-specific and usually need a vendor driver feature; tools that replay change timing, so do not trust wall-clock from replayed passes.

## Use it for / not for
- **Nsight Systems (`nsys`)**: where is GPU time relative to CPU; kernel launch gaps, memcpy overlap, NCCL/MPI, CUDA/Vulkan/DX12/OpenGL API timelines, NVTX ranges.
  - First stop on NVIDIA.
- **Nsight Compute (`ncu`)**: why is one CUDA kernel slow (SOL throughput, occupancy, memory tables, SASS/source). Kernel-level, replay-based.
- **Nsight Graphics**: frame debugger, GPU Trace (timeline plus hardware unit throughput), shader profiler, ray tracing inspector for D3D12, Vulkan, OpenGL, OpenXR on NVIDIA.
- **RenderDoc**: correctness and inspection of one frame (draw state, textures, shader debugging, pixel history) on any vendor; limited performance data (an optional counter viewer, vendor-dependent).
- **PIX on Windows**: D3D12 captures and timing;
  - GPU captures with counters, timing captures (CPU samples, context switches, file IO, memory), `pixtool` CLI, TDR debugging.
- **Xcode Metal tools**: Metal frame capture, shader profiler, counters, Metal System Trace (Instruments) on Apple GPUs.
- **AGI / Android Performance Analyzer**: Android GPU system profile and frame profile (Vulkan, OpenGL ES) on Adreno, Mali, PowerVR;
  - Google says Android Performance Analyzer is the new recommended tool for game profiling (public beta, per AGI landing page 2026-09).
- **Perfetto GPU data sources**: GPU frequency, counters, render stages, memory tracks as part of a whole-system trace; the open, scriptable path on Android/Linux.
- Not for: CPU-only hotspots (use `perf`, `vtune`, `amd-uprof`), cross-vendor counter comparisons, release telemetry.

## Setup and permissions
- NVIDIA counters: by default the driver requires elevated permission (`ERR_NVGPUCTRPERM`).
  - Run as root/Administrator or enable counter access for all users in the driver/OS settings (see https://developer.nvidia.com/ERR_NVGPUCTRPERM); on mobile/L4T profile as root.
  - `nsys` on Windows must run as administrator; on Linux the recommended mode is non-root installed in a directory you own;
  - `sudo` enables system-wide CPU sampling and ftrace;
  - `--run-as` keeps the app unprivileged.
- Linux CPU sampling in `nsys` also needs `perf_event_paranoid <= 2` and no seccomp blocking `perf_event_open`.
- `ncu` serializes processes because HW counters can be owned by one process at a time; clock control locks clocks by default (on L4T use `jetson_clocks`).
- RenderDoc: build must match OS and bitness (64-bit process needs 64-bit RenderDoc); capture key F12 or Print Screen; in-app API (`RENDERDOC_API`) for programmatic captures.
- PIX: install from Microsoft; add `WinPixEventRuntime` markers to the game for readable captures; `pixtool.exe` installs to `%programfiles%\Microsoft PIX`.
- Perfetto: producers register data sources with vendor suffix (`gpu.counters.adreno`, `gpu.renderstages.mali`); the trace config must use the exact suffixed name.

## Core usage
- `nsys profile --trace=cuda,nvtx,osrt -o report ./app` then `nsys stats report.nsys-rep` (default reports include `cuda_api_sum`, `cuda_gpu_kern_sum`, `cuda_gpu_mem_time_sum`, `cuda_gpu_mem_size_sum`, `nvtx_sum`, `osrt_sum`).
- `ncu --set full -k regex:myKernel -c 5 -o prof ./app` (kernel filter, launch count), open with `ncu-ui prof.ncu-rep`; or add `--csv` for terminal output.
- RenderDoc: File > Launch Application, press F12 in the app, open the capture; Event Browser for draws, Texture Viewer, Pipeline State, Mesh Viewer, API Inspector.
- PIX: `pixtool.exe open-capture citydemo.pix3 save-event-list events.csv --counter-groups=D3D*` (documented example; see `pixtool --help`).
- Perfetto (Android): add `gpu.counters`, `gpu.renderstages`, plus `linux.ftrace` with `power/gpu_frequency` and `gpu_mem/gpu_mem_total` to the trace config.
- Cross-tool habit: annotate code with NVTX / PIX events / debug markers / Perfetto slices so every tool shows named regions.

## Lesser-known features
### Nsight Systems (`nsys`, 2026.6)
- **Commands** — `profile`, `launch` + `start` + `stop` (interactive), `stats`, `analyze` (expert-system rules on a report), `export`, `import` (convert `.qdstrm` to `.nsys-rep`), `finalize` (process `stop --defer-report` data later), `status` (environment suitability), `sessions list`, `recipe`, and new `query`, `survey`, `docs`.
- **Capture ranges** — `--capture-range=cudaProfilerApi|nvtx|hotkey` with `--capture-range-end`; then `nsys start -c cudaProfilerApi` / `nsys launch -w true ./app`.
  - Use `cudaProfilerStart()/Stop()` or NVTX ranges to bound the trace;
  - `-d` duration and `-y` delay also work.
- **Trace selection** — `--trace=` takes a comma list (no spaces): `cuda, cuda-sw, opengl, vulkan, dx11, dx12, wddm, nvtx, osrt, cudnn, cublas, cusolver, cusparse, mpi, nccl, openmp, openacc, openxr, python-gil, gds, nvvideo, none` with `-annotations` variants for DX/Vulkan/OpenGL.
  - Reflex SDK latency markers are collected when DX or Vulkan tracing is on.
- **GPU metrics sampling** — `--gpu-metrics-devices=all|<ids>` (`=help` lists), `--gpu-metrics-frequency`, `--gpu-metrics-set` (`=help`): SM utilization, memory throughput over time; also `--nic-metrics`, `--cpu-metrics`, `--event-sample`.
- **CUDA extras** — `--cuda-memory-usage=true` tracks allocations; `--cuda-graph-trace=graph|node`; `--pytorch=functions-trace-shapes,autograd-nvtx` for PyTorch.
- **Stats reports** — `nsys stats -r cuda_gpu_kern_sum,cuda_api_sum --format csv,column report.nsys-rep`: reports are scripts (custom dirs via `--report-dir` or `NSYS_STATS_REPORT_PATH`);
  - `--help-reports` lists them;
  - `--timeunit`; formats `column, table, csv, tsv, json, hdoc, htable`; output to console (`-`), file basename, or a command (`@cmd`).
- **Expert rules** — `nsys analyze report.nsys-rep` runs rule-based diagnostics (`--help-rules`); good as a first pass.
- **Export** — `nsys export --type sqlite|hdf|jsonlines|arrow|arrowdir|parquetdir|info`, with `--tables` regex subset, `--include-json`, `--include-blobs`; the SQLite schema (`CUPTI_ACTIVITY_KIND_KERNEL`, `NVTX_EVENTS`, ...) is the stable analysis interface.
- **Agent-friendly new commands** — `nsys query report.nsys-rep --sql "SELECT ..." --format jsonl` (single read-only SELECT/WITH, `--max-rows` 100 default up to 1000, `--max-chars`, `--timeout` 10 s default up to 60; large event tables need LIMIT/GROUP BY/aggregate);
  - `nsys survey report.nsys-rep -f jsonl` summarizes platform, event sources, tables and applicable recipes;
  - `nsys docs "NVTX capture ranges"` searches the installed docs.
  - First query exports Parquet beside the report (`<report>_pqtdir`), so the directory must be writable.
- **Multi-report** — `nsys recipe` runs post-collection analysis over several reports (plots, statistics).
- **Sessions** — `--session-new=name`, `nsys launch --session=name` run concurrent collections.
- Notes: launched process is terminated when collection ends (even with `--duration`) unless disabled; CLI option names are case-sensitive; Windows needs admin.
### Nsight Compute (`ncu`, 2026.4)
- **Replay modes** — `--replay-mode kernel` (replays each kernel transparently), `application` (relaunch whole app; needs determinism), `range` and `app-range` (profile ranges delimited by `cu(da)ProfilerStart/Stop` or NVTX); application replay has buffer and kernel-matching options (see the CLI guide).
- **Selecting what to profile** — `-k <name|regex:...>` (also `--kernel-name`, `--kernel-name-base demangled`), `--kernel-id context:stream:name:invocation`, `-s` skip, `-c` count, `--launch-skip`, `--launch-count`, `--nvtx --nvtx-include "A_range/"` (push/pop ranges with trailing `/`, start/end with `]` forms; supports `Domain@Range`, `regex:`), `--range-filter`, `--devices`, `--target-processes all` with `--target-processes-filter`, and CPU call-stack filters `--call-stack-type native|python` with `--native-include/--python-include`.
- **Sets, sections, metrics** — `--list-sets`, `--list-sections`, `--set basic|full|...`, `--section <id|regex:>`, `--metrics name,regex:...,group:...,breakdown:...,pmsampling:...`, `--query-metrics` (with `--query-metrics-mode base|suffix|all`, `--chips`), `--list-metrics`.
  - Metrics are named `base.suffix` like `sm__throughput.avg.pct_of_peak_sustained_elapsed`.
- **PM sampling** — `--metrics pmsampling:<metric>` adds a timeline of single-pass metrics inside the kernel.
- **Rules** — `--apply-rules yes`, `--list-rules`, `--rule <id>`: built-in guidance text per section; custom `.section`/`.py` rules via `--section-folder`.
- **Source correlation** — build with `-lineinfo`; `--import-source yes --source-folders <dirs>` embeds CUDA source into the report; `--import-sass` default yes.
- **Output** — `-o file`/`--export`, `-f`, `--import file.ncu-rep --page details|raw|source --csv`, `--open-in-ui`, filtering an imported report into a new one with `--import` + `--export` + filters.
- **CUDA graphs** — `--graph-profiling node|graph` (profile kernel nodes or whole graph).
- **Multi-process and MPI** — `ncu --target-processes all -o <report-name> mpirun [mpi args] <app>` (one report per rank via a wrapper script using `$OMPI_COMM_WORLD_RANK`);
  - `--communicator tcp|shmem` for lockstep multi-process (kernel and range replay only).
- **Kernel renaming** — `--rename-kernels-path yaml` plus `--kernel-name-base demangled` makes noisy template names filterable.
### RenderDoc
- Free, MIT licensed; v1.47 current. Capture a single frame, replay on any machine; handles Vulkan, D3D11, D3D12, GL, GLES.
- **Remote/Android** — remote replay over network and Android capture; guide "How do I use RenderDoc on Android?"; Nintendo Switch supported.
- **In-app API** — trigger and configure captures from code, with capture options and overlay config;
  - UI extension via Python scripting (`qrenderdoc`, `renderdoc` modules); import/export captures; export to RGP profile ("How do I generate an RGP profile?") for AMD Radeon GPU Profiler.
- **Windows** — Performance Counter Viewer (vendor-dependent), Resource Inspector, Shader Viewer with source-level debug and edit/replace, Pixel History, Mesh Viewer, Timeline Bar, bookmarks (`Ctrl+B`, `Ctrl+1..0`) saved in captures, capture comments, custom visualization shaders, callstack capture with symbol resolution.
- Per-event GPU durations are only approximate; use RenderDoc for correctness, a vendor tool for cost.
### Nsight Graphics
- Standalone for D3D, Vulkan, OpenGL, OpenXR;
  - Windows (x64 and Arm64) and Linux (x64 and Arm64) downloads.
  - GPU Trace (full timeline with hardware unit throughput, cache hit rates, automated analysis), Frame Debugger, Shader Profiler (stall reasons, shader timing heatmap), Real-Time Shader Profiler, Ray Tracing Inspector, C++ Capture, Vulkan Shader Debugger, Pixel History.
  - Related: Nsight Aftermath SDK (D3D12/Vulkan GPU crash dumps) and Nsight Perf SDK (collect GPU metrics inside your app, built-in HUD).
### PIX on Windows
- Capture types: GPU captures, Timing captures (CPU samples, stalls and context switches, memory, Win32 file IO), System Monitor.
  - `WinPixEventRuntime` for markers; remoting to run UI and capture on different machines; programmatic capture triggering from game code;
  - TDR debugging, GPU memory/heap residency analysis, GPU selection on hybrid systems.
- `pixtool.exe` CLI: launch and capture, open captures, list counters, save event list CSV (with chosen columns such as timing and counters), force the D3D debug layer on playback, extract the capture screenshot, save render target or depth output (optionally up to a `--marker=` region).
  - Compare PIX's PNG output with a baseline for automated playback tests.
### Xcode Metal tools (not verified from official docs in this run)
- Metal frame capture and GPU counters in Xcode's Metal debugger, Metal System Trace in Instruments for CPU-GPU timeline and encoder/command-buffer timing, and the Metal HUD for on-device frame stats.
  - Use `instruments`/`xctrace` references for CLI recording; xctrace's Metal-related instrument settings are listed there.
  - Check Apple's current docs for exact options before scripting.
### Android GPU Inspector / Android Performance Analyzer
- AGI: system profile (system-wide trace of GPU, CPU, memory, battery, GPU counters) and frame profile (single-frame, Vulkan and OpenGL ES calls) on Adreno, Mali, PowerVR GPUs.
  - Docs now live at developer.android.com/agi; the page points to Android Performance Analyzer (public beta) as the new recommended game profiling tool.
  - Specific CLI flags not verified.
### Perfetto GPU
- Data sources: `gpu.counters` (periodic or instrumented), `gpu.renderstages`, `vulkan.memory_tracker`, `gpu.log`, and `linux.ftrace` events `power/gpu_frequency`, `gpu_mem/gpu_mem_total`, DRM scheduler events.
- `counter_period_ns` sets sampling; select counters by `counter_ids` or `counter_names` (not both; glob patterns if the producer sets `supports_counter_name_globs`).
- **Instrumented sampling** for GPGPU: `instrumented_sampling: true` or `instrumented_sampling_config` with `activity_name_filters` (`name_glob`, `name_base`), `activity_tx_include_globs`/`activity_tx_exclude_globs` (NVTX ranges, excludes win), and `activity_ranges {skip, count}`; counters like `sm__cycles_elapsed.avg`.
  - Multi-GPU and multi-machine traces carry `gpu_id` and `machine_id`;
  - `GpuInfo` packet records name, vendor, architecture, UUID.
- Android producers must use counter descriptor mode 1; mode 2 (interned descriptor per sequence) is recommended for GPGPU.
  - Counter groups: SYSTEM, VERTICES, FRAGMENTS, PRIMITIVES, MEMORY, COMPUTE, RAY_TRACING.

## Reading the output
- `nsys` timeline: look for GPU idle gaps between kernels (launch latency, CPU-bound, sync), memcpy not overlapped with compute, many tiny kernels.
  - `cuda_gpu_kern_sum` ranks kernels by total time;
  - `cuda_gpu_mem_time_sum` shows transfer cost.
- `ncu`: start from the GPU Speed Of Light section (compute vs memory throughput percent of peak), then Memory Workload and Warp State statistics; rule text suggests the next step.
  - `pct_of_peak_sustained_elapsed` is relative to peak over elapsed cycles.
- GPU Trace / PIX / Metal: draw-level duration plus unit utilization; high "top limiter" unit tells the bound resource.
- RenderDoc: read event state, not timing; texture "writes/reads" markers on the Timeline Bar show where a resource is used in the frame.
- Perfetto: render-stage slices on GPU tracks; counter tracks grouped by category in the UI.

## Headless and agent use
- `nsys profile ... -o out` then `nsys stats -r <report> -f csv`;
  - `nsys analyze`;
  - `nsys export --type sqlite`;
  - `nsys query ... --format jsonl`;
  - `nsys survey -f jsonl`.
  - All run without a GUI; copy `.nsys-rep` to a workstation for the GUI if needed.
- `ncu --csv --metrics ... ./app` or `--import report.ncu-rep --csv`; `ncu --query-metrics` to discover names; `-f` to overwrite reports.
- `pixtool.exe` for Windows automation;
  - RenderDoc via its Python module/`renderdoccmd` (CLI; not re-verified here) and in-app API;
  - Perfetto traces through `trace-processor` SQL.
- Keep captures small: bound ranges (capture ranges, `-c`, `--launch-count`, `--duration`), then summarize with stats/CSV rather than reading raw output.

## Gotchas
- `ncu` replays kernels; app-visible side effects (host memory, atomics) can differ unless saved/restored (`--replay-mode`); use application replay only with deterministic apps.
- `nsys` launched processes are killed when collection ends; default CLI collects the whole run, so bound it.
- Counter permission errors (`ERR_NVGPUCTRPERM`) are the most common first failure on NVIDIA.
- RenderDoc 64-bit/32-bit mismatch; capture only the frame after the keypress.
- Driver/GPU timestamp quirks: mobile tools cannot always lock clocks, so results vary.
- Android and Perfetto GPU producers differ by vendor; counter IDs are device-specific (read `GpuCounterSpec`).
- Do not compare numbers across vendors or tools; each has different counter definitions.

## Related
`perfetto-recording`, `trace-processor` (GPU slices and counters in SQL), `tracy` (CPU/GPU zones in-app), `instruments`/`xctrace` (Apple), `android-studio-profiler`, `windows.md` reference (ETW GPU), `vtune` (Intel GPUs, `xpu-offload`), `amd-uprof` (Instinct GPU kernel tracing).
