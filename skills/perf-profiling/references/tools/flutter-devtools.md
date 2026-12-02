# Flutter DevTools and the Flutter CLI
Flutter DevTools (a web app served by `dart devtools` or auto-launched by `flutter run`) plus the `flutter` CLI
tracing flags profile Dart/Flutter apps through the Dart VM Service and the engine timeline. It ships with the
Flutter and Dart SDKs (BSD-3-Clause). Use a profile-mode build on a physical device.
Platforms: profiles Android, iOS, macOS, Linux and Windows apps (Performance view: "mobile and desktop"); Flutter web is NOT supported by the DevTools CPU/Performance views (use Chrome DevTools); runs on macOS, Linux and Windows hosts (iOS device targets need a macOS host).
Checked against: Flutter 3.50.1 / Dart 3.14.0 / DevTools 2.61.0 (local `--help` and tool source, Dec 2026) and
docs.flutter.dev pages dated Jul-Nov 2026. Sources: https://docs.flutter.dev/perf/ui-performance,
/tools/devtools/performance, /tools/devtools/cpu-profiler, /tools/devtools/memory, /perf/impeller,
/perf/best-practices, /perf/web-performance, /cookbook/testing/integration/profiling, /testing/code-debugging;
`flutter_tools` source (`tracing.dart`, `common_options.dart`).

## How it works
- The Dart VM exposes a VM Service (websocket, JSON-RPC). The flutter tool runs a DDS (Dart Development Service) in
  front of it; DevTools, IDEs and `flutter drive` connect to DDS. The VM keeps a CPU sample ring buffer, a heap, and
  a **timeline** with streams (Dart, Embedder, GC, API, Microtask...). The engine writes frame events into the same
  timeline.
- Per frame Flutter runs two main threads: the **UI thread** (all Dart: build, layout, paint, creating the layer
  tree) and the **raster thread** (engine turns the layer tree into GPU work, Skia or Impeller). Plus the platform
  thread (plugins, native UI) and an I/O thread. A frame is "janky" if either thread exceeds the budget (about 16 ms
  at 60 Hz, ~8 ms at 120 Hz). If both graphs are red, fix the UI thread first.
- CPU profiler: sampling, default 250 us ("medium" = 4,000 Hz; low 1,000 Hz, high 20,000 Hz). Dart frames only plus
  native frames the VM knows about; it does not see GPU time or platform-thread native code beyond what the VM
  records.
- Build modes: **debug** = JIT, asserts, slow, timings meaningless; **profile** = AOT like release plus tracing and
  VM service; **release** = no profiling. Profile mode has no hot reload.
- Output data model: timeline = Chrome trace-event JSON (`traceEvents`); `--trace-to-file` writes a Perfetto proto
  instead; CPU samples = VM `CpuSamples`; memory = periodic polled heap stats (every 500 ms) plus on-demand
  snapshots.

## Use it for / not for
- Use: jank triage (UI vs raster thread), finding expensive builds/layouts/paints, Dart CPU hotspots, startup time
  to first frame, leaks and retained-size analysis, regression metrics from integration tests, shader-compile and
  `saveLayer` hunting.
- Not for: web apps (Chrome DevTools, see `devtools-performance-panel`), native plugin code (Instruments / Android
  Studio profiler / simpleperf), GPU internals (Xcode GPU capture, Android GPU Inspector, RenderDoc), anything in
  debug mode or on simulators for absolute numbers.

## Setup and permissions
- Physical device, `flutter run --profile -d <device>`. Docs: simulators/emulators have different hardware; debug
  asserts and JIT distort timings. Test on the slowest device users plausibly have.
- iOS physical device in profile mode: `--ios-profile-debugger` attaches LLDB (Xcode 26 only; off by default).
- `flutter devices` must list the device (USB or wireless).
- `flutter run` prints the DevTools URL; press `P` in the terminal to toggle the performance overlay. VS Code: set
  `"flutterMode": "profile"` in launch.json. Android Studio: Run > Flutter Run main.dart in Profile Mode.
- Close other apps, plug in power, let the device cool; fixed refresh rate if you can.

## Core usage
- `flutter run --profile -d <id>` : run profile build; open DevTools Performance, CPU Profiler, Memory.
- `flutter run --profile --trace-startup` : launch, record until first frame, then exit; writes
  `build/start_up_info.json` and `build/start_up_timeline.json`.
- `flutter drive --driver=test_driver/perf_driver.dart --target=integration_test/x_test.dart --profile --no-dds` :
  scripted scenario with timeline summary (`--no-dds` needed on mobile devices/emulators per docs).
