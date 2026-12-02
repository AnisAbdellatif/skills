# Tracy Profiler
Tracy is a real-time, nanosecond-resolution hybrid profiler: manual instrumentation zones plus optional call-stack sampling, GPU zones, locks, memory, plots, messages and frame tracking, streamed over TCP to a viewer/server (GUI or headless). BSD 3-clause, source at https://github.com/wolfpld/tracy (build the tools from the same tag as the client; binary releases for Windows, macOS and a Linux AppImage exist; a web viewer is at https://tracy.nereid.pl).
Platforms: profiled clients on Windows, Linux, Android, macOS, iOS, BSD and QNX (system tracing/sampling/context switches only on Windows, Linux, Android; iOS/macOS have no context switches, sampling, wait stacks; no consoles in the public repo, use the C API and a custom platform header for ports); viewer GUI and tools run on Windows, Linux and macOS (headless tools Linux/macOS/Windows), plus a browser build.
Checked against: Tracy 0.15.0 manual and NEWS (2026-11-05), read Dec 2026. Sources: https://github.com/wolfpld/tracy (releases: tracy.pdf manual, NEWS), https://github.com/wolfpld/tracy/blob/master/NEWS

## How it works
- **Client** = `TracyClient.cpp` compiled into your program with `TRACY_ENABLE` defined for the WHOLE project (same flags everywhere; 0.14+ detects macro mismatches at link time).
  - Events go into lock-free per-thread queues, a worker thread compresses (LZ4) and sends them to the server.
  - Measured cost about 2.25 ns per zone (start+end) in the manual's benchmark; call-stack capture adds ~100-1000 ns on x64 depending on depth (linear in depth; max depth 62).
- **Default (not on-demand)**: events are buffered in RAM from before `main` until the first connection (can reach GBs), and only ONE connection per run is possible.
  - **On-demand** (`TRACY_ON_DEMAND`): collects only while connected, each connection is a separate capture, but costs extra bookkeeping per event.
- **Server** = GUI `tracy-profiler` or headless `tracy-capture`; it holds the whole trace in memory and builds statistics.
  - Traces are `.tracy` files (immutable; per-trace UI settings go to a sidecar JSON).
- **Zones** are identified by static source-location structs embedded in the binary (so code that is unloaded, e.g. dlclose, needs transient zones).
  - Zone grouping for statistics is by source location, NOT by per-call `ZoneName`.
- **System tracing** (needs elevation on Windows/Android-root/Linux for context switches, kernel data; the PROFILED program must be elevated, not the viewer): context switches (when a zone was actually on-CPU), CPU topology, system CPU usage plot (100 ms), call-stack sampling (8 kHz Windows, 10 kHz Linux/Android, auto-lowered to `kernel.perf_event_max_sample_rate`), wait stacks, hardware counters (Linux only: IPC, branch-miss rate, cache-miss rate), vsync events.
- It sees only what you instrument plus what sampling reveals; no sampling-free off-CPU view except context-switch gaps and wait stacks.

## Use it for / not for
- Use: frame-based/real-time work (games, rendering, audio, simulation), multi-threaded task systems (fibers supported), lock contention, per-frame allocation, CPU+GPU timelines, A/B comparison of two traces, finding frame-time outliers (frame graph).
- Not for: one-shot sampling of a binary you cannot rebuild (use `tracy-monitor` on Linux, or perf/samply), cold-start only issues with on-demand mode, VMs/cloud (timers and sampling degrade), huge always-on production use (traces held fully in RAM).

## Setup and permissions
- Add `public/TracyClient.cpp` (or CMake `FetchContent`/`add_subdirectory` + link `Tracy::TracyClient`, Meson wrap `dependency('tracy', static: true)`), `#include <tracy/Tracy.hpp>`, define `TRACY_ENABLE`, build optimized WITH debug info: gcc/clang `-g -fno-omit-frame-pointer`, link `-rdynamic`;
  - MSVC Generate Debug Info; macOS `dsymutil`.
  - Do not strip.
