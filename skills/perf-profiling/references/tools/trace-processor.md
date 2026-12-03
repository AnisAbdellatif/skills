# trace_processor (Perfetto trace processor, PerfettoSQL)

`trace_processor` is Perfetto's SQL engine for traces: it parses Perfetto protobuf, Chrome JSON, ftrace/systrace text, simpleperf/perf.data, heap dumps, Android bugreports and more into SQLite tables, and ships a standard library (stdlib) of PerfettoSQL modules (Android startup, jank, binder, memory, power, CPU). Standalone binary (Linux/macOS/Windows), a Python API, a WASM build in ui.perfetto.dev (same engine and stdlib). Apache-2.0. Get it: `curl -LO https://get.perfetto.dev/trace_processor && chmod +x trace_processor` (self-updating wrapper) or `pip install perfetto`.

Checked against: Perfetto v59.1 docs and stdlib sources (Oct 2026) plus unreleased CHANGELOG entries; NOT executed locally (binary not installed), every flag below is from `docs/reference/trace-processor-cli.md` and the Python API docs. Sources: https://perfetto.dev/docs/analysis/trace-processor, /docs/reference/trace-processor-cli, /docs/analysis/perfetto-sql-syntax, /docs/analysis/stdlib-docs, /docs/analysis/trace-processor-python, /docs/analysis/batch-trace-processor, /docs/analysis/metrics, https://github.com/google/perfetto/tree/main/src/trace_processor/perfetto_sql/stdlib

## How it works
- Ingest: tokenize -> sort by timestamp (windowed; `--full-sort` forces a full sort for badly ordered traces) -> populate typed tables (`slice`, `thread_track`, `sched`, `thread_state`, `counter`, `args`, `stats`, heap/callstack tables, `actual_frame_timeline_slice`, `heap_graph_*`, `perf_sample`...). Everything is SQLite plus PerfettoSQL extensions; tables are columnar and queried lazily.
- Time units: ns (int64); `ts` = start, `dur` = duration (-1 = unfinished slice), `utid`/`upid` = trace-internal thread/process ids (not tid/pid!), `track_id` joins to tracks. Hierarchy: `slice.parent_id`, `depth`, `ancestor_slice(id)`, `descendant_slice(id)`.
- Stdlib modules are loaded lazily with `INCLUDE PERFETTO MODULE android.startup.startups;` (wildcards `android.*`, `*` work). Prelude (`slice`, `thread`, `process`, `thread_state`, `sched`...) is always available.
- Warm sessions: `trace_processor server ...` keeps the parsed DB in memory; queries and created tables persist across client calls.
- Metrics v1 (`--run-metrics`, `metrics` command, `.proto` metric descriptors) are legacy; the replacement is trace summaries / metrics v2 (`summarize --metrics-v2`).

## Use it for / not for
- For: every quantitative question on a Perfetto/Chrome/simpleperf trace; batch comparisons across many traces; CI regression checks on trace-derived numbers; converting to other formats.
- Not for: recording (perfetto-recording), live data, source-level profiles without a trace file.

## Setup and permissions
- Network access only for: downloading the self-updating wrapper, loading `http(s)://` or ui.perfetto.dev share-link traces (cached in `~/.cache/perfetto/`), and `--debuginfod` symbolisation. No special permissions.
- Python: `pip install perfetto`; `TraceProcessor(trace='t.pftrace', config=TraceProcessorConfig(bin_path=...))`. By default it downloads a matching binary; `fetch_latest_trace_processor=True` forces latest.
- Large traces: allow RAM several times the file size; `BatchTraceProcessor` needs about 2 * size * parallelism.

## Core usage
```
trace_processor query t.pftrace "SELECT count(*) FROM slice"                 # one-shot (v59 CLI)
trace_processor query -f q.sql t.pftrace                                       # SQL from file; -f - reads stdin
trace_processor t.pftrace                                                      # interactive shell, .help
trace_processor server unix --name tp1 --daemonize t.pftrace                    # warm session
trace_processor query --remote tp1 "SELECT ..."  ;  trace_processor server kill tp1
trace_processor export sqlite -o t.db t.pftrace                                # query later with sqlite3
```
Python:
```python
from perfetto.trace_processor import TraceProcessor
tp = TraceProcessor(trace='t.pftrace')
df = tp.query("INCLUDE PERFETTO MODULE android.startup.startups; SELECT * FROM android_startups").as_pandas_dataframe()
```

## Lesser-known features

