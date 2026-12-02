# memray
Bloomberg's memory profiler for Python (C++ extension, Apache-2.0, Linux and macOS only, Python 3.9+; wheels for Linux i686/x86-64/aarch64 and macOS). Install: `python3 -m pip install memray`. Tracks Python allocations, native C/C++ allocations (numpy, pandas, extensions), and the interpreter itself. CLI plus a Python API, Jupyter magic, and the `pytest-memray` plugin.
Checked against: memray v1.21.0 (Nov 2026), pytest-memray main. Sources: https://github.com/bloomberg/memray (README, docs/*.rst: run, attach, flamegraph, transform, stats, native_mode, performance, python_allocators, temporary_allocations, live; src/memray/commands/_parse_args.py, src/memray/_memray.pyi/.pyx), https://github.com/bloomberg/pytest-memray (src/pytest_memray/plugin.py, docs/usage.rst). memray was not installed locally; flags come from the argparse source of main.

## How it works
- Interposes on the system allocator (`malloc/calloc/realloc/free/mmap/munmap/posix_memalign/...`) via dynamic-linker symbol patching, so it records every call with size, address, thread and stack. Deallocations are recorded too, so it can compute the heap high-water mark and leaks exactly (not sampled).
- Python stacks: a `sys.setprofile`-style hook in C++ records Python call/return so each allocation maps to a Python stack. `--native` additionally unwinds native frames (libunwind) and merges them ("hybrid" stack).
- Symbolication of native frames is delayed until a report is generated (cheaper at runtime): reports must be built on the same machine with the same interpreter and shared libraries. DWARF gives file, line and inlined frames; symbol table only gives function names (`<unknown>`, line 0 without DWARF; check with `readelf -S $(which python) | grep debug`).
- Capture file (`.bin`): allocation records written through a memory-mapped file (fast, survives crashes/OOM kills; lz4-compressed on exit by default) plus periodic RSS/heap samples (`memory_interval_ms`, default 10).
- Overhead comes from the profile hook (per Python call) and per-allocation recording. `--trace-python-allocators` (pymalloc objects) multiplies the allocation rate recorded, so it is the most expensive option; `--native` adds unwinding cost. Typical: modest, but allocation-heavy programs slow noticeably. Never compare timings of tracked and untracked runs.
- Sees: malloc-level heap (not individual small objects, unless `--trace-python-allocators`), mmap, thread attribution, RSS vs heap timeline. Cannot see: GPU memory, memory in other processes, pymalloc arena internals without the flag.

## Use it for / not for
- For: peak-memory attribution (who owns the high-water mark), leak hunting, allocation churn (temporary allocations), native-extension memory, memory regression tests in pytest, memory growth in a running process (`attach`/`live`).
- Not for: CPU time (py-spy, scalene), cheap always-on production monitoring (use attach only on dev machines), non-CPython runtimes.

