# heaptrack (and bytehound)

heaptrack is a heap profiler for Linux from KDE. It interposes the allocation functions with `LD_PRELOAD`, logs every
allocation and free with a stack trace, and aggregates only later, in `heaptrack_print` or `heaptrack_gui`. That
"record everything, aggregate at analysis time" design is what lets it answer how often, where, and how long-lived,
questions that massif's up-front aggregation cannot. bytehound is the other tool in the same niche, covered at the end.

Checked against: heaptrack master 1.6.80 (data file format 3; last commit 2026-11-26; latest tag v1.5.0) and
bytehound master (last push 2023-07), December 2026. Sources: https://github.com/KDE/heaptrack (`README.md`,
`src/track/heaptrack.sh.cmake`, `src/analyze/print/heaptrack_print.cpp`), https://github.com/koute/bytehound
(`README.md`). No local install was available, so every flag below comes from those files, not from a local `--help`.

## How it works
- `heaptrack APP args` is a shell script. It creates a fifo (`/tmp/heaptrack_fifo<pid>`), starts `APP` with
  `LD_PRELOAD=libheaptrack_preload.so` and `DUMP_HEAPTRACK_OUTPUT=<fifo>`, and pipes the raw event stream through
  `heaptrack_interpret`. The interpreter resolves addresses to symbols, interns strings and stack traces, and
  compresses the result (zstd if the `zstd` binary and build support exist, else gzip): `heaptrack.APP.PID.zst|gz`.
- Every `malloc`-family call and `operator new` is logged with a backtrace (libunwind). Cost is paid only when the
  program allocates; CPU-bound code between allocations runs at native speed, and threads are not serialized
  (unlike Valgrind).
- A helper thread in the target records a timestamp and the RSS every 10 ms. That is the RSS-over-time series in the
  GUI, next to heap bytes.
- "Temporary allocation" means an allocation directly followed by its own deallocation: the classic wasted-work signal
  that massif cannot report.
- `--use-inject` swaps `LD_PRELOAD` for symbol interception through `libheaptrack_inject.so` (the same mechanism that
  runtime attach uses). Marked experimental in the script.

## Use it for / not for
- Use it for: peak-memory composition by call path, leaks (allocated, never freed), allocation-count hotspots,
  temporary allocations, allocation size histograms, before/after diffs of two runs, running on real workloads
  where Valgrind is too slow, and multi-threaded programs.
- Not for: stack memory, memory obtained straight from `mmap` or a pool allocator that bypasses malloc (README: needs
  code annotations; massif `--pages-as-heap` does this without changes), statically linked allocators (inference:
  `LD_PRELOAD` cannot interpose what is not dynamically linked), macOS or Windows targets (collection is Linux-only;
  only `heaptrack_print`/`heaptrack_gui` can be built elsewhere), or timing and CPU questions (use perf).
- Page-level or RSS questions: heaptrack reports heap blocks plus sampled RSS; fragmentation shows up as the gap.

## Setup and permissions
- Install the `heaptrack` package No root needed
  for launching a process.
- Build with symbols and frame info: stripped binaries give only addresses (it unwinds with libunwind; whether frame
  pointers help is not documented). Rust: `[profile.release] debug = true`, in the *workspace*
  `Cargo.toml` if there is one. Rust and D symbol demangling uses `rustc_demangle` / `d_demangler`, loaded at
  runtime if present.
- Do not run `heaptrack cargo run`; it profiles cargo. Run `heaptrack ./target/release/app`, or use the unofficial
  `cargo-heaptrack`.
- Runtime attach (`-p`) needs `gdb`, a target that already links libdl, and
  `/proc/sys/kernel/yama/ptrace_scope` = 0 (the script exits otherwise).

## Core usage
- Record: `heaptrack ./app args` (output goes to the current directory: `$(pwd)/heaptrack.<app>.<pid>.<zst|gz>`; the
  upstream README text says `/tmp`, the script says cwd, trust the script). `-o FILE` sets the name; `%h` is
  hostname and `%p` pid; parent directories are created. `-q` quiet.
- Analyze: `heaptrack --analyze FILE` opens `heaptrack_gui` if installed, else falls back to `heaptrack_print`.
- Headless summary: `heaptrack_print FILE | less`. Default sections: MOST CALLS TO ALLOCATION FUNCTIONS, PEAK MEMORY
  CONSUMERS, MOST TEMPORARY ALLOCATIONS, top ten entries each.
- Compare: `heaptrack_print new.zst -d old.zst` reads both and prints the differences (slow: parses both files).
- Flame graph: `heaptrack_print FILE -F stacks.txt --flamegraph-cost-type peak`, then
  `flamegraph.pl --colors mem --countname allocations < stacks.txt > out.svg`.
- Massif-compatible output: `heaptrack_print FILE -M out.massif` (tune with `--massif-threshold`).

## Lesser-known features
### Recording
- **`--unwind-depth N`** (1 to 64, default 64): the cheapest overhead knob. Shallow stacks make aggregation coarser
  but recording faster. New processes only, not with `--pid`.
- **`--follow-children`**: traces forked and exec'd processes (server workers, build tools), each into its own file
  `heaptrack.APP.PID.CHILDPID.zst`; an exec'd process gets a further `.1`. Data is recorded raw while running and
  interpreted at exit. Incompatible with `--pid`, `--debug`, `--use-inject`, `--asan`. A forked child starts with its
  parent's heap but its data covers only allocations after the fork.
- **`--no-timer-thread`**: skips the 10 ms sampling thread (timestamps and RSS are then taken at allocation time).
  Needed for programs that assert they are single-threaded (for example before they fork). Combines with
  `--follow-children`.
