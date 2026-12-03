# Load generators: oha, wrk/wrk2, k6, vegeta (and coordinated omission)
HTTP load generators differ mostly in one design choice: closed loop (N workers each wait for a response before sending again) or open loop (requests leave on a schedule regardless of responses). That choice decides whether your tail latency numbers are real. This file covers oha, wrk, wrk2, vegeta and k6 and the options in each that fix or expose that problem.

Checked against: oha v1.17.0, vegeta v12.13.0, k6 v2.4.0 (latest GitHub release tag), wrk and wrk2 READMEs (no tagged versions checked), as read Dec 2026. None of the four tools is installed on this machine, so no `--help` output was run; everything is from READMEs and docs. Sources: https://github.com/hatoo/oha, https://github.com/wg/wrk, https://github.com/giltene/wrk2, https://github.com/tsenart/vegeta, https://grafana.com/docs/k6/ (docs source: github.com/grafana/k6-docs, `docs/sources/k6/next`).

## How it works
- **Closed model**: a connection/VU sends, waits, sends again. If the server stalls for 1 s, the generator sends nothing for that second, so only one slow sample is recorded instead of the hundreds that real arrivals would have produced. k6 docs name this "coordinated omission" and say the SUT's response time then lowers your throughput (k6 `open-vs-closed`).
- **Open model**: iterations/requests start on a schedule independent of completions. k6 implements it in `constant-arrival-rate` and `ramping-arrival-rate`; wrk2 with `-R`; vegeta always (`-rate`); oha with `-q` plus `--latency-correction`.
- **wrk2** (wrk fork, Gil Tene): constant throughput total across all connections; latency is measured from the point in time a request was supposed to be sent, not when it was sent (README: "from the point in time where a request was supposed to be sent"). Recorded in an HdrHistogram. README warns accuracy is about +/- 1 ms because of OS sleep behaviour, and that it extends calibration to 10 s (wrk: 0.5 s), so runs shorter than 10-20 s are not useful.
- **wrk**: multithreaded, epoll/kqueue, LuaJIT scripting hooks. Closed loop. Good for max-throughput probing, not for latency percentiles under a target rate.
- **oha** (Rust, ratatui TUI by default): closed loop unless `-q` or `--burst-delay` is used.
- **vegeta** (Go): constant-rate attacker; results stream out as an encoded record stream that you pipe to `report`, `plot` or `encode`.
- **k6** (Go core, JS test scripts): VUs run JS iterations scheduled by an executor; metrics engine feeds thresholds, summaries and outputs.

## Use it for / not for
- Use for: finding the knee of the throughput/latency curve of a service you can run, regression gates in CI (k6 thresholds, vegeta reports), checking a fix lowered tail latency under a fixed arrival rate.
- Not for: browser-level performance (see lighthouse.md, devtools-performance-panel.md), finding where the server spends time (pair with a profiler from server.md), or anything where the generator saturates first. Always check the generator's own CPU.

## Setup and permissions
- oha: `cargo install oha`, brew, winget, or container `ghcr.io/hatoo/oha` (README). HTTP/3 needs the experimental `http3` cargo feature (README).
- wrk/wrk2: build from source with make (not verified here which platforms build cleanly; wrk2 README targets Linux/BSD/macOS style event loops).
- vegeta: Go binary or Go library `github.com/tsenart/vegeta/v12/lib`. The library is versioned separately from the CLI since lib/v9.0.0 (README).
- k6: single binary; also container `grafana/k6`. Extensions need a custom build (not covered).
- Raise limits on the generator host: file descriptors (`ulimit -n`) for high connection counts; vegeta's README tells you to raise open-file and process limits on each machine for distributed runs. wrk's README tips mention ephemeral port range and listen backlog as limits.

## Core usage
```sh
# oha: 50 conns, 200 qps open-loop, corrected latency, 30 s, JSON out
oha -c 50 -q 200 -z 30s --latency-correction --output-format json --no-tui http://localhost:8080/
# wrk: closed loop
wrk -t2 -c100 -d30s --latency http://localhost:8080/
# wrk2: constant 2000 rps total, 60 s so calibration is amortised
wrk -t2 -c100 -d60s -R2000 --latency http://localhost:8080/
# vegeta: constant rate, save, then report
echo "GET http://localhost:8080/" | vegeta attack -rate=500/s -duration=60s > r.bin
vegeta report r.bin
```
(The wrk2 binary is also called `wrk`, as in its README.)

## Lesser-known features

