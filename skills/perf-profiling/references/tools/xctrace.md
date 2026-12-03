# xctrace (Instruments from the command line)
Command-line front end of Instruments, shipped with Xcode (`xcrun xctrace`, man page `xctrace(1)`). Records `.trace` bundles with any Instruments template on the Mac, a Simulator or a device, and (new in Xcode 27) can also read traces itself: `toc`, `show`, `triage`. Everything the GUI records can be recorded headless; analysis used to need the GUI or XML export and now has native text views. macOS and iOS/iPadOS targets; free with Xcode.
Checked against: xctrace 27.2 (27B52) / Xcode 27.2 / macOS 27.2.1 on an Apple M5, December 2026; every flag below was confirmed with `xcrun xctrace help <cmd>`, `man xctrace`, or run. Sources: local `man xctrace` and `xctrace help`, https://developer.apple.com/documentation/xcode/analyzing-cpu-usage-with-processor-trace, WWDC25 session 308 transcript.

## How it works
`record` drives the same recording engine as Instruments.app: a *template* is a saved set of *instruments* (data sources: samplers, kdebug/ktrace events, os_signpost/os_log, malloc stack logging, ...). Data lands in a `.trace` bundle (a directory) as raw tables, then *modelers* turn the raw data into tables (schemas) and details (call trees, summaries, lists). `remodel` re-runs the modelers (useful after installing an Instruments Package); `symbolicate` re-resolves addresses with a dSYM.
Overhead depends entirely on the template (Time Profiler is light; Allocations, System Trace and Leaks are heavy). Time Profiler is timer-based sampling (aliasing bias); `CPU Profiler` samples on each CPU's cycle counter (PMI) and is what Apple recommends for CPU optimization (WWDC25 308). Processor Trace records every branch (no sampling).
Data model: a trace has runs (`list runs`); each run has static tracks (one per instrument) and dynamic tracks (CPU, Process, Process/Thread); each track exposes details of three kinds: `[calltree]`, `[summary]`, `[list]`, each backed by a schema (table).

## Template picker
| Symptom | Template (27.2 names) | Notes |
| --- | --- | --- |
| high CPU, where | `CPU Profiler` (cycle-PMI sampling), `Time Profiler` | prefer CPU Profiler for optimization (WWDC25 308); Time Profiler aliases with periodic work |
| exact call counts/paths of a short hot function | `Processor Trace` | every branch; few seconds, M4/A18 or newer |
| why is the CPU stalled (cache, branch miss) | `CPU Counters` | guided modes: CPU Bottlenecks, then suggested next mode |
| blocked, locks, IO, scheduling | `System Trace` | thread states, syscalls, VM faults, run loops |
| hangs (main thread unresponsive) | System Trace / Time Profiler + Hangs, then `triage` | threshold 250 ms default |
| scroll/animation frames | `Animation Hitches` | hang threshold preset to 33 ms |
| memory growth, leaks | `Allocations`, `Leaks`, `VM Tracker` | generations only in the GUI |
| launch | `App Launch` | waiting threads + context-switch sampling on |
| Swift async | `Swift Concurrency` | Swift Tasks / Actors / Executors instruments |
| SwiftUI body churn | `SwiftUI` | cause and effect graph (GUI) |
| power | `Power Profiler` (iOS 26+), `Activity Monitor` | see instruments.md |
| files, network | `File Activity`, `Network`, `Disk I/O Latency` | |

## Use it for / not for
- Use: headless or scripted profiling, CI traces, profiling a launched binary from a shell, device captures, exporting tables, hang triage from the terminal.
- Not for: quick first look at a busy process (use `sample`, see macos-cli-profilers); live interactive exploration (Instruments.app); Linux/Windows.

## Setup and permissions
- Developer mode / DevToolsSecurity: `DevToolsSecurity -status` (it printed "Developer mode is currently disabled" here, recording still worked with `--no-prompt`; enabling is a system change, ask first).
- Target must be debuggable for most templates: your own Debug/Release build with `get-task-allow`. Hardened or App-Store-signed apps need the entitlement or re-signing. Observed: profiling Apple's `/usr/bin/yes` for 3 s produced only ~6 ms of samples; profile your own build.
- iOS device: `xcrun xctrace list devices`, then `--device <name|UDID>`; Developer Mode on the device. Processor Trace needs the Privacy & Security > Developer Tools toggle (Mac) or Developer section (iOS).
- Processor Trace hardware: Mac with M4 or later, iPad Pro M4+, iPhone 16 / A18+; macOS 15.4+/iOS 18.4+ to record, any Mac can open the trace.