## Setup and permissions
- Install into the same environment as the target (required for `attach`, which runs `import memray` in the target).
- `attach`: Python 3.14+ target uses `sys.remote_exec` by default (same major.minor as memray's interpreter); otherwise gdb or lldb must be installed. Needs root/CAP_SYS_PTRACE for other users' processes; Linux Yama may block even own processes (`/proc/sys/kernel/yama/ptrace_scope` = 0; ask before changing). Docker: `--cap-add=SYS_PTRACE`. macOS may prompt for credentials.
- Filesystems without shared writable mmap or `posix_fallocate`: use `memray run --buffered-file-io` (slower, less crash-safe).

## Core usage
- `memray run -o out.bin script.py [args]` / `memray run -m pkg.mod`/`-c "code"`: capture (`-f` overwrite; default name `memray-<script>.<pid>.bin`). Also callable as `python -m memray run`.
- `memray flamegraph out.bin`: HTML flame graph of peak memory (`--leaks` for unfreed memory, `--temporal` for time-range selection).
- `memray summary out.bin` / `memray tree out.bin`: terminal tables/tree of the heaviest functions at peak.
- `memray stats out.bin` (or `--json`): totals, size histogram, allocator mix, top allocators by size and by count.
- `memray run --live script.py` or `memray attach PID`: live TUI.
- `memray transform csv|gprof2dot|speedscope out.bin`: export for other tools.

## Lesser-known features
### Choosing the right view
- Peak vs leaks: default reports show allocations alive at the heap high-water mark. `--leaks` (flamegraph, table, transform; exclusive with the temporary options) shows what was never freed when tracking ended. Leaks need `--trace-python-allocators` to see small Python objects. A leak report is only meaningful if tracking covers the whole lifetime of the thing that should be freed (wrap a function call with the Tracker API, not the whole process).
- Temporary allocations: `--temporary-allocation-threshold=N` (or `--temporary-allocations` = N=1) shows allocations freed after at most N other allocations: pure churn (list growth, repeated string building, numpy temporaries). N=0 means freed immediately. Requires the default full capture format (not `--aggregate`).
- `flamegraph --temporal`: dynamic flame graph with a memory-over-time chart; select a time range and see what was allocated (or leaked with `--leaks`) in it. Larger HTML; needs a full capture.
- `--inverted`: inverted flame graph, aggregates by leaf function so "who allocates the most in total" is the widest bar regardless of caller.
- `--split-threads` (flamegraph, table): do not merge threads; the HTML gets a "Filter Thread" dropdown. `csv` transform never merges threads and has `tid`/`thread_name` columns.
- "Hide Irrelevant Frames" checkbox (on by default) hides interpreter/Memray internal frames; their memory still counts in parents. Works best when DWARF is available.

### Capture options (`memray run`)
- `--native`: native frames in all reports (native frames shown in a different color; inlined functions and macros resolved with DWARF).
- `--trace-python-allocators`: also record pymalloc small-object allocations (<=512 bytes), shows individual objects; needed for leak checks of Python objects; slow.
- `--follow-fork`: continue tracking in forked children (multiprocessing, gunicorn, Celery prefork); one output file per child, named after the parent's with the child pid. File output only (incompatible with `--live`, `--live-remote`).
- `--aggregate`: write only per-location aggregates (peak/leaked counts and bytes): much smaller files, works with flamegraph/table/tree/summary, but no temporary allocations, no `--temporal`, no `stats`, no live; a process killed by the OOM killer leaves nothing usable.
- `--no-compress` (lz4 is the default, `--compress-on-exit`), `-q/--quiet`, `-c`/`-m` to run a string or module.
- `--live-remote [--live-port N]`: tracked process waits for a client; connect with `memray live PORT` from another shell. `memray live PORT -o file.bin` captures remote allocations to a file instead of a TUI.

### Attaching to a running process
- `memray attach PID` opens the live TUI; `memray attach -o out.bin PID` keeps recording to the file after attach returns; `--duration SECS` records in the background for that long; `memray detach PID` stops. `--method auto|sys.remote_exec|gdb|lldb` forces the injection method (e.g. gdb for a target on a different Python version); `-v` prints the debugger session. Injection can crash or deadlock the target (docs say dev machines only) and a Python <=3.12 process that never imported `threading` gets a wrong main-thread name.

### Live TUI
- Sort: `t` total, `o` own, `a` allocation count; `m` toggles thread merging, then `<`/`>` switch threads. Works over `run --live`, `run --live-remote` + `memray live`, and `attach`.

### Exports and analysis
- `transform csv`: columns `allocator,num_allocations,size,tid,thread_name,stack_trace` (frames `|`-separated, innermost first, each `func;file;line`) for the high-water-mark. Load into pandas.
- `transform speedscope` and `gprof2dot` (JSON; pipe to `gprof2dot -f json | dot -Tpng`). Output `memray-<format>-<name>.<suffix>`, override with `-o`.
- `memray stats --json -o s.json -f out.bin`: includes `total_num_allocations`, `total_bytes_allocated`, `allocation_size_histogram` (bins `min_bytes,max_bytes,count`), plus per-top-allocator lists and process metadata. New fields may be added.
- `memray parse out.bin`: dump raw records for debugging a capture.
- `--confidential-files all|none|default` (flamegraph): controls source lines embedded in the HTML. Use `all` before sharing a report.
- `--no-web` (flamegraph/table): use local assets instead of the CDN (air-gapped viewing).
- `memray table --max-memory-records N`; `memray tree -b N` (biggest allocations, default 200); `memray summary -s COL -r ROWS` (sort column, max rows); `memray stats -n N` (top N). `tree` and `summary` accept the temporary-allocation options but not `--leaks`. Check `--help` per subcommand.

### Python API and notebooks
- `with memray.Tracker("out.bin", native_traces=False, memory_interval_ms=10, follow_fork=False, trace_python_allocators=False, file_format=memray.FileFormat.ALL_ALLOCATIONS|AGGREGATED_ALLOCATIONS): ...` tracks just the block (also `destination=SocketDestination(...)`). Use it to exclude startup/import noise and to track one request/test.
- `track_object_lifetimes=True` (Python 3.13.3+ only) records which objects stay alive; basis of pytest-memray's `limit_leaked_objects`.
- `memray.FileReader(path)`: `get_high_watermark_allocation_records()`, `get_leaked_allocation_records()`, `get_temporary_allocation_records(threshold=...)`, `get_temporal_*` variants, `get_memory_snapshots()` (RSS/heap over time): script your own queries without HTML.
- Jupyter: `%load_ext memray`, then `%%memray_flamegraph --trace-python-allocators --leaks` in a cell (writes the HTML in the current directory).

### pytest-memray
- `pytest --memray tests/`: per-test table plus "most allocations" summary. Flags: `--most-allocations N` (0 = all), `--stacks N`, `--native`, `--trace-python-allocators`, `--memray-bin-path DIR`, `--memray-bin-prefix`, `--hide-memray-summary`, `--fail-on-increase`. Same options as ini keys (`memray`, `stacks`, `native`, `trace_python_allocators`, `fail_on_increase`, `most_allocations`).
- Markers: `@pytest.mark.limit_memory("24 MB", current_thread_only=False)` fails on peak above limit; `@pytest.mark.limit_leaks("5 MB", filter_fn=..., current_thread_only=...)` fails on leaks per call stack (needs Python allocator tracing + native frames, so slow; interpreter caches and pytest logging show up as false "leaks", use `filter_fn`); `limit_leaked_objects` (needs track_object_lifetimes). Markers are not enforced unless `--memray` is passed. `--memray-bin-path` keeps the `.bin` files for CLI follow-up.

## Reading the output
- Flame graph width = bytes live at the high-water mark (or leaked bytes with `--leaks`), not total allocated. `stats` "total allocated" counts all allocations ever made. A function can be huge in `stats` yet absent from the peak flame graph if it frees quickly (that is a temporary-allocation case).
- RSS above heap = fragmentation, mmap'd files, allocator caching, shared pages. Heap that stays flat while RSS grows = not Python allocations (arena fragmentation, native libs bypassing malloc interposition).
- `table`/`summary` columns: Total (function + callees), Own (function only), Allocations.
- `<unknown>` file/line 0 in native frames = no debug info or report built on a different machine.

## Headless and agent use
```
memray run -fo m.bin script.py
memray stats --json -f -o m.json m.bin && jq '{total_num_allocations,total_bytes_allocated}' m.json
memray summary m.bin -n 15            # terminal table, no HTML
memray transform csv -o m.csv m.bin   # one row per peak call stack, sort by size
python - <<'P'
import memray
r=memray.FileReader("m.bin")
for a in sorted(r.get_high_watermark_allocation_records(),key=lambda a:-a.size)[:10]:
    print(a.size,a.n_allocations,a.thread_name,a.stack_trace()[:3])
P
```
- Never open the HTML; use summary/tree/stats/csv or FileReader. Use `--no-web` HTML only when a human will open it.

## Gotchas
- Report on the same machine where the capture ran when using `--native`.
- `memray run` only runs valid Python files/modules/strings; it cannot wrap a non-Python command. For a framework entry point use `-m`.
- `--aggregate` captures are not recoverable after a crash/OOM kill; the default format usually is.
- `memray attach` injects code; install the same memray version in the target's environment.
- Comparing across runs: sizes vary with allocator caching; compare peak/leak counts from the same flags only.

## Related
py-spy (CPU), scalene (CPU + memory per line, lower fidelity), tracemalloc (stdlib, in-process, Python-only, slower), heaptrack/valgrind massif (native programs, see ../native.md).
