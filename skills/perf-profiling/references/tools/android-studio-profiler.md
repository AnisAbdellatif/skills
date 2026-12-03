# Android Studio Profiler

The Android Studio Profiler (Profiler tool window, task-based UI in current Studio releases) attaches to an app process on a device/emulator and runs one profiling task at a time: live telemetry, CPU callstack sampling (simpleperf), Java/Kotlin method tracing, system trace (Perfetto), Java/Kotlin allocation tracking, native allocation tracking (heapprofd), heap dump, LeakCanary leak analysis, power (ODPM rails). Results are saved as recordings you can compare, export (`.hprof`, trace files) and re-import. GUI only (part of Android Studio, free). A few of its engines are scriptable outside Studio, which matters for agents.

Checked against: Android Studio Quail 2 (stable July 2026) docs, pages last updated Sept-Dec 2026. Sources: https://developer.android.com/studio/profile (and sub-pages: cpu-profiler, record-java-kotlin-methods, sample-callstack, record-java-kotlin-allocations, record-native-allocations, capture-heap-dump, jank-detection, power-profiler, inspect-app-live, build-run-manually, generate-trace-logs), https://developer.android.com/studio/releases/past-releases/as-quail-2-release-notes, https://developer.android.com/develop/ui/compose/tooling/tracing

## How it works
- A Studio-side profiler talks to the device through adb; each task starts its own engine: callstack sampling = `simpleperf`; system trace = Perfetto (system-wide, ftrace + atrace + frame timeline + power rails); native allocations = heapprofd; Java/Kotlin methods = ART runtime instrumentation (entry/exit timestamps); Java/Kotlin allocations = ART allocation tracking (Full or Sampled); heap dump = ART hprof of the process; LeakCanary task = leak analysis done on the dev machine from a dump.
- Process classes: **profileable** (release build + `<profileable android:shell="true"/>`, near-release performance, subset of tasks) vs **debuggable** (debug build, full data, perf cost). In Studio: "Profile 'app' with low overhead" (profileable) vs "Profile 'app' with complete data" (debuggable).
- Startup: "Start profiler task from" drop-down chooses profiling from process startup vs attaching to the running process.
- Data model: every task opens in its own tab, with timelines (CPU usage, interactions, display, threads, cores, memory, power rails, battery), an analysis pane (flame chart, top-down/bottom-up, call chart, events table, instance list) and is saved in Past Recordings for the Studio session.

## Use it for / not for
- For: interactive exploration of an unknown problem; visual system trace for jank (Janky frames track); Java heap leaks with the dominator-based Retained Size; seeing allocations and their stacks; comparing two recordings; quick native allocation hotspots; power rail correlation.
- Not for: repeatable numbers (use Macrobenchmark), CI/headless (use Perfetto, simpleperf, dumpsys, `am dumpheap`), long traces (parsing large recordings freezes the IDE), accurate timing with method tracing (instrumentation overhead).

## Setup and permissions
- Device API 29+ with Google Play and AGP 7.3+ recommended for the task-based flow; profileable app default is `true` for release in AGP (check the manifest `<profileable android:shell="true" />`).
- **Debuggable required** for: Java/Kotlin allocations, heap dump, the Interactions timeline (API 26+ and debuggable process). Everything else works with profileable.
- Manual profileable build: sign release with the debug key (`buildTypes { release { signingConfig signingConfigs.debug } }`), select the release variant, add `<profileable android:shell="true"/>` inside `<application>`; if manifest validation complains and you accept it: `aaptOptions { additionalParameters = ["--warn-manifest-validation"] }`.
- CPU callstack sampling needs API 26+. Power rails need ODPM hardware (Pixel 6+ on API 29+).
- Launch: Profiler tool window (View > Tool Windows > Profiler) or "More actions > Profile 'app' with low overhead / with complete data" for a run configuration.

