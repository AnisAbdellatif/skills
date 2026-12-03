# ETTrace
Open-source (MIT, EmergeTools) sampling profiler for iOS apps that produces a flamechart over time (not just an aggregated call tree), with built-in launch profiling and no Instruments session needed. It is the practical way to get a time-ordered view of app launch or one interaction from a physical device or simulator and to share it as a file. Main thread by default.
Checked against: EmergeTools/ETTrace source read via `gh api` (latest tag v1.1.1, 2024-10-22; `main` has later commits, e.g. `--sample-rate` committed 2024-11-27), December 2026. Not installed or run here (no installs, no iOS device). Sources: https://github.com/EmergeTools/ETTrace, https://docs.emergetools.com/docs/ettrace.

## How it works
- Two parts: the `ettrace` runner on the Mac (`brew install emergetools/homebrew-tap/ettrace`) and a framework linked into the app (SwiftPM product `ETTrace`, or `ETTrace.xcframework`). The app prints "Starting ETTrace" at launch when the framework is active.
- Sampler: a dedicated NSThread (QoS UserInteractive) loops: `thread_suspend` the target thread, unwind its stack with a Crashlytics-derived unwinder (`FIRCLSWriteThreadStack`), `thread_resume`. Default delay is `usleep(4500)` between samples (about 4.5 ms plus overhead).
- It does not check thread state, so time blocked on locks, I/O or semaphores shows up as stack time, like a wall-clock profile. A function that appears wide may be waiting, not computing.
- Transport between runner and app uses PeerTalk (USB or simulator). The runner pulls results, symbolicates with your dSYMs and serves the flamegraph on localhost port 37577 (`/output.json`), opening the emergetools.com/ettrace viewer in the browser.

## Use it for / not for
- Use: launch-time timeline (from `main`), one slow interaction, seeing order and overlap of work on the main thread, quick profiling of a release-like build without Instruments, sharing a trace as `output.json`.
- Not for: CPU-only attribution (blocked time counts), allocations, energy, GPU, system-wide view, the macOS desktop apps, or precise timing (suspend-based sampling perturbs the app; the interval is coarse). Use Instruments or xctrace for those (xctrace.md).

## Setup and permissions
- Add the framework to the app (debug or a profiling configuration; do not ship it). Build with optimization like release and keep dSYMs.
- Install the runner with Homebrew; it is a Mac CLI, no sudo.
- Launch the app by tapping its icon (not from Xcode: the debugger attached changes timings and can block the connection).
- dSYMs: pass the folder that contains them (`--dsyms <folder>`, not an individual `.dSYM`); they are matched to binaries by UUID (`dwarfdump --uuid`), so a rebuild without matching dSYMs yields unsymbolicated frames.

## Core usage
- `ettrace` (physical device) or `ettrace --simulator`: start, interact with the app, then press Enter in the terminal to stop and receive the result. A viewer tab opens.
- `ettrace --launch` : profile launch (see below). Add `--dsyms /path/to/dSYMs` for symbol names.
- `ettrace --multi-thread` (`-m`): sample all threads, not only main.
- `ettrace --output ./out` (`-o`): where to write the JSON; `--verbose` (`-v`) for runner logging.

## Lesser-known features
**Launch profiling**
- `--launch` (`-l`): the runner force-quits the app when it first connects; the next time you launch the app by tapping its icon, profiling starts from `main`, and you stop it the same way.
- First launch after a fresh install: the runner has nothing to connect to yet, so set the Info.plist boolean `ETTraceRunAtStartup` = YES (also read from NSUserDefaults key `runAtStartup`) so the app begins sampling on its own.
- Launch before `main` (dyld, static initializers) is not sampled; pair with Instruments App Launch for that (instruments.md).

**Custom sections in the flamechart**
- Post a NotificationCenter notification named `EmergeMetricStarted` with userInfo `["metric": "NAME"]` and later `EmergeMetricEnded` with the same name; the viewer marks that span so you can see it against the stack timeline. No import of the ETTrace framework is needed to post them, so they can sit in app code permanently.

**Sampling and threads**
- `--sample-rate <microseconds>` sets the usleep (default 4500). It is on `main` (late 2024); the v1.1.1 release/brew build may not have it. Check `ettrace --help`. The runtime also reads the NSUserDefaults key `ETTraceSampleRate` (the runner sets it).
- With `--multi-thread`, each thread is written as `output_<threadId>.json` in the output directory, so you can load a single thread; more threads means more suspend and unwind time and more perturbation.

**Files and offline use**
- `--save-intermediate` keeps the raw pre-symbolication output at `$TMPDIR/emerge-output/output.json` so you can re-symbolicate later with different dSYMs.
- On the device the raw result is at `Documents/emerge-output/output.json` inside the app container (retrievable with Xcode's Devices window or `devicectl`).
- The symbolicated flamegraph is saved as `output.json` in the working or `--output` directory: the flamechart JSON can be parsed with a script (nested nodes with function names, durations) for agent analysis; inspect the structure first, I did not verify the schema.

## Reading the output
- X axis is time (flamechart), Y is stack depth; width is time the frame was on the sampled stack. Look for the widest main-thread blocks in the first seconds for launch work; blocked waits (locks, `dispatch_sync`, I/O) look like long flat frames.
- The viewer can also show an aggregated view; compare two runs by repeating the same steps and looking at the same custom markers.
- At 4.5 ms sampling, anything under a few samples is noise; do 3 runs and keep what repeats.

## Headless and agent use
- The runner is interactive (Enter to stop) and opens a browser; for automation use `--output <dir>` and read `output.json`, but it still needs a human-started app on a device (tap to launch). Not suited to unattended CI: use xctrace or XCTest metrics there (signposts-metrickit.md).
- Never paste the full JSON into context: load it with a script (`python3 -I`), walk the tree, and print the top N frames by duration.

## Gotchas
- Launching from Xcode, or with the debugger attached, breaks launch profiling and skews timings.
- Missing symbols: wrong or missing dSYM folder, or dSYM UUID differs from the installed binary; pass the folder, not a `.dSYM` bundle.
- Wall-clock semantics: waiting looks like work; cross-check with Time Profiler CPU samples if the cause matters.
- Suspend-based sampling adds overhead and can distort tight timings; do not read absolute durations as exact.
- Framework must not ship in release builds; keep it in a separate configuration.
- Project is lightly maintained (last release Oct 2024): check compatibility with your iOS and Xcode version before relying on it; flags in `main` may not be in your installed binary.
- Release v1.1.1 vs main differences are only partly checked: confirm every flag with `ettrace --help`.

## Related
instruments.md (Time Profiler, App Launch), xctrace.md (headless recording), signposts-metrickit.md (signposts, XCTest launch metrics), ../references/apple.md.