- **Raw record and offline interpretation**: `heaptrack --raw ./app` on an embedded or stripped target, then
  `heaptrack --interpret app.raw.zst --sysroot /path/to/sysroot [--debug-paths DIRS] [--extra-paths DIRS]` on a
  machine that has the debug symbols. `--record-only` records and interprets without opening analysis.
- **`--asan`**: for gcc ASAN builds (implies `--use-inject`); fixes "ASan runtime does not come first in initial
  library list". Clang ASAN is not supported.
- **`-d/--debug`**: run the target in gdb with heaptrack loaded.

### Analysis with `heaptrack_print`
- **Sorting and limits**: `-p` peaks, `-a` call counts, `-T` temporary (all default on; switch one off with e.g.
  `--print-peaks=0`), `-l` leaks (off by default), `-n N` top N peaks (10), `-s N` backtraces per merged peak (5).
- **`--filter-bt-function FUNC`**: keep only allocations whose backtrace contains FUNC. The cheap way to ask "what does
  this subsystem allocate".
- **`-m/--merge-backtraces`** is on by default. The docs warn the merged peak consumption is not exact; pass
  `--merge-backtraces=0` for exact peak attribution.
- **`-H FILE`** writes the allocation size histogram. **`--flamegraph-cost-type`**: `allocations`, `temporary`,
  `leaked`, or `peak` (bytes at highest total consumption). One recording gives four different flame graphs.
- **`-t/--shorten-templates`** is on by default; turn it off (`--shorten-templates=0`) to see full C++ template names.
- **Leak suppressions**: `--suppressions FILE` with LSAN-format lines (`leak:pattern`);
  `__lsan_default_suppressions()` in the target is embedded into the data file and applied automatically
  (`--disable-embedded-suppressions` to ignore). Built-in suppressions hide known libc leaks
  (`--disable-builtin-suppressions` to see them); `--print-suppressions` shows match counts.
- **Massif tuning**: `--massif-threshold` (default 1 percent) and `--massif-detailed-freq` (default 2; 0 disables
  detailed snapshots, shrinking the file).

### GUI
- Pages: summary, bottom-up and top-down trees, flame graph, and cost-over-time charts (the chart page needs the
  KDiagram/KChart build option). Double-clicking a location in caller/callee opens an editor; for Rust, start the GUI
  at the project or workspace root because paths are relative.

### Tools in the repo
- `tools/anonymize in.gz out.gz` scrubs a data file before sharing it in a bug report.
- Unofficial: `heaptrack-trim` extracts a time slice from a huge profile; `cargo-heaptrack` wraps Rust runs.

## Reading the output
- **Peak**: bytes live at the moment of highest total heap use. "Peak RSS" is separate (sampled by the timer thread).
  A large gap between them is fragmentation, allocator caching, or non-malloc memory.
- **Leaked**: bytes still allocated at exit. Many intentional "leaks" are long-lived caches; check the call path
  rather than trusting the count.
- **Temporary allocations**: count of allocate-then-immediately-free pairs per call path. High numbers in hot loops
  are the best cheap win (reuse a buffer, `reserve`, small-vector, arena).
- **Calls to allocation functions**: pure frequency; relates to allocator lock contention and CPU, not bytes.

## Headless and agent use
- Everything agents need runs without a display: record with `heaptrack -q -o /tmp/ht/%p ./app`, summarize with
  `heaptrack_print FILE | head -150`, drill with `--filter-bt-function`, diff with `-d`, and produce flame graph input
  with `-F`. Parse sections by their headers; the output is plain text.
- Long runs: use `timeout` on the target, and restart profiling every N minutes for services. Profiles cannot be
  seeked, so hour-long files load slowly in the GUI and each zoom reloads the file.
- CI gate: assert on the totals in the `heaptrack stats` block printed at exit (allocations, leaked allocations,
  temporary allocations).

## Gotchas
- Old `ld.gold` links can make libunwind produce garbage backtraces; the GUI may then run out of memory loading the
  file. Relink with `ld.bfd`, application and libunwind both.
- `--pid` attach is documented as unstable: it can crash the target, even after detaching. Prefer starting under
  heaptrack. Allocations made before attach are invisible, so frees of pre-attach blocks look odd.
- Programs that check thread count, or that set their own `LD_PRELOAD` or sandbox, need `--no-timer-thread` or
  `--use-inject`.
- Compressed files are zst or gz depending on the machine that recorded them; the analyzer handles both.
- The GUI needs Qt5 and KDE Frameworks 5 (README); on headless servers use `heaptrack_print`.

## bytehound (alternative)
- Rust-written, `LD_PRELOAD` profiler: `MEMORY_PROFILER_LOG=warn LD_PRELOAD=./libbytehound.so ./app`, then
  `./bytehound server memory-profiling_*.dat` and open `http://localhost:8080`. Must be built from source (Rust
  nightly >= 1.62 and yarn for the GUI); no recent upstream activity (last push 2023-07).
- Differences from heaptrack, per its README: a custom stack unwinder (claimed up to orders of magnitude cheaper in
  some cases), dynamic culling of temporary allocations for very long runs, streaming data to another machine for
  memory-constrained targets, jemalloc support (AMD64 with the `jemallocator` crate), a Rhai scripting console for
  automated analysis, and fragmentation analysis; it can export JSON, flame graphs, and heaptrack format (open it
  in heaptrack_gui). Supports AMD64, ARM, AArch64, MIPS64. Full docs: https://koute.github.io/bytehound/.
- Pick heaptrack as the default (packaged, maintained, CLI report); pick bytehound for multi-hour runs, embedded
  streaming or scripted analysis.

## Related
`valgrind.md` (massif and DHAT: slower but handle pool allocators and per-block access data), `perf.md` (CPU time and
page faults), `flamegraphs.md` (render `-F` output), `bpf-tools.md` (`memleak` for attach-to-running without restart).