- `flutter attach --profile -d <id>` (or `dart devtools <vm-service-uri>`) : connect to an app already running.
- `dart devtools --record-memory-profile=memory_samples.json <vm-service-uri>` : headless memory sampling.
- `flutter run --profile --trace-to-file=out.binpb` : Perfetto-format timeline file for ui.perfetto.dev.

## Lesser-known features
### Startup
- **Startup numbers without a UI** — `flutter run --profile --trace-startup` computes from timeline events
  `FlutterEngineMainEnter`, `Framework initialization`, `Widgets built first useful frame`, `Rasterized first useful
  frame`. `start_up_info.json` keys: `engineEnterTimestampMicros`, `timeToFrameworkInitMicros`,
  `timeToFirstFrameMicros`, `timeToFirstFrameRasterizedMicros`, `timeAfterFrameworkInitMicros`. Parse with `jq`; run
  10+ times and compare medians. Set `FLUTTER_TEST_OUTPUTS_DIR` to redirect output files.
- **`--no-await-first-frame-when-tracing`** — dump the trace as soon as the app is running instead of waiting for
  the first frame (use for apps that never paint a frame or hang early).
- **`--endless-trace-buffer`** — infinite timeline buffer instead of ring buffer; combine with `--trace-startup` for
  long startups, so early events are not overwritten.
- **`--cache-startup-profile`** / **`--profile-startup`** — `--cache-startup-profile` caches the CPU profile
  collected before the first frame; `--profile-startup` (hidden, `flutter run -v --help`) makes the VM discard new
  samples when the buffer is full (instead of overwriting oldest), so the start of a long run is kept. DevTools CPU
  profiler docs name this flag.
### Trace control and overhead
- **`--trace-skia`** — enables Skia tracing events for raster-thread debugging; docs warn it adds significant
  overhead, so never use it for timings. Hidden filter `--trace-skia-allowlist=skia.gpu,skia.shaders` limits it.
- **`--trace-allowlist=foo,bar`** (hidden, verbose help) — keep only timeline events whose category starts with
  those prefixes; shrinks traces.
- **`--trace-systrace`** — also send events to the OS tracer (Android atrace, iOS/macOS signposts), so Flutter
  slices appear in Perfetto system traces or Instruments next to native threads (see `perfetto-recording`,
  `instruments`).
- **`--profile-microtasks`** (hidden) — records each microtask in the "Microtask" timeline stream; queued ones
  visible in DevTools.
- **`--dart-flags=...`** — pass VM flags; engine allowlist only, not on stable channel, debug/profile only. Unknown
  flag kills the process. Experiments only.
- **`--[no-]enable-dart-profiling`** — turns the Dart sampling profiler off (debug/profile only) to measure its
  overhead.
- **`dart:developer` custom events** — `Timeline.startSync('x'); ... Timeline.finishSync();`,
  `Timeline.timeSync('x', () {...})`, `TimelineTask` for async spans (see the API). They show in Performance >
  Timeline events. On web they appear in the Chrome DevTools Performance panel.
- **Framework tracing switches** — set top-level `debugProfileBuildsEnabled`,
  `debugProfileBuildsEnabledUserWidgets`, `debugProfileLayoutsEnabled`, `debugProfilePaintsEnabled` to `true` in
  `main()` (docs, web page) or use the DevTools "Enhance tracing" menu (Track Widget Builds / Layouts / Paints).
  Names widgets in `build` events; slows frames, so use them to attribute not to time.
### DevTools Performance view
- **Frames chart colors** — each frame is two bars (UI, raster); red overlay = missed budget; dark red = frame that
  compiled a shader. Select a frame to get the **Frame analysis** tab hints (it flags known expensive operations)
  and the frame's timeline events.
- **Layer toggles for A/B** — "More debugging options" lets you disable Render Clip layers, Opacity layers, Physical
  Shape layers (shadows/elevation). If raster time drops sharply with one off, that effect is your raster cost.
  Reproduce the interaction, compare the new frames.
- **Performance overlay** — engine-drawn, 300-frame history, top graph = raster ("GPU" label), bottom = UI. Toggle
  with `P`, the DevTools button, or `MaterialApp(showPerformanceOverlay: true)` / `PerformanceOverlay.allEnabled()`.
