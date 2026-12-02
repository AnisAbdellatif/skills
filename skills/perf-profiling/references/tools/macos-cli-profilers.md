# macOS built-in command-line profilers
`sample`, `spindump`, `leaks`, `heap`, `vmmap`, `footprint`, `malloc_history`, `stringdups`, `filtercalltree`, `/usr/bin/time -l`, plus the `Malloc*` environment variables. All ship with macOS (some man pages say Xcode tools), need no project and no Instruments, and most also read `.memgraph` files saved from Xcode's Memory Graph Debugger. Text output, easy to grep.
Checked against: macOS 27.2.1 (arm64, Apple M5), man pages dated 2008-2026, December 2026; all flags below are from local `man` pages and were exercised on a toy binary unless marked. Sources: `man sample spindump leaks heap vmmap footprint malloc_history stringdups filtercalltree time malloc libgmalloc open`.

## How it works
- `sample`: suspends the target at an interval (1 ms default), walks all thread stacks, resumes; reports a merged call tree. Statistical, includes blocked threads (shows their wait frames); overhead is the suspend/resume per sample.
- `spindump`: samples user and kernel stacks of every process on the system (10 ms default), with thread state (running/blocked, QoS, darwinbg, timers coalesced). Also parses tailspin and microstackshot data.
- `leaks`/`heap`/`vmmap`/`footprint`/`malloc_history`/`stringdups`: inspect a live process (via task port) or a `.memgraph`. `leaks` scans memory conservatively for pointers: unreachable malloc blocks are "leaks", grouped into root leaks and root cycles.
- Allocation backtraces exist only if the target ran with `MallocStackLogging` (set at launch); then `leaks`, `heap` and `malloc_history` can show who allocated.
- `footprint` reports the kernel's per-process dirty-memory ledger (`phys_footprint`), the same number Activity Monitor and Xcode's memory gauge show.

## Use it for / not for
- Use: first look at a busy/stuck process (`sample`), system-wide stall (`spindump`), memory split by category (`footprint`, `vmmap`), leak and class-count checks, scripted memory checks in CI, per-run peak RSS/footprint (`time -l`).
- Not for: precise call counts (Processor Trace), timeline correlation (Instruments), off-CPU attribution beyond a snapshot, iOS devices (these run on the Mac; use Instruments for devices).