### Coordinated omission handling per tool
| Tool | Open loop? | How |
|---|---|---|
| wrk | no | closed loop |
| wrk2 | yes | `-R` total rate; latency from intended send time |
| oha | optional | `-q` (overall QPS) or `--burst-delay`; add `--latency-correction` |
| vegeta | yes | `-rate` |
| k6 | optional | `constant-arrival-rate` / `ramping-arrival-rate` executors |
- oha: `--latency-correction` only takes effect together with `-q` or `--burst-delay`; it measures latency from the scheduled time (README). Without a rate you get closed-loop numbers.
- vegeta `-rate=0` (or `infinity`) sends as fast as possible; combine with `-max-workers` to model a fixed set of users who each wait for a reply, i.e. a deliberate closed loop (docs). `-rate=0` with a huge `-max-workers` can exhaust the generator and crash it (docs).

### oha
- `--burst-delay` + `--burst-rate`: send N requests every interval instead of smooth pacing.
- `--rand-regex-url` generates URLs from a regex; `--urls-from-file`; `-Z` reads bodies from file lines (README).
- `--output-format text|json|csv|quiet`; `--db-url` writes each successful request into a sqlite database for ad hoc SQL; `--debug` performs one request and prints it.
- `--connect-to host:port` override (test a host without DNS changes), `--unix-socket`, `--http-version` 0.9 to 3, `-p` for HTTP/2 parallel requests per connection, `--stats-success-breakdown`, `--worker-threads`.
- `--no-tui` with no `-q` and no `--burst-delay` takes a faster code path (README).
- `-z` on HTTP/1 aborts in-flight requests at the deadline unless `-w` (wait for ongoing requests) is given, which otherwise counts as errors.
- Realistic user-like run suggested by the docs: `-c N -q QPS --latency-correction --disable-keepalive`.

### wrk Lua
- Phases: `setup(thread)`, `init(args)`, `delay()`, `request()`, `response(status, headers, body)`, `done(summary, latency, requests)`. Script args follow `--`.
- `wrk.format(method, path, headers, body)` builds requests; `thread:get/set/stop` share data between threads.
- If `response` is not defined after `init`, wrk skips parsing headers and body (faster); generate request strings once in `init` and return the cached string from `request()` for max speed (README scripting notes).
- `done` can print any percentile: `latency:percentile(99.0)`; `summary.errors` has `connect`, `read`, `write`, `status`, `timeout`.

### vegeta
- `report -type=hist[0,2ms,4ms,6ms]` text histogram with your own buckets (upper bound non-inclusive); `-type=hdrplot` writes a file for the HdrHistogram plotter; `-type=json` for machines; `--every 100ms` rewrites the report periodically (live view); `plot` writes an interactive HTML latency-over-time scatter.
- `encode --to csv|json|gob`; CSV has no header, 12 columns (timestamp ns, status, latency ns, bytes out/in, error, body b64, attack name, seq, method, URL, headers b64). Pipe through `jq` to drop the body then back to gob.
- `report` accepts many result files and sorts by timestamp: run on N machines each at rate/N, merge afterwards (docs, "Usage: Distributed attacks"). Alternative: `attack -prometheus-addr` exposes metrics.
- Many `attack` flags: `-lazy` (read targets stream lazily), `-targets` file in `http` or `json` format with per-target headers/body, `-connect-to`, `-resolvers`, `-dns-ttl`, `-session-tickets`, `-h2c`, `-max-connections`, `-name` (tag a run, shows in CSV), `-max-body`. Global `-cpus`, `-profile` (profile vegeta itself).
- `-workers` is the initial pool; vegeta grows it up to `-max-workers` to sustain the rate.

### k6 arrival-rate executors
- `constant-arrival-rate` needs `duration`, `rate`, `preAllocatedVUs`; optional `timeUnit` (default 1s), `maxVUs` (default = preAllocated). `ramping-arrival-rate` takes `stages`, `startRate` (default 0), `timeUnit` fixed for the whole scenario.
- Do not `sleep()` at the end of an iteration; the executor paces it.
- Iterations start fractionally spaced (rate 10/s = one per ~100 ms), not in bursts.
- If no VU is free, k6 emits `dropped_iterations` and the offered load silently falls below target. Treat it as a result: it can be put in a threshold as an error budget (docs, "Dropped iterations"). Dropped early = too few VUs; dropped later = SUT slowing down.
- Sizing rule from the docs: `preAllocatedVUs = median_iteration_duration * rate + variance cushion`. `maxVUs` allocates VUs mid-test, which costs CPU/memory and "can overload the load generator and skew results"; docs recommend pre-allocating instead.
- `discardResponseBodies: true` cuts memory when you do not read bodies.