- **Export/import** — export button snapshots the Performance page; DevTools only re-imports its own exports. For
  other viewers use `--trace-to-file` (Perfetto) or `TimelineSummary.writeTimelineToFile` (chrome://tracing JSON).
- **`saveLayer` hunting** — best-practices page: `saveLayer()` allocates an offscreen buffer and is expensive; check
  for it in the timeline (`PerformanceOverlayLayer.checkerboardOffscreenLayers` marks them); the page lists
  `ShaderMask`, `ColorFilter`, `Chip` and text with an `overflowShader` as possible triggers, and
  `Clip.antiAliasWithSaveLayer` calls it explicitly. Plain clipping does not call `saveLayer` unless requested.
- **Other pitfalls from the same page** — intrinsic passes (`IntrinsicHeight/Width`), non-lazy lists (use
  `ListView.builder`), `shrinkWrap`, heavy `build()`; see `/perf/best-practices`.
### Impeller (rendering engine)
- State per docs (Jul 2026): the only renderer on iOS; default on Android API 29+ (OpenGL fallback below that or
  without Vulkan); default on macOS from 3.47, Linux and Windows listed as default too; web still Skia. Impeller
  precompiles shaders at engine build time, so classic first-run shader jank should be gone; frames flagged dark-red
  or a sudden raster spike on Skia-based setups are shader compilation.
- Toggle for A/B: `flutter run --no-enable-impeller` (Android debug, and per docs macOS). `flutter run --help` text
  still says the flag only applies to Android ("ignored on other platforms"), so confirm the renderer in `flutter
  run -v` startup logs. Release Android: `<meta-data android:name="io.flutter.embedding.android.EnableImpeller"
  android:value="false"/>` in `AndroidManifest.xml`.
- `--[no-]enable-vulkan-validation` — Vulkan validation layers for Impeller on Android (when available); heavy,
  debug only.
- **`--purge-persistent-cache`** — clears persistent caches so shader-compile jank reproduces on every run (use
  before comparing Skia warm-up fixes).
- The old SkSL warm-up flow (`--cache-sksl`, `--bundle-sksl-path`) and `--dump-skp-on-shader-compilation` are not in
  Flutter 3.50's `flutter run --help` (including `-v`), and docs.flutter.dev/perf/shader-jank is gone. Do not use
  them. `--enable-software-rendering` and `--skia-deterministic-rendering` are marked deprecated and unsupported
  with Impeller.
- `flutter screenshot --type=skia --vm-service-url=<uri> -o out.skp` exists (renders the app as a Skia picture);
  with Impeller as the renderer I could not verify it still works.
### CPU profiler
- **Four views** — Call tree (top-down, find expensive paths by total time), Bottom up (find hot leaf by self time,
  expand to callers), Method table (per-method self/total, call graph), Flame chart. The rate selector
  (low/medium/high = 1,000/4,000/20,000 Hz) trades overhead for resolution. Higher rate on a short scenario, lower
  on long ones.
- **Load all CPU samples** — pulls whatever the VM buffer still holds, no Record/Stop needed; handy after the jank
  already happened. Buffer is a ring: use `--profile-startup` to keep the start instead.
- **Deep trees** — the docs' Guidelines section covers the options for trimming very deep call trees; the profiler
  also has a search bar.
### Memory view
- **Diff Snapshots** — snapshot, repeat the action N times, snapshot, diff by class. Filter to your packages; a
  class whose count rises per iteration is a leak. Retained path shows who holds it. CSV download available on
  Profile Memory and Diff tabs.
- **Trace Instances** — pick classes, interact, Refresh: shows allocation stack traces (bottom-up or call tree) for
  those classes; this is allocation-site profiling for churn.
- **Chart series** — Dart/Flutter Heap, Dart/Flutter Native (decoded images, file buffers), Raster Cache, Allocated,
  RSS. RSS growing while heap flat = native/image memory.
- **Shortest-path retention** — DevTools attributes a shared object's retained size only to members of its shortest
  retaining path (docs), so retained sizes do not sum.
- **Headless recording** — `dart devtools --record-memory-profile=<file> <vm-service-uri>` samples without a browser
  (default file `memory_samples.json`). `dart devtools --machine` outputs JSON for tools; `--no-launch-browser`,
  `--port`, `--host` are available; `--app-size-base=<file>` for app-size diffing.
- **Common leak shapes** (docs): closures capturing `BuildContext` stored in long-lived objects; undisposed
  controllers/listeners/streams (objects with `dispose()`).
### Integration-test metrics
- **traceAction + TimelineSummary** — `await binding.traceAction(() async {...}, reportKey: 'scrolling_timeline');`
  in an `integration_test` test using `IntegrationTestWidgetsFlutterBinding.ensureInitialized()`; in
  `test_driver/perf_driver.dart` call `integrationDriver(responseDataCallback: ...)`, build
  `driver.TimelineSummary.summarize(driver.Timeline.fromJson(data['scrolling_timeline']))` and
  `summary.writeTimelineToFile('scrolling_timeline', pretty: true, includeSummary: true)`. Output in `build/`:
  `<name>.timeline_summary.json` and `<name>.timeline.json` (docs example names them
  `scrolling_summary.timeline_summary.json` / `scrolling_timeline.timeline.json`; use `ls build/*timeline*`) (open
  in chrome://tracing / Perfetto). Not supported on web.
- **Summary fields** — `average_frame_build_time_millis`, `worst_frame_build_time_millis`,
  `missed_frame_build_budget_count`, `average_frame_rasterizer_time_millis`, `worst_frame_rasterizer_time_millis`,
  `missed_frame_rasterizer_budget_count`, `frame_count`, `frame_build_times` (us), `frame_rasterizer_times` (us).
  Gate CI on missed-budget counts and worst frame, not averages.
- **`flutter drive` knobs** — `--use-existing-app=<vm-service-uri>`, `--keep-app-running`, `--screenshot=<dir>` on
  failure, `--timeout=<s>` (default 360), `--device-timeout`; web: `--browser-name`, `--headless`, `--driver-port`.
- **`flutter run --benchmark`** (hidden) — measures startup and app-restart time, writes `refresh_benchmark.json`,
  exits; used for Flutter's own benchmarks.
- Disable animations/timers noise: pin the same device, same refresh rate, `--profile`, repeat 5-10 runs and take
  the median.
### Web
- DevTools Performance/CPU views do not apply: `flutter run -d chrome --profile` (add `--wasm`) then record in
  Chrome DevTools Performance panel; Flutter timeline events appear there. `flutter build web --profile` makes a
  deployable profile bundle (symbol names kept).

## Reading the output
- Frame chart: bar height is ms; compare UI vs raster. Tall UI = Dart work (build/layout/paint; check Track Widget
  Builds). Tall raster with a cheap UI = scene too heavy (saveLayer, clips, opacity, big blurs, unlucky shader
  compile, oversized images).
- First-frame jank on debug is not information. A single red frame at navigation is often shader/ image decode;
  repeated red frames in a scroll are build cost.
- CPU profile: "Total" includes callees, "Self" only the frame itself; self time in `dart:ui`/`Skia` frames points
  back at what you asked the engine to draw. Native frames from plugins may be missing; use the platform profiler
  for those.
- Memory: Heap used climbs then drops with GC (normal); a staircase that never drops across repeated actions is a
  leak. Large "Native" with small heap: images and platform buffers (`cacheWidth/cacheHeight`, `ResizeImage`).
- `traceAction` frame counts only cover frames inside the action; a scenario too short gives noisy worst-frame values.

## Headless and agent use
- Agents cannot read the DevTools UI; use files:
  `flutter drive ... --profile --no-dds` then `jq '{n:.frame_count, avg_build:.average_frame_build_time_millis,
  worst_build:.worst_frame_build_time_millis, missed_build:.missed_frame_build_budget_count,
  avg_raster:.average_frame_rasterizer_time_millis, worst_raster:.worst_frame_rasterizer_time_millis,
  missed_raster:.missed_frame_rasterizer_budget_count}' build/*.timeline_summary.json`
- Startup: `flutter run --profile --trace-startup -d <id>` then `jq . build/start_up_info.json`.
- Timeline to Perfetto: `--trace-to-file=trace.binpb`, then query with `trace_processor` (see `trace-processor`).
  `build/*.timeline.json` can also be loaded in Perfetto UI.
- Memory: `dart devtools --record-memory-profile=mem.json <vm-service-uri>` and `jq` over the samples.
- Always record the contract fields (device, mode, Flutter version, refresh rate) next to every file.

## Gotchas
- Profile mode on web: DevTools cannot connect; use Chrome DevTools.
- `flutter drive` on a mobile device without `--no-dds` can fail because DDS is not reachable from the host (docs
  recipe note).
- `--trace-startup` is not compatible with `--hot`; profile mode has no hot reload anyway.
- Debug mode, simulators and emulators: JIT, asserts and different GPUs distort every number.
- `--trace-skia`, Enhance tracing options and the widget-build/layout/paint debug flags slow frames; capture timing
  runs without them.
- DevTools imports only DevTools-exported performance snapshots, not arbitrary traces.
- Hidden flags (`--profile-startup`, `--trace-allowlist`, `--profile-microtasks`) appear only with `flutter run -v
  --help` and may change between releases.
- `Impeller` toggles differ by platform and release; read the current doc page before claiming a renderer.
- Metrics change with each Flutter release; keep the Flutter version in the capture contract.

## Related
`devtools-performance-panel` (Flutter web), `perfetto-recording` / `trace-processor` (system traces,
`--trace-to-file`), `android-studio-profiler` and `simpleperf` (native Android), `instruments` / `xctrace` (iOS
native, GPU), `android-benchmark` (Macrobenchmark for the Android shell), `signposts-metrickit`.