### CLI commands and output control
- **Subcommands** — `query`, `interactive`, `server`, `summarize`, `export`, `convert`, `bundle`, `util`, `metrics` (legacy). Global flags: `--no-progress`, `--quiet`, `--full-sort`, `--no-ftrace-raw`, `--analyze-trace-proto-content`, `--crop-track-events`, `--dev`, `-m/--metatrace FILE` with `--metatrace-categories` (profile trace_processor itself).
- **Agent mode** — `query` auto-switches to compact markdown output and JSON errors on stderr when an agent env var is set (`AI_AGENT`, `AGENT`, `CLAUDECODE`, `CODEX_*`, `GEMINI_CLI`, cursor/copilot vars), stdout is not a TTY and no `--format` was given. Force with `--agent` / `--no-agent`. Errors: `{"error":..., "statement":..., "location":..., "traceback":..., "hint":...}`.
- **Format and truncation** — `--format csv|markdown`; markdown defaults `--max-rows 1000 --max-bytes 10000 --max-cell-width 500`, showing first and last 20 rows when cut (so you see tails). Raise limits deliberately, prefer `LIMIT`/aggregation.
- **`NO_COLOR` / `FORCE_COLOR`** control ANSI in interactive output. `--perf-file` writes timings of the run.
- **Remote traces** — the trace arg can be an `http(s)` URL or a ui.perfetto.dev share link; cached under `~/.cache/perfetto/`.

### Warm sessions and servers
- `server unix --name X --daemonize trace` (query with `query --remote X`), `server http --port 9001 --ip-address 127.0.0.1 --additional-cors-origins ORIGIN` (the UI can attach: "Use trace_processor_shell at localhost:9001"), `server stdio` (JSON-RPC framed on stdin/stdout for embedding).
- Idle timeout 30 min by default (`--idle-timeout`, `--idle-start`); `--path` sets the unix socket directory. Loading flags (`--add-sql-package`, `--full-sort`...) belong on the `server` command, not on `query --remote`.
- State persists: `CREATE PERFETTO TABLE hot AS ...` and `INCLUDE ...` made in one call are visible in the next. Materialise heavy joins once.

### Extending the stdlib and registering files
- `--add-sql-package PATH[@PKG]` loads your own PerfettoSQL modules as `PKG.*` (or `PATH` basename); `--override-sql-package` replaces a built-in one (patch a stdlib view without forking).
- `--metric-extension DISK@VIRTUAL` (v1 metrics), `--register-files-dir DIR` makes extra files available to the trace (e.g. proguard maps, symbol files).
- Symbolisation: `--debuginfod` with `--debuginfod-urls`, `--debuginfod-cache-path`, timeouts (needs `curl` and `llvm-symbolizer`).

### Symbolise/deobfuscate/merge offline
- **`bundle`** — package a trace plus symbols/proguard maps into one self-contained file: `trace_processor bundle --symbol-paths DIR --proguard-map [pkg=]map.txt t.pftrace out.tar`; `--no-auto-symbol-paths` and `--no-auto-proguard-maps` disable discovery (it scans env `PERFETTO_BINARY_PATH` and, for Gradle projects, `./app/build/intermediates/merged_native_libs`). `--verbose` shows what was found.
- **`util`** — `util symbolize`, `util deobfuscate` (apply proguard/R8 map to heap/java frames), `util decompress_packets` (zstd/deflate compressed traces), `util text_to_binary` (text proto to binary), `util merge -o merged.tar a b [--strict] [--manifest FILE]` (combine multiple traces onto one timeline; compare/diff in the same UI/DB).
- **`convert`** — `systrace`, `json` (Chrome), `ctrace`, `text`, `profile` (`--perf` -> pprof from callstack samples), `firefox` (Firefox profiler). `export perfetto|arrow_tar|sqlite -o FILE` re-emits the processed trace.

### PerfettoSQL extensions
- `CREATE PERFETTO TABLE|VIEW|FUNCTION|MACRO|INDEX`; `CREATE OR REPLACE PERFETTO INDEX` (speeds repeated joins on a column).
- `CREATE PERFETTO FUNCTION name(arg TYPE) RETURNS TABLE(col TYPE) AS ...` vs scalar `RETURNS INT`; macros take table/expr args: `CREATE PERFETTO MACRO m(t TableOrSubquery, c ColumnName) RETURNS TableOrSubquery AS ...`.
- `INTERVAL INTERSECTION OF (a, b)` and `SPAN_JOIN(a, b)` find overlap of intervals.
- Experimental pipe syntax: `PERFETTO PRAGMA pipelines = 1;` then `slice |> where dur > 1e6 |> aggregate count() group by name`. Experimental; do not rely on it in committed queries.
- `thread_slice` (stdlib) avoids hand-written `thread_track` joins.