- CMake options (all macros of the same name, default OFF): `TRACY_ENABLE`, `TRACY_ON_DEMAND`, `TRACY_NO_EXIT` (flush before exit; unsupported on Apple), `TRACY_ONLY_LOCALHOST`, `TRACY_NO_BROADCAST`, `TRACY_NO_SAMPLING`, `TRACY_NO_CONTEXT_SWITCH`, `TRACY_NO_SYSTEM_TRACING`, `TRACY_NO_CODE_TRANSFER` (keep machine code/source out of traces), `TRACY_CALLSTACK=<depth>`, `TRACY_FIBERS`, `TRACY_NO_CALLSTACK_INLINES`, `TRACY_DEBUGINFOD`, `TRACY_VERBOSE` (prints which features were detected, first debugging step).
- Network: TCP 8086 data + UDP broadcast discovery.
  - Change with `TRACY_PORT`/`TRACY_DATA_PORT`/`TRACY_BROADCAST_PORT` macros; env `TRACY_PORT` overrides data port without rebuild;
  - `TRACY_ONLY_LOCALHOST=1` / `TRACY_ONLY_IPV4=1` env at runtime.
  - If 8086 is taken the client tries other ports;
  - `TracyPort` macro returns the bound port.
  - Firewalls/AV must allow it.
  - For remote targets use `-a host`.
- Linux privileges: run the profiled app as root for context switches/kernel stacks; sampling works unprivileged but kernel frames need root. perf_event uses one fd per CPU per category: `ulimit -n 65536` on big machines.
  - Docker: `--privileged`, bind-mount `/sys/kernel/debug` read-only, `--user 0:0`, `--pid=host`.
- Rooted Android only for full features (setenforce 0, `hidepid=0`, `perf_event_paranoid=-1`, `kptr_restrict=0`).
  - VMs: expect missing RDTSC/invariant TSC; build with `TRACY_TIMER_FALLBACK` (+ `TRACY_DISALLOW_HW_TIMER` for WSL2/virtualized).

## Core usage
- Instrument: `FrameMark;` once per frame;
  - `ZoneScoped;` (or `ZoneScopedN("name")`, `ZoneScopedC(0xRRGGBB)`) at scope start;
  - `tracy::SetThreadName("Worker 1");` per thread.
  - Every Tracy macro must end with `;`.
- Live: `tracy-profiler` then Connect (or `tracy-profiler -a 127.0.0.1 -p 8086 trace.tracy` to auto-connect/open).
- Headless capture: `tracy-capture -o out.tracy -f -s 30 -a 127.0.0.1` (`-p` port, `-m` memory limit as % of RAM;
  - Ctrl-C saves).
  - It prints bandwidth, compression ratio, memory, backlog.
- Stats to text: `tracy-csvexport out.tracy > zones.csv` (see Headless).
- Upgrade/compress/strip a trace: `tracy-update old.tracy new.tracy` (`-z 8` zstd, `-s CSi` strip data, `-j N` streams).
- Compare builds: record before/after traces, open "after", Compare traces window > Open second trace.

## Lesser-known features
### Instrumentation macros
- **Per-call data** — `ZoneText(txt,len)` (many allowed per zone), `ZoneTextF(fmt,...)`, `ZoneValue(uint64)` (numeric, no string conversion), `ZoneColor`, `ZoneIsActive`.
  - For several zones in one scope use `ZoneNamed(var, true)` + `ZoneTextV(var, ...)`.
  - Runtime filter: the second argument of `ZoneNamed(name, active)` can be a runtime bool; constant false compiles out.
- **Transient zones** (`ZoneTransient`, `ZoneTransientN`) copy the source location; required for script/plugin code with unloadable string data.
  - `TracyCZoneN`-family C API has the same zones for any language;
  - `___tracy_get_time()` and `TracyIsConnected` exist.
- **Sections** (0.14+/0.15) — high-level timeline bands independent of zones: `TracySectionEnter(fmt, ...)` returns an id, `TracySectionLeave(id)`; categories via `TracySectionEnterCategory(cat, fmt, ...)` and `TracySectionSetup(cat, fmt,...)`; rows can be grouped by category (0.15), and `tracy-csvexport -F -S` gives per-section frame statistics.
  - C API for sections added in 0.15.
- **Frames** — `FrameMark`, secondary sets `FrameMarkNamed("physics")`, discontinuous frames (audio callback, fixed-step) `FrameMarkStart/End("name")` (never mix kinds in one name).
  - `FrameImage(rgba, w, h, offset, flip)` attaches a screenshot to frames (w,h multiples of 4, DXT1 compressed, 320x180 suggested, <256 KB compressed;
  - `TRACY_NO_FRAME_IMAGE` removes the compression thread).