## Core usage
1. Build the release/profileable variant, click Profile with low overhead (or complete data for allocations/heap).
2. Home tab: pick the process (top entry = your app), choose a task, choose start from startup or attach, click Start profiler task.
3. Interact with the app, stop, wait for parsing, analyse in the task tab.
4. Past Recordings tab: compare/export/import. Edit configuration via the profiler settings icon.
5. For system-level jank: the System Trace task -> Display track -> Janky frames -> click a frame, press `M` to zoom to it.
6. For leaks: Heap Dump task (debuggable) with Filter by "Activity/Fragment leaks", or the LeakCanary task (Quail 2+).

## Lesser-known features

### Tasks and what each really does
- **View Live Telemetry** (live view) — real-time CPU %, thread count, memory by category; thread colours: green = running/runnable, yellow = waiting on I/O, gray = sleeping. Studio/profiler threads (JDWP, Profile Saver, `Studio:VMStats`, `Studio:Perfa`, `Studio:Heartbeat`) are reported so you can ignore them. Start here when you do not know where to look.
- **Find CPU Hotspots (Callstack Sample)** — simpleperf sampling with native, Java/Kotlin and kernel frames (API 26+). Use the Collapse frames menu to hide `[kernel.kallsyms]`, `/apex/`, `/system/*` and ART frames (`android::AndroidRuntime::start`, `art::{...}`). Jump to source from a frame. For more control (specific CPUs, high-accuracy durations, extra events) run simpleperf from the command line.
- **Find CPU Hotspots (Java/Kotlin Methods)** — runtime instrumentation of every method entry and exit: exact call counts but heavy overhead (docs recommend recordings of 5 s or less; timings deviate from production). Prefer callstack sampling for timing, method tracing for "who calls what and how often".
- **System Trace** — Perfetto trace: CPU Usage, Interactions (debuggable + API 26+), Display (frame lifecycle/janky frames), Threads, CPU cores (big/little view), Process Memory (RSS), Power Rails, Battery. Keyboard: W/S zoom, A/D pan, `M` zoom to selection, Enter/double-click expands thread. Composition tracing shows composables here when `runtime-tracing` is on the classpath (see compose-performance).
- **Track Memory Consumption (Java/Kotlin Allocations)** — debuggable only. Allocation Tracking: Full (every allocation; can slow the app) or Sampled. Garbage-can button forces GC during recording. Columns: Allocations, Deallocations, Total Count (= Allocations - Deallocations), Allocations Size, Remaining Size. Table, Visualization tab (stack aggregation), arrange by callstack, heap filter includes the JNI heap. Instance pane shows Allocation Call Stack and when freed. Android 7.1 and lower cap at 65535 allocations.
- **Track Memory Consumption (Native Allocations)** — heapprofd-based; Allocations/Deallocations counts and sizes; default sample size 2048 bytes (smaller = more accurate and costlier); change in the recording configuration.
- **Analyze Memory Usage (Heap Dump)** — debuggable. Columns: Total Count, Native Size, Shallow Size, Retained Native Size, Retained Size (Native columns need Android 7.0+). Heap menu: All, App, Image, Zygote; Class menu: All/Project/System classes; Arrange by Class or Package; Filter by: Activity/Fragment leaks, Duplicate Bitmaps (since Android Studio Narwhal 4: flagged with a warning triangle, Bitmap Preview pane). Instance list gives Depth (hops from a GC root), Fields, References (jump to source). Call `Debug.dumpHprofData()` in app code to get a dump at an exact moment.
- **LeakCanary task** (Android Studio Quail 2, July 2026) — runs LeakCanary in the Profiler, moves leak analysis from the device to the dev machine (faster), shows leaks contextualised with Jump to Source and lets you copy the full analysis to feed an AI assistant. Prerequisites and the exact task flow were not verified beyond the release notes.
- **Power Profiler** (since Hedgehog) — shows ODPM power rails in the system trace (CPU Big/Mid/Little, Camera, Cellular, Display, GPS, GPU, Memory, Sensor core, UFS, WLAN) and, where ODPM is absent, Coulomb-counter data: Capacity (%), Charge (uAh), Current (uA). Measures the device, not the app: close other apps and compare A/B scenarios with identical conditions.