## Core usage
- `xcrun xctrace list templates [-v]` / `list instruments [-v]` / `list devices`: names differ per Xcode version (27.2 has Time Profiler, CPU Profiler, CPU Counters, Processor Trace, Power Profiler, Allocations, Leaks, System Trace, Swift Concurrency, SwiftUI, Animation Hitches, App Launch, File Activity, Network, Logging, Game Performance, Metal System Trace, Core ML, Core AI, Foundation Models, ...).
- `xcrun xctrace record --template 'Time Profiler' --time-limit 30s --output /tmp/a.trace --no-prompt --launch -- /path/bin arg1`: launch and record (`--launch` must be last).
- `... --attach <pid|name>` or `--all-processes`: record an existing process or the whole system.
- `xcrun xctrace toc a.trace`: tree of tracks and details (what you can `show`).
- `xcrun xctrace show a.trace --track "Time Profiler" --calltree Profile --function invert-calltree`: text call tree (new in Xcode 27).
- `xcrun xctrace triage a.trace --style hangs --limit 5`: hang report with main-thread stacks.
- `xcrun xctrace export a.trace --xpath '/trace-toc/run[@number="1"]/data/table[@schema="time-profile"]' --output tp.xml`: raw rows as XML.

## Lesser-known features
**Recording control**
- **Recording options as JSON**: `xctrace record --template 'System Trace' --show-recording-options` prints every tunable of the template's instruments and exits (no target needed). Edit the JSON, pass it back with `--recording-options opts.json`; only keys of instruments in the recording are honored.
  - Top-level keys are instrument display names with spaces: `"Time Profiler"`, `"Points of Interest"`, `"Processor Trace"`.
  - `Hangs.hangsThreshold` (ms; 250 default, Animation Hitches template uses 33), `Hangs.detectPriorityInversions`.
  - `Time Profiler.{highFrequencySampling, recordKernelStacks, recordWaitingThreads, contextSwitchSampling}`; the App Launch template turns on `contextSwitchSampling` and `recordWaitingThreads`, the SwiftUI template turns on `highFrequencySampling`.
  - `CPU Profiler.{highFrequency, recordKernelCallstacks}`.
  - `Allocations.{recordReferenceCounts, onlyTrackVMAllocations, discardEventsForFreedMemory, enableNSZombieDetection, identifyVirtualCppObjects, recordedTypes[]}`; `recordedTypes` is a list of `{action: record|ignore, match: contains|hasPrefix, type}` filters (default records `*`, ignore rules for `NS`, `CF`, `Malloc` prefixes are present but disabled).
  - `VM Tracker.{automaticSnapshotEnabled, snapshotIntervalInSeconds}` (3 s); `Leaks.{automaticSnapshotEnabled, snapshotIntervalInSeconds}` (10 s).
  - `SwiftUI.enableLayoutTracing`; `Points of Interest.excludeOSLogs`; `os_signpost.dynamicTracingEnabledSubsystems`; `Metal Performance Overview.{perFrameMetrics, shaderCompilationMetrics}`.
  - `CPU Counters.{selectedCountingMode, countingLevel, sampleByTime, pmiThreshold, pmiEventAliasOrMnemonic, processBucketSize, configurationType}`.
  - `Processor Trace.{ringBufferMode, bufferSizeFill, bufferSizeWrap, decodeOnDevice, throttleEnabled, forceDevTrace}`.
- **Add instruments to a template**: `--instrument <name>` (repeatable), e.g. `--template 'Time Profiler' --instrument 'Processor Trace'`. Names from `list instruments`.
  - Trap verified here: the Time Profiler template records only signposts of the Points of Interest category. Add `--instrument os_signpost` to capture every subsystem/category (without it, a custom category showed 0 rows in the `os-signpost` table; with it both categories appear).
- **Ring buffer**: `--window 5s` keeps only the last 5 s (trace buffer acts as a ring buffer). Stop with SIGINT or `--time-limit` right after the symptom so the trace holds the lead-up to a rare event.
- **Start sync**: `--notify-tracing-started <name>` posts a Darwin notification once recording is live. `notifyutil -1 <name>` blocks until it arrives (verified), so a script starts the workload only after tracing began.
- **Multiple runs in one file**: `--append-run --run-name 'after-fix' --output existing.trace` (template comes from the existing file).
  - `list runs --input t.trace`, then `--run <number|label>` on toc/show/triage/list tracks.
  - Instruments shows runs side by side: baseline and fix in one file.