- **Plots / messages / app info** — `TracyPlot("name", value)`, `TracyPlotConfig(name, tracy::PlotFormatType::Memory|Percentage|Number, step, fill, color)`;
  - `TracyMessageL("lit")`, `TracyMessageC(txt,len,color)`; severities via `TracyLogString(tracy::MessageSeverity::Warning, color, callstackDepth, len, txt)`;
  - `TracyAppInfo(txt,len)` stamps revision/env into trace info (0.15 adds plot filtering and a tree hierarchy for plots).
- **Locks** — replace `std::mutex m;` with `TracyLockable(std::mutex, m);` (or `TracyLockableN(type, var, "desc")`, `LockableName(var,name,len)`, `TracySharedLockable`);
  - `std::lock_guard<LockableBase(std::mutex)>`;
  - `LockMark(m)` after acquiring marks the owner site;
  - `condition_variable_any` only. 0.15 rewrote lock processing: 65K threads per lock, deadlock detection reported in UI, and API break (`AfterUnlock` renamed `BeforeUnlock` for custom locks, fix call-site placement).
- **Memory** — `TracyAlloc(ptr,size)`/`TracyFree(ptr)` in operator new/delete, under a lock so event order matches reality; named pools `TracyAllocN(ptr,size,"pool")`, `TracyMemoryDiscard("pool")` for arena resets; pointers can be arbitrary ids (GPU memory) but the memory map then loses meaning.
  - A free without an alloc kills the session (`TRACY_IGNORE_MEMORY_FAULTS` relaxes; on-demand mode relaxes automatically).
  - The "Secure" macro variants were removed in 0.14.
- **Fibers** — build with `TRACY_FIBERS`; `TracyFiberEnter("job1")` / `TracyFiberLeave` around fiber dispatch; zones can then start on one thread and end on another.
- **Call stacks** — `ZoneScopedS(depth)`, `TracyAllocS`, `TracyMessageS`, or force for all with `TRACY_CALLSTACK=N`.
  - If sampling is on and a zone had no stack, 0.14+ reconstructs a heuristic stack (magic-wand icon) when at least one sample falls in it.
  - `TRACY_LIBUNWIND_BACKTRACE` can be faster.
- **Trace parameters** — `TracyParameterRegister(cb,data)` + `TracyParameterSetup(idx,"name",TracyParamTypeBool|Int|Trigger,val)` adds checkboxes/triggers in the GUI connection popup (GUI only; not in `tracy-capture`).
  - `TracySourceCallbackRegister` serves source files the viewer cannot read.
### GPU
- Contexts: OpenGL (`TracyGpuContext`, `TracyGpuZone`, `TracyGpuCollect` after swap), Vulkan (`TracyVkContext`, `TracyVkZone(ctx,cmdbuf,"n")`, `TracyVkCollect`), D3D11/D3D12, Metal (zone must be placed BEFORE the encoder is created; timestamps only per encoder;
  - Apple Silicon M1 tested), OpenCL, CUDA, WebGPU (0.14), ROCm via rocprofiler (`TRACY_ROCPROF_CALIBRATION`).
  - Max 256 GPU contexts per process.
  - Place zones outside the command-buffer begin/end gap, not inside a scope that ends after `vkEndCommandBuffer`.
- Calibrated contexts avoid CPU/GPU clock drift; otherwise correct drift in the viewer options.
  - GPU timer quality is driver-dependent (manual documents 36-bit Intel timestamps and AMD low-power timestamp resets);
  - `TRACY_OPENGL_AUTO_CALIBRATION` costs a CPU/GPU sync.
- 0.15 Find-zone and 0.15+ Compare window handle GPU zones.
### Sampling and hardware
- `TRACY_SAMPLING_HZ=n`;
  - `TRACY_SAMPLING_PROFILER_MANUAL_START` with `tracy::BeginSamplingProfiling()/EndSamplingProfiling()`;
  - `TRACY_NO_SAMPLING`, `TRACY_NO_WAIT_STACKS` (wait stacks cost on weak CPUs).
  - Hardware counters (Linux, no root needed): `TRACY_NO_SAMPLE_RETIREMENT|BRANCH|CACHE` turn individual PMU stats off when counters collide.
  - Statistics are two random samples combined: cross-check with sample counts.
