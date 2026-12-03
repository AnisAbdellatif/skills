# Valgrind profiling tools: callgrind, cachegrind, massif, dhat (+ KCachegrind, annotate scripts)
Valgrind is a dynamic binary translation framework: the target runs on a synthetic CPU and tools instrument
every instruction. The profiling tools are **callgrind** (instruction counts + call graph, optional cache/branch
simulation), **cachegrind** (flat per-line instruction/cache/branch counts, merge and diff), **massif** (heap
size over time), **dhat** (per-allocation-site lifetimes, access counts, churn). All give deterministic,
exact-instruction-level results. Primarily Linux; on a macOS host run it in a Linux VM or the devbox (platform
support list not re-verified). https://valgrind.org.
Checked against: Valgrind 3.28.0 (released 23 Oct 2026) manual. Sources:
https://valgrind.org/docs/manual/{cl-manual,cg-manual,ms-manual,dh-manual,manual-core,cl-format}.html;
`dhat/dh_main.c` (JSON format comment).

## How it works
- The program is translated block by block (VEX IR), instrumented by the tool, JIT'd and run in the Valgrind
  core. Cost: 10-50x slower than native (core manual); callgrind adds roughly 2x more for `--branch-sim`
  (cl-manual); `--instr-atstart=no` before switching on is about 4x faster than full instrumentation;
  `--tool=none` is the floor.
- **Instruction counts (Ir) are the metric**, not time. They are nearly noise-free, so they detect 1%
  regressions that timing cannot and are stable on CI. They ignore stalls, cache effects (unless simulated),
  I/O, syscalls (unless `--collect-systime`) and parallelism: a faster-by-Ir change can be slower in wall time.
- Callgrind adds call-graph tracking (caller -> callee, call counts, inclusive cost). Cachegrind is flat
  (exclusive cost only).
- The cache model is simple (I1, D1, last-level; ~2002 AMD Athlon style, write-allocate, LRU); modern cores
  differ. For real cache behaviour use hardware counters (perf). Branch simulation is also basic.
- Massif samples the heap at allocation events, taking snapshots at an instruction/ms/byte "time"; DHAT tracks
  every heap block from malloc to free.
- Single-threaded execution: Valgrind serializes threads (`--fair-sched=yes|try` improves fairness for spin-wait
  code); so no true parallel behaviour and lock contention is not representative.
- Default output files: `callgrind.out.<pid>`, `cachegrind.out.<pid>`, `massif.out.<pid>`, `dhat.out.<pid>` (%p
  = pid, %q{ENV} supported).

## Use it for / not for
- Use: a deterministic instruction-count profile with exact call counts; CI regression gates and A/B comparison
  of small changes; finding what a function really executes (inline-level with debug info); heap peak
  composition and growth over time (massif); allocation churn, short-lived or never-read allocations, and
  per-field access layout (dhat); cache-line utilization hints (callgrind `--cacheuse`).
- Not for: wall-clock time, multithreaded scaling, I/O-bound or lock-bound code, JIT-heavy runtimes without
  extra setup, programs needing realistic cache/branch behaviour (use perf stat/record). 10-50x slowdown means:
  use small inputs and short runs. Custom allocators need `--alloc-fn` (massif) or client requests.

## Setup and permissions
- No privileges needed. Install `valgrind` (apt/dnf/brew on Linux), `kcachegrind` or `qcachegrind` for the GUI,
  `massif-visualizer` (optional, separate project).
- Build with debug info and the optimization level you ship: `-g -O2` (Rust: `[profile.release] debug = true`).
- `--read-inline-info=yes` (DWARF inline frames), `--debuginfod` via `DEBUGINFOD_URLS` (core manual section
  "Debuginfod"), `--extra-debuginfo-path`, `--fullpath-after=`.
- Massif and DHAT intercept the standard allocation functions; custom pools need `--alloc-fn` or the MALLOCLIKE
  client requests below.

## Core usage
- `valgrind --tool=callgrind --dump-instr=yes --collect-jumps=yes ./prog args` then `callgrind_annotate
  --auto=yes --inclusive=yes callgrind.out.<pid> | head -60` or `kcachegrind callgrind.out.<pid>`.
- `valgrind --tool=cachegrind --cache-sim=yes ./prog` then `cg_annotate cachegrind.out.<pid>`.
- `valgrind --tool=massif ./prog` then `ms_print massif.out.<pid> | head -80`.
- `valgrind --tool=dhat ./prog` then open `dh_view.html` (installed with Valgrind; path varies by distro) in a
  browser and use "Load" on `dhat.out.<pid>`.
