# React Native performance tooling
React Native has no single profiler: JS time is profiled with React Native DevTools (Hermes, Chrome-DevTools-based)
or a Hermes sampling profile; native UI time with Android Studio system traces / Perfetto and Xcode Instruments;
screens-per-device scores with Flashlight; component render regressions with Reassure in Jest. All are free
(MIT/Apache or part of React Native); DevTools ships with React Native (`react-native` package, open with `j` in the
Metro terminal).
Platforms: profiles Android and iOS apps (DevTools/Perf Monitor on both; Flashlight Android only, iOS "in the works"; Reassure host-side in Jest, no device); hosts: macOS, Linux, Windows (iOS builds, Instruments and the iOS Simulator need macOS).
Checked against: React Native 0.88 (latest per reactnative.dev/versions, Dec 2026), React Native DevTools docs
(Performance and Network panels "Since 0.83"), Flashlight 0.21.0 (Nov 2026), Reassure 1.6.1 (Oct 2026),
react-native-release-profiler README, React Native archive docs (profile-hermes). Sources:
https://reactnative.dev/docs/{profiling,performance,react-native-devtools,debugging,hermes},
https://reactnative.dev/blog/2025/12/10/react-native-0.83,
https://react.dev/reference/dev-tools/react-performance-tracks, https://github.com/bamlab/flashlight (docs under
`website/docs`), https://github.com/callstack/reassure, https://github.com/margelo/react-native-release-profiler,
https://github.com/facebook/hermes/tree/main/doc.