- Env `TRACY_NO_SYSTEM_TRACING=1` disables kernel data without rebuild;
  - `TRACY_CRASH_SIGNAL` changes the crash-handler signal (default SIGPWR;
  - Mono conflicts);
  - `TRACY_NO_CRASH_HANDLER`.
- Offline symbol resolution: run with env `TRACY_SYMBOL_OFFLINE_RESOLVE=1`, then `tracy-update -r -p /build/path=/dev/path -a llvm-addr2line -A "--relative-address" in.tracy out.tracy` (macOS/Windows images need `--relative-address`).
  - Symbols stay [unresolved] in the symbol stats.
- Windows: `TRACY_NO_CALLSTACK_INLINES` (inline resolution can be orders of magnitude slower), `TRACY_NO_DBGHELP_INIT_LOAD=1` env, `TRACY_DBGHELP_LOCK=<prefix>` to share dbghelp safely.
### Tools (all report version+git sha with `--help`)
- **tracy-monitor** (0.15, Linux x86-64/ARM64) — profile ANY program with no Tracy code: `tracy-monitor ./prog args`, `-p PID`, `-n name`, `--hz N` (default 10000), `-o file.tracy`, `--port`.
  - Gives sampled stacks, disassembly, CPU usage, optionally context switches, RAPL power, vsync.
  - Optimized builds without frame pointers truncate stacks.
- **tracy-capture-daemon** (0.14) — `tracy-capture-daemon -o dir/ --filter-name app --filter-port 8086 -m 50`: auto-discovers broadcasting clients, one `<prog>_<ip>_<port>.tracy` each; locks the dir.
- **tracy-merge** — `tracy-merge -o all.tracy a.tracy b.tracy`; keeps only zones/messages/plots (drops GPU, memory, call stacks, locks, ctx switches, frame images); no clock sync between traces.
- **tracy-import-chrome** / **tracy-import-fuchsia** — convert chrome:tracing JSON(.zst) or `.fxt` to `.tracy`; a custom `"loc":"file.c:42"` tag on begin events gives source locations.
  - Any tool that can emit Chrome trace JSON can therefore be viewed in Tracy.
- **tracy-update** — `-4/-h/-e/-z lvl` compression, `-j streams`, `-s lmpMicCsS` strip (l locks, m messages, p plots, M memory, i images, c ctx switches, s sampling, C symbol code, S source cache), `-c` rescan source cache.
  - Pre-0.11 traces cannot be loaded since 0.14.1.
- **Web viewer** — `https://tracy.nereid.pl/?t=<https-url-of.tracy>` (CORS header required; HTTP allowed for LAN; large traces will fail in the browser).
- **Tracy Assist** (0.14+) — in-GUI LLM chat (local or API model) and an MCP server (`extra/mcp/tracy_mcp.py`, see below).
### GUI analysis features
- **Statistics window** (instrumentation or sampling mode), **Find zone** (histogram, self/total time, MPTC = mean per thread call, per-thread breakdown, sample list), **Flame graph**, **Wait stacks**, **Memory window** (active allocations, memory map, rewind history, top-down/bottom-up allocation trees), **Frame statistics**, **Source/assembly view** with sampled cost and uops.info data, **Messages** (filter, copy).
- **Time ranges** (Ctrl+drag) can limit Find zone, Statistics, Flame graph, Wait stacks, Memory, Frame stats independently; annotate ranges (stored in sidecar JSON, not the trace).
- **Compare traces** — Zones/Frames/Source diff tabs; "Normalize values" compensates different zone counts; link selection keeps the same source location selected; "Limit range" per trace via annotations or sections.
- **Timeline** — zone call stacks inline, GPU zones, thread pinning to the viewport (0.15), thread ordering, color presets, context-switch wake graph.

## Reading the output
- Timeline zone width = wall time on that thread, not CPU time; with context switches on, the zone shows grey/hatched gaps where the thread was off-CPU.
  - Self time excludes children.
  - Frame graph colors: below target FPS = green/yellow, red = over budget.