### Stdlib modules worth knowing (all public names verified in source)
- **Startup** (`android.startup.*`): `android_startups`, `android_startup_opinionated_breakdown`, `android_startup_time_to_display`, `android_app_process_starts`.
- **Frames/jank** (`android.frames.*`, `android.input`): `android_frames`, `android_frames_layers`, `android_frames_choreographer_do_frame`, `android_frames_draw_frame`, `android_input_events`. `android.cujs.*` covers Critical User Journeys.
- **Locks/binder**: `android_monitor_contention`, `android_monitor_contention_chain`, `android_binder_txns` (client/server pairs, with thread state and latency).
- **GC/ANR/memory**: `android_garbage_collection_events`, `android_anrs`, `android_dmabuf_allocs`, `memory_rss_and_swap_per_process`, `android_oom_adj_intervals`, `android_freezer_events`; heap: `android_heap_profile_summary_tree`, `android_heap_graph_class_summary_tree`, `heap_graph_shortest_path_tree`, `android.memory.heap_graph.*`.
- **Power/CPU**: `android_battery_stats_*` (needs battery stats data source), `android_power_rails_counters`, `android_cpu_per_uid_track`, `android_wakeups`, `android_screen_state`, `wattson.*` (CPU power estimation from traces), `linux.cpu.*`, `linux.perf.*` (incl. ETM/SPE).
- **Generic**: `sched_with_thread_process`, `thread_slice`, `slices.flow`, `slices.self_dur`, `slices.hierarchy`, `slices.cpu_time` (CPU time per slice), `stacks.*`, `sched_state_to_human_readable_string(state)`, `export.to_firefox_profile`, `android_job_scheduler_events`.
- Find columns by reading the module source or `SELECT * FROM <view> LIMIT 1`; docs list them at /docs/analysis/stdlib-docs.

### Query recipes
- Data loss first: `SELECT name, idx, severity, source, value FROM stats WHERE value > 0 AND severity IN ('data_loss','error')`.
- Why was a thread blocked (needs `sched_blocked_reason` recorded):
```
SELECT blocked_function, sum(dur)/1e6 AS ms, count(*) FROM thread_state JOIN thread USING (utid) JOIN process USING (upid)
WHERE process.name = 'com.example.app' AND state = 'D' GROUP BY 1 ORDER BY 2 DESC LIMIT 20
```
- Jank frames from frame timeline: `SELECT layer_name, jank_type, count(*) FROM actual_frame_timeline_slice WHERE jank_type != 'None' GROUP BY 1,2`.
- Main-thread top slices of a process: join `thread_track` -> `thread` with `thread.tid = process.pid` and `ORDER BY dur DESC`.
- Heap profile flame-style: `SELECT * FROM android_heap_profile_summary_tree LIMIT 50` (module path: grep the stdlib source for the view name).

### Python and batch
- `.query()` returns rows convertible with `as_pandas_dataframe()`, `as_polars_dataframe()`, `as_arrow_table()` (PyCapsule); `tp.trace_summary(specs=...)`, `tp.export()`, metatrace helpers; `tp.metric([...])` is deprecated.
- `BatchTraceProcessor(traces, ...)` runs one query across many traces: `query`, `query_and_flatten` (adds trace metadata columns), `query_polars`, `execute(fn)`; trace URIs resolved by pluggable resolvers (file glob, ...). Memory about 2 * size * N.
- `TraceProcessorConfig(bin_path, verbose, add_sql_packages=[...], fetch_latest_trace_processor)` to pin a binary or add modules.

### Summaries (metrics v2)
- `trace_processor summarize --metrics-v2 all|id1,id2 [spec.textproto] --format text|binary [--metadata-query ID] [--post-query FILE] t.pftrace` runs declarative metric specs (SQL + dimensions) and emits one structured result: the CI-friendly path (stable output instead of ad-hoc SQL).
- Legacy: `trace_processor --run-metrics android_startup t.pftrace` (v1 proto metrics such as `android_startup`, `android_cpu`, `android_mem`) still works but is not where new work goes.