### k6 thresholds
- Syntax `<aggregation> <operator> <value>`. Counter: `count`, `rate`; Gauge: `value`; Rate: `rate`; Trend: `avg`, `min`, `max`, `med`, `p(N)` with N in 0..100 (e.g. `p(99.99)`); out-of-range N fails parsing.
- Sub-metric by tag: `'http_req_duration{type:API}': ['p(95)<500']`, `'group_duration{group:::name}': [...]`.
- Long form aborts early: `{ threshold: 'p(99)<10', abortOnFail: true, delayAbortEval: '10s' }`. In k6 cloud, thresholds are evaluated every 60 s so abort can lag up to 60 s.
- Repeating the same key in the `thresholds` object silently drops all but the last; use an array of expressions.
- Failed threshold = non-zero exit code. `checks` alone never change the exit status; add `checks: ['rate>0.9']` as a threshold.
- With `--scenario` selection, k6 drops thresholds tagged for excluded scenarios and logs a warning. `--no-thresholds` disables them.

### k6 output and summaries
- `handleSummary(data)` returns a map `{stdout|stderr|<file path>: string|ArrayBuffer}`; defining it suppresses the default summary (re-add with `textSummary` from jslib `k6-summary`; `jUnit` also there). File outputs overwrite existing files.
- `--summary-mode compact|full|disabled`; `disabled` also disables `handleSummary` and `--summary-export`. `--summary-export` is not deprecated but discouraged in favour of `handleSummary`.
- `--summary-trend-stats="avg,min,med,max,p(90),p(99.9),p(99.99),count"` to get the tail in the summary (default stops at p(95)).
- Streaming outputs via `--out`: `json=file.json` (`.gz` suffix gzips; line-per-record `Metric` / `Point`, times in ms, tail with `tail -f`, filter with `jq`), `csv`, `opentelemetry` (env `K6_OTEL_*`: exporter protocol `grpc` default or `http/protobuf`, `K6_OTEL_METRIC_PREFIX`, `K6_OTEL_EXPORT_INTERVAL` default 10s; Trend -> histogram, Rate -> counter with `condition` attribute `zero`/`nonzero`), `experimental-prometheus-rw` (see below).
- Prometheus remote write: `K6_PROMETHEUS_RW_SERVER_URL` (default `http://localhost:9090/api/v1/write`), `K6_PROMETHEUS_RW_PUSH_INTERVAL` default 5s. Trends become counters/gauges via `K6_PROMETHEUS_RW_TREND_STATS` (e.g. `p(90),p(95),max`) by default, or native histograms with `K6_PROMETHEUS_RW_TREND_AS_NATIVE_HISTOGRAM=true` for real percentile math in Prometheus.
- Other relevant options: `--no-connection-reuse` (disable keep-alive; DNS is only resolved on new connections, so combine with the `dns` option to exercise DNS), `hosts` (override DNS like /etc/hosts), `--tag k=v` on the run.

## Reading the output
- wrk2 `--latency` prints "Recorded Latency" (HdrHistogram) and, also wrk2's internal "uncorrected" distributions (labeled CO) when you look at the README example; compare them: a big gap means the server stalled and coordinated omission would have hidden it.
- vegeta text report: `Requests [total, rate, throughput]` (rate sustained during the attack, throughput of successful requests over the total period), `Duration [total, attack, wait]` (wait = time waiting for the last response), `Latencies [min, mean, 50, 95, 99, max]` (docs also describe a 90th percentile; the sample output omits it), `Success [ratio]`, `Status Codes`. If `rate` is far below what you asked, the generator was the bottleneck.
- k6: iterations vs `dropped_iterations`; `http_req_duration{expected_response:true}` excludes failed responses so errors that return fast do not flatter latency; `http_req_failed` is a Rate.
- oha JSON includes latency percentiles and a status code distribution; use `--stats-success-breakdown` for per-success detail.
- Always compare offered rate against achieved rate before reading any percentile.

## Headless and agent use
- All five run non-interactively. oha: `--no-tui --output-format json`. k6: `--quiet`/`-q`, thresholds for pass/fail via exit code, `--summary-export` or `handleSummary` for a JSON file. vegeta: stdout is a binary stream, so always redirect to a file or pipe to `report`. wrk: text only (parse with a `done()` Lua function printing JSON).
- Run the generator on a different host or at least pin its CPUs away from the target; check generator CPU during the run.

## Gotchas
- Throughput from a closed-loop run at fixed connection count is not an arrival rate; do not report it as "handles N rps".
- wrk2 runs under ~10-20 s give meaningless calibration.
- oha `-q` is the overall rate, not per connection; `--latency-correction` without `-q`/`--burst-delay` does nothing.
- vegeta with too low `-max-workers` throttles itself and quietly delivers less than `-rate`.
- k6 arrival-rate with too few `preAllocatedVUs` quietly delivers less than `rate`; read `dropped_iterations`.
- k6 default JS iteration includes your script's own overhead (JSON parsing, checks), which uses generator CPU.
- Duplicate threshold keys: silently ignored.

## Related
- ../SKILL.md, ../method.md for the generic method; server.md for pairing a load run with a profiler.
- db-query-profiling.md and continuous-profiling.md for finding the cause once a load run shows a regression.
