# Signposts, XCTest performance metrics, MetricKit, Xcode Organizer
The in-code and field-data side of Apple performance work: `OSSignposter` (os_signpost) marks intervals and events that Instruments, `log`, `xctrace`, XCTest and MetricKit can all read; the XCTest `XCTMetric` family turns a code block into repeatable numbers with baselines; MetricKit and Xcode Organizer give aggregated data from real users. Apple platforms; part of the OS/Xcode SDKs, no install.
Checked against: Xcode 27.2 SDK headers and swiftinterfaces (MetricKit, os, XCTest), `xcodebuild -help`, `xcresulttool` help, Apple docs fetched December 2026. Note the iOS 27 / macOS 27 MetricKit rewrite (below). Sources: https://developer.apple.com/documentation/os/recording-performance-data, https://developer.apple.com/documentation/os/ossignpostid, https://developer.apple.com/documentation/xcode/writing-and-running-performance-tests, https://developer.apple.com/documentation/metrickit, https://developer.apple.com/documentation/metrickit/monitoring-app-performance-with-metrickit, https://developer.apple.com/documentation/xcode/analyzing-responsiveness-issues-in-your-shipping-app, https://developer.apple.com/documentation/xcode/understanding-hitches-in-your-app.

## How it works
- A signpost is a structured, timestamped log record (subsystem, category, name, signpost ID, optional message). It is emitted into the unified logging system and only costs real work when something is consuming it, so you can leave intervals in release builds (the repo's rules allow signposts behind flags). `OSSignposter.isEnabled` lets you skip building expensive arguments.
- Intervals pair a begin and an end by (subsystem, category, name, signpost ID); the interval state returned by `beginInterval` is what you pass to `endInterval`.
- XCTest metrics sample around a block (default: 5 iterations plus a discarded first), report each metric's values and compare to a stored baseline.
- MetricKit is on-device aggregation by the OS (histograms and averages for a 24 h window) delivered to your app once per day; diagnostics (hang, crash, CPU/disk exception, launch) arrive immediately with call-stack trees.

## Use it for / not for
- Use: boundaries for a flow (start/stop), regression tests with numbers, field p50/p90 of hangs, hitches, launch, memory, disk writes and your own intervals.
- Not for: finding the hot function (profile with Instruments), second-by-second field traces (MetricKit is aggregate), non-Apple platforms.

## Setup and permissions
- Signposts: `import os`; give the signposter a stable subsystem (bundle id) and category. Category `.pointsOfInterest` shows up in the Time Profiler template without extra setup; other categories need the os_signpost instrument (xctrace.md).
- XCTest performance: Release build configuration for the test scheme, "Debug executable" off, test plan with code coverage and sanitizers disabled (Apple's guidance); run on a device for UI/launch metrics.
- MetricKit: nothing to enable; the app must run on real devices with users. Reports are per app version.

## Core usage
```swift
import os
let signposter = OSSignposter(subsystem: "com.example.app", category: .pointsOfInterest)
let id = signposter.makeSignpostID()
let state = signposter.beginInterval("import", id: id, "rows \(n)")
// ... work ...
signposter.emitEvent("parsed", id: id)
signposter.endInterval("import", state)
signposter.withIntervalSignpost("render") { draw() }   // closure form
```
```swift
func testImportPerf() {
  let o = XCTMeasureOptions(); o.iterationCount = 10
  measure(metrics: [XCTClockMetric(), XCTCPUMetric(), XCTMemoryMetric(),
                    XCTOSSignpostMetric(subsystem: "com.example.app", category: "perf", name: "import")],
          options: o) { importFixture() }
}
```
- Read signposts live: `log stream --signpost --process MyApp --style compact`; later `log show --signpost --last 5m`.
- Record and query: `xcrun xctrace record --template 'Time Profiler' --instrument os_signpost ...` then `xctrace show ... --summary "Summary: Regions of Interest"` (xctrace.md).

## Lesser-known features
**Signpost API (verified in the os swiftinterface)**
- IDs: `OSSignpostID.exclusive` (default; only if same-named intervals never overlap), `makeSignpostID()` (unique per signposter), `makeSignpostID(from: object)` (not across processes), `OSSignpostID(UInt64)` for your own unique data, `.null` (disabled), `.invalid` (error). Overlapping intervals with the same name and `.exclusive` pair wrongly.
- Interval state also enforces assertions: ending an interval twice trips a runtime check (assert in debug), so keep one state per begin.
- `beginAnimationInterval(...)` marks the interval as an animation (adds `isAnimation=YES` metadata) so hitch metrics count it; MetricKit's `mxSignpostAnimationIntervalBegin` does the same for MetricKit.
- Init variants: `OSSignposter()` (default subsystem/category), `(subsystem:category:)` with a String or `OSLog.Category`, `(logHandle:)`, `(logger:)`; `OSSignposter.disabled` is a no-op instance for switching off at runtime.
- Messages are `OSLogMessage` string interpolation; privacy defaults apply, mark numbers/strings you want to see in Instruments as `.public` when profiling a release build.
- Name must be a `StaticString`: use it for the interval *kind* and put the instance (`rows 5000`) in the message, because Instruments and `xctrace` group by name.

**XCTest metrics (verified in XCTest headers)**
- Classes: `XCTClockMetric` (wall clock), `XCTCPUMetric` (`initLimitingToCurrentThread:`), `XCTMemoryMetric`, `XCTStorageMetric` (disk writes), `XCTApplicationLaunchMetric` (`initWithWaitUntilResponsive:` waits for responsiveness), `XCTOSSignpostMetric(subsystem:category:name:)` (duration of your intervals), `XCTHitchMetric` (macOS/iOS/tvOS/watchOS 26+, init with an `XCUIApplication`), plus the built-ins on `XCTOSSignpostMetric`: `scrollingAndDecelerationMetric` (iOS 15+/macOS 11+), `navigationTransitionMetric` and `customNavigationTransitionMetric` (iOS 14+, not macOS). `applicationLaunchMetric` is deprecated in favor of `XCTApplicationLaunchMetric`.
- UI tests can pass an `XCUIApplication` to the CPU/Memory/Storage/Hitch metrics (`initWithApplication:`) to measure the app process rather than the test runner.
- Options (`XCTMeasureOptions`): `iterationCount` default 5, the block actually runs count+1 times and the first run is discarded; `invocationOptions` `.manuallyStart` / `.manuallyStop` with `startMeasuring()`/`stopMeasuring()` to exclude setup and teardown inside the block.
- Per-class defaults: override `XCTestCase.defaultMetrics` and `defaultMeasureOptions`; `defaultPerformanceMetrics` is the legacy string-based list (wall clock).
- Custom metric: implement `XCTMetric` (`reportMeasurementsFromStartTime:toEndTime:`) returning `XCTPerformanceMeasurement` with a polarity (`PrefersSmaller` / `PrefersLarger`).
- Baselines: set in the gutter overlay ("Set Baseline", Max STDDEV); a test fails when the metric is worse than baseline by more than the allowed deviation. Baselines are stored per device configuration inside the project (`xcshareddata/xcbaselines`, community-documented), so commit them if you want CI to compare, and they do not transfer between hardware models.
- CLI: `xcodebuild test -scheme S -destination ... -only-testing:Target/Class/testName -resultBundlePath /tmp/r.xcresult -enableCodeCoverage NO`. Repeat runs: `-test-iterations N` (optionally with `-run-tests-until-failure` / `-retry-tests-on-failure`), `-test-repetition-relaunch-enabled YES` (fresh process per repetition; default repeats in the same process). `-testPlan <name>` picks the test plan with perf-friendly settings.
- Read numbers headless: `xcrun xcresulttool get test-results metrics --path /tmp/r.xcresult [--test-id <id>] --compact`; `--schema` prints the JSON schema (default version 0.5.0). Other subcommands: `summary`, `tests`, `test-details`, `activities`, `insights`.

**MetricKit (iOS 27 / macOS 27 rewrite, verified in the SDK)**
- Legacy `MXMetricManager`, `MXMetricPayload`, `MXSignpostMetric`... are marked deprecated ("Use MetricManager instead"); the new API is Swift: `MetricManager()` with async sequences `metricReports` and `diagnosticReports`. Keep the manager in a long-lived property; use one manager with all state domains.
- `MetricReport` has `intervalEntries` (including a full-day entry, each with `states`), `stateEntries` (metrics split by state), `timeRange`, `environment` (os version, device type, `isTestFlightApp`, `lowPowerModeEnabled`, `hasExceededStateLimit`...). Reports are `Codable`: JSON-encode to your backend; `MetricReport.encodingFormatKey` selects `.byStateReportingDomain` layout.
- `MetricResult` cases: `hangTime`, `hitchTime`, `foregroundTermination`, `backgroundTermination`, `signpostInterval`, `cpuTime`, `cpuInstructionsCount`, `gpuTime`, `logicalDiskWrites`, `totalWiFiUpload/Download`, plus iOS-only ones (`peakMemory`, `suspendedMemory`, `pixelLuminance`, cellular, location, foreground/background time). Use `@unknown default`.
- `DiagnosticResult`: `crash`, `hang`, `cpuException`, `diskWriteException`, `appLaunch`, (`memoryException`, iOS only); each with a `CallStackTree`.
- **Custom intervals in the field**: log with `mxSignpost(.begin, log: MetricManager.logHandle(category: "import"), name: "import")` / `.end`; they appear as `signpostInterval` (`SignpostIntervalMetric`: name, category, `totalCount`, duration `Histogram`, optional `cpuTime`, `logicalWrites`, `averageMemory`, `hitchTimeRatio`, `totalHitchTime`, `totalAnimationTime`). Signposts must use that MetricKit log handle; ordinary os_signpost logs are not collected. Keep them for critical sections only (header guidance: avoid losing telemetry by limiting signposts).
- **State reporting** (new `StateReporting` framework): define `@ReportableMetadata struct`, `StateReporter.reporter(for: "com.app.graphics", stableMetadata: T.self)`, `reporter.reportTransition(to: "low", stableMetadata: ...)`, `reportTransition(to: nil)` to end; register domains via `MetricManager(enabledStateReportingDomains:)`. Lets hitch time or launch be sliced by feature flag, experiment or setting. Only stable metadata reaches MetricKit (volatile goes to Instruments). There is a per-period limit on unique states: check `hasExceededStateLimit`; excess goes to the full-day entry.
- **Launch tasks**: `MetricManager.trackLaunchTask(id:onTrackingError:_:)` (MainActor) extends the launch measurement to cover async startup work.
- Development: run from Xcode, Debug > MetricKit > Simulate MetricKit Payloads (sample data, only for managers that are observing).
- Delivery: metric report at most once a day for the previous 24 h "when conditions permit"; diagnostics immediately (iOS 15+/macOS 12+). visionOS: diagnostics only. macOS lacks memory, display, cellular, location, app run-time and disk-space groups.

**Xcode Organizer (field aggregates, same data as MetricKit)**
- Hang rate: seconds of unresponsiveness per hour counting only hangs over 250 ms, shown as median and 90th percentile; per device filter; macOS, iOS and visionOS. Hang reports: when the main thread is unresponsive for 1 s or more the system samples a backtrace profile.
- Hitch rate: ms of hitch per second per animation type, iOS and iPadOS only: <=10 good, <=25 warning, <=50 critical, >50 act now. Not available on visionOS.
- Also launch time, memory, disk writes, battery. Use per-version comparison to confirm a fix reached users; allow days for data.

## Reading the output
- XCTest reports the mean and standard deviation across iterations; a failure compares to baseline. Compare mean +/- stddev between runs, and treat a delta inside the spread as noise. 5 iterations is small: raise `iterationCount` to 10-20 for noisy metrics.
- `XCTClockMetric` includes everything in the block (also waiting); `XCTCPUMetric` reports CPU time, cycles and instructions retired, which is far steadier than wall time.
- MetricKit histograms are bucketed; p50/p90 come from bucket boundaries, so treat them as approximate. Version and OS skew: filter on `environment` before comparing.
- Signpost `Duration` in Instruments is wall time between begin and end events, not CPU.

## Headless and agent use
```
xcodebuild test -scheme App -destination 'platform=macOS' -testPlan Perf \
  -only-testing:AppTests/PerfTests -test-iterations 3 -resultBundlePath /tmp/perf.xcresult -quiet
xcrun xcresulttool get test-results metrics --path /tmp/perf.xcresult --compact | python3 -I -c \
 "import json,sys; d=json.load(sys.stdin); print(json.dumps(d)[:2000])"
log show --signpost --last 2m --style compact --predicate 'subsystem == "com.example.app"' | head -40
```
Inspect with the JSON schema (`--schema`) before writing a parser; never print the whole result.

## Gotchas
- Debug build, attached debugger, coverage and sanitizers all change timings: follow the Release/no-debugger setup.
- Missing signposts in a trace: wrong category for the template (needs os_signpost instrument) or `OSSignposter.disabled`.
- Concurrent intervals with `.exclusive` or the same ID get mismatched.
- Baselines recorded on one device do not apply to another; CI machines should compare to their own baselines.
- The first XCTest iteration is discarded by default options; `manuallyStart` blocks still run extra times, so setup must be idempotent.
- MetricKit data lags a day; test with simulated payloads, not by waiting.
- Pre-27 deployment targets still need the old `MXMetricManager` API (deprecated, still available) behind availability checks.

## Related
xctrace.md (querying signpost intervals), instruments.md (POI and custom instruments), macos-cli-profilers.md (`log` and `time -l`), ettrace.md (launch flamechart), powermetrics.md.