### Data model cheat sheet (core tables)
- `process(upid, pid, name, uid, start_ts, end_ts)`, `thread(utid, tid, name, upid, is_main_thread)`; `args` holds key/value extras (`arg_set_id`); `extract_arg(arg_set_id, 'debug.x')` reads one.
- `slice(id, ts, dur, name, track_id, depth, parent_id, category, arg_set_id)`; thread slices via `thread_track(utid)`; async via `process_track`. Slice `thread_dur` = CPU time when recorded.
- `sched(ts, dur, cpu, utid, end_state, priority)` is CPU scheduling; `thread_state(ts, dur, utid, state, cpu, blocked_function, waker_utid)` is per-thread state intervals.
- `counter(ts, value, track_id)` with `counter_track(name)` for rss, cpu freq, battery, memory counters; `perf_counter_track` for hardware counters in perf traces.
- Profiles: `stack_profile_mapping/frame/callsite/symbol`, `heap_profile_allocation`, `perf_sample`, `cpu_profile_stack_sample`; Java heap graph: `heap_graph_object/class/reference`.
- `metadata` (trace type, android build fingerprint, SDK), `trace_bounds`, `stats` (see data loss).

### Useful idioms
- Self time of slices: stdlib `slices.self_dur` (module `slices.self_dur`) beats manually subtracting children.
- Time in a state for the main thread of a package: join `thread_state` -> `thread` (`is_main_thread = 1` or `tid = pid`) -> `process`; group by `state`.
- Restrict to a window: filter `ts >= X AND ts + dur <= Y`, or use `INTERVAL INTERSECTION OF` for clipped overlap.
- Use `EXPLAIN QUERY PLAN` and `CREATE PERFETTO INDEX` when a self-join is slow; materialise with `CREATE PERFETTO TABLE` in a warm session.
- Trace-processor itself can be profiled: `-m FILE.pb --metatrace-categories ...`, open the metatrace in the UI.

## Reading the output
- `dur`/`ts` in ns; divide by 1e6 for ms. `dur = -1` means the slice never ended (trace cut): filter `dur > 0` or clamp to the trace end.
- `thread_state.state`: `R` runnable (waiting for CPU), `R+` preempted, `S` sleeping, `D` uninterruptible (I/O, binder), `Running`. Runnable time = CPU contention; D with `blocked_function` = kernel wait reason.
- `upid`/`utid` are not pids/tids; join `thread`/`process`. A pid can be reused: filter with `process.start_ts`.
- Multiple processes with the same name (app subprocesses, before/after restart) multiply sums; group by `upid`.
- Frame timeline `jank_type` can contain several comma-joined values.
- Heap profile `size` and `count` are scaled estimates for sampled allocations; `heap_graph` sizes are exact for Java reachable objects.
- Missing slices on a thread usually mean the atrace category was not enabled, not that the code did not run.

## Headless and agent use
- Prefer `query` with explicit columns and `LIMIT`; the default agent-mode truncation (10 KB, 1000 rows, 500-char cells) keeps context small. Ask for aggregates, not raw `slice` dumps.
- Pattern: start one warm server, ask many narrow questions, kill it:
```
trace_processor server unix --name tp --daemonize t.pftrace
trace_processor query --remote tp --format csv "SELECT name, count(*) c, sum(dur)/1e6 ms FROM slice GROUP BY name ORDER BY ms DESC LIMIT 15"
trace_processor server kill tp
```
- Errors are JSON on stderr in agent mode: read `hint` before retrying; fix the SQL once, do not loop.
- To compare A/B traces: run the same `.sql` via `-f` on both, diff CSVs; or `BatchTraceProcessor.query_and_flatten`.
- Parse failures of oddly ordered traces: add `--full-sort`. Huge traces: `--crop-track-events`, `--no-ftrace-raw` reduce memory.

## Gotchas
- Not executed locally here: confirm exact flags with `trace_processor --help` / `trace_processor query --help` for your wrapper version; older binaries predate the `query` subcommand and use the legacy `-q file.sql` style (not verified here).
- stdlib views change between versions; pin the binary in CI (`bin_path`) and guard with the stats check.
- The self-updating wrapper downloads on first run (offline CI fails); vendor the binary.
- `android_startups` and CUJ views depend on specific atrace/ftrace data; an empty view means the data source was missing, not that nothing happened.
- Pipe syntax and some newest modules are experimental and can change between releases.

- Shell dot-commands (e.g. `.help`) exist only in interactive mode; scripts should use `query`.
- Reusing a name for a table you created in a warm session errors; drop it or `server kill` and restart.
- Slice names from different apps can collide; always scope by `process.name`/`upid` before summing.
- A trace of a few GB is fine for `query` but slow for the UI; keep analysis in SQL.

## Related
- perfetto-recording: produce the traces (and the data sources these views need).
- android-benchmark: Macrobenchmark traces per iteration feed the same SQL.
- simpleperf: `trace_processor convert profile --perf` and `perf.data` import; use simpleperf for function-level CPU views.
- android-dumpsys: gfxinfo/meminfo numbers when a trace is overkill.