- **Env and stdio** (launch only): `--env K=V`, `--target-stdout -|file`, `--target-stdin -|file` (local Mac launches only); keeps the target's output out of the tool's output.
- **Other inputs**: `xctrace import --input x.ktrace|x.logarchive --template 'System Trace'`. `.atrc` files are also accepted (origin not documented in the man page). toc/show/export/triage accept these directly via implicit import; `--template`, `--instrument`, `--package` override the default template.

**Reading traces natively (Xcode 27)**
- **`toc` + `list tracks`** — `toc` prints static tracks and a catalog of dynamic shapes (`Process`, `Process/Thread`, `CPU`); `list tracks --input t.trace --type Process` lists names like `yes (12662)` usable as `--track`. Track path = displayed titles joined by `/`, e.g. `"Process/Thread"` entries or `"Calculator/Main Thread"`.
- **`show` filters**:
  - `--sort <col> [--ascending]`, `--filter col=value` (repeat; `--match-any`), `--minimum-value Duration=10ms`, `--maximum-value` (summary/list only).
  - `--arrange-columns 'Weight|...'` (`...` = remaining default columns; hidden columns may be named), `--time-start 1s --duration 500ms`, `--format markdown`, `--hide-node-ids`, `--hide-heaviest-stack`.
  - Example: `show t.trace --track "Calculator/Main Thread" --list "Run Loop Busy Intervals" --sort Duration`.
- **Call-tree functions** — `--list-functions` lists them (verified): `invert-calltree`, `separate-by-thread`/`no-separate-by-thread`, `hide-system-libraries`, `hide-inlined`, `flatten-recursion`, `callers-of:symbol:<json>`, `callees-of:...`, `prune:<json>`, `charge:<json>`, `flatten-library:<uuid>`, `charge-system-libraries`, `flatten-unknown-library`. Get the descriptor JSON with `--resolve <node-id>` (IDs are the first column, like `40:3`). Functions stack: repeat `--function`.
- **Source and disassembly** — `--include-source-info` adds file:line; `--source <node-id> --source-mode source|disassembly|interleave [--full-source]` prints per-line weights for that symbol (text only).
- **Summary drill-down** — a summary row's `--focus <id> [--title <label>]` follows its focus action to the list behind it (`toc` shows each summary's `focus:` targets). Signposts: `--track "Points of Interest" --summary "Summary: Regions of Interest"` gives count/total/min/avg/stddev/max per interval name (verified); `--list "List: Regions of Interest" --sort Duration` lists each interval with thread and messages.
- **Hang triage** — `triage --style hangs [--process pid|name] [--run n] [--limit N|none] [--format markdown]`; needs a trace with Hangs and Time Profiler instruments (System Trace, Animation Hitches, SwiftUI templates carry both). Default top 10 hangs, longest first. `Hangs.hangsThreshold` at record time decides what counts.

**Export (stable, raw)**
- **XPath schemas** — `export --toc` lists tables; verified names: `time-profile`, `os-signpost`, `os-signpost-arg`, `os-log`, `potential-hangs`, `hang-risks`, `life-cycle-period`, `thread-info`, `process-info`, `runloop-events`, `dyld-library-load`, `device-thermal-state-intervals`, `tick`. Each export begins with the schema (mnemonics, docs). Selectors: `/trace-toc/run[@number="1"]/data/table[@schema="os-signpost"]`; the expression must select an entity, attributes cannot be exported; fails if nothing matches.
- **Time-window export** — `export ... --time-start 500ms --duration 1s` (units ns|us|ms|s required).
- **HAR** — `export t.trace --har` for traces containing the HTTP Traffic instrument (not combinable with `--xpath`/`--toc`).
- **Symbolication** — `symbolicate --input t.trace --dsym <dir|X.dSYM> [--output t2.trace]`; a directory is searched recursively; without `--dsym` it searches the system (slow). Without `--output` it rewrites the input in place.

**Custom instruments**
- `--package file.instrdst` on record/import/export/remodel loads an Instruments Package for the duration of the command; `remodel --input a.trace --output b.trace --package X.instrdst` applies a new modeler to an old trace. See instruments.md.