### Recording configuration and files
- **Sample interval and File size limit** — profiler settings (gear icon): shorter interval fills the file limit faster; on API 26+ there is no limit on trace size and the limit setting is ignored, but large traces are still slow to parse.
- **Past Recordings** — kept for the Studio session; Export recording to save (heap dumps export as `.hprof`; not all trace types export); Import by button or drag the file into the editor.
- **Heap dump for other tools** — exported hprof is Android format; convert with `hprof-conv heap-original.hprof heap-converted.hprof` (in `platform-tools/`) before MAT/jhat.
- **System trace outside the IDE** — export the trace (Export icon in the Profiler pane) and open in https://ui.perfetto.dev for SQL queries (frame timeline, VSYNC, SurfaceFlinger); same engine as `trace_processor`.
- **simpleperf data in Studio** — `simpleperf report-sample --protobuf --show-callchain -i perf.data -o perf.trace`, then open `perf.trace` in Studio (prefer converting on the host with `--symdir` for better symbols).

### Jank workflow by Android version
- Android 12+ (API 31): Display -> Janky frames track (only janky frames by default; red part = time past the deadline); toggle All Frames or Lifecycle for a per-stage breakdown. Click a frame then `M`; relevant events highlight in main thread, RenderThread and GPU completion threads.
- Android 11 (API 30): Frame Lifecycle section with tracks Application, Wait for GPU, Composition, Frames on display and an All Frames table sortable by column (Frame Duration = Application start to Frames on Display start).
- Android 10 and lower: Display section with Frames (>16 ms red), SurfaceFlinger, VSYNC, BufferQueue (value 2 = triple buffered, extra input latency).
- For Compose apps use the system trace for system-level causes (disk I/O, GC, GPU), and composition tracing plus compiler reports for UI-layer causes.

### Interop with Studio features
- Layout Inspector (separate tool) shows Compose recomposition counts; the profiler does not.
- `android layout` (Android CLI) is mentioned in the docs as the command-line alternative to the Layout Inspector for non-Studio users; not verified further here.
- UI Check mode in Compose Preview is an accessibility/adaptive audit, not performance.

### Leak hunting (heap dump task) in detail
- Provoke leaks deliberately: rotate portrait/landscape several times in different activity states, switch to the home screen and back, run UI Automator scripts, or just run long and look at growth (small leaks need long runs). Then take the dump after the extended session.
- In single-activity Compose apps the Fragment filter often finds nothing; the Activity filter matters because a leaked host Activity retains the whole Compose hierarchy and state trees.
- Typical Compose/View leak causes the docs list: long-lived references to Activity/Context (leaking ComposeView and sub-composables), leaked `MutableState`/state holders or lambdas capturing Context, listeners not removed in `DisposableEffect { onDispose { } }`, non-static inner classes (e.g. `Runnable`) holding an Activity, caches that hold objects too long.
- Workflow: Filter by Activity/Fragment leaks -> pick the class -> Instance List -> select instance -> References tab (who holds it; follow the shortest path from a GC root via Depth) -> right-click to jump to source. Large Retained Native Size = something pins native memory (Bitmap pixel data).
- Duplicate bitmaps: Filter by Duplicate Bitmaps (or warning triangle), open Bitmap Preview, find the redundant loading path and fix caching.
- JNI references: in the allocation task choose View JNI heap to browse global JNI references by Java type and native call stack; right-click a field -> Go to instance for the allocation call stack (shows where refs are created and released). Use for objects kept alive by native code, discarded refs never deleted, or hitting the global JNI reference limit.

