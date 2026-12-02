# Database query profiling: PostgreSQL, MySQL, SQLite
Per-engine tools for finding which queries cost time and why: plan inspection (EXPLAIN variants), per-statement aggregates (pg_stat_statements, MySQL performance_schema digests), slow-query plan capture (auto_explain), and I/O counters (pg_stat_io). SQLite has no server, so its tools are plan output and per-loop scan statistics in the CLI.

Checked against: PostgreSQL 19 docs ("Current", PG 19 released 2026-11-19; options marked "(19)" below appear only in that doc set), MySQL 8.4 Reference Manual, SQLite 3.54.0 (2026-04-09; this is the local `/usr/bin/sqlite3`, where `.help`, `.scanstats`, `.eqp` were run). psql and mysql are not installed here, so Postgres and MySQL claims come from docs only. Sources: https://www.postgresql.org/docs/current/{sql-explain,using-explain,pgstatstatements,auto-explain,monitoring-stats}.html, https://dev.mysql.com/doc/refman/8.4/en/{explain,performance-schema-statement-digests,performance-schema-statement-summary-tables}.html and sys schema statement_analysis page, https://www.sqlite.org/{eqp,cli}.html, https://www.sqlite.org/c3ref/stmt_scanstatus.html.

## How it works
- **Postgres EXPLAIN** shows the planner's chosen plan with estimated cost (arbitrary units, startup..total) and row estimates. `ANALYZE` also runs the statement and adds actual time, actual rows and loops per node.
- **pg_stat_statements** (extension, needs `shared_preload_libraries` and a restart) aggregates every normalized statement by `queryid` across all databases. Constants become `$1`. Query identifier computation must be on (`compute_query_id` auto/on).
- **auto_explain** (contrib module) logs the plan of any statement slower than a threshold, so you see the plan that actually ran in production with real parameters.
- **pg_stat_io** is a cluster-wide view of I/O per backend type, object and context; it explains buffer-cache and checkpoint behaviour, not individual queries.
- **MySQL** builds `EXPLAIN ANALYZE` on the iterator executor and prints a tree. `performance_schema.events_statements_summary_by_digest` aggregates normalized statements (SHA-256 digest per schema); `sys` views wrap it.
- **SQLite** EXPLAIN QUERY PLAN prints one record per loop (`SCAN` or `SEARCH`). Optional scan statistics (SQLITE_ENABLE_STMT_SCANSTATUS, enabled in this CLI build) add measured loop counts and rows.

## Use it for / not for
- Use for: a query that is slow in isolation (EXPLAIN), a workload where you do not know which query is slow (pg_stat_statements / digests), a slow query you cannot reproduce (auto_explain), a suspicion of cache or checkpoint pressure (pg_stat_io).
- Not for: application-level N+1 patterns that are each fast (aggregates will show it as high `calls`, but the cause is in code), lock waits (use pg_stat_activity / pg_locks; not covered here), network transfer cost (EXPLAIN SERIALIZE says it cannot measure it).
- EXPLAIN ANALYZE adds per-node timing overhead; docs warn it can be much slower than normal execution, worst for cheap nodes and slow clock reads. Use `TIMING OFF` when only row counts matter.

## Setup and permissions
- Postgres: `CREATE EXTENSION pg_stat_statements;` in each database where you want the view, after adding it to `shared_preload_libraries` and restarting. `pg_stat_statements.max` default 5000 (start-only); `.track` default `top` (`all` includes nested statements in functions); `.track_utility` default on; `.track_planning` default off and "may incur a noticeable performance penalty" with many concurrent identical statements; `.save` default on.
- auto_explain: `LOAD 'auto_explain'` needs superuser; preload via `session_preload_libraries` (or `shared_preload_libraries`). Default does nothing until `auto_explain.log_min_duration` is set (default -1; 0 logs everything). All its settings are superuser-only.
- `track_io_timing` must be on for any `*_time` columns (pg_stat_io, pg_stat_statements `shared_blk_read_time`, EXPLAIN BUFFERS I/O timings) to be non-zero.
- MySQL: statement digests need the `statements_digest` consumer and `max_digest_length` nonzero (0 disables digests). Table size via `performance_schema_digests_size` (startup).
- EXPLAIN ANALYZE on writes: wrap in `BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;` (Postgres docs). Side effects of the statement still happen otherwise.