- `valgrind --tool=callgrind --instr-atstart=no ./prog` + `callgrind_control --instr=on` : profile only a phase.
- `cg_diff before.out after.out > diff.out; cg_annotate diff.out` : instruction-level before/after.

## Lesser-known features
### callgrind: limit what is measured
- **Skip startup** — `--instr-atstart=no` runs at near-native-core speed until you switch it on with
  `callgrind_control --instr=on` (from another shell) or the client request `CALLGRIND_START_INSTRUMENTATION`
  (`#include <valgrind/callgrind.h>`); `CALLGRIND_STOP_INSTRUMENTATION` skips back. Each switch flushes the
  translation cache and simulated caches, so cache-sim results right after a switch show artificial warm-up
  misses.
- **Collect only inside a function** — `--toggle-collect='ns::func*'` (wildcards `*` `?`; repeat the option;
  implies collection off at start; recursion does not re-toggle) or `CALLGRIND_TOGGLE_COLLECT` markers.
  `--collect-atstart=no` starts with collection off. Collection off is fine-grained but does not speed things
  up; instrumentation off does.
- **Dump per phase** — `callgrind_control --dump[=desc]` dumps without stopping; `--dump-before=FN`,
  `--dump-after=FN`, `--zero-before=FN`, `--dump-every-bb=N` (>= ~100000), client requests
  `CALLGRIND_DUMP_STATS`, `CALLGRIND_DUMP_STATS_AT("label")`, `CALLGRIND_ZERO_STATS`. Files become
  `callgrind.out.<pid>.<part>` and per-thread `-<tid>` with `--separate-threads=yes`.
- **`callgrind_control`** — `-b` live backtraces, `-e` live exclusive counters (with `-b`: inclusive), `-s`
  stats, `-z` zero, `-k` kill, `--instr=on|off`; `--vgdb-prefix` if the run used one. Also the `gdbserver`
  monitor commands `dump`, `zero`, `instrumentation`, `status`.
- **Forked/child processes** — `--trace-children=yes` (follows exec), keep `%p` in `--callgrind-out-file`;
  `CALLGRIND_ZERO_STATS` in the child right after `fork` clears inherited counts;
  `--trace-children-skip=patt,..` / `--trace-children-skip-by-arg=` prune uninteresting subtrees (skips the
  whole subtree).

### callgrind: richer events
- **Cache and branch simulation** — `--cache-sim=yes` (Ir, I1mr, ILmr, Dr, D1mr, DLmr, Dw, D1mw, DLmw),
  `--branch-sim=yes` (Bc, Bcm, Bi, Bim), `--simulate-wb=yes` (dirty-miss events ILdmr, DLdmr, DLdmw),
  `--simulate-hwpref=yes` (best-case prefetcher), `--I1=/--D1=/--LL=size,assoc,line` to match your CPU.
- **`--cacheuse=yes`** — per cache line from load to eviction: AcCost1/2 (bad temporal locality: 5000 on a line
  read 5 times = every access loaded a new line) and SpLoss1/2 (bytes loaded but never used: bad data
  layout/padding). Points at the cause, not just the miss. Inclusive costs for these counters are meaningless.
- **`--collect-systime=yes|msec|usec|nsec`** — adds `sysCount`, `sysTime` (and `sysCpuTime` with nsec): syscall
  time attributed per function (callgrind is otherwise blind to I/O waiting). `--collect-bus=yes` counts
  atomic/locked instructions (`Ge` events): contention precursor.
- **Instruction-level data** — `--dump-instr=yes` (assembly annotation; KCachegrind only), `--collect-jumps=yes`
  (jump arrows). Pure `callgrind_annotate` cannot show these.

### callgrind: call-graph shaping (cycles, recursion, wrappers)
- **Cycles** break inclusive costs (callgrind_annotate has no cycle detection and can print inclusive >100%;
  KCachegrind collapses cycles into "cycle N"). Fix them in the data: `--separate-recs=N` (distinguish N
  recursion levels, symbols `f'2`, `f'3`), `--separate-recs10=FN`, `--separate-callers=N` or
  `--separate-callers2=B --separate-callers2=C` (context-dependent function names `B'A`), `--fn-skip=FN` (ignore
  calls to/from a dispatcher or trampoline; costs go to the enclosing function), `--skip-plt=yes` (default),
  `--skip-direct-rec=yes` (default). Bigger files and memory with higher N.

