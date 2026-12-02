# Instruments (the app): templates, lesser-known instruments, custom instruments
Instruments is Apple's profiler UI (ships with Xcode, Mac only; targets macOS, iOS, iPadOS, tvOS, watchOS, visionOS, Simulator). A *template* is a preset bundle of *instruments*; each instrument is a data source plus modelers that turn raw events into tracks, call trees, summaries and lists. This file is about what each instrument measures and the features that live mainly in the UI. Headless recording and querying of the same data is in xctrace.md.
Checked against: Instruments 27.2 / Xcode 27.2 (template and instrument lists from `xcrun xctrace list templates|instruments -v`), plus Apple docs and WWDC25 sessions 306, 308, 226; December 2026. Sources: https://developer.apple.com/documentation/xcode/analyzing-cpu-usage-with-processor-trace, https://developer.apple.com/documentation/xcode/measuring-your-app-s-power-use-with-power-profiler, https://developer.apple.com/documentation/xcode/understanding-hitches-in-your-app, https://developer.apple.com/documentation/xcode/analyzing-responsiveness-issues-in-your-shipping-app, https://developer.apple.com/documentation/os/recording-performance-data, https://developer.apple.com/documentation/xcode/creating-custom-modelers-for-intelligent-instruments, WWDC25 308/306/226 transcripts.

## How it works
- Sources: timer or PMI-driven samplers (Time Profiler, CPU Profiler), kernel tracing (System Trace: scheduling, syscalls, VM faults), the unified log (`os_log`, `os_signpost`), malloc/VM stack logging (Allocations, Leaks, VM Tracker), hardware PMU counters (CPU Counters), and CPU branch tracing (Processor Trace).
- Custom modelers are written as CLIPS rules over the raw events (Apple sample); `xctrace remodel` re-runs the installed modelers on an existing trace, and custom instruments derive intervals from your signposts.
- The same trace shows several instruments on one timeline, so correlate by time: select a range, "set inspection range" (secondary-click a region or interval), and every detail view filters to it.
- Sampling profilers see only what was on CPU (Time Profiler samples running threads); blocked time needs System Trace thread states or Time Profiler with `recordWaitingThreads`.

## Use it for / not for
- Use: anything Apple-platform specific that needs OS events (hitches, hangs, SwiftUI updates, Swift tasks, VM regions, power subsystems, counters).
- Not for: unattended CI (use xctrace), field data (use signposts-metrickit), cross-platform stacks.

## Setup and permissions
- Profile a Release build with symbols (`DEBUG_INFORMATION_FORMAT=dwarf-with-dsym`); Xcode: Product > Profile (builds Release); or right-click a test in the gutter and Profile it, so the workload is a repeatable XCTest.
- Device: Developer Mode on; wired or wireless pairing. Processor Trace on a Mac needs the setting under Privacy & Security > Developer Tools turned on (WWDC25 308); on iPhone/iPad it is in the Developer section of Settings.
- Add dSYMs for binaries Xcode did not build: File > Symbols > Add Symbols > Add Folder of dSYMs.
- Simulator and Debug builds distort every number; use a device.

## Core usage
- Pick the template by symptom (xctrace.md has the table); start recording from a clean app state; mark phases with signposts.
- Record mode: the recorder settings offer *immediate* (default, live analysis, confirms your interaction was captured) and *deferred* (analysis after stop, lower tool overhead; Apple recommends it for automated tests on the same machine, WWDC25 308).
- Call Tree options: Invert, Hide System Libraries, Separate by Thread, Flatten Recursion; the Call Tree view also has a flame graph toggle ("Graph" button).
- Save the `.trace`, then query it with `xctrace show/export` for numbers you can quote.

## Lesser-known features
**Signposts and Points of Interest**
- **Points of Interest** only records signposts in the `.pointsOfInterest` category (`OSSignposter(subsystem:category: .pointsOfInterest)`). It displays them as *Regions of Interest* (intervals, with Summary: count/total/min/avg/stddev/max per name) and *Points of Interest* (events). Option `excludeOSLogs` keeps plain os_log lines out.
- **os_signpost instrument** records every subsystem and category (one row per pair). Add it to any template (`xctrace record --instrument os_signpost`) or you will silently miss non-POI categories (verified). Its toc offers Intervals, Events, Metadata Distribution and Metadata Statistics summaries: numbers you put in signpost messages become aggregatable columns.
- **Interval naming discipline**: summaries group by interval *name*, then by start message, so keep `name` static (`StaticString`) and put variable data in the message.