## Core usage
```sql
-- Postgres: the useful default for a single query
EXPLAIN (ANALYZE, BUFFERS, SETTINGS, FORMAT TEXT) SELECT ...;
-- top total-time statements
SELECT queryid, calls, total_exec_time, mean_exec_time, stddev_exec_time, rows, left(query,80)
FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 20;
```
```sql
-- MySQL 8.4
EXPLAIN ANALYZE SELECT ...;
SELECT schema_name, digest_text, count_star, sum_timer_wait, quantile_95, sum_no_index_used
FROM performance_schema.events_statements_summary_by_digest ORDER BY sum_timer_wait DESC LIMIT 20;
```
```
sqlite> .eqp on          -- auto EXPLAIN QUERY PLAN before each statement
sqlite> .scanstats on    -- measured loops/rows appended to plan lines
sqlite> .timer on
```

## Lesser-known features

### Postgres EXPLAIN options (docs: all default FALSE unless noted)
- `SETTINGS`: lists planner-relevant GUCs that differ from built-in defaults, so a plan pasted from someone else shows `random_page_cost` etc.
- `BUFFERS`: on by default with `ANALYZE`. Reports shared/local/temp blocks hit, read, dirtied, written and I/O times (with `track_io_timing`). Upper nodes include their children. Without `ANALYZE`, reports buffer use during planning only. `Planning:` buffers line appears in output.
- `WAL`: records, full page images (fpi), bytes; ANALYZE only. Good for finding what makes a write statement expensive.
- `SERIALIZE [NONE|TEXT|BINARY]`: measures conversion of output to text/binary, including TOAST fetches, which normal EXPLAIN ANALYZE skips. Needs `ANALYZE`. It does not measure network transfer.
- `MEMORY`: planner memory use (planner structures and total with allocation overhead).
- `GENERIC_PLAN`: allows `$1` placeholders and shows the generic plan; cannot be combined with `ANALYZE`. Cast params (`$1::integer`) if types cannot be inferred.
- `IO` (19): prefetch queue distance/capacity and I/O request stats per scan node; ANALYZE only.
- `TIMING OFF`: keep row counts, drop per-node clock reads. Whole-statement time is still measured.
- `SUMMARY`: planning/execution time lines (default on with ANALYZE). `EXPLAIN EXECUTE` planning time includes plan cache fetch and any replanning.
- `VERBOSE` also prints the query identifier when computed; join it to pg_stat_statements `queryid`.
- `FORMAT JSON|YAML|XML` for tooling.
- `auto_explain.log_extension_options` (19) can pass options provided by other modules (docs name pg_plan_advice, pg_overexplain) into logged plans. Not exercised here.

### Postgres reading the plan
- `actual time` and `rows` are per-execution averages; multiply by `loops` for totals. Parallel workers also show up as loops, and `rows` can be fractional (e.g. `rows=3.33 loops=3`); the PG 19 docs show `rows=10.00` style output and `Index Searches: N` lines under index scans.
- `rows` in `EXPLAIN` is rows emitted by the node, not scanned. A `Filter:` on a scan means rows are read and then discarded; the plan shows it in the node, not the row count.
- Compare estimated vs actual rows first; the docs call that "usually most important". Cost units and ms are not comparable.
- `Buffers: shared hit=... read=...` per node tells cache vs disk; `written` counts evictions of previously dirtied blocks by this backend, `dirtied` counts newly modified blocks.

