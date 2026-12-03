# Flutter DevTools and the Flutter CLI

Flutter DevTools is a browser UI over the Dart VM Service and Flutter engine instrumentation. Combine its timeline, frame chart, CPU samples, heap data, and CLI artifacts to isolate regressions. Use profile builds on representative physical hardware for runtime attribution; measure production download size and cold load with release artifacts.

Platforms: Android, iOS, macOS, Linux, Windows. Flutter web runtime profiling uses Chrome DevTools, not Flutter DevTools Performance/CPU views. Tool hosts: macOS, Linux, Windows; iOS targets require macOS/Xcode.

Checked against: Flutter 3.50.1 / Dart 3.14.0 / DevTools 2.61.0, December 2026. Sources: [Flutter performance](https://docs.flutter.dev/perf), [DevTools guides and release notes](https://docs.flutter.dev/tools/devtools), [Flutter contributor docs](https://github.com/flutter/flutter/tree/main/docs), [Flutter API](https://api.flutter.dev/), [dart:developer](https://api.dart.dev/dart-developer/), [Dart VM Service protocol](https://github.com/dart-lang/sdk/blob/main/runtime/vm/service/service.md), installed SDK help/source. Newer DevTools behavior is marked separately.

## How it works

- VM Service is JSON-RPC over WebSocket; DDS (Dart Development Service) is middleware in front of it.
  Flutter's CLI normally manages DDS and prints the service and DevTools URLs. Timeline recording, CPU
  sampling, heap polling and heap snapshots are separate instruments, with different clocks, cost, retention
  and scope.
- The framework runs build, layout, paint and compositing on the UI task runner, then hands a scene to the
  engine. The raster task runner prepares/submits graphics work; its duration is **not GPU execution time**.
  Platform work includes native input and plugins; I/O and worker threads exist too. Task runners are
  logical roles, not necessarily distinct OS threads.
- UI and platform threads are merged by default since 3.29 on Android/iOS, 3.35 on macOS/Windows and 3.39 on
  Linux. Native work on this shared thread can delay Dart or frame work; a Flutter-only CPU profile won't
  tell the whole story. Android hybrid platform views can additionally merge raster/platform roles.
- The pipeline can build frame N+1 while rasterizing N. Compare each stage to `1000 / refreshHz` ms (~16.67
  at 60 Hz, ~8.33 at 120 Hz) for throughput. Both stages can fit individually while `FrameTiming.totalSpan`
  exceeds one vsync: smooth animation, slower input response. `totalSpan` ends at raster finish, not display
  presentation.
- Native debug uses JIT and assertions; profile uses AOT with tracing/VM Service, without hot reload;
  release has no ordinary DevTools session. Web profile is optimized and keeps useful symbols; debug web is
  not representative either.
- Trace formats aren't interchangeable: VM `getVMTimeline` / driver timeline = Chrome trace-event JSON
  (`traceEvents`); `--trace-to-file` = Perfetto proto; DevTools snapshot = view-specific offline export. CPU
  samples are statistical call stacks; heap charts are ~500 ms polling plus events, not a census of every
  allocation.

## Use it for / not for

- Use for: UI/raster triage, Dart computation, layout/rebuild/paint attribution, startup milestones,
  image/cache churn, retained objects, integration regression metrics, HTTP timing, release artifact
  breakdown.
- Use another recorder for: OS process startup or presentation/input-to-photon timing, native plugin stacks,
  system scheduling and GPU counters/captures, native allocations outside known Dart wrappers, device
  energy. Use Chrome Performance/Memory/Network for web. Don't report a debug or emulator timing as a device
  baseline.

## Setup and permissions

- Choose a physical reference device (include a slow supported tier), profile mode and reproducible
  interaction. Record OS, model/SoC, refresh rate, renderer/backend, orientation/viewport, app commit, SDK,
  asset/data state, network and whether process/engine/cache were cold or warm. Hold power/thermal
  conditions stable; don't compare a throttled run to a fresh one.
- Use the URL from `flutter run --profile -d <id>` or the IDE profile launch. VS Code: `"flutterMode":
  "profile"`; Android Studio/IntelliJ: Run in Profile Mode. iOS physical-device `--ios-profile-debugger`
  attaches LLDB with Xcode 26; use only for diagnosis, not timing comparisons.
- Keep DevTools and the VM Service on loopback or an authenticated forwarding path. Treat the full URI/auth
  code, traces, heap exports and headers/bodies as sensitive. Don't disable auth/origin checks to make an
  agent connection work.
- If a custom embedder launches without DDS, use the [custom-embedding
  guide](https://github.com/flutter/flutter/blob/main/docs/engine/Using-the-Dart-Development-Service-%28DDS%29-and-Flutter-DevTools-with-a-custom-Flutter-Engine-Embedding.md):
  `dart devtools <uri>` can supply DDS for a VM that doesn't have it, or use `dart development-service
  --vm-service-uri=<uri>`. Don't start a second DDS over an existing session without checking ownership.

## Core usage

- `flutter run --profile -d <id>` → Performance for slow frames, CPU Profiler for Dart stacks, Memory for
  allocation/retention. Capture a clean baseline first; turn on one expensive diagnostic at a time and
  replay the same action.
- `flutter attach --profile -d <id>` or `dart devtools <vm-service-uri>` → existing profile session.
  `flutter run` terminal `P`, DevTools Performance Overlay toggle, or `MaterialApp(showPerformanceOverlay:
  true)` → on-device overlay.
- `flutter run --profile --trace-startup -d <id>` → startup JSON and trace, then exit. `flutter run
  --profile --trace-to-file=<path/to/trace.binpb>` → engine-side Perfetto trace on supported targets; verify
  the output path on the target.
- `flutter drive --profile --driver=test_driver/perf_driver.dart --target=integration_test/x_test.dart -d
  <id>` → scripted interaction and reports. If the test binding can't connect to the VM Service, its
  diagnostic suggests `--no-dds`; don't disable DDS for normal DevTools attachment.
- `flutter run -d chrome --profile` (add `--wasm` for candidate Wasm builds) → Chrome Performance. `flutter
  build apk --release --analyze-size --target-platform=android-arm64` → size JSON, no device/session needed.

## Lesser-known features

### Frames, layers and the inspector

- [Performance](https://docs.flutter.dev/tools/devtools/performance) pairs UI/raster bars per frame; pause
  the live chart or collapse it. Red overlay = missed budget; dark red = shader compilation detected, not
  proof it caused the miss. Select a frame for **Frame analysis** hints, then inspect overlapping events on
  all relevant tracks in **Timeline events**. Refresh the trace explicitly; viewer `?` documents
  selection/navigation.
- **Enhance tracing**: Track Widget Builds, Track Layouts, Track Paints. Re-run the action after toggling.
  These emit individual events, useful for attribution, not timings. Programmatic equivalents:
  `debugProfileBuildsEnabled`, `debugProfileBuildsEnabledUserWidgets`, `debugProfileLayoutsEnabled`,
  `debugProfilePaintsEnabled`. User-widget filtering is based on creation site in the root library, not the
  class's declaration. `debugEnhanceBuildTimelineArguments`, `debugEnhanceLayoutTimelineArguments`,
  `debugEnhancePaintTimelineArguments` add detail only in debug builds.
- **Track Widget Builds ≠ widget rebuild statistics.** Build timeline events work in profile. Per-widget
  rebuild counts/aggregate stats require debug (DevTools 2.61 explicitly warns; Android Studio Flutter
  Performance has a debug-only rebuild profiler too). Use counts to locate redundant work, then measure the
  fix in profile.
- **More debugging options**: turn off Render Clip layers, Opacity layers or Physical Shape layers
  separately. Reproduce the same frames; a raster-time drop implicates that effect class. Restore settings;
  modified rendering is not a shipping performance result.
- **Overlay**: engine-drawn, 300 frames per graph, top “GPU” = raster CPU, bottom = UI. Only updates when
  painting; white guides are 16 ms increments in the guide, not a high-refresh SLA.
  `PerformanceOverlay.allEnabled()` or overlay `optionsMask` / `PerformanceOverlayOption` separate graph vs
  statistic displays.
- **Visual debug pass**: Inspector Highlight Repaints (rainbow), Highlight Oversized Images, Slow Animations
  (5×) and Flex Explorer for constraints. Inspect which regions repaint together, then verify timing without
  overlays/time dilation. Oversized-image checker compares decoded/display size; it isn't a heap leak
  detector.
- **`saveLayer`** allocates an offscreen buffer and can force render-target changes. Look for its events or
  enable `checkerboardOffscreenLayers` (`MaterialApp`, `PerformanceOverlayLayer`). Suspects: group opacity,
  `ShaderMask`, `ColorFilter`, some `Chip` states and text overflow shaders, explicit
  `Clip.antiAliasWithSaveLayer`. Ordinary clipping can still cost time but doesn't implicitly call
  `saveLayer`.
- **Separate layout, paint, cache**: `RepaintBoundary` isolates paint/display lists; it doesn't prevent
  rebuilds or layout, and raster caching is a separate heuristic with build/upload and GPU-memory cost.
  `checkerboardRasterCacheImages` shows cache usage, not `ImageCache` hits. Boundaries help when a subtree
  repaints independently; verify rather than wrapping everything.
- **Intrinsic passes**: layout trace can show `$runtimeType intrinsics`; intrinsic operations can size
  nonvisible cells before real layout. Prefer fixed sizes, known extents (`itemExtent`, `prototypeItem`,
  `itemExtentBuilder` where applicable), or layout around an anchor; use builders/slivers rather than
  eagerly creating all rows. Treat `shrinkWrap` as a measured trade-off, not the default way to nest
  scrollables.
- **Expensive builds**: push frequently changing state down, pass invariant subtrees as cached/`const`
  children, and check listener/selector scope; a traversal can stop when it encounters the same widget
  instance. Avoid expensive synchronous parsing/computation in `build` or frame callbacks. Don't infer
  raster cost from rebuild count.
- **Offline handoff**: export Performance data via its export button; drop that snapshot onto DevTools to
  import. It won't import arbitrary Chrome/Perfetto traces as snapshots. DevTools **2.62** shrinks saved
  Performance files; 2.62 reads older exports, older DevTools cannot read that new format. Record the
  exporting version.

### Timeline controls and custom events

- [VM timeline](https://github.com/dart-lang/sdk/blob/main/runtime/docs/timeline.md): enabled streams (e.g.
  `Dart`, `Embedder`, `GC`, `Compiler`, `Microtask`) determine what gets emitted; recorder determines
  retention/output. Ring overwrites old data; startup/early-preserving and endless modes have different
  trade-offs. `--endless-trace-buffer` is unbounded; use on a bounded capture if early startup events would
  be overwritten.
- `--trace-skia` instruments Skia, with significant overhead; `--trace-skia-allowlist=<prefixes>` narrows
  Skia events, `--trace-allowlist=<prefixes>` narrows general trace events. Don't use these to time Impeller
  as if it were Skia. `--profile-microtasks` adds individual Microtask stream events; look for long chains
  monopolizing the event loop.
- `--trace-systrace` sends tracing to the system tracer on Android/iOS/macOS/Fuchsia where supported; record
  with the OS tool to correlate Flutter slices, native scheduling and I/O. `--trace-to-file` uses the
  Perfetto proto recorder, not the desktop DevTools export path. A file path accepted by the CLI does not
  prove a particular target can write it.
- `--no-enable-dart-profiling` disables VM CPU samples in debug/profile; useful for isolating profiler
  overhead, not as the default. `--dart-flags` is experimental, VM allowlist-limited, debug/profile only,
  unavailable on stable.
- [`Timeline.timeSync`](https://api.dart.dev/dart-developer/Timeline/timeSync.html) measures synchronous
  code; wrapping a `Future` only measures time to return the future. For manual `startSync`/`finishSync`,
  balance calls with `try/finally`. `Timeline.instantSync` marks a point; `Timeline.now` is the timeline
  clock, not civil time.
- [`TimelineTask`](https://api.dart.dev/dart-developer/TimelineTask-class.html) spans async work, supports
  nested sections and `instant`, and can be passed via `pass()`/`TimelineTask.withTaskId(id)` after closing
  outstanding operations. [`Flow.begin`/`step`/`end`](https://api.dart.dev/dart-developer/Flow-class.html)
  connect slices by shared flow ID, e.g. scheduling → worker → result. Keep names stable, arguments small
  and free of identifiers/secrets.

### Startup and readiness

- `--trace-startup` writes `start_up_timeline.json` and `start_up_info.json` in `build/` or
  `FLUTTER_TEST_OUTPUTS_DIR`. Tool source uses timeline events `FlutterEngineMainEnter`, `Framework
  initialization`, `Widgets built first useful frame`, `Rasterized first useful frame`. Preserve the trace
  when summary generation fails; if the engine-enter event is absent, deltas cannot be computed.
- JSON fields are microseconds: `engineEnterTimestampMicros` is the timeline origin event timestamp,
  `timeToFrameworkInitMicros` the delta to framework init, `timeToFirstFrameMicros` the legacy delta to
  framework **build**, `timeToFirstFrameRasterizedMicros` the delta to raster milestone,
  `timeAfterFrameworkInitMicros` framework init → built. Framework-init fields depend on events present.
  None covers OS process launch, display presentation, or first usable content by itself.
- `--no-await-first-frame-when-tracing` captures once running; useful if an app never renders, but no
  first-frame deltas are emitted. Normal `--trace-startup` waits for the useful frame and doesn't support
  `--hot` or resident mode. `--benchmark` is a Flutter developer-tool mode: it measures startup/restart and
  writes `refresh_benchmark.json`, not a substitute for an app scenario.
- `--cache-startup-profile` concerns **CPU samples** before first frame (CPU Profiler app startup profile,
  `AppStartUp` tag); `--profile-startup` changes CPU buffer saturation policy to discard new samples, not
  capture a timeline or postpone sampling until a user clicks Record.
- Use app-specific readiness markers for data-ready/interaction-ready/cached content, not only first raster.
  `WidgetsBinding.deferFirstFrame()` / `allowFirstFrame()` gate sending the first visible frame;
  `waitUntilFirstFrameRasterized` waits for the engine signal. A warm-up frame can build/layout/paint
  without a regular vsync and need not be the useful presented frame.
- [Add-to-app](https://docs.flutter.dev/add-to-app/performance): distinguish loading engine
  libraries/assets, one-time VM start, per-engine isolate/entrypoint execution and attaching a render
  surface. Compare a cold process to attaching an already-running engine; pre-warming shifts cost earlier,
  doesn't erase it, and can raise memory usage. Use an OS trace for the host's launch/splash boundary.

### Impeller and native surfaces

- [Impeller](https://docs.flutter.dev/perf/impeller) precompiles shaders/reflection with the engine and
  controls its resource caches; it avoids classic runtime shader generation/compilation jank, not every
  first-use raster spike. Check image decode/upload, pipeline/resource creation, offscreen effects, texture
  interop and synchronization before labeling a spike “shader jank”.
- Current docs: iOS Impeller only; Android default on API 29+ with fallback on lower versions or unusable
  Vulkan (OpenGL paths; verify actual renderer/backend); macOS/Linux/Windows default since 3.47; web
  CanvasKit/Skwasm use Skia. Local help's `--enable-impeller` description contradicts current defaults and
  desktop opt-outs. Verify startup logs for each target, especially fallback devices.
- Docs' development A/B switch: `--no-enable-impeller` on Android/macOS/Linux/Windows; not iOS. Deployment
  opt-outs (where supported): Android `io.flutter.embedding.android.EnableImpeller=false`; macOS
  `FLTEnableImpeller` false; Linux `fl_dart_project_set_enable_impeller(project, FALSE)`; Windows
  `project.set_impeller_switch(flutter::ImpellerSwitch::Disabled)`. Desktop opt-out is planned to go away.
- Android [platform views](https://docs.flutter.dev/platform-integration/android/platform-views):
  texture-layer composition keeps Flutter transforms but adds texture work and can jank on fast scroll;
  original hybrid composition preserves native fidelity/accessibility but merges raster/platform work.
  Experimental HCPP (`--enable-hcpp`) requires Android API 34+ and Impeller/Vulkan; it changes
  composition/sync, falls back on unsupported devices, and has documented transparent-overlay limits.
  Measure the actual mode and isolate “with vs without native view”.
- `--purge-persistent-cache` isolates cold persistent-cache behavior (e.g. Skia shader warm-up); document
  purges and compare normal warm runs too. `--enable-vulkan-validation` is diagnosis-only when supported.
  Use backend-specific captures (Metal/Xcode or Vulkan/RenderDoc where supported) for actual GPU work; the
  [Impeller contributor docs](https://github.com/flutter/flutter/tree/main/docs/engine/impeller/docs)
  explain markers, frame captures and renderer benchmarks.
- `flutter screenshot --type=skia --vm-service-url=<uri> -o out.skp` exists; it is not an Impeller GPU
  capture. `--enable-software-rendering` and `--skia-deterministic-rendering` are deprecated Skia paths, not
  Impeller workarounds.

### CPU, isolates and network

- [CPU Profiler](https://docs.flutter.dev/tools/devtools/cpu-profiler): Record/Stop retrieves a range;
  **Load all CPU samples** retrieves what's still in the VM buffer without an explicit recording. Medium
  4,000 Hz/250 µs; low 1,000 Hz for long runs, high 20,000 Hz for short detail at higher interruption and
  faster buffer rollover.
- **Call tree** = top-down caller→callee path and inclusive total. **Bottom up** = hot leaf→callers; each
  expanded caller's self contribution is the root callee's self time through that caller, not time executing
  the caller body. **Method table** aggregates across stacks and exposes caller/callee graph; flame chart
  widths represent sampled stack cost, not one uninterrupted wall-clock call. Display guidelines help read
  deep parent/child branches.
- Filter by library, method or [`UserTag`](https://api.dart.dev/dart-developer/UserTag-class.html). Use
  `previous = tag.makeCurrent()` and restore via `previous.makeCurrent()` in `finally` around targeted work;
  tags select sample subsets, not trace duration. Sample and inspect worker isolates separately; service
  `getCpuSamples` is isolate-scoped. Pin the capture window before looking at percentages.
- [Isolates](https://docs.flutter.dev/perf/isolates): async/await alone doesn't move CPU work off the UI
  isolate. `Isolate.run`/native `compute` offload one-shot heavy work; repeated work may justify a
  long-lived isolate to amortize spawn/transfer. Messages normally copy mutable data; immutable objects can
  be shared, and `Isolate.exit` transfers a result (used by `Isolate.run`/`compute`). Measure handoff, queue
  and result application as well as worker CPU. Web `compute` runs on the same event loop. Background
  isolates cannot use `dart:ui`/`rootBundle`; initialized background plugin channels can send requests but
  can't receive unsolicited host messages.
- [Network](https://docs.flutter.dev/tools/devtools/network): `dart:io` traffic and clients instrumented
  with `http_profile` (including supported native HTTP clients), not arbitrary native sockets or browser
  `fetch`. Inspect Timing/headers/body and filter by request metadata. DevTools 2.61 adds WebSocket
  lifecycle, timing and frame details. To see the first requests, start paused (`flutter run
  --start-paused`), connect and start recording, then resume; use Chrome Network for browser traffic.

### Memory, allocation sites and decoded images

- [Memory](https://docs.flutter.dev/tools/devtools/memory) chart separates heap **used**, heap capacity
  (**Allocated**), VM-accounted native/external memory, raster cache, and process RSS. GC markers identify
  collection; a sawtooth is normal. Flat Dart heap with rising RSS suggests checking
  external/graphics/platform allocations but doesn't prove an image leak. RSS includes resident stacks,
  heaps and shared libraries, not swap, and isn't a sum of the chart's component series.
- **Profile Memory**: current usage by class/type, pin classes (2.61), Refresh on GC, CSV export. **Diff
  Snapshots**: compare equivalent quiescent states, repeat N times, filter classes/packages and export CSV.
  Cohort growth after disposal/GC plus a retaining path supports a leak; pools, memoization and images can
  plateau as legitimate bloat.
- **Shallow** size is the object itself; **retained** size is what keeping it alive prevents from being
  freed under the retaining analysis. DevTools attributes shared retained data through a shortest retaining
  path; don't sum arbitrary rows as disjoint ownership. Inspect live-object retaining paths back to roots
  (static fields, listeners, closures, registries); snapshots explain why objects are alive, not where code
  allocated them.
- **Trace Instances**: select specific classes, replay the feature, refresh, then inspect call-tree or
  bottom-up allocation stacks. Distinguish churn (high allocation, flat live set) from retention. Turn off
  tracing for baseline timings. `FlutterMemoryAllocations` provides framework allocation/disposal
  instrumentation for supported classes; leak tracking in tests complements snapshots, not a native heap
  profiler.
- Audit long-lived closures capturing `BuildContext`/state and registrations without matching teardown:
  controllers, listeners, subscriptions, timers and caches. Prefer capturing a small required value over
  keeping a widget tree reachable. A single reachable object or a high post-warmup RSS isn't itself a leak
  diagnosis.
- Image file size is not decoded memory (`width × height × ~4` bytes for typical RGBA, before further
  copies). Use `cacheWidth`/`cacheHeight` or `ResizeImage` at intended **physical** pixel size when the
  codec/platform supports it. Flutter `ImageCache` is LRU (default 1,000 entries / ~100 MiB) with separately
  tracked live images; oversized entries don't auto-expand its budget and can churn. Image cache, native
  textures, raster cache and browser cache are different things.

### Integration benchmarks and frame telemetry

- [Cookbook](https://docs.flutter.dev/cookbook/testing/integration/profiling):
  `IntegrationTestWidgetsFlutterBinding.ensureInitialized()`, then `await binding.traceAction(action,
  reportKey: 'scrolling_timeline')`. `traceTimeline` returns `vm.Timeline`; `traceAction` adds its JSON to
  `reportData`. Both default to streams `['all']`, clear prior events by default, and wait for `action`'s
  future; `retainPriorEvents: true` keeps earlier data. Use a unique `reportKey` per window, and ensure the
  interaction's final frames complete inside it.
- Host `integrationDriver(responseDataCallback: ...)` can write each entry or
  `TimelineSummary.summarize(Timeline.fromJson(data['scrolling_timeline']))` (from `flutter_driver`);
  `writeTimelineToFile('scrolling_timeline', pretty: true, includeSummary: true)` makes
  `<name>.timeline.json` plus `<name>.timeline_summary.json`. Without a custom callback, host writes
  `build/integration_response_data.json`. The native integration trace recipe does not work on web; capture
  browser traces there.
-
  [`watchPerformance`](https://api.flutter.dev/flutter/package-integration_test_integration_test/IntegrationTestWidgetsFlutterBinding/watchPerformance.html)
  reports a `FrameTimingSummarizer` summary under `performance` by default rather than returning raw
  timeline events. It flushes stale batches before measuring and waits for timing delivery; the action must
  actually produce frames. Prefer it for frame-only regression checks; use `traceAction` when event
  attribution matters.
- [`addTimingsCallback`](https://api.flutter.dev/flutter/scheduler/SchedulerBinding/addTimingsCallback.html)
  multiplexes listeners unlike the single `PlatformDispatcher.onReportTimings` slot. Remove the same
  callback afterward. First frame reported promptly; later lists ordered earliest-first, typically ~100 ms
  batching in debug/profile, ~1 s in release. Don't confuse callback arrival with frame time or assume a
  final `pump` flushes engine reports.
- [`FrameTiming`](https://api.flutter.dev/flutter/dart-ui/FrameTiming-class.html): `buildDuration`,
  `rasterDuration`, `vsyncOverhead`, `totalSpan`, `frameNumber`, `timestampInMicroseconds(FramePhase...)`,
  and layer/picture cache counts/bytes. Use per-stage budgets for throughput, total span for pipeline
  latency; compare against actual vsync interval and measure presentation elsewhere. Lightweight batches
  also work natively in release; keep telemetry callback work minimal.
- Summary keys shared by both: `frame_count`, `frame_build_times`, `frame_rasterizer_times` (raw µs),
  `average_frame_build_time_millis`, `worst_frame_build_time_millis`,
  `average_frame_rasterizer_time_millis`, `worst_frame_rasterizer_time_millis`, p90/p99
  (`90th_percentile_frame_build_time_millis`, `99th_percentile_frame_rasterizer_time_millis`, and
  counterparts), `missed_frame_build_budget_count`, `missed_frame_rasterizer_budget_count`, layer/picture
  cache and GC metrics. `TimelineSummary` can also report `frame_begin_times`,
  `stddev_frame_rasterizer_time_millis`, frame-request latency, refresh distribution and GPU statistics
  where the relevant events exist; don't assume all renderer counters are populated.
- Stock missed-budget counts use **16 ms**, not measured refresh or actual dropped presentations; compute
  your own threshold from the raw arrays for 90/120 Hz. Build and raster sample counts can differ in a trace
  window; don't zip arrays as frame identities, or add the two miss counts as unique dropped frames. Compare
  tails, count/sample coverage and repeated runs, not just averages or one worst frame.
- Driver knobs: `--use-existing-app=<uri>` avoids launching, `--keep-app-running` overrides tool cleanup,
  `--screenshot=<dir>` for failures, `--timeout=<s>` sets a test timeout (no timeout by default). `flutter
  test integration_test -d <id>` runs integration tests on target devices but is not the host
  `integrationDriver` report writer. Plain widget tests aren't device rendering benchmarks.
- Flutter's own [engine/contributor benchmarks](https://github.com/flutter/flutter/tree/main/dev/benchmarks)
  are examples of repeatable scenarios, not product SLAs. The [CI trace download
  guide](https://github.com/flutter/flutter/blob/main/docs/infra/How-to-download-a-timeline-from-a-benchmark.md)
  explains how to retrieve raw `timeline.json` rather than inferring causes from dashboard aggregates.

### App size and shipped payloads

- [Measure app size](https://docs.flutter.dev/perf/app-size) separates build artifact size, store/device
  download estimate and installed footprint. APK/AAB/IPA size is not user download size. Compare same
  release/ABI/split settings; use Play Console or Xcode App Thinning Size Report for store/device estimates.
  Debug hot-reload payloads aren't representative.
- [App Size](https://docs.flutter.dev/tools/devtools/app-size) opens offline from the landing page or a
  connected session. `flutter build <target> --analyze-size` prints artifact summary and size JSON path. For
  APK use release + one `--target-platform`; this flag cannot combine with `--split-per-abi`. JSON includes
  Dart AOT, native code and non-code assets/fonts; sizes from different stages (compressed vs uncompressed)
  are not additive.
- **Analysis**: treemap/table drilldown; **dominator tree** explains why code remains reachable (every path
  to child passes through its dominator), **call graph** shows direct multiple callers/callees. **Diff**
  shows changed nodes after loading old/new JSON for the same app; it doesn't explain the history of the
  dependency by itself. CLI preload: `dart devtools --app-size-base=<old.json> --app-size-test=<new.json>`
  (`--app-size-test` in verbose help; requires base).
- Check asset resolution/locales/fonts, plugin/native binaries and unexpected Dart roots before trimming.
  Android [deferred components](https://docs.flutter.dev/perf/deferred-components) can move code/assets to
  dynamic features; budget first-use install/download latency separately. Debug-symbol stripping/obfuscation
  is not evidence that a package was tree-shaken.

### Web: JS, Wasm, cold load and browser responsiveness

- [Web performance](https://docs.flutter.dev/perf/web-performance): `flutter build web --profile`
  (optionally `--wasm`) can deploy to staging with readable symbols; use Chrome Performance for timeline
  frames, workers, User Timing and custom Dart timeline marks. The default build uses CanvasKit; Wasm builds
  prefer Skwasm with a CanvasKit/JS fallback when WasmGC isn't available. Record what actually loaded.
- Cross-origin isolation enables multithreaded Skwasm where supported. Compare with production COOP/COEP,
  resource/CORS rules and worker configuration; per-frame cross-worker texture/`ImageBitmap` transfers can
  dominate even when Dart CPU looks fine. A development server can differ from staging in threading,
  caching, network and compression.
- **LCP** can be the host splash/canvas rather than Flutter content. Mark `flutter_main_start` /
  `flutter_first_frame` (e.g. `package:web` `window.performance.mark` from `addPostFrameCallback`) and a
  meaningful ready milestone; post-frame is not browser present. Inspect bootstrap, engine and app downloads
  for unwanted waterfalls. **INP**: correlate long main/worker tasks, GC and next paint. **CLS**: inspect
  splash removal and embedded `addView()` containers shifting surrounding DOM.
- Use stripped **release** output for download/cold-load measurements, not a profile bundle. Inspect
  `main.dart.wasm` or `.js`, engine `.wasm`, and `assets/**` separately in Chrome Network (transfer vs
  decoded size). Consider `--enable-wasm-deferred-loading` with deferred imports; quantify initial-byte gain
  vs first-use cost. For memory, profile or `flutter build web --wasm --no-strip-wasm` keeps names;
  distinguish Dart WasmGC objects on V8 heap from engine `WebAssembly.Memory` linear memory and
  native/browser allocation.

## Reading the output

- **UI slow:** inspect long Dart stacks, builds, intrinsic passes, synchronous handlers, GC and native work
  on a merged main thread. **Raster slow:** check scene/layer changes, paint bounds, platform texture
  copies, offscreen effects and uploads. **Both slow:** start on UI, then test raster separately; don't
  attribute a same-time slice as causal without matching frame or flow IDs.
- **Bars pass but input feels late:** inspect queueing, `vsyncOverhead`, `totalSpan`, input-to-frame flow
  and native/browser presentation. A busy VM can also stall without producing a frame to show in the chart.
  No Dart samples during a delay can mean a wait, native stall, wrong isolate or dropped/overwritten
  samples, not zero latency.
- **Cold-only vs repeated:** compare cold process/engine/cache, warm navigation and sustained interaction. A
  first-use hitch is not necessarily a shader; decode, I/O and initialization can also be cold-only.
  Preserve outliers and report test context with p50/p90/p99 and budget counts.
- **Growing memory:** distinguish temporary allocation, expected stable cache, live retained Dart objects
  and native footprint. Use snapshots to test ownership, Trace Instances to test allocation sites,
  OS/browser profilers for unaccounted growth.

## Headless and agent use

- Store raw traces plus scenario, device/renderer and build metadata. Use `--vmservice-out-file=<file>` to
  receive the service URI without parsing console output; keep the file private. `dart devtools --machine
  --no-launch-browser <uri>` configures machine-readable server output, **not** an automatic CPU/timeline
  recorder. `--host` defaults to localhost; `--port=0` chooses an available port.
- `dart devtools --record-memory-profile=<file> <uri>` is the headless memory sampler; `memory_samples.json`
  is the option's default output name. Snapshot/class/retaining-path analysis requires a separate capture;
  samples alone don't expose retaining paths.
- Prefer documented VM RPCs over UI scraping: `getVMTimelineFlags`, `setVMTimelineFlags`, `clearVMTimeline`,
  `getVMTimelineMicros`, `getVMTimeline`, `getPerfettoVMTimeline`, `getCpuSamples`, `getAllocationProfile`,
  `setTraceClassAllocation`, `getAllocationTraces`, `getRetainingPath`, `requestHeapSnapshot` where
  available. CPU/timeline time windows use `timeOriginMicros` plus a duration `timeExtentMicros`, not a
  wall-clock end timestamp. Check service version/availability and restore shared tracing settings; clearing
  or changing streams affects other clients.
- For a driver summary, count raw microsecond durations against observed Hz rather than interpreting the
  stock fixed threshold as dropped frames:
  ```sh
  jq --argjson hz 120 '{n:.frame_count,
    slow_ui:([.frame_build_times[] | select(. > (1000000 / $hz))] | length),
    slow_raster:([.frame_rasterizer_times[] | select(. > (1000000 / $hz))] | length)}' \
    build/scrolling_timeline.timeline_summary.json
  ```
- Analyze Chrome trace JSON / Perfetto proto with Perfetto UI or `trace_processor`; preserve the DevTools
  snapshot separately if frame-analysis/interactive handoff is needed. Cold-start JSON can be read directly
  with `jq`; treat missing startup fields or zero frames as invalid for a comparable run, not zero cost.

## Gotchas

- `flutter run -h -v` is broader than short help. Old SkSL warm-up flags (`--cache-sksl`,
  `--bundle-sksl-path`, `--dump-skp-on-shader-compilation`) are absent in local verbose run/build help;
  still-linked `/perf/shader-jank` returned 404. Don't follow legacy capture recipes. The deprecated
  `--disable-dds` became `--no-dds`; use `--host-vmservice-port` rather than deprecated `--vm-service-port`.
- IDE/layout inspection, frequent heap polling/snapshots, validation layers, sample-rate changes, enhanced
  tracing, time dilation and enabled debug flags alter workload. Capture attribution separately; re-run with
  normal instrumentation to confirm any improvement.
- Startup tools measure different boundaries (host launch, engine enter, framework first useful frame,
  raster finish, user ready). Never compare unnamed “startup ms” or a release web transfer against a profile
  web bundle.
- Native Flutter plugin cost, browser workers, GPU and compositor presentation require matching platform
  evidence. A flat chart on any one tool doesn't rule out a bottleneck on another thread or outside its
  capture window.

## Related

`devtools-performance-panel` (Flutter web), `perfetto-recording` / `trace-processor` (trace capture/query), `android-studio-profiler` / `simpleperf` (native Android), `instruments` / `xctrace` (Apple native/GPU), `android-benchmark` (Android host startup/scenarios), `signposts-metrickit` (Apple lifecycle and production metrics).
