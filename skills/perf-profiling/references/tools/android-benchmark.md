# Jetpack Benchmark (Macrobenchmark, Microbenchmark, Baseline Profiles)

`androidx.benchmark` is Google's on-device benchmarking stack: Microbenchmark (in-process, nanosecond-level loops over a code path), Macrobenchmark (black-box UI benchmarks of a separate, fully built target app: startup, scrolling, animation, power, memory) and Baseline Profile generation (same Macrobenchmark runner, outputs ART profile rules). Results are JSON plus Perfetto traces (and optional method/stack-sample profiles) per iteration. Apache-2.0, distributed as Maven artifacts (`androidx.benchmark:benchmark-macro-junit4`, `benchmark-junit4`), with Gradle plugins `androidx.baselineprofile` and `androidx.benchmark`.

Checked against: androidx.benchmark 1.5.0 stable and 1.6.0-alpha03 (Dec 2026); behaviour taken from androidx-main source (`Arguments.kt`, `Metric.kt`, `CompilationMode.kt`, `Errors.kt`, `Profiler.kt`, `MicrobenchmarkConfig.kt`, `BaselineProfileRule.kt`, Gradle plugin extensions). The 1.5.0 release-notes list was not fully read. Sources: https://developer.android.com/topic/performance/benchmarking/{macrobenchmark-overview,macrobenchmark-metrics,macrobenchmark-instrumentation-args,microbenchmark-overview,baselineprofiles/overview}, https://developer.android.com/jetpack/androidx/releases/benchmark, https://cs.android.com/androidx/platform/frameworks/support/+/androidx-main:benchmark/