## Reading the output
- Time Profiler `Weight` is a fixed amount per sample derived from the sampling rate, not a measured duration on CPU (schema docs say so). 1 ms weights at ~1 kHz. Self weight = exclusive.
- `show` text columns: `ID`, `Weight` (time and %), `Self Weight`, `Symbol Names`; indentation is call depth; `0x197ebfa65` rows are unsymbolicated frames.
- Hex frames in the first call tree after recording usually mean the dSYM/binary is not found: run `symbolicate` or fix the build.
- `triage` prints `Trace Duration`, per-type hang summary, then "Hangs By Duration".
- CPU Profiler / Processor Trace weights count cycles; cross-thread comparisons are then fair across P and E cores.

## Headless and agent use
```
xcrun xctrace record --template 'Time Profiler' --instrument os_signpost --time-limit 20s \
  --no-prompt --output /tmp/p.trace --launch -- ./MyApp.app/Contents/MacOS/MyApp
xcrun xctrace toc /tmp/p.trace | head -40
xcrun xctrace show /tmp/p.trace --track "Time Profiler" --calltree Profile \
  --function invert-calltree --function hide-system-libraries --hide-heaviest-stack | head -40
xcrun xctrace show /tmp/p.trace --track "Points of Interest" --summary "Summary: Regions of Interest"
xcrun xctrace triage /tmp/p.trace --style hangs --limit 5
```
Always `| head`. For per-sample data use `export --xpath ... --time-start/--duration` and aggregate in Python. The XML uses `id`/`ref` back-references (a repeated thread, weight, frame or binary is only `<x ref="N"/>`), so resolve refs through an id map; frame 0 of a `<tagged-backtrace>` is the leaf. Verified top-self-time script (`python3 -I top.py tp.xml 10`):
```python
import sys, collections, xml.etree.ElementTree as ET
ids, top = {}, collections.Counter()
for _, el in ET.iterparse(sys.argv[1], events=("end",)):
    if "id" in el.attrib: ids[el.get("id")] = el
    if el.tag != "row": continue
    r = lambda e: ids.get(e.get("ref"), e) if e is not None and "ref" in e.attrib else e
    bt = r(el.find("tagged-backtrace"))
    fr = [r(f) for f in bt.iter("frame")] if bt is not None else []
    w = r(el.find("weight"))
    if fr and w is not None: top[fr[0].get("name")] += int(w.text)
for n, w in top.most_common(int(sys.argv[2])): print(f"{w/1e6:8.1f} ms  {n[:100]}")
```
Row columns of `time-profile` (from its schema): `time` (sample time, ns since trace start), `thread`, `process`, `core` (e.g. "CPU 6 (S Core)"), `thread-state` (Running, ...), `weight` (ns), backtrace.

## CI use
- Record on a self-hosted Mac runner with `--no-prompt --time-limit`, upload the `.trace` as an artifact, run `toc`/`show`/`triage` with `--format markdown` in the same job and paste the result into the PR.
- Pin the capture contract: same template, same recording options JSON (commit it), same `--run-name`.
- Gate on numbers from `show --summary` (signpost Duration stats) or XCTest metrics (signposts-metrickit.md), not on flamegraph shape.

## Gotchas
- `xctrace help record` works; `xctrace record --help` does not (no subcommand).
- Launching a `.app` can resolve to an installed copy; launch the Mach-O inside it or `--attach` a verified pid.
- `show` is new and uneven: on an Allocations trace (27.2) `--list Statistics` failed with "Detail does not reference a valid UI plan" and `--summary Generations` did not finish within 2 minutes. For headless memory work use `leaks`/`heap`/`malloc_history` or export; use the GUI for generations.
- `--time-limit` includes startup; short traces from `--launch` of tiny programs may hold few samples.
- Platform/SIP binaries give nearly empty profiles.
- Processor Trace is gigabytes per second per busy thread: keep to a few seconds; it "limits tracing time" itself.
- `list runs` requires `--input <trace>` (positional path works for toc/show/export/triage/list tracks).

## Related
instruments.md (what each template/instrument measures, custom instruments, Instruments-only features), macos-cli-profilers.md (`sample`, `leaks`, no-trace first look), signposts-metrickit.md (emit the signposts you then query here), ettrace.md (iOS launch flamechart).