### Allocation and memory-accounting notes
- Why allocation churn matters: if the app allocates faster than the collector frees, allocations stall waiting on GC, which drops frames. Use Allocations (churn) sort with Full/Sampled tracking and look at stacks inside draw/scroll paths.
- Memory categories: Java (Java/Kotlin objects), Native (C/C++ plus framework native memory, e.g. Bitmap pixels), Graphics (buffer queues, GL surfaces/textures; shared with CPU, not dedicated GPU memory), Stack (native + Java stacks; scales with thread count), Code (dex, oat/compiled code, .so, fonts), Others (unclassified).
- Allocated counter: Java/Kotlin objects only; on Android 7.1 and lower it only counts from task start. Android 8.0+ adds up to 10 MB of tool-caused native overhead per ~100K Java objects.
- GC events appear as icons on the memory timeline; compare with Logcat GC lines and `dumpsys meminfo` for the same moment.

### Power workflow
- Run system trace on a physical device; Power Rails track appears. Correlate a spike (e.g. modem/WLAN rail) with threads active at that moment in the Threads section.
- A/B example from the docs: compare many small network requests vs one large download over WLAN: the rail signatures differ; repeat scenarios in identical conditions to build an A/B test. ODPM is device-level; background apps add noise.
- Devices without ODPM: Capacity, Charge, Current counters only (coarse).

### Keyboard and navigation (Threads timeline)
- Zoom: `W` or Ctrl/Cmd + wheel up; zoom out: `S` or Ctrl/Cmd + wheel down; pan left `A` or Space + drag right; pan right `D` or Space + drag left; expand/collapse thread: double-click or Enter; `M` zooms to the selected frame/slice.
- Click a CPU core activity to see which thread ran; the per-core view can hint which cores are big or little.
- Frame/event selection in the Display track highlights the matching slices in main, RenderThread and GPU threads.

### Choosing a task quickly
- Unknown problem: View Live Telemetry, then one of the below.
- Slow screen/jank: System Trace (+ composition tracing for Compose).
- CPU hot code: Callstack Sample; "how often is X called": Java/Kotlin Methods (short!).
- Memory growing: Heap Dump (leaks), Java Allocations (churn), Native Allocations (C++), LeakCanary task (Activity leaks).
- Startup: any task with "start from startup" selected, plus System Trace for lifecycle phases.
- Battery: System Trace with power rails on a Pixel 6+.

### Requirements per task (from the docs)
| Task | Profileable | Debuggable | Min API / notes |
| --- | --- | --- | --- |
| View Live Telemetry | yes | yes | Interactions timeline needs debuggable + API 26 |
| Callstack Sample | yes | yes | API 26+ (simpleperf) |
| Java/Kotlin Methods | yes | yes | keep recordings <= 5 s |
| System Trace | yes | yes | janky frames track API 31+; power rails need ODPM |
| Java/Kotlin Allocations | no | yes | Full or Sampled; JNI heap view |
| Native Allocations | yes | yes | default 2048-byte sample size |
| Heap Dump | no | yes | Native Size columns Android 7.0+ |
| LeakCanary | see release notes | see release notes | Quail 2+; not verified |
(Table follows the "debuggable needed for Java allocations, heap dump, Interactions" statements; individual cells for other tasks are inferred from the page text, not tested.)

### Profileable vs debuggable, practical consequences
- A profileable app is based on the release variant and avoids the performance overhead of the debug build; it is the right base for CPU/frame/power decisions. Debuggable (debug variant) apps carry performance costs and can skew hot spots (debug builds may not optimise C/C++ code and enable JNI checks).
- If you need allocation or heap data, accept the debuggable distortion for that data only; confirm timing conclusions on the profileable build.
- Release builds can be made profileable by manifest only; see the manifest tag and the `aaptOptions` workaround above.
- Interactions timeline (touch/lifecycle events over time) only exists on debuggable processes API 26+, so jank investigations lose that lane on profileable builds.

