# Servers: load, databases, continuous profiling

Deep dives (`tools/<slug>.md`): `load-generators`, `db-query-profiling`, `continuous-profiling`.

**Only load-test targets you own and are allowed to stress** (local, dedicated staging). Never production or shared services without explicit permission: a load test is indistinguishable from a DoS.

## Load generators
Report throughput and latency percentiles (p50, p95, p99, max) at a stated concurrency or arrival rate, plus error rate. Mean latency alone hides the tail.
- **oha**: `oha -z 30s -c 50 http://localhost:8080/api` (TUI, histogram, JSON with `--output-format json`).
- **wrk / wrk2**: `wrk -t4 -c64 -d30s --latency URL`; wrk2 `-R 2000` holds a constant rate and avoids coordinated omission (closed-loop tools under-report tail latency when the server stalls).
- **k6**: scripted scenarios in JS, thresholds as pass/fail gates (`k6 run script.js`). **vegeta**: constant-rate attacks, `vegeta attack -rate=500 -duration=30s | vegeta report`.
- Warm up first, run long enough to cover GC cycles and cache churn, generate load from a different machine or cores than the server, and watch the server's CPU, memory and connection counts during the run.
- Profile the server *while under load* (perf/samply/async-profiler/pprof/py-spy per native.md) — idle profiles show nothing useful.

## Databases
- **PostgreSQL:** `EXPLAIN (ANALYZE, BUFFERS) <query>`: compare estimated vs actual rows (bad estimates → stale stats, `ANALYZE`), seq scans on big tables, nested loops over many rows, sorts spilling to disk. `pg_stat_statements` ranks queries by total time — fix the top of that list, not the slowest single query. `auto_explain` logs plans of slow queries.
- **MySQL:** `EXPLAIN ANALYZE`, slow query log, `performance_schema`.
- **SQLite:** `EXPLAIN QUERY PLAN`, `.timer on` in the CLI; WAL mode and batching writes in transactions are the usual big wins.
- **N+1 queries:** count queries per request (ORM query logging, APM spans). A request that issues one query per row is the most common server slowness.
- Connection pools: pool size vs DB `max_connections`, time spent waiting for a connection.

## Continuous profiling and tracing (production-safe)
- **Grafana Pyroscope** / **Parca**: always-on low-overhead sampling (eBPF or SDK) with flamegraphs over time; compare a slow period against a normal one with a diff view. Pyroscope SDKs cover Go, Java, Python, Ruby, .NET, Rust, Node; the eBPF agent covers native code without changes.
- **OpenTelemetry tracing** (Jaeger, Tempo, vendor APM): per-request spans across services; find which hop owns the latency before profiling a process.
- **Metrics:** RED (rate, errors, duration) per endpoint and USE (utilization, saturation, errors) per resource; saturation (queue length, run queue, connection waits) explains tail latency that CPU% doesn't.

## Linux host checks
`vmstat 1`, `iostat -xz 1`, `mpstat -P ALL 1`, `pidstat 1`, `sar -n DEV 1`, `free -m`, `dmesg | tail` (OOM kills, throttling): Brendan Gregg's 60-second checklist to tell CPU, memory, disk and network saturation apart before choosing a profiler.