### pg_stat_statements
- Min/max/stddev: `min_exec_time`, `max_exec_time`, `stddev_exec_time` (and plan equivalents when `track_planning` on). `pg_stat_statements_reset(userid, dbid, queryid, minmax_only)` with `minmax_only => true` resets only the min/max, keeping totals.
- Reset by `queryid` only: `SELECT pg_stat_statements_reset(0,0,queryid)`. The function returns the reset timestamp; `stats_since` and `minmax_stats_since` columns tell you the window the counters cover.
- Planning and plan-cache columns: `plans`, `total_plan_time`, `generic_plan_calls`, `custom_plan_calls`; `parallel_workers_to_launch` vs `parallel_workers_launched` shows starved parallelism; `toplevel` separates top-level from nested statements; JIT columns (`jit_*_time`) show whether JIT cost is paid.
- Block and WAL accounting: `shared_blks_hit/read/dirtied/written`, `local_*`, `temp_blks_read/written` (spills), `wal_records`, `wal_fpi`, `wal_bytes`.
- Constants: queries differing only in constants share an entry; with many deallocations you may see constants un-normalized; raise `pg_stat_statements.max` and watch `pg_stat_statements_info` deallocation count. `IN (1,2,3...)` lists of different lengths are collapsed (docs show `IN ($1 /*, ... */)`).
- `pg_stat_statements(showtext := false)` omits query text for tooling that caches texts itself.

### auto_explain
- `log_analyze` turns on per-node timing for every statement, not just slow ones ("extremely negative impact"). Pair with `log_timing = off` to cut cost; or use `sample_rate` (<1) to explain a fraction per session (nested statements: all or none).
- `log_buffers`, `log_wal`, `log_io` (19), `log_settings`, `log_triggers`, `log_verbose`, `log_format` (text/xml/json/yaml), `log_level` (default LOG), `log_nested_statements` (off by default), `log_parameter_max_length` (-1 logs full parameter values; 0 none; N truncates).
- Logged plan includes `Query Text:`, so you get the real statement for a slow call that `pg_stat_statements` only shows normalized.

### pg_stat_io
- One row per (`backend_type`, `object` [relation, temp relation, wal], `context` [normal, init, vacuum, bulkread, bulkwrite]). Columns: reads/writes/extends with bytes and time, `hits`, `evictions`, `reuses`, `fsyncs`, `writebacks`.
- `bulkread`/`bulkwrite`/`vacuum` contexts use a small ring buffer outside shared buffers; `reuses` counts ring buffer reuse. Large sequential scans are counted under `bulkread`.
- Doc's tuning hints: high `evictions` suggests larger `shared_buffers`; many `fsyncs` or `writes` by client backends suggest shared buffers or checkpointer misconfiguration.
- It does not distinguish disk reads from OS page cache hits; combine with OS tools.

### MySQL
- `EXPLAIN ANALYZE` (8.4): SELECT, multi-table UPDATE/DELETE, TABLE statements only; always TREE format; `FORMAT=TRADITIONAL` and `FORMAT=JSON` raise error 1235. Shows per iterator: estimated cost and rows, time to first row, time to last row (ms), rows, loops; times are per-loop averages when loops > 1. Cannot be used with `FOR CONNECTION`; can be cancelled with `KILL QUERY` or Ctrl-C.
- `EXPLAIN FORMAT=TREE FOR SCHEMA s1 SELECT ...` (also `FOR DATABASE`) explains a statement as if run in another schema.
- `explain_format` system variable sets default format.
- events_statements_summary_by_digest columns beyond totals: `SUM_NO_INDEX_USED`, `SUM_NO_GOOD_INDEX_USED`, `SUM_ROWS_EXAMINED`, `SUM_CREATED_TMP_DISK_TABLES`, `FIRST_SEEN`, `LAST_SEEN`, `QUANTILE_95/99/999` (picoseconds, high estimates from histogram) and `QUERY_SAMPLE_TEXT/_SEEN/_TIMER_WAIT` (a real example statement with literals, up to 1024 bytes by default, `performance_schema_max_sql_text_length`). Digest hash computed from normalized text only to `max_digest_length` bytes; longer statements truncated may collide into one digest.
- sys schema views over these: `statement_analysis`, `statements_with_full_table_scans`, `statements_with_runtimes_in_95th_percentile`, `statements_with_sorting`, `statements_with_temp_tables`, `statements_with_errors_or_warnings`, `schema_unused_indexes`, `schema_redundant_indexes`, `schema_index_statistics`; each has an `x$` variant with raw picosecond values.