## How it works
- An RN app has a **JS thread** (Hermes runs your React code, API calls, touch handling), the **UI/main thread**
  (native layout/draw) and, on Android, a render thread (plus native-module threads, named `mqt_js` /
  `mqt_native_modules` in the docs' traces, names may differ on the new architecture). Two frame rates matter: JS
  FPS and UI FPS. A locked JS thread drops touch responsiveness and JS-driven animation; native-driven scroll and
  `useNativeDriver: true` animations keep running.
- Hermes (default engine) compiles JS to bytecode (`.hbc`) at build time; release builds therefore start faster.
  Verify with `global.HermesInternal` (non-null) and benchmark a release build. Hermes V1 is the experimental next
  engine from 0.82 (opt-in build-from-source flags in the 0.82/0.83 blog posts: `hermesV1Enabled=true` in
  `android/gradle.properties`, `RCT_HERMES_V1_ENABLED=1 bundle exec pod install`); Hermes' own docs say later RN
  versions use it by default; check your version. Legacy architecture is only supported up to 0.81 (0.82 blog).
- **DevTools Performance panel** (0.83+): a Chrome-DevTools-frontend trace combining JS execution (Hermes sampling),
  React Performance tracks, Network events and custom User Timings (`performance.mark` / `performance.measure`) on
  one timeline. It needs a debuggable (dev or profiling) build connected to Metro.
- **React Performance tracks**: Scheduler (Blocking, Transition, Suspense, Idle lanes), Components flame graph
  (render and effect durations; effects under 0.05 ms are hidden unless they triggered an update), cascading-update
  markers. Dev builds: full; React profiling builds: only Scheduler tracks and `<Profiler>`-wrapped subtrees
  (react.dev; "profiling instrumentation adds overhead, disabled in production").
- Native side: Android system trace (atrace/Perfetto) records per-thread slices and frame boundaries; the
  Java/Kotlin method recorder is instrumented and slow (proportions only); iOS uses Instruments.
- Flashlight samples the device from outside via `adb` (per-thread CPU, RAM, FPS) with no SDK in the app, so it
  works on production APKs. Reassure uses `React.Profiler` inside Jest, measuring render duration and count, then
  compares runs statistically against a baseline.

## Use it for / not for
- DevTools Performance: "what is the JS thread doing during this interaction", slow renders, long tasks, effect
  storms, network waterfall; React Profiler panel for commit-by-commit render cost; Memory panel for JS heap leaks.
- Android Studio system trace / Perfetto: UI-thread or render-thread overrun, GPU stalls (`DrawFrame` crossing frame
  boundaries), jank that is not JS. Instruments Time Profiler / Animation Hitches for iOS (see `instruments`).
- Flashlight: Android score and A/B of whole-app flows incl. production builds; CPU per thread (JS thread near 100%
  = JS-bound), FPS, RAM.
- Reassure: CI guard against component render-time and render-count regressions.
- Not for: absolute timings in dev mode (`dev=true` is much slower), the Perf Monitor as a measurement (docs: "a
  guide", use native tooling), startup/TTI of the native shell alone (use `android-benchmark` / `xctrace`).

## Setup and permissions
- Profile **release or profiling builds** for numbers; dev mode, `console.log` volume and LogBox change JS timing.
  Strip logs: Babel `transform-remove-console` under `env.production.plugins` (docs). Test on a physical,
  low/mid-tier device.
- Open DevTools: `j` in the Metro terminal, or "Open DevTools" in the Dev Menu. Dev Menu: iOS Simulator Ctrl+Cmd+Z,
  Android emulator Cmd+M / Ctrl+M, or `adb shell input keyevent 82`. DevTools reconnect dialog appears when the app
  rebuilds, crashes natively or Metro quits.
- Android system trace: open the `android` folder in Android Studio, run as **profileable**, Profiler > "Capture
  System Activities", tick "VSync highlighting" for 16 ms stripes. The standalone `systrace` tool was removed from
  platform-tools (RN docs).
- Flashlight: `curl https://get.flashlight.dev | bash` (macOS/Linux) or `iwr https://get.flashlight.dev/windows
  -useb | iex` (Windows); an Android device with adb access.
- Reassure: `npm i --save-dev reassure` plus a working Jest and React Native Testing Library (or React Testing
  Library).

## Core usage
- `j` in Metro terminal, Performance tab > Record > interact > Stop : JS + React + network + user-timing trace.
- DevTools Profiler tab : React commit/render profile; Components tab "Highlight updates when components render" in
  View Settings.
- Dev Menu > Show Perf Monitor : JS vs UI frame rate overlay (indicative only).
- Android Studio Profiler > Capture System Activities : native thread timeline (opens in Perfetto too).
- `flashlight test --bundleId <id> --testCommand "maestro test flow.yml" --duration 10000 --resultsFilePath
  results.json` then `flashlight report results.json` : repeated scored runs.
- `yarn reassure --baseline` (on main) then `yarn reassure` (on branch) : compare render performance; output
  `.reassure/current.perf` and baseline.

## Lesser-known features
### DevTools Performance panel
- **User Timings in your own code** — `performance.mark('x')` / `performance.measure('flow', 'a', 'b')` render in
  the Performance panel; the Web Performance APIs (`performance.now`, `PerformanceObserver`, `getEntries*`, User
  Timing, Event Timing, Long Tasks) are stable from 0.83 (0.82 introduced them). `PerformanceObserver` also works in
  **production builds**, so you can send `longtask` and Event Timing entries as field telemetry.
- **Annotations** — Shift-drag in the trace to label spans and measure seconds; do this before exporting a trace to
  a teammate.
- **React Compiler visibility** — components optimized by React Compiler show a "Memo ✨" badge in the Components
  panel; use it to see what is already memoized before adding `memo`.
- **Network panel** (0.83+) — records `fetch()`, `XMLHttpRequest` and `<Image>` requests; no WebSocket events,
  mocking or throttling yet; response previews are cached on device up to 100 MB (oldest evicted); Expo Fetch
  requests are not captured and Expo network events have no Performance-panel integration. Network events also show
  as a track in the Performance panel.
- **Memory panel** — heap snapshots and an allocation timeline for the JS heap only (native memory is not shown);
  `Cmd/Ctrl+F` filters objects.
- **DevTools runs in an isolated browser profile** (0.83), so Chrome extensions no longer break it.
### Hermes profiling outside DevTools
- **Old sampling-profiler flow (legacy docs)** — Dev Menu > "Enable Sampling Profiler", exercise the app, "Disable
  Sampling Profiler"; a toast shows the `.cpuprofile` path (Android `cache/`); `npx react-native profile-hermes
  [destinationDir]` converted and pulled it for Chrome DevTools. This is from the React Native **archive** docs; the
  `cli-hermes` package exists in the community CLI at v13 but is absent from v14 and later tags, so treat
  `profile-hermes` as removed and prefer the DevTools Performance panel.
- **Release-build JS profiles** — `react-native-release-profiler` (Margelo): `startProfiling()` / `await
  stopProfiling(true)` (true saves to the device Downloads folder), then Android `npx react-native-release-profiler
  --fromDownload --appId <your.app.id>`, iOS/web `npx react-native-release-profiler --local <path>`; open the result
  in SpeedScope, ui.perfetto.dev or chrome://tracing. Expo needs `@react-native-community/cli` as a devDependency.
  Web builds use the JS Self-Profiling API (needs `Document-Policy: js-profiling` header; 10 ms minimum interval, 16
  ms on Windows). Passive field use: collect profiles from users to find regressions.
- **Hermes' own docs** — `facebook/hermes/doc/MemoryProfilers.md` (heap/allocation profilers) and `PerfProfiling.md`
  (Linux `perf` with `-Xperf-prof`, **JIT builds only, ARM64 Linux only**, Static Hermes) are standalone-engine
  references, not RN app workflows.
### Native profiling for RN apps
- **Reading an Android trace the RN way** — find the process (kernel truncates the name), then three rows: UI
  thread, `mqt_js`, `mqt_native_modules` (or `<...>`). JS thread busy across frame boundaries = JS problem;
  UI/render thread crossing boundaries = too much native/GPU work; JS then native-module then big UI-thread
  traversal = creating views mid-interaction (fix by deferring or simplifying UI).
- **GPU-bound fixes the docs name** — `renderToHardwareTextureAndroid` for complex static content that is animated;
  avoid `needsOffscreenAlphaCompositing`; animate image size with `transform: [{scale}]` rather than width/height on
  iOS (re-crop/scale on every change).
- **Java/Kotlin method recorder** — pick "Find CPU Hotspots (Java/Kotlin Method Recording)", not "Callstack Sample";
  slow, so it gives proportions not timings; keep recordings short; export and open in Firefox Profiler or Perfetto.
- **JS-thread levers** — `FlatList` `getItemLayout`, FlashList / Legend List, `requestIdleCallback` deferral,
  `useNativeDriver: true`, `LayoutAnimation` (native, fire-and-forget only), `requestAnimationFrame` around
  expensive `onPress` work so the pressed state paints first.
### Flashlight (Android)
- **Metrics without app changes** — score aggregating per-thread CPU (JS thread via `ThreadNames.JS_THREAD`), FPS
  and RAM; works on release/production APKs and third-party apps. `flashlight measure` is live; `flashlight test`
  runs a command N times.
- **`flashlight test` options** — `--bundleId`, `--testCommand`, `--iterationCount` (default 10), `--maxRetries`
  (default 3 across iterations), `--duration <ms>` (fixed measure window, more consistent than test length),
  `--beforeEachCommand`, `--afterEachCommand`, `--beforeAllCommand`, `--resultsFilePath`, `--resultsTitle`,
  `--record` (+ `--recordBitRate`, `--recordSize`), `--logLevel`, `--skipRestart` if your test launches the app
  itself.
- **Useful TTI** — with Maestro, plain runtime includes Maestro start/stop. Use the maintainers' forked runner: `npx
  @perf-profiler/maestro@latest start-session` in one terminal, then `--testCommand "npx
  @perf-profiler/maestro@latest test flow.yaml"`; "Average test runtime" then spans app start to the asserted
  element.
- **Compare and script** — `flashlight report a.json b.json c.json` (or a folder) opens a comparison;
  `@perf-profiler/reporter` exports `getAverageCpuUsage`, `getAverageFPSUsage`, `getAverageRAMUsage` over
  `results.json` `.iterations[].measures`; `@perf-profiler/profiler` offers `detectCurrentAppBundleId`, `getPidId`,
  `pollPerformanceMeasures(pid, {onMeasure})`.
- **Helpers** — `flashlight tools android_get_bundle_id` (focused app id), `flashlight tools video_fix_metadata
  <file>` (fix videos from AWS Device Farm). CI needs full `adb`: AWS Device Farm, Saucelabs Enterprise with Virtual
  USB, Genymotion Cloud (emulators not representative), or Flashlight Cloud (open beta per docs).
### Reassure (render regression tests)
- **API** — `measureRenders(<C/>, {scenario, runs, warmupRuns, removeOutliers, wrapper, beforeEach, afterEach,
  writeFile})`, `measureFunction(fn)`, `measureAsyncFunction(fn)` (mock I/O or timings are noise). Files named
  `*.perf-test.tsx` or under `__perf__/`. Defaults: `runs: 10`, `warmupRuns: 1`, `removeOutliers: true`; output
  `.reassure/current.perf`.
- **Scenarios** — async `scenario` using RNTL `fireEvent` + `findBy*`/`waitFor` to include interaction renders.
- **CI** — `yarn reassure init` scaffolds `reassure-tests.sh` (baseline on main, then current), a Dangerfile and
  `.gitignore`; Danger posts the markdown report. Report buckets: Significant / Meaningless Changes To Duration,
  Changes To Count, Added / Removed Scenarios.
- **Stability check** — `reassure check-stability` runs current code twice; expect under 5% noise, 10%+ means the
  runner is too noisy. Raise `runs` to 20-100 as last resort.
- **Env/config** — `configure({runs, warmupRuns, outputFile, verbose, testingLibrary: 'react-native' | 'react' |
  {render, cleanup}})`, `resetToDefaults()`, `TEST_RUNNER_PATH`, `TEST_RUNNER_ARGS` (default `--runInBand
  --testMatch ...`), CLI `--branch`, `--commit-hash`, `--baseline`.

## Reading the output
- DevTools Performance: JS tracks show Hermes call stacks; React Scheduler lanes tell you what triggered work
  (Blocking = user input). Cascading updates (an update scheduled during render) are a regression pattern. Long
  Tasks entries (via `PerformanceObserver`) flag JS work that blocks touch handling.
- Perf Monitor: two numbers, JS and UI FPS. UI fine + JS low = JS-bound; both low = native overload.
- Android trace: zebra stripes are 16 ms frames; work crossing a stripe is a missed frame.
- Flashlight: CPU per thread can exceed 100% in total (each core counts 100%); look at the JS-thread row. Scores
  depend on how you use the app, so average several iterations and compare under the same device/script.
- Reassure: duration changes are only meaningful when marked significant; count changes are deterministic and the
  most reliable signal.

## Headless and agent use
- Flashlight and Reassure are the scriptable ones. `jq` over Flashlight results: `jq '.iterations | length'
  results.json`; compute averages with `@perf-profiler/reporter`. Reassure writes `.reassure/current.perf` and a
  baseline file (`--baseline` run); Danger renders the report.
- For DevTools traces, an agent cannot read the UI: export the trace (Performance panel download) or use
  `react-native-release-profiler` output, then load it with `trace-processor` / Perfetto (see `trace-processor`) or
  summarize the Chrome-format JSON by `cat` / `jq`.
- Pipeline example: `flashlight test ... --resultsFilePath after.json` on both builds, `flashlight report
  before.json after.json`, quote the JS-thread average CPU and FPS per build.

## Gotchas
- Dev mode and `console.*` in release bundles are the top false-positive sources; confirm `__DEV__ === false` and
  Hermes bytecode.
- Perf Monitor and the in-app overlays cost time themselves; docs recommend native tooling for accurate numbers.
- `profile-hermes` instructions in older blog posts predate DevTools Performance; check RN version first
  (Performance/Network panels need 0.83+).
- Thread names (`mqt_js`, `mqt_native_modules`) come from legacy-architecture docs; with the new architecture
  identify the JS thread by Hermes frames rather than name.
- Samsung devices can fail to show VSync stripes in Android Studio (docs suggest another device).
- Reassure numbers differ per machine: run baseline and current on the same machine back to back.
- Network panel misses Expo Fetch and custom clients; do not conclude "no requests".

## Related
`devtools-performance-panel` (Chrome DevTools frontend features), `android-studio-profiler`, `perfetto-recording` /
`trace-processor`, `instruments` / `xctrace` (iOS), `android-benchmark` (Macrobenchmark startup), `node-profiling`
(Metro/bundler), `flamegraphs`.