## How it works
- Macrobenchmark: a test APK (`com.android.test` module, `targetProjectPath` points at the app) drives the target app via UiAutomator, kills/launches it per iteration, records a Perfetto trace and computes metrics from the trace (frame timeline, startup slices, rss counters, power rails) or from `dumpsys`-style sources. The app is a real release-like build (`benchmark` build type, profileable, minified, debug-signed).
- Per iteration the framework: sets `CompilationMode` (compiles/dont-compiles the app with `cmd package compile`), optionally drops shader and kernel page caches, runs `setupBlock`, then `measureBlock` inside the trace, then kills the app and saves the trace.
- Microbenchmark: runs the lambda in a hot loop in the test process (`BenchmarkRule.measureRepeated`), with warmup until timings stabilise (JIT'd), clock-lock and allocation guard rails; captures `timeNs`, allocation counts, optional CPU counters.
- Baseline Profile: `BaselineProfileRule.collect` runs the critical user journey repeatedly until the profile is stable, extracts the HRF rules from ART, writes `baseline-prof.txt` (and startup profile).
- Overhead: tracing is cheap; `profiling.mode=MethodTracing` slows execution a lot, so never mix it with timing metrics unless intentional (`MethodTracing.AFFECTS_MEASUREMENTS_ON_THIS_DEVICE` is flagged when ART issue 316174880 applies).

## Use it for / not for
- For: A/B tests of startup and jank with statistics (many iterations), regression gates in CI, validating that Baseline Profiles / R8 / Compose changes help, power per scenario (rails), memory after scenario.
- Not for: root-causing; follow with a Perfetto trace of the slow iteration (`perfetto-recording`, `trace-processor`) and simpleperf for CPU. Emulators produce unrealistic numbers (errors out unless suppressed).

## Setup and permissions
- Physical device, API 23+ (Macro; `CompilationMode.Full()` only on API 23), API 31+ for `frameOverrunMs`. Battery must be sufficiently charged (error `LOW-BATTERY`); unplugged for power tests.
- Target app: `profileable` (the Gradle plugin sets `<profileable android:shell="true"/>`; `android:debuggable=false`), minified with R8 as users get, non-debug signing config is fine (`signingConfig = debug`). Build the app as `benchmark`/`nonMinified` variants via the baselineprofile plugin or a manual `buildTypes.create("benchmark") { initWith(release) ... }`.
- Run: `./gradlew :macrobenchmark:connectedBenchmarkAndroidTest` (or Studio gutter icon). Output lands in `build/outputs/connected_android_test_additional_output/...` (`*-benchmarkData.json` plus `.perfetto-trace` files).
- Microbenchmark: put code in a `com.android.library` module with `androidx.benchmark.junit4`, run on a device in `androidTest`; plugin `androidx.benchmark` gives `lockClocks`/`unlockClocks` tasks (needs a rooted device; 1.6.0-alpha01 uses fixed performance mode on more devices without root).

## Core usage
```kotlin
@get:Rule val rule = MacrobenchmarkRule()
@Test fun coldStart() = rule.measureRepeated(
  packageName = "com.example.app",
  metrics = listOf(StartupTimingMetric(), TraceSectionMetric("MyInit")),
  compilationMode = CompilationMode.Partial(baselineProfileMode = BaselineProfileMode.Require, warmupIterations = 3),
  startupMode = StartupMode.COLD, iterations = 10,
  setupBlock = { pressHome() }
) { startActivityAndWait() }
```
```
./gradlew :macrobenchmark:connectedBenchmarkAndroidTest -P android.testInstrumentationRunnerArguments.androidx.benchmark.dryRunMode.enable=true   # compile-check only
adb shell am instrument -w -e androidx.benchmark.profiling.mode StackSampling com.example.macro/androidx.test.runner.AndroidJUnitRunner
```
Scrolling: `metrics = listOf(FrameTimingMetric())`, `compilationMode = CompilationMode.DEFAULT`, block with `device.findObject(By.res("list")).fling(Direction.DOWN)` using `setGestureMargin`.

## Lesser-known features

### Instrumentation arguments (all prefixed `androidx.benchmark.`)
Pass with `-P android.testInstrumentationRunnerArguments.<name>=<v>` (Gradle) or `-e <name> <v>` (am instrument).
- **`dryRunMode.enable`** — 1 iteration, no metrics, no errors on emulator/debuggable: use in PR CI to prove tests still compile and run.
- **`suppressErrors`** — comma list of error ids to downgrade to warnings: `DEBUGGABLE, EMULATOR, ENG-BUILD, CODE-COVERAGE, UNSUSTAINED-ACTIVITY-MISSING, ACTIVITY-MISSING, LOW-BATTERY, NOT-AOT-COMPILED, JIT-ENABLED, SHELL-ACCESS-DENIED`. `SIMPLEPERF` errors are never suppressible. Output with suppressed errors gets prefixed names so you cannot mistake it for clean data.
- **`skipBenchmarksOnEmulator`** — skip instead of error on emulators (matches the baseline profile producer default `true`).
- **`enabledRules`** — `Microbenchmark,Macrobenchmark,BaselineProfile` or `None`: run only some rule types in a mixed test module.
- **`iterations`** — override iteration counts globally; **`targetPackageName`** override the target; **`output.enable`** (default true) and **`additionalTestOutputDir`** control files; **`output.payload.*`** adds custom key/value to the JSON.
- **`compilation.enabled`** — set false to skip compilation (defaults to false under dryRun).
- **`profiling.mode`** — `MethodTracing`, `StackSampling`, `ConnectedAllocation`, `ConnectedSampling` (and legacy names `MethodSampling`, `MethodSamplingSimpleperf`, `Method`, `Sampled`, `ConnectedSampled`, `none`): attaches a profiler to the final iteration(s) and saves `.trace`/`.perfetto-trace`-style outputs next to the JSON. `profiling.sampleFrequency` (default 1000), `profiling.sampleDurationSeconds` (default 5), `profiling.skipWhenDurationRisksAnr`, `profiling.perfCompare.enable`.
- **`perfettoSdkTracing.enable`** (legacy `fullTracing.enable`) — records app `track_event` slices (Compose composition tracing, `androidx.tracing:tracing-perfetto`) in every trace.
- **`startupInsights.helpUrlBase`** — help links in startup insights output.
- **`cpuEventCounter.enable`** + **`cpuEventCounter.events`** (default `Instructions,CpuCycles,BranchMisses`; rooted device) — hardware counters via simpleperf in Micro/Macro runs.
- **`thermalThrottle.sleepDurationSeconds`** (default 90) — cool-down when the device throttles. Raise on hot lab devices.
- **`dropShaders.enable`** and **`dropShaders.throwOnFailure`** (default true) — clear the shader cache before startup so GPU-compile time is consistent; `killProcessDelayMillis`, `saveProfileWaitMillis` (default 1000) tune kill/profile-save timing.
- **`requireAot`** (default true), **`requireJitDisabledIfRooted`**, **`requireLockedClocks`** (default false) — stricter environment checks.
- **`killExistingPerfettoRecordings`** (default true) — kills other Perfetto sessions so tracing starts; turn off if a system recorder must survive. **`measureRepeatedOnMainThread.throwOnDeadline`**, **`throwOnMainThreadMeasureRepeated`** — micro-benchmark main-thread guard rails.
- AndroidX Test Orchestrator is not supported (traces per process). Use plain `AndroidJUnitRunner`.

### Macrobenchmark metrics
- **`FrameTimingMetric`** — `frameDurationCpuMs` (P50..P99 reported), `frameOverrunMs` (API 31+; negative = headroom before deadline, positive = jank amount; the best jank number), `frameCount`. `FrameTimingGfxInfoMetric` (older gfxinfo-based, may be removed).
- **`StartupTimingMetric`** — `timeToInitialDisplayMs` and `timeToFullDisplayMs` (the latter needs `reportFullyDrawn()` / `ReportDrawn` in the app); `StartupTimingLegacyMetric` for older measurement semantics.
- **`TraceSectionMetric(sectionName, mode, label, targetPackageOnly)`** — time of any `Trace.beginSection` slice; `%` wildcard in the name; modes `First`, `Sum`, `Min`, `Max`, `Count`, `Average`. Lets you benchmark your own code path in a Macro test.
- **`ArtMetric`** (1.4.0-alpha03+) — `artClassLoadCount`, `artClassLoadSumMs`, `artVerifyClass`, `artVerifyClassSumMs`, JIT counts. Shows if profile compilation actually avoided class verification/loading.
- **`PowerMetric(Type.Power|Energy|Battery)`** with `PowerCategory` and `PowerCategoryDisplayLevel`; guard with `PowerMetric.deviceSupportsHighPrecisionTracking()` and `deviceBatteryHasMinimumCharge()`. Needs ODPM rails (recent Pixels) for per-category data.
- **`MemoryUsageMetric(mode = Last|Max, subMetrics = ...)`** — `memoryRssAnonKb`, `memoryRssAnonFileKb`, `memoryHeapSizeKb`, `memoryGpuKb`. **`MemoryCountersMetric`** — page faults.
- Subprocesses: `processNameSuffix` and `metricNameSuffix` parameters measure e.g. `:renderer`.
- Custom metrics: subclass `Metric` (see `Metric.kt` for the current abstract members) and query the trace through the supplied trace session.

### Compilation modes and startup modes
- `CompilationMode.None()` (worst case, first install), `Ignore()` (leave as is; for already-compiled targets), `Partial(baselineProfileMode = Require|UseIfAvailable|Disable, warmupIterations = N)` (what Play-installed users get: profile plus warm-up JIT profile), `Full()` (= `cmd package compile -f -m speed`, upper bound), `Interpreted` (rooted only). `CompilationMode.DEFAULT` is Partial with profile.
- `Require` fails the test if the baseline profile is not installed, the right guard for "did my profile ship". Compare `None()` vs `Partial(Require)` to quantify profile benefit; if `Full()` equals `Partial` you are not profile-limited.
- `StartupMode.COLD` (process killed), `WARM` (process alive, activity destroyed), `HOT` (activity restarted); `MacrobenchmarkScope` helpers: `startActivityAndWait()`, `pressHome()`, `killProcess()`, `dropShaderCache()`, `dropKernelPageCache()` (root), `iteration`.

### Microbenchmark
- `BenchmarkRule.measureRepeated { runWithMeasurementDisabled { setup } ... }`; `MicrobenchmarkConfig(metrics = listOf(TimeCapture("timeNs"), AllocationCountCapture(), CpuEventCounterCapture(...)), traceAppTagEnabled, perfettoSdkTracingEnabled, profiler = StackSampling()|MethodTracing(), warmupCount, measurementCount)`.
- Results JSON includes min/median/max, `coefficientOfVariation` (1.4.0-alpha03+), allocation counts. High CV means noisy: add warmup or lock clocks, not more code.
- Experimental R8 on micro-benchmarks: `buildTypes.release.androidTest.enableMinification = true` (since 1.3.0-alpha02) to measure minified code.

### Baseline Profile generation
- `BaselineProfileRule.collect(packageName, maxIterations = 15, stableIterations = 3, outputFilePrefix, includeInStartupProfile = false, strictStability = false, filterPredicate, profileBlock)`; `collectWithResults` returns the rules in-memory (assert on them in tests).
- Consumer module (`baselineProfile { ... }` block): `saveInSrc`, `automaticGenerationDuringBuild`, `dexLayoutOptimization`, `mergeIntoMain`, `baselineProfileOutputDir`, `filter { include("com.example.**"); exclude("...") }`, `hideSyntheticBuildTypesInAndroidStudio`; `baselineProfileRulesRewrite` is experimental and reported broken.
- Producer module: `managedDevices` (Gradle Managed Devices), `useConnectedDevices` (default true), `skipBenchmarksOnEmulator` (default true). Synthetic build types `nonMinifiedRelease` / `benchmarkRelease` are created by the plugin.
- Startup profiles: `includeInStartupProfile = true` puts rules in `startup-prof.txt` for dex layout (`dexLayoutOptimization`).

### Code recipes
Baseline Profile generator (producer module, then `./gradlew :app:generateBaselineProfile`):
```kotlin
@get:Rule val rule = BaselineProfileRule()
@Test fun generate() = rule.collect(packageName = "com.example.app", includeInStartupProfile = true) {
  pressHome(); startActivityAndWait()
  device.findObject(By.res("list")).also { it.setGestureMargin(device.displayWidth / 5); it.fling(Direction.DOWN) }
}
```
Consumer block with a filter and in-source output:
```kotlin
baselineProfile {
  saveInSrc = true
  dexLayoutOptimization = true
  filter { include("com.example.**"); exclude("com.example.debug.**") }
}
```
Benchmark profile A/B in one class (same journey, two compilation modes, compare medians):
```kotlin
@Test fun noProfile() = run(CompilationMode.None())
@Test fun withProfile() = run(CompilationMode.Partial(BaselineProfileMode.Require))
private fun run(mode: CompilationMode) = rule.measureRepeated(packageName = PKG, metrics = listOf(StartupTimingMetric()),
  compilationMode = mode, startupMode = StartupMode.COLD, iterations = 10) { pressHome(); startActivityAndWait() }
```
Custom trace section in the app, then measured in the benchmark:
```kotlin
// app:   androidx.tracing.trace("MyInit") { init() }
// test:  metrics = listOf(TraceSectionMetric("MyInit", TraceSectionMetric.Mode.Sum))
```
Microbenchmark with a guarded setup:
```kotlin
@get:Rule val benchmarkRule = BenchmarkRule()
@Test fun parse() = benchmarkRule.measureRepeated {
  val input = runWithMeasurementDisabled { buildInput() }
  parser.parse(input)
}
```

## Reading the output
- JSON (`*-benchmarkData.json`): per test `metrics` with `minimum/median/maximum/runs[]`; `sampledMetrics` with P50/P90/P95/P99 for frame metrics; `context` (device, build, `compilationMode`, power). Look at `runs` spread, not only median.
- Startup: TTID vs TTFD differ by async content; a big gap means data loading, not rendering.
- `frameOverrunMs` P99 > 0 = frames missed deadline; compare P50/P90 across builds, not averages.
- Always open the saved trace of the worst iteration in Perfetto: the per-iteration `.perfetto-trace` files sit beside the JSON.
- Statistical honesty: 10 iterations is a minimum; compare distributions (median shift larger than run-to-run spread), rerun on a cooled device.
- Warnings printed in the test name prefix (`DEBUGGABLE_`, `EMULATOR_`, `UNLOCKED_`) mean the numbers are not representative.

## Headless and agent use
- Run from Gradle, parse JSON: `jq '.benchmarks[] | {name, median: .metrics.timeToInitialDisplayMs.median}' build/outputs/connected_android_test_additional_output/**/**-benchmarkData.json`.
- Use `dryRunMode.enable=true` first (seconds) to prove the harness works, then the real run.
- Pull per-iteration traces out and query them with `trace_processor query` (see trace-processor.md); for startup use `android_startups`.
- CI: pin a device model and OS, keep cooling (`thermalThrottle.sleepDurationSeconds`), fail on `Require` baseline profile absent.
- Managed devices (`managedDevices` in the producer) let Gradle create emulator-like AVDs for profile generation, but benchmarking numbers still need physical devices.

## Gotchas
- Debuggable/emulator/eng builds give errors by default; suppress only for smoke tests (`suppressErrors=DEBUGGABLE,...`).
- A benchmark build type that is not minified or is debuggable measures the wrong thing (JIT, no R8).
- Profile install is async: `Partial` with `Require` needs the profile packaged and `saveProfileWaitMillis` allows ART to flush.
- `targetProjectPath` must point at the app module whose `benchmark` variant is built.
- `StackSampling` needs simpleperf support on device; unsupported images fail with a `SIMPLEPERF` error.
- `skipBenchmarksOnEmulator` (Arguments.kt) is the argument name; a `skipOnEmulator` string appears in plugin constants, not in the runner.
- Unverified here: the full 1.5.0 feature list and exact Android-version limits of each profiling mode (read the release notes page).

## Related
- perfetto-recording / trace-processor: per-iteration traces and deeper queries.
- simpleperf: CPU hotspots when a benchmark regresses.
- compose-performance: Compose-specific causes and composition tracing in benchmarks.
- android-dumpsys: quick `am start -W` / gfxinfo numbers without a harness.
- android-studio-profiler: interactive follow-up on a regression.