## Reading the output
- Memory graph = private memory the system has committed (excludes shared pages): Java, Native, Graphics (shared with CPU, GPU buffers/textures), Stack, Code (dex/oat/.so/fonts), Others. "Allocated" counts Java/Kotlin objects only. On API 26+ the profiler adds up to ~10 MB of false-positive native memory (~100K Java objects) belonging to the tools.
- Heap dump: Retained Size (dominator tree) shows what would be freed if the object were collected: sort by Retained Size and inspect references of leaked Activity/Context. Shallow is only the object's own fields. Native Size shows Bitmap pixel data on the native side.
- Total Count in allocation tables = net live objects at end of window; Allocations = churn. Debug leaks with Total Count, GC pressure with Allocations.
- CPU: flame chart (time on x, call depth on y) vs top-down/bottom-up (aggregated). Sampling shows relative hot spots, tracing shows exact counts; neither is wall time without off-CPU info.
- CPU Usage graph includes native code, not only the Java methods in the task.

## Headless and agent use
- The GUI cannot be scripted, so use the same engines directly: Perfetto (`record_android_trace`), simpleperf, heapprofd (`tools/heap_profile`), `am dumpheap` + `hprof-conv`, `dumpsys meminfo/gfxinfo`, Macrobenchmark. Then feed the artifacts to `trace_processor` or text reports.
- To hand a Studio recording to an agent: export the system trace and run `trace_processor query` on it; export heap dumps as `.hprof` and analyse with a headless analyzer (MAT CLI/other, not covered here).
- LeakCanary itself can be run in-app (debug) and produces leak traces in logcat/notifications; that text is agent-readable without Studio.

- Example hand-off: export system trace from the Profiler pane to `trace.perfetto-trace`, then `trace_processor query trace.perfetto-trace "SELECT name, count(*) c FROM slice GROUP BY name ORDER BY c DESC LIMIT 20"`; for an exported `.hprof`, run `hprof-conv` and open in a heap analyzer of your choice.
- Reproduce Studio's tasks without Studio: callstack sample -> `app_profiler.py`; system trace -> `record_android_trace`; native allocations -> `tools/heap_profile`; Java heap -> `am dumpheap`; live telemetry -> `dumpsys meminfo`/`gfxinfo`/`top`.
- When a Studio task misbehaves (stuck "parsing", empty result), repeating the capture with the CLI engine often gives a clearer error (permissions, non-profileable app, missing symbols).

## Gotchas
- Wrong process target: the profiler lists multiple processes per app (subprocesses, services); select the top app process. Multiple devices: pick the correct device first.
- Debuggable/complete-data runs distort CPU timing (JIT/debug build); release-like profileable runs are the baseline for hot-path decisions.
- Method tracing timing is not production timing; long method traces become huge and freeze the IDE.
- Heap dump pauses the app and temporarily raises Java memory (the dump is made in-process); do not conclude a leak from one number.
- Not every trace exports; Past Recordings vanish when Studio closes unless exported.
- File size limit is ignored on API 26+, but oversized recordings can make Studio unresponsive.
- Heap dumps on non-debuggable apps are unavailable; profileable apps cannot record Java/Kotlin allocations.
- Emulators lack ODPM rails and give non-representative CPU/GPU timing.
- Compose single-activity apps: Fragment leak filter has little to find; Activity leaks keep the whole composition alive.
- Task names and UI labels change between Studio releases (task-based UI replaced the older CPU/Memory/Energy profiler panes); trust the labels in your installed version.

- The profiler's own threads and agents add overhead and a little native memory; do not interpret them as app behaviour.
- Switching the target process or restarting the app ends the current task; start a new one and use Past Recordings to compare.
- Stopping a recording starts parsing; do not trigger another capture until parsing finishes, or the IDE can stall.

## Related
- perfetto-recording / trace-processor: the system trace engine and its SQL analysis.
- simpleperf: the engine behind callstack sampling, with more options on the CLI.
- android-dumpsys: command-line meminfo/gfxinfo/`am dumpheap`.
- compose-performance: composition tracing, Layout Inspector recomposition counts.
- android-benchmark: reliable numbers after the profiler finds the problem.