## Setup and permissions
- Your own processes work as-is. Other users' or system processes need `sudo` (`footprint` states it; `spindump` live sampling refuses to run without root ("spindump must be run as root when sampling the live system", verified): ask the user before using sudo).
- Hardened/App-Store binaries without `get-task-allow` print "Process N is not debuggable ... can only show contents of readonly memory"; stacks and counts still work, object content is limited.
- `DevToolsSecurity -status` shows whether developer tools authorization is enabled; changing it is a system change.
- Set `Malloc*` variables in the launching shell; for apps launched by LaunchServices use `open -n --env MallocStackLogging=lite /path/App.app` (open's `--env VAR`).

## Core usage
- `sample <pid|name> 10 1 -file /tmp/s.txt`: 10 s at 1 ms; no `-file` prints to stdout and saves in /tmp.
- `sample <name> -wait -mayDie`: wait for the process to appear (launch profile) and keep symbols if it exits.
- `sudo spindump <pid> 10 10 -o /tmp/spin.txt`: all-process stacks for a hang.
- `footprint <pid>` then `vmmap --summary <pid>`: where memory is.
- `leaks -atExit -- ./tool`: run a CLI to completion, then leak check (exit code 1 if leaks).
- `/usr/bin/time -l ./tool`: one-line cost: real/user/sys, max RSS, page faults, instructions retired, cycles elapsed, peak memory footprint (these last three printed on this macOS).

## Lesser-known features
**sample**
- Output sections (verified): `Call graph:` (indented tree, counts first, `+ ! : |` are only drawing characters), `Total number in stack`, `Sort by top of stack, same collapsed` (flat self-time view: read this first), `Binary Images`. A header lists `Physical footprint` and peak.
- `sample <name> -wait` samples from process launch; `-fullPaths` shows source paths when debug info exists; the third positional is the interval in ms (default 1).
- Post-process with `filtercalltree file -invertCallTree`, `-pruneCount N`, `-chargeSystemLibraries`, `-chargeLibrary <name>` (repeatable), `-keepBoundaries`. Works on `sample` and `malloc_history -callTree` output.
- Sampling can miss functions that are not running at a sample point (man page): short bursts need Instruments.

**spindump**
- `-timeline` sorts leaf frames chronologically with sample ranges (`23 frame` / `50-72`) so you can read concurrency; `-heavy` (default) sorts by count. Timeline reports mark state changes like `<darwinbg, timers coalesced>`. A leading `*` marks kernel frames.
- Re-report without resampling: `spindump -i report.txt -timeline -onlyBlocked -o out.txt`. `-i` accepts spindump text (with binary tail), timeline-format text, tailspin files, kcdata stackshots, microstackshots. Hang reports from force-quit live in `/Library/Logs/DiagnosticReports/`.
- Filters: `-onlyRunnable`, `-onlyBlocked`, `-onlyTarget` (faster rate), `-proc <name>` (with -onlyTarget, repeatable), `-indexRange s-e`, `-omitFramesBelowSampleCount c`, `-threadprioritythreshold t`, `-aggregateCallTreesByThread|ByProcess`, `-displayIdleWorkQueueThreads`, `-noBinary` (smaller file), `-noFile -stdout`, `-timelimit t`, `-siginfo` (sample until SIGINFO).
- **Microstackshots** are kernel-collected, near-free sampling kept in the background: `spindump -microstackshots -microstackshots_pid <pid> -microstackshots_starttime "12/02/26 9:00am"` reports CPU time attribution for the past without having been attached; `-microstackshots_io` reports where file-backed memory was dirtied; `-batteryonly`, `-aconly`, `-useridleonly`, `-useractiveonly` slice by power and user state; save/replay with `-microstackshots_save -microstackshots_datastore path`.

**leaks**
- `leaks <pid> -outputGraph /tmp/a.memgraph` snapshots (add `-fullContent` to keep object content; default redacts to read-only content for security); later `leaks live-pid -diffFrom=/tmp/a.memgraph` prints only new leaks since the snapshot; `heap -diffFrom=` does the same for objects.
- `-traceTree <addr>`: reverse reference chain from a block to the roots (why isn't it freed); `-referenceTree[=addr|regex]` top-down ownership tree of all malloc and VM (`-referenceTree='NS.*'`, `CFData[50k+]`, `'VM:.*IOKit.*'`, add `-groupByType`); `-autoreleasePools` shows what an autorelease pool pins; `-exclude symbol` (repeat) hides leaks from libraries you cannot fix; `-nostacks`, `-nosources` (speed with huge debug info), `-quiet`.
- `-atExit -- cmd` sets `MallocStackLogging=lite` automatically; pass your own value by setting the variable first. Exit code 0 none, 1 leaks found, >1 error: usable as a CI gate.
- Conservative: a toy with 3 deliberate leaks reported 2 (probably a stale pointer to the last block still in a register or stack). `MallocScribble=1` in the target reduces stale-pointer false negatives.
- Needs no stack logging for detection, only for allocation stacks.

**heap**
- `heap <pid> -s` (sort by size, default is count); `-z` per malloc zone; `-H` human sizes; `-showSizes` size distribution per class; `-guessNonObjects` / `-sumObjectFields` attribute pointed-to buffers (`__NSCFArray[12]`) to owners.
- `-addresses all|<regex>[size]` lists blocks, e.g. `-addresses 'malloc[1k-8k]'`, `CFData[50k+]`, `[-1024]`, `non-object`; with `-s` sorted by size.
- With stack logging on, non-objects get names like `malloc in grow` (verified), which turns an anonymous `malloc` bucket into a call site.

**vmmap**
- `vmmap --summary <pid>` gives the region-type table (VIRTUAL, RESIDENT, DIRTY, SWAPPED, VOLATILE, NONVOL, EMPTY, REGION COUNT; the header is split over two lines, so a naive grep for `REGION TYPE` shows SIZE x7) and a `MALLOC ZONE` table with `% FRAG = 100 - 100*Allocated/(Dirty+Swapped)`.
- `-sortBySize`/`-s`, `-wide`, `-pages`, `-interleaved` (address order), `-attributes` (JIT, TPRO...), `-submap`, `-allSplitLibs`, `-noCoalesce`, `-verbose`. `vmmap pid 0x7ff...` shows the region containing an address. Virtual size can be huge (386 GB here) and means nothing; read DIRTY+SWAPPED.
- Share modes: PRV private, COW, NUL, ALI/SHM shared.

**footprint**
- Default view is dirty memory by category (matches the ledger). `-v` vmmap-like regions, `-f bytes|formatted|pages`, `--sort Dirty|Clean|Category`, `-p`/`-x` include/exclude process, `-t` include children, `-a` all processes with system aux data (`boot_carveout`, `sys_wired`, `sys_unwired`, `sys_footprint`), `-s` skip idle, `--minFootprint MiB`, `--swapped`, `--wired`, `-w`.
- **Time series**: `footprint <pid> --sample 0.5 --sample-duration 60 -j /tmp/fp.json` writes samples of `phys_footprint` (verified JSON: top keys `unit`, `bytes per unit`, `samples`, `page size`; each sample has `start_time`, `processes`, `summary`, `total footprint`, `shared`, `end_time`). Best way to plot memory growth without Instruments.
- `phys_footprint_peak` = peak since launch. `--vmObjectDirty` is the pre-10.15 accounting (includes dirty file-backed); `--unmapped` finds memory owned by the process but mapped elsewhere; `--forkCorpse` analyzes a corpse copy.
- Categories: `MALLOC_*`, binary segments, `mapped file`, VM tags; `(nofootprint)` memory is dirty but not billed.

**malloc_history and stringdups**
- Needs `MallocStackLogging` (`1`/`lite`: current allocations only; `full`: all events on disk; `vm`: VM only; `malloc`: malloc only). `MallocStackLoggingNoCompact` keeps alloc/free pairs and implies full. `MallocStackLoggingDirectory` redirects the log from /tmp.
- Modes: `malloc_history <pid> <addr...>` (who allocated/freed this block), `-allBySize`, `-allByCount`, `-allEvents`, `-callTree [-invert] [-showContent] [-collapseRecursion] [-ignoreThreads] [-chargeSystemLibraries] [-virtual] [addr|regex]`. `-highWaterMark` shows what was live at peak (needs full mode or a memgraph saved with `leaks -fullStackHistory`).
- Typical: `malloc_history <pid> -callTree -invert -showContent`, then `filtercalltree out -pruneMallocSize 500K`.
- `stringdups <pid> [-minimumCount N] [-stringsOnly] [-callTrees|-invertCallTrees]`: duplicate C/Pascal strings, NSString, NSNumber, NSDate... with totals; strong win for string interning and memory trimming. From a memgraph, generate it with `leaks -fullContent`.

**Malloc environment** (man malloc)
- `MallocStackLogging` values above; `MallocScribble` (0xaa on alloc, 0x55 on free); `MallocGuardEdges`; `MallocErrorAbort`/`MallocCorruptionAbort`; `MallocCheckHeapStart=<n>` + `MallocCheckHeapEach=<n>` (periodic heap consistency check) + `MallocCheckHeapAbort`; `MallocZeroOnFree=0|1` (zeroing on free is default since macOS 13; set 0 to isolate a perf effect, not for shipping); `MallocDebugReport=stderr`; `MallocHelp` prints the list. Debug-malloc settings change timings: never profile with them on.
- `DYLD_INSERT_LIBRARIES=/usr/lib/libgmalloc.dylib` (Guard Malloc) puts each allocation on its own page: a correctness tool, 10-100x slower.

**time -l**
- `/usr/bin/time -l -o /tmp/t.txt -a cmd` (also `-h`, `-p`): `maximum resident set size` (bytes on macOS), `peak memory footprint`, `instructions retired`, `cycles elapsed`, page reclaims/faults, voluntary and involuntary context switches. Instructions retired is far more stable than wall time for A/B: run it N times and compare medians. The shell builtin `time` lacks these; use the full path.

**Unified log (timing logs)**: `log stream --signpost --process <name> --style ndjson` and `log show --signpost --last 5m --style compact` (verified flags `--[no-]signpost`, `-P predicate`, `-l info|debug`, `-Y activity|log|trace`) read signposts without Instruments.

## Reading the output
- `sample` counts are samples (1 ms each by default), per tree node inclusive; compare with the Sort-by-top-of-stack list for exclusive cost. A thread whose samples sit in `mach_msg2_trap`/`__psynch_cvwait`/`kevent` is idle, not slow.
- `spindump` leaf with "suspended" is blocked, "running" or "runnable" is CPU-bound or waiting for CPU.
- `heap` columns: COUNT BYTES AVG CLASS_NAME TYPE BINARY. Rows named `malloc in <fn>` need stack logging; `non-object` is anything untyped.
- `footprint` Dirty is what counts toward memory limits; Clean/Reclaimable can be dropped by the kernel; Wired cannot.
- vmmap RESIDENT includes clean file pages; do not use it as "app memory".

## Headless and agent use
```
/usr/bin/time -l ./tool 2> /tmp/t.txt; grep -E "maximum resident|instructions retired|peak memory" /tmp/t.txt
sample "$name" 5 -file /tmp/s.txt >/dev/null; sed -n '/^Sort by top of stack/,/^Binary Images/p' /tmp/s.txt | head -25
footprint $pid --sample 1 --sample-duration 30 -j /tmp/fp.json >/dev/null
python3 -I -c "import json;s=json.load(open('/tmp/fp.json'))['samples'];print(len(s),'samples')"
leaks -quiet -atExit -- ./tool | head -40; echo exit=$?   # 0 clean, 1 leaks
```
Everything prints to stdout or a file you choose; always cap with `head`/`sed -n`.

## Gotchas
- `sample`/`leaks` of an app launched from Xcode with Malloc debug diagnostics enabled show distorted costs.
- `leaks` pauses the process while scanning; do not run it repeatedly in a latency measurement.
- Stack logging must be set before launch; attaching afterwards gives counts but no stacks.
- `-atExit` runs leaks only on normal exit of the child; a crash gives nothing.
- `heap -s` default sorts by count: huge objects hide at the bottom.
- Numbers are in binary-prefixed units (1K = 1024).

## Related
xctrace.md (Instruments data headless, Allocations generations in the GUI), instruments.md, powermetrics.md (energy/CPU frequency).