**CPU**
- **CPU Profiler vs Time Profiler**: Time Profiler samples on a timer and suffers aliasing with periodic work and bias against fast-clocked cores. CPU Profiler samples each CPU on its own cycle counter (hardware PMI), is weighted in cycles, and is stable across P and E cores; Apple says prefer it for CPU optimization. Option `highFrequency`, `recordKernelCallstacks`.
- **Time Profiler options** (record options): high frequency sampling, kernel stacks, record waiting threads (name-implied: also samples blocked threads, a wall-clock view), context-switch sampling. App Launch turns the last two on, which is why launch traces show waiting time.
- **Processor Trace** (Instruments 16.3+, macOS 15.4+/iOS 18.4+): the CPU streams every branch decision with cycle counts; Instruments rebuilds the exact call sequence from the binaries. No sampling bias, under ~1% slowdown, but gigabytes per second per busy thread, so trace a few seconds (a single call of the function is enough).
  - Hardware: Mac with M4+, iPad Pro M4+, iPhone 16 / A18+. Any Mac can open the file.
  - Views: per-thread flame graph *timeline* (exact calls over time; brown = system frameworks, magenta = Swift runtime/stdlib, blue = your binaries); Call Tree with cycles and instructions; *Summary: Function Calls* (call count, active duration, instructions per function, includes compiler-generated ARC and C++ ctor/dtor code); *Function Calls* list (select one call, set inspection range to it). Track histograms: Average IPC, Total Instructions, Total Cycles.
  - Branch islands appear as raw addresses even with dSYMs.
  - Use when a sampler says "something in generics/ARC is hot" and you need exact counts and overhead of abstractions.
- **CPU Counters** (guided, Instruments 26): choose a *mode*; the instrument turns hardware counters into bottleneck percentages and tells you the next mode.
  - Start with *CPU Bottlenecks* (breaks all potential CPU performance into four categories); the detail view's *Suggested Next Mode* column links to the follow-up (for example Discarded Sampling when branch misprediction work dominates, Instruction Processing, then *L1D Cache Miss Sampling* for memory-bound code).
  - Sampling modes arm the counters to trigger samples, so you get *Instruction Samples* at exact instructions with the Source Viewer and disassembly, not call stacks.
  - Restrict to your test's threads, and re-run CPU Bottlenecks after every micro-optimization to see where the bottleneck moved. Options (see `--show-recording-options`): `countingLevel`, `sampleByTime`, `pmiThreshold`, `useDebuggingInformation`.

**Responsiveness**
- **Hangs instrument**: marks main-thread unresponsiveness; default threshold 250 ms (Animation Hitches template preset: 33 ms), optional `detectPriorityInversions`. Also a *Hang Risks* list on Process tracks (toc). Field reporting counts only >250 ms (Organizer hang rate); the system samples a backtrace when the main thread is unresponsive 1 s or longer.
- **Hitches**: Animation Hitches template shows commit hitches (app process misses the commit deadline, typically main thread) vs render hitches (render server/GPU). Apple's hitch-rate bands in ms of hitch per second: <=10 good, <=25 warning, <=50 critical, >50 act now. If you fix hangs in an area you usually remove commit hitches too.
- **Instruments that are not in a template by default** (add with the + button or `--instrument`): Run Loops, GCD Performance (flags sub-optimal GCD use), dyld Activity (dlopen, static initializers, dyld tasks), Disk I/O Latency, Virtual Memory Trace (per thread), System Call Trace, Thread Activity (states, syscalls, VM faults, priority, QoS), System Load, Frame Lifetimes, Core Animation Commits, Thermal State, Neural Engine, Metal GPU Counters, Core ML / Core AI / Foundation Models, Data Faults/Fetches/Saves (SwiftData, Core Data).

**SwiftUI and Swift concurrency**
- **SwiftUI instrument** (Xcode 26+, iOS 26+): lanes *Update Groups*, *Long View Body Updates*, *Long Representable Updates*, *Other Long Updates*, colored orange/red by hitch likelihood. The *Cause & Effect Graph* walks from an interaction or state change to the view bodies it caused: if tapping one heart updates every row, each row depends on a whole array. Record option `SwiftUI.enableLayoutTracing`; the template turns on high-frequency Time Profiler. Legacy `View Body` / `View Properties` instruments still exist for older OSes.
- **Swift Concurrency template**: Swift Tasks (states, structured-concurrency relationships), Swift Actors (contention), Swift Executors (main actor, thread pool), plus how tasks execute on CPU.