### callgrind_annotate / output
- `callgrind_annotate --inclusive=yes --tree=caller|calling|both --show=Ir,Dr --sort=Ir --threshold=99
  --show-percs=yes --auto=yes --context=N -I DIR callgrind.out.N`. `--tree=both` interleaves callers and
  callees; call counts appear on call-site lines.
- **File format** (cl-format) is plain text and parseable: header `events: Ir ...`, `fl=`/`fn=` for
  file/function, `cfn=`/`calls=count target` followed by a line with the inclusive cost of that call,
  `positions: line`; names may be compressed as `fn=(12) name` then `fn=(12)`. Useful for scripts that sum
  events per function or diff two runs.
- Core `--xtree-memory-file=x.kcg` writes the same format, loadable in KCachegrind.

### cachegrind
- Flat but diffable: `cg_annotate --diff a.out b.out`, `cg_diff a b > d`, `cg_merge -o merged a b c` (merge runs
  on different inputs), `--mod-filename='s/version[0-9]/versionN/'` and `--mod-funcname=` regexes to align
  functions across two source trees (line-level annotation is dropped for files that differ). `--show=Ir,I1mr
  --sort=Ir --threshold=0.1 --context=N --annotate=no|yes`.
- `--instr-at-start=no` with `CACHEGRIND_START_INSTRUMENTATION` / `CACHEGRIND_STOP_INSTRUMENTATION`
  (`valgrind/cachegrind.h`). The output file header shows `Events recorded`, `Command`, threshold; `Ir` is exact
  instructions executed.
- Documented as "high-precision tracing profiler"; use it for reproducible deltas. Cache/branch sims are basic:
  do not trust absolute miss rates.

### massif
- `--time-unit=i|ms|B` (instructions, wall ms, or bytes allocated: `B` is the most reproducible across machines
  and good for short runs), `--max-snapshots=N` (default 100), `--detailed-freq=N`, `--depth=N` (default 30),
  `--threshold=%`, `--peak-inaccuracy=%` (record the true peak: 0.0 = exact but much slower), `--peak-only`
  (print only peak bytes: handy in CI).
- `--stacks=yes` adds stack memory (very slow). `--pages-as-heap=yes` profiles mmap/brk pages instead of malloc
  blocks: whole-process memory including code/data/bss and custom allocators (not combinable with
  `--stacks=yes`).
- `--alloc-fn=NAME` (repeat; treats wrappers like `xmalloc` or `operator new(unsigned long)` as allocation
  functions: only the top-of-stack ones and C++ names fully written), `--ignore-fn=NAME`, `--heap-admin=N`
  (bytes of allocator overhead per block).
- `ms_print --threshold=% --x=W --y=H file`; GUI: `massif-visualizer`. Monitor commands via vgdb: `snapshot`,
  `detailed_snapshot`, `all_snapshots`, `xtmemory`. Core `--xtree-memory=allocs|full
  --xtree-memory-file=x.kcg|x.ms` gives an "execution tree" of allocation costs openable in KCachegrind/massif
  tools.
- Massif counts only heap blocks by default: its totals will be smaller than RSS in `top`.

### dhat
- Output `dhat.out.<pid>` is JSON (`dhatFileVersion` 2; keys `pps` program points with `tb` total bytes, `tbk`
  total blocks, `tl` lifetime, `mb`/`mbk` max, `gb`/`gbk` at global max, `eb`/`ebk` at end, `rb`/`wb` bytes
  read/written, `acc` per-byte access histogram, `fs` frame indexes into `ftbl`): agents can parse it directly
  without the viewer.
- Viewer `dh_view.html` sort metrics: Total (blocks) (default), Total (bytes), "tiny" blocks, "short-lived"
  blocks, "zero reads or zero writes" (blocks never read/written: wasted allocations), "low-access", At t-gmax
  (peak composition), At t-end (leaks). The viewer shows the access-count layout of blocks up to 1024 bytes
  (`DHAT_HISTOGRAM_MEMORY(ptr)` right after the allocation raises this to 25 KB): reveals padding and unused
  fields.
- **Modes** — `--mode=heap|copy|ad-hoc`: `copy` profiles `memcpy/memmove/strcpy/bcopy` volume per call site;
  `ad-hoc` aggregates your own `DHAT_AD_HOC_EVENT(weight)` calls (`#include <valgrind/dhat.h>`) with stacks, for
  "who calls this hot function how often / with what vector length". `--num-callers=N` (default 12) lower to
  shrink the file; `--dhat-out-file=`.
