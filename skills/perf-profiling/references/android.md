# Android

Deep dives (`tools/<slug>.md`): `perfetto-recording`, `trace-processor`, `android-benchmark`, `simpleperf`, `android-dumpsys`, `compose-performance`, `android-studio-profiler`.

Measure a release (or `profileable`) build on a physical device; emulators distort CPU, GPU and power. Keep the R8 `mapping.txt` of the measured build to deobfuscate stacks. Add `<profileable android:shell="true"/>` to the manifest of a release build to profile it without making it debuggable.

## Quick numbers (adb, no setup)
- **Startup:** `adb shell am force-stop <pkg>; adb shell am start -W -S -n <pkg>/<activity>` → `TotalTime` (ms to first frame). Repeat ≥10 times, report median. Logcat line `Displayed <pkg>/...: +NNNms` gives the same.
- **Frames:** `adb shell dumpsys gfxinfo <pkg> reset`, run the flow, `adb shell dumpsys gfxinfo <pkg>` → janky frames %, 50/90/95/99th percentile frame times; `framestats` for per-frame timestamps.
- **Memory:** `adb shell dumpsys meminfo <pkg>` (PSS/RSS by Java heap, native heap, graphics, code). Repeat the action N times and compare.
- **Battery:** `adb shell dumpsys batterystats --reset`, use the device unplugged (`adb shell dumpsys battery unplug`), then `adb shell dumpsys batterystats <pkg>` or `adb bugreport` into **Battery Historian** for wakelocks, alarms, jobs and radio.
- **CPU now:** `adb shell top -H -p <pid>` (per thread).

## Perfetto (system traces)
- Record: `record_android_trace` from the Perfetto repo (`tools/record_android_trace -o trace.pftrace -t 10s -b 64mb sched freq idle am wm gfx view binder_driver dalvik input res memory -a <pkg>`), the Perfetto UI's "Record new trace", or on-device System Tracing (Developer options). Add app-side markers with `androidx.tracing` `trace("name") { }` so the flow has visible boundaries.
- Read: ui.perfetto.dev for the timeline, `trace_processor` for questions. Start a warm session once and query it, never re-parse per query:
  `trace_processor trace.pftrace` (interactive SQL) or Python `from perfetto.trace_processor import TraceProcessor`.
- First query `SELECT name, idx, severity, source, value FROM stats WHERE value > 0 AND severity IN ('data_loss','error')`: dropped events mean gaps, say so.
- Useful starts:
  - startup: `INCLUDE PERFETTO MODULE android.startup.startups; SELECT * FROM android_startups;`
  - jank: `SELECT ts, dur, jank_type, layer_name FROM actual_frame_timeline_slice WHERE jank_type != 'None' ORDER BY dur DESC LIMIT 20;`
  - why a thread waited: `thread_state` for the main thread in the window (Running vs Runnable vs Sleeping vs D state), then follow the waker (`waker_utid`) upstream; binder calls via `INCLUDE PERFETTO MODULE android.binder;`.
  - metrics in one pass: `trace_processor --run-metrics android_startup,android_cpu,android_mem,android_lmk,android_binder trace.pftrace`.
- Main thread long slices (`Choreographer#doFrame`, `inflate`, `bindApplication`, `activityStart`), RenderThread `DrawFrame`, `GC` slices, lock contention slices (`monitor contention with owner ...`), binder transactions over a few ms.

## Benchmarks (Jetpack)
- **Macrobenchmark**: startup, scrolling and animation on a real device, compiled like a user's install. `StartupTimingMetric`, `FrameTimingMetric`, `TraceSectionMetric`, `PowerMetric`; `CompilationMode.None/Partial()/Full()` to compare. Run the module's connected test task (e.g. `./gradlew :macrobenchmark:connectedCheck`); JSON and Perfetto traces land under `build/outputs/connected_android_test_additional_output/`.
- **Microbenchmark** (`androidx.benchmark`, `BenchmarkRule`): hot functions, with warmup and clock locking (`./gradlew lockClocks` on rooted devices).
- **Baseline Profiles**: generate with `BaselineProfileRule`, verify the startup gain with Macrobenchmark (`CompilationMode.Partial(BaselineProfileMode.Require)` vs `None`). Usually the cheapest large startup win.

## CPU and memory profilers
- **Android Studio Profiler**: CPU (sampled Java/Kotlin, callstack sample for native, system trace), memory (allocations, heap dump), energy. Profile "as profileable (low overhead)" for timings, "as debuggable" only for full features.
- **simpleperf** (NDK): native and Java sampling. `adb shell simpleperf record --app <pkg> -g --duration 10 -o /data/local/tmp/perf.data`, or NDK `simpleperf/app_profiler.py -p <pkg>` then `report_html.py` / `gecko_profile_generator.py` (Firefox Profiler).
- **heapprofd** (native heap, via Perfetto): `tools/heap_profile -n <pkg>`. Java heap dumps: `adb shell am dumpheap <pkg> /data/local/tmp/h.hprof`, or Perfetto `java_hprof`.
- **LeakCanary** (debug builds): finds retained Activities/Fragments/ViewModels with the retaining path.
- **StrictMode** (debug): flags disk and network IO on the main thread.

## Jetpack Compose
- Layout Inspector recomposition counts (per composable, live) and Perfetto composition tracing (`androidx.compose.runtime:runtime-tracing`) to see which composables recompose and how long.
- Compose compiler reports: `composeCompiler { reportsDestination = layout.buildDirectory.dir("compose_compiler"); metricsDestination = ... }` → `*-classes.txt` shows unstable parameters that prevent skipping.
- Common causes: reading fast-changing state high in the tree (read it in a lambda or `Modifier` instead), unstable lambdas or collections as parameters, missing `key` in lazy lists, heavy work in composition instead of `remember`/`derivedStateOf`/a ViewModel.

## Other
- **APK Analyzer** (Studio, or `apkanalyzer`) for app size; R8 `-printusage` for removed code.
- **Gradle build speed**: `./gradlew assembleRelease --profile` (HTML in `build/reports/profile`) or `--scan`; configuration cache and build cache status.
