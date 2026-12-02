# Apple platforms (macOS, iOS)

Deep dives (`tools/<slug>.md`): `xctrace`, `instruments`, `macos-cli-profilers`, `powermetrics`, `signposts-metrickit`, `ettrace`.

Profile on device with a Release build (Simulator uses the Mac's CPU and memory). Keep dSYMs for the exact build: an unsymbolicated hot frame proves nothing.

## xctrace (Instruments from the CLI)
- `xcrun xctrace list templates` (names differ by Xcode version; common: `Time Profiler`, `Allocations`, `Leaks`, `App Launch`, `Animation Hitches`, `System Trace`, `Swift Concurrency`, `SwiftUI`, `Network`), `xcrun xctrace list devices`.
- Record: `xcrun xctrace record --template 'Time Profiler' --time-limit 30s --output /tmp/app.trace --launch -- /path/App.app/Contents/MacOS/App` or `--attach <pid>`; iOS: add `--device <UDID>`. Help: `xcrun xctrace help record` (`--help` isn't a subcommand).
- **Wrong-app trap:** launching a `.app` can resolve to an installed copy (`/Applications`). Launch the binary path directly or `--attach` a PID you verified with `ps -p <pid> -o command=`.
- Read: `open -a Instruments /tmp/app.trace`, or headless `xcrun xctrace export --input /tmp/app.trace --toc` then `--xpath '/trace-toc/run[@number="1"]/data/table[@schema="time-profile"]' --output tp.xml` and aggregate with a script. Exports are huge: never print them.
- In the Instruments UI: Call Tree → Invert, Hide System Libraries, Separate by Thread; check the main thread first for hangs.
- Templates by symptom: hangs and high CPU → Time Profiler (+ Hangs track); dropped frames → Animation Hitches; waiting/locks/IO → System Trace (thread states, syscalls, VM faults); memory growth → Allocations with generation marks (mark, repeat the action, mark: persistent growth per generation is the leak); retain cycles → Leaks and Xcode's Memory Graph; launch → App Launch; async code → Swift Concurrency; SwiftUI body re-evaluation → SwiftUI template.

## Built-in CLIs (macOS, no Xcode project needed)
- `sample <pid> 10 -file /tmp/s.txt`: 10 s of call stacks as text. Cheapest first look at a busy or stuck process.
- `spindump <pid> 10 -file /tmp/spin.txt` (sudo): stacks of all threads including blocked ones; good for hangs.
- `leaks <pid>` (set `MallocStackLogging=1` at launch for allocation stacks), `heap <pid>` (live objects by class), `vmmap --summary <pid>` and `footprint <pid>` (where the memory is: heap, mapped files, IOKit/GPU).
- `/usr/bin/time -l cmd`: max RSS, page faults.
- `sudo powermetrics --samplers cpu_power,gpu_power,tasks -i 1000 -n 10`: per-process energy impact, CPU frequency, package power. Battery and thermal questions.
- `log stream --predicate 'subsystem == "..."'` to read signpost/timing logs live.

## Instrumentation in code
- `os_signpost` / `OSSignposter` intervals around the flow under test: they appear as regions in every Instruments template and give a precise start/stop boundary.
- **XCTest metrics**: `measure(metrics: [XCTClockMetric(), XCTCPUMetric(), XCTMemoryMetric(), XCTStorageMetric(), XCTApplicationLaunchMetric()])` for repeatable benchmarks with baselines in Xcode.
- **MetricKit** (`MXMetricManager`): field data from real users (launch time, hang rate, memory peak, disk writes, hang diagnostics with stacks), delivered daily. Xcode Organizer shows the same aggregated.
- **ETTrace** (Emerge): open-source flamegraph profiler for iOS, useful for precise launch profiles on device; needs dSYMs matched by UUID (`dwarfdump --uuid`).

## Xcode diagnostics (Scheme → Run → Diagnostics)
Main Thread Checker (UI work off main), Thread Sanitizer (races), Malloc Stack Logging (allocation stacks for leaks/heap), Zombie Objects. These are correctness aids; switch them off when timing.

## Checks that often pay off
Synchronous work on the main thread (>100 ms is a visible hang, >250 ms is reported as a hang), file or network IO on main, images decoded on main, unbounded caches, timers without tolerance (prevents wakeup coalescing), polling instead of notifications, `@MainActor` on work that doesn't touch UI.