### SQLite
- Plan vocabulary: `SCAN t` full-table scan; `SEARCH t USING INDEX i (a=?)` subset by index; `COVERING INDEX` means table not touched; `USE TEMP B-TREE FOR ORDER BY|GROUP BY|DISTINCT` is a sort or hash the planner could not avoid with an index; `MULTI-INDEX OR`; `CO-ROUTINE` vs materialized subqueries; `CORRELATED SCALAR SUBQUERY` runs once per outer row. Nesting in the tree is nested-loop order (outer first).
- `.eqp on|full` prints the plan automatically before each statement; `full` adds bytecode (`.eqp trigger` also trigger bytecode). `.explain on|off|auto` formatting.
- `.scanstats on|off|est` (this build 3.54.0): appends measured loop and row counts to plan lines; `est` adds further columns. On this build a plan line shows trailing numbers, e.g. `SCAN t USING INDEX tb 1 1 5000 262K`. The column meaning is not documented on the CLI page I read; the underlying API gives per loop: NLOOP (times run), NVISIT (rows examined), EST (planner's average rows out per iteration), NCYCLE (documented only by name in the pages read), SELECTID/PARENTID (same ids as EXPLAIN QUERY PLAN columns). Library API `sqlite3_stmt_scanstatus_v2(..., SQLITE_SCANSTAT_COMPLEX)` needs the `SQLITE_ENABLE_STMT_SCANSTATUS` compile option. Intended use per the docs: compare predicted vs measured and re-run `ANALYZE` on discrepancy.
- `.expert` (experimental) proposes `CREATE INDEX` statements for the next query typed; `--verbose`; `--sample PERCENT` (default 0 = schema-only) gathers distribution stats over a sample of rows.
- `.stats on|stmt|vmstep` shows statement/VM-step statistics; `.timer on|off|once`; `.lint`, `.indexes`, `.fullschema` (also shows sqlite_stat tables).

## Reading the output
- Estimated vs actual row ratio drives most Postgres plan problems; the docs note `ANALYZE` (autovacuum normally does it) keeps the statistics the planner uses current.
- `Buffers: ... read=` high and `track_io_timing` times high: I/O bound. `temp read/written` non-zero: spills to disk.
- pg_stat_statements: sort by `total_exec_time` for system impact, by `mean_exec_time` and `stddev_exec_time` for latency, by `calls` for chatty patterns, by `shared_blks_read` for cache misses.
- MySQL digest: `SUM_NO_INDEX_USED` and rows examined vs rows sent flag scans; `QUANTILE_99` for tails.
- SQLite: a `SCAN` on a large table inside a nested loop, or `USE TEMP B-TREE`, is the usual suspect.

## Headless and agent use
- Everything is plain SQL or CLI text; use `FORMAT JSON` (Postgres) for machine reading. MySQL EXPLAIN ANALYZE has TREE text only.
- Reset counters before a measured run (`pg_stat_statements_reset()`; for MySQL, look up the reset procedure for your version, not checked here) so numbers cover only your test.
- Use a transaction with ROLLBACK for write statements.
- Do not enable auto_explain `log_analyze` globally on a production server without `sample_rate` or `log_timing=off`.

## Gotchas
- `EXPLAIN` without `ANALYZE` shows no actual numbers; `GENERIC_PLAN` can not be combined with `ANALYZE`.
- pg_stat_statements is per-server but the view is per-database after `CREATE EXTENSION`; statistics are lost on reset or (if `save` off) restart.
- A pg_stat_statements entry shows the text of the first query seen for that `queryid`.
- `pg_stat_io` timing columns stay zero without `track_io_timing`, and can be misleading if it was off for part of the window.
- Cache hit in Postgres statistics means shared buffers hit, not "no disk I/O"; the OS page cache is invisible.
- MySQL digests are truncated by `max_digest_length`; very long statements merge.
- SQLite `.scanstats` output format and column meaning can change between versions; check `.help scanstats` for yours.

## Related
- ../SKILL.md and ../method.md for the generic method; server.md for connection pool and I/O at the OS level.
- load-generators.md to reproduce the workload before profiling queries; continuous-profiling.md for CPU profiles of the app process.