- Sample marker colors on the timeline (0.14+): green = your program, blue = external code (libraries, no source in project), red = kernel.
  - Context-switch samples are excluded from sampling stats; they only show on the timeline and wait stacks.
- Sampling percentages are relative to collected samples (0.14 fix).
  - Inclusive counts of inlined functions were double counted before 0.14: avoid conclusions from older traces.
- GPU time can be wrong with drifting clocks; check calibration before trusting a CPU/GPU gap.

## Headless and agent use
- `tracy-csvexport trace.tracy` prints zones as CSV: `name,src_file,src_line,total_ns,total_perc,counts,mean_ns,min_ns,max_ns,std_ns`.
  - Options: `-f name` filter (substring, `-c` case-sensitive), `-e` self time, `-u` unwrap (one row per zone with timestamp+duration), `-g` GPU zones, `-m` messages, `-p` plots (with `-u`), `-t [pct]` truncated mean (default 90), `-s sep`, `-F` frame stats (`frame_set,continuous,frames,counts,total_ns,min_ns,max_ns,mean_ns,median_ns,std_ns,cv_perc,p75/p90/p99/p99_9_ns`), `-S` add section stats.
- Pipeline: `tracy-capture -f -s 20 -o /tmp/t.tracy && tracy-csvexport /tmp/t.tracy | sort -t, -k4 -nr | head -20`;
  - `tracy-csvexport -F /tmp/t.tracy` for p99 frame time; compare p99 and `cv_perc` between builds in CI.
- **MCP / Python worker API** (0.15): build with `-DTRACY_CLIENT_PYTHON=ON`, `pip install mcp`, run `python extra/mcp/tracy_mcp.py` (env `PYTHONPATH=build/python/Release`, `TRACY_CAPTURES_DIR`, `TRACY_MCP_PORT` default 47380, `TRACY_MCP_TRANSPORT=streamable-http|sse`);
  - MCP URL `http://127.0.0.1:47380/mcp`.
  - Tools: `list_captures`, `load_capture`, `live_connect`, `discover_instances`, `save_trace` (snapshot A then B for A/B), `eval` (Python against `ctx` Worker: `get_all_zone_stats()`, `get_root_zone_stats()`, `get_zone_durations(name)`, `get_frame_times()`, `get_symbol_stats()`, `get_plots()`, `get_locks()`, `get_memory_events()`, ...), `task`.
  - Traces must be loaded explicitly.
- Keep agent output small: sort and `head` csvexport output; use `-F` for per-frame aggregates instead of `-u`.

## Gotchas
- Different compile options across the program/shared libs break the ABI; link fails by design.
  - Multi-DLL setups need a shared Tracy library (`TRACY_STATIC=OFF`); a zone's name/file strings must outlive the profiler (or use transient zones).
- Exiting from inside a zone hangs (the client waits for zones to end); throw to main and exit.
  - Short-lived apps need `TRACY_NO_EXIT` (not on Apple) else the tail is lost;
  - Apple also loses data when the app exits.
- Stray `TracyFree` without matching alloc ends the session; mix of `new`/`malloc` hooks is the usual cause.
- Without `-fno-omit-frame-pointer`/frame pointers, call stacks and tracy-monitor stacks are truncated.
  - `TRACY_ENABLE` forgotten in one translation unit = silently missing zones.
- Overhead distortion: heavy `ZoneScopedS` depths, zones in tiny hot functions (tens of ns), frame images, and wait stacks on weak hardware.
  - Check the timeline for the profiler's own backlog (capture status line) before drawing conclusions.
- Trace RAM: the GUI loads the whole trace; use `-m` memory limit on capture, compress with `tracy-update -z`.
- Tracy requires Pandoc to build the GUI (0.15 auto-downloads);
  - `-DNO_LTO`/`NO_MOLD_LINKER`/`NO_CCACHE` CMake switches exist for build trouble.
  - `TRACY_ENABLE` is OFF by default in the CMake/Meson config since 0.14.

## Related
`perf`/`samply` (no instrumentation needed, sampling only), `gpu-profilers` (vendor GPU counters, shader-level detail), `vtune`/`amd-uprof` (deeper CPU microarchitecture; Tracy itself points to them for PMU detail), `firefox-profiler` (viewer for sampling data), `trace-processor` (Perfetto SQL on traces).