- The Rust `dhat` crate writes the same file format (open in the same viewer).

### Core options useful for profiling
`--trace-children=yes`, `--log-file=out.%p` (per-process logs), `--time-stamp=yes`, `--smc-check=all`
(self-modifying/JIT code: default `all-non-file` on x86/amd64), `--soname-synonyms=`, `--main-stacksize=`,
`--max-stackframe=`, `--fair-sched=yes|try`, `--vgdb=yes|full` (`vgdb` command-line talks to the running
process), `-q`, `--sim-hints=...` (only documented hints; some change behaviour: use with caution),
`--show-below-main=yes`, `--demangle=no`, `--stats=yes`.
- **Client requests** (`valgrind/valgrind.h`) compile into near-no-ops outside Valgrind: `RUNNING_ON_VALGRIND`,
  `VALGRIND_MALLOCLIKE_BLOCK` / `VALGRIND_FREELIKE_BLOCK` (teach massif/dhat about custom pool allocators), plus
  the tool headers above.

## Reading the output
- `Ir` = instructions executed. In `callgrind_annotate` the first column is exclusive (self) cost, with
  `--inclusive=yes` it includes callees. Percentages are of total program cost; `main` is slightly below 100%
  inclusive (startup and static constructors run before main).
- Cache columns: `I1mr`/`D1mr`/`D1mw` L1 misses, `ILmr`/`DLmr`/`DLmw` last-level misses. A miss costs far more
  than an instruction, so weigh them separately from Ir; the simulated model is crude (see How it works).
- Massif graph: `:` normal snapshot, `@` detailed snapshot, `#` the peak. Peak detailed tree shows allocation
  chains with percent of peak bytes; "in N places, all below massif's threshold" means aggregated small sites.
- DHAT: `Total` = bytes/blocks allocated, `Max` = highest simultaneous, `At t-gmax` = alive at global peak, `At
  t-end` = leaked; `Reads`/`Writes` = bytes accessed; avg lifetime in instructions (`Minstr` units).
- Instruction counts are exact for a given binary, input and environment; run-to-run differences point at
  threads, environment variables, or time/random-dependent paths (inference).

## Headless and agent use
- Everything is text: `callgrind_annotate --inclusive=yes --threshold=95 --show-percs=no callgrind.out.N | head
  -50` (functions sorted by cost); `cg_annotate --show=Ir --threshold=0.5 cachegrind.out.N | head -40`;
  `ms_print massif.out.N | head -120`; DHAT JSON via `python3 -c`/`jq`: sort `pps` by `tb`/`tbk`, map `fs`
  through `ftbl` to print top 10 sites.
- Keep runs bounded: small input, `timeout`, `--toggle-collect`, `--instr-atstart=no`. On a macOS host use
  `~/dev/dev-setup/scripts/devbox.sh run valgrind ...`.
- Compare two builds: `valgrind --tool=cachegrind --cachegrind-out-file=a.out ./old` and `b.out ./new`, then
  `cg_annotate --diff a.out b.out | head -40`: the top lines are the functions that moved.
- CI gate: assert on the total from `valgrind --tool=callgrind --callgrind-out-file=cg.out`; parse `summary:` /
  `totals:` in the output file; tolerate ~0.1% for alignment-driven changes.

## Gotchas
- Without debug info you get function names but no per-line data. With inlined code, line-level numbers need
  `--read-inline-info=yes` (DWARF) and `-g`.
- Large binaries start slowly while debug info loads; `--demangle=no` and `--read-var-info=no` (default) help.
- Callgrind on recursive/event-driven code produces cycles and misleading inclusive numbers; use KCachegrind or
  the `--separate-*`/`--fn-skip` options above.
- `callgrind_annotate` cannot show `--dump-instr`/`--collect-jumps` data; KCachegrind (or `qcachegrind` on macOS
  via Homebrew) can.
- Valgrind forks into children with `--trace-children=yes`; outputs need `%p`. `fork` without exec duplicates
  counters.
- Self-modifying/JIT code needs `--smc-check`; for JIT runtimes expect results dominated by the runtime itself
  (not verified here).
- Instruction counts are not time; always confirm a win with hyperfine/perf before claiming speedup.

## Related
`perf` (real timings/counters, same call graphs but sampled), `heaptrack` (faster allocation profiler, no
instruction slowdown), `hyperfine` (end-to-end timing to confirm), `flamegraphs` (use KCachegrind's call graph
view for callgrind data), `bpf-tools` (memleak sampling in production).