**Memory**
- **Allocations** tracks heap and anonymous VM, class names, optional retain/release histories (`recordReferenceCounts`; Leaks template turns it on). Record options filter types: `recordedTypes` rules (record/ignore by contains/hasPrefix, e.g. ignore `NS`, `CF`, `Malloc`), `onlyTrackVMAllocations`, `discardEventsForFreedMemory` (smaller trace, loses histories), `enableNSZombieDetection`.
- **Generations**: the Allocations trace has a *Generations* summary. In the UI use Mark Generation before/after each repeat of an action; objects persisting in later generations are growth. (The existing apple.md describes the workflow.)
- **VM Tracker** (in Allocations/Game Memory): regions by tag with dirty/swapped; `automaticSnapshotEnabled` + `snapshotIntervalInSeconds` (3 s) give a time series without clicking Snapshot. **Leaks** takes automatic snapshots every 10 s by default (`Leaks.snapshotIntervalInSeconds`).
- **Game Memory** template: CPU+GPU memory, VM regions, GPU memory wiring.

**Power**
- **Power Profiler** (iPhone/iPad iOS 26+ only; template says iOS and iPadOS devices only): shows system power as fraction of battery per hour, charging state, thermal state, display brightness, Apple-silicon sleep, and per-app lanes for CPU, GPU, display and networking power impact.
  - Record via Blank template + Power Profiler instrument; pick the app target (All Processes gives system power only).
  - Values are not comparable across device models; compare before/after on the same device.
  - Charging (cable or MagSafe) makes system power read 0: use wireless debugging. Xcode keeps the SoC awake while paired, so sleep/wake only shows in unpaired captures.
  - **On-device capture**: Settings > Developer > Performance Trace, turn on, set mode *Power Profiler*, enable your app in the monitored list, add the Performance Trace control in Control Center, record away from the Mac, then transfer the file and open it in Instruments. Testers can send you traces.
- Activity Monitor template: CPU, memory, disk, network usage for processes and the system.

**Custom instruments**
- Build with the *Instruments Package* project in Xcode (WWDC18 session 410; modeling with CLIPS rules in WWDC19 session 421; Apple sample "Creating custom modelers for intelligent instruments").
  - The package declares schemas over your signposts (tutorials use `os-signpost-interval-schema` and `os-signpost-point-schema`) and an `<instrument>` that displays them as tracks and tables.
  - The *Instruments Distribution Package* target produces an `.instrdst` that teammates double-click, or that you load per command: `xctrace record|import|export|remodel --package X.instrdst`.
  - Use when you have a domain workload (sync engine, render pipeline) and want one interval row per business unit rather than raw signposts.
- Custom templates installed in Instruments' Application Support directory (or bundled in an installed package) become usable names for `xctrace --template` (man page).

## Reading the output
- Weights in Time Profiler are sample counts times a fixed period, not durations; CPU Profiler weights are cycles; Processor Trace gives actual cycles and elapsed ns per call.
- A long interval in Regions of Interest is wall time. Overlay thread state (System Trace) to see on-CPU vs blocked.
- In Instruments hitch graphs, a late frame often causes a skipped frame afterward; not every hitch drops a frame.
- Counter percentages are only meaningful within the inspection range of the workload you chose; idle gaps dilute them.

## Headless and agent use
- Record headless and read back with `xctrace toc/show/triage/export` (xctrace.md); commit the recording-options JSON.
- For an agent, expose workload boundaries as signposts, then take `Summary: Regions of Interest` stats instead of eyeballing timelines.

## Gotchas
- Wrong template choice hides data: Time Profiler template drops non-POI signposts; Time Profiler alone cannot show blocked time.
- Processor Trace and Allocations traces get large fast; keep runs short and prefer deferred mode.
- `View > Selected Track > Size to Fit` is needed to read function names in Processor Trace thread tracks.
- Instrument and template names change between Xcode releases (Core AI, Foundation Models, Game Performance are new); `list templates` is the source of truth.
- Power metrics are relative; the system's overall figure is per-hour battery fraction, not watts.

## Related
xctrace.md (record/query headless), signposts-metrickit.md (emit signposts; field data), macos-cli-profilers.md (no-GUI memory tools), powermetrics.md (Mac power), ettrace.md (alternative iOS launch flamechart).
