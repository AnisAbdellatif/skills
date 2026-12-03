# tokio-console (+ console-subscriber, tokio-metrics)
Live diagnostics for async Rust, "top for tasks". Three parts: `console-subscriber` (a `tracing-subscriber` Layer in your app that aggregates Tokio's runtime `tracing` events and serves them over gRPC, default `127.0.0.1:6669`), `console-api` (protobuf wire format), and the `tokio-console` terminal UI (TUI) client. MIT. Install the client: `cargo install --locked tokio-console`. For non-interactive numbers use the sibling crate `tokio-metrics` (task and runtime counters). Only Tokio emits the needed instrumentation (Tokio 1.7+, custom runtimes possible).
Checked against: tokio-console 0.1.14, console-subscriber 0.5.0 (both Oct 2025), tokio-metrics 0.5.2, tokio 1.54.1 (crates.io, Dec 2026). Sources: https://github.com/tokio-rs/console (README.md, console-subscriber/README.md, console-subscriber/src/{builder,lib,record}.rs, tokio-console/src/{config,view/*}.rs), https://github.com/tokio-rs/tokio-metrics (README.md). Not installed locally; flags come from the repo's README help output and source.

## How it works
- Tokio, built with `--cfg tokio_unstable` and its `tracing` feature, emits spans/events (targets `tokio` and `runtime`, TRACE level) for task spawn, poll start/end, wake, drop, and for resources (`tokio::time` sleeps/intervals, `tokio::sync` mutex/rwlock/semaphore/channels) and async ops.
- `ConsoleLayer` receives those events through a bounded channel (event buffer 100 Ki events; excess events are dropped), an aggregator task folds them into per-task/resource stats (poll count, poll-time histogram, scheduled-time histogram, waker clones/drops/wakes, self-wakes), and publishes deltas to each subscribed client every `publish_interval` (1 s). Completed data is kept for `retention` (1 h) then discarded. Per-client buffer is 4 Ki updates; a client that does not read may be disconnected.
- Overhead: instrumentation is nontrivial (every poll emits events; histograms use memory per task; higher histogram maxima cost more). Use it in dev/staging or a short production window, not as always-on telemetry. The console's own subscriber thread events are excluded by default (`enable_self_trace(true)` includes them).
- Sees: per-task poll time, scheduled (wake-to-poll) time, idle time, waker behavior, who holds which sync resource, tasks that never yield or block the executor. Cannot see: CPU hotspots inside a poll (use perf/samply/flamegraph), non-Tokio tasks, memory, and anything on runtimes without the instrumentation.

## Use it for / not for
- For: "latency high but CPU low", blocked executor (long poll times), lost wakers (tasks dropped without being woken), tasks stuck idle forever, lock/semaphore contention, self-wake busy loops, oversized futures (stack size, auto-boxing).
- Not for: CPU profiling, precise latency percentiles over days (tokio-metrics/metrics exporters), throughput benchmarks.

## Setup and permissions
```toml
# Cargo.toml
console-subscriber = "0.5"
tokio = { version = "1", features = ["full", "tracing"] }
```
```toml
# .cargo/config.toml at workspace/crate root (not in a subdirectory: cargo ignores child dirs)
[build]
rustflags = ["--cfg", "tokio_unstable"]
```
```rust
console_subscriber::init();      // first line of main
```
- Flipping `tokio_unstable` on/off forces full rebuilds. Missing the cfg = console shows nothing.
- If you build your own subscriber: `console_subscriber::spawn()` returns a Layer to combine with `tracing_subscriber::registry().with(console_layer).with(fmt::layer())`. Your `EnvFilter` must include `tokio=trace,runtime=trace` (automatic with `init()`/Builder). No compile-time `tracing` level-filter features (`max_level_*`) may be set.
- Custom runtimes that emit compatible events: set cfg `console_without_tokio_unstable` instead of `tokio_unstable`.
- Network: binds loopback only by default; expose deliberately (`TOKIO_CONSOLE_BIND=0.0.0.0:6669`) and treat it as unauthenticated debug access.

## Core usage
- `tokio-console`: connect to `http://127.0.0.1:6669`.
- `tokio-console http://host:5555` (or `host:5555`, DNS ok): remote target. Unix: `file://localhost/path/to/socket`; `vsock://2:6669` when built with the `vsock` feature.
- `TOKIO_CONSOLE_BIND=127.0.0.1:6669 TOKIO_CONSOLE_RETENTION=... ./app`: configure the app side.
- `tokio-console --retain-for none` (default `6s`): keep completed tasks/dropped resources visible.
- `tokio-console -A all` / `-W self-wakes,lost-waker`: lint allow/warn lists.
- `tokio-console gen-config > console.toml`: write a config file from defaults plus given flags.

## Lesser-known features
### TUI
- Views: `t` tasks, `r` resources (sync/time resources), `enter` details of the selected row, `esc` back. Table keys: left/right or `h`/`l` choose sort column, `i` invert sort, up/down or `k`/`j` scroll, `gg`/`G` top/bottom, `space` toggle pause (freeze the display), `q` quit. The help line at the bottom lists the active controls.
- Task detail view shows poll-time and scheduled-time histograms with percentiles, wakers (clones, drops, wakes, self-wakes), and the task's location, fields and spawn target.
- Mini histograms in the table (poll times) make outliers visible without opening a row; sort by `Busy`, `Sched`, `Idle`, `Polls` columns to find the worst task.

### Lints (warnings column)
- `self-wakes` (task wakes itself > threshold, default 50% of wakes; a busy-yield loop), `lost-waker` (task dropped without being woken: deadlock/forgotten waker), `never-yielded` (task polled but never returned Pending: it hogs a worker), `auto-boxed-future` and `large-future` (future size; need tokio >= 1.41). Control with `-W/--warn` and `-A/--allow` (`-A all`).
- Name tasks to be findable: `tokio::task::Builder::new().name("db-writer").spawn(...)` (needs tokio_unstable; Builder APIs from 1.21). Tasks otherwise show spawn location and fields.

### Subscriber configuration
- Env vars (via `init()`/`spawn()`/`with_default_env()`): `TOKIO_CONSOLE_BIND` (HOST:PORT, default 127.0.0.1:6669), `TOKIO_CONSOLE_RETENTION` (default 3600 s), `TOKIO_CONSOLE_PUBLISH_INTERVAL` (default 1000 ms), `TOKIO_CONSOLE_RECORD_PATH` (write a recording of all events to a file), `TOKIO_CONSOLE_BUFFER_CAPACITY` (event buffer).
- Builder: `ConsoleLayer::builder().retention(Duration).server_addr(([127,0,0,1], 5555)).publish_interval(..).event_buffer_capacity(n).client_buffer_capacity(n).poll_duration_histogram_max(d).scheduled_duration_histogram_max(d).recording_path(p).enable_self_trace(bool).enable_grpc_web(bool).filter_env_var("MY_LOG").init()`. Increase the histogram max (default 1 s) if you expect longer polls; costs per-task memory. `filter_env_var` changes which env var controls stdout log filtering (default `RUST_LOG`); it does not affect what the console records.
- Dropped events: if you see gaps, raise `event_buffer_capacity` or shorten `publish_interval`; a huge task count with 1 h retention grows memory, lower `TOKIO_CONSOLE_RETENTION`.
- Features of `console-subscriber`: `env-filter` (default), `parking_lot`, `grpc-web` (serve gRPC-Web for browser clients, mind browser-blocked port 6669), `vsock`.
- `.build()` returns `(ConsoleLayer, Server)` so you can run the server yourself (e.g. `Server::serve_with_grpc_web`); see crate docs for other transports.

### Client configuration
- `console.toml` is read from `./console.toml` or `<config_dir>/tokio-console/console.toml` (e.g. `~/.config/tokio-console/console.toml`); CLI flags override it. `gen-config` emits the full default file.
- Display: `--no-colors`, `--palette 8|16|256|all|off`, `--colorterm truecolor|24bit`, `--ascii-only true`, `--lang en_US.UTF-8` (needed on Windows terminals without UTF-8 detection), `--no-duration-colors`, `--no-terminated-colors`.
- Diagnostics: `--log LEVEL` (or `RUST_LOG`) with `--log-dir` (default `/tmp/tokio-console/logs`) writes the client's own debug log; off by default.
- `tokio-console gen-completion <shell>` for completions.
- `console-subscriber/examples/`: `app.rs` (sample load) and `dump.rs` (CLI that dumps the data stream; a scripting starting point, no JSON export in the TUI).

### Runtime metrics without a TUI: tokio-metrics
- Per-task: `let m = tokio_metrics::TaskMonitor::new(); tokio::spawn(m.instrument(fut));` then `for metrics in m.intervals() { ... }` yields per-interval `TaskMetrics`: `total_poll_duration`, `mean_poll_duration`, `slow_poll_ratio`, `total_scheduled_duration`, `mean_scheduled_duration`, `long_delay_ratio`, `mean_first_poll_delay`, idle durations, etc.. One monitor aggregates all tasks instrumented with it: use one monitor per task kind.
- Runtime: `tokio_metrics::RuntimeMonitor::new(&tokio::runtime::Handle::current())`, `.intervals()`: stable fields `workers_count`, `total_busy_duration`, `max_busy_duration`, `min_busy_duration`, `total_park_count`, `global_queue_depth`, `live_tasks_count`, `elapsed`; with `tokio_unstable`: poll durations, steal counts, local queue depth, overflow, etc. Imbalance (`max_busy` far above `min_busy`) shows an unbalanced runtime. Log these as structured JSON for headless analysis.
- Tokio's own `Handle::metrics()` (`RuntimeMetrics`) exposes the same raw counters if you do not want the crate.

## Reading the output
- Task table columns (names as I remember the UI; verify on screen): state, Total (lifetime), Busy (time in poll), Sched (wake-to-poll wait), Idle (waiting for events), Polls, Location, Fields. Busy high + Polls low = long polls (blocking in async). Sched high = executor starved or too few workers. Idle high is normal for waiting tasks unless the task should have been woken.
- Long polls (heuristic, not from the docs): well above ~100 us per poll is suspicious for latency-sensitive services; tens of ms block other tasks on that worker. Put blocking/CPU work in `spawn_blocking` or a separate pool.
- A task count that only grows = leak; use the dropped/terminated colors and retention to see completed ones.
- Resource view: for `Mutex`/`Semaphore`, the async-op (waiter) counts show contention; long-held guards across `.await` are a classic problem.

## Headless and agent use
- The TUI is interactive only; for an agent use tokio-metrics intervals (`serde`/`Debug` output) printed as JSON lines, or `TOKIO_CONSOLE_RECORD_PATH` to capture events and the `dump` example to stream them. Run the app under a load generator, collect 30-60 s, then read the text.
- Quick stuck-task triage without the TUI: log `RuntimeMonitor` `live_tasks_count`, `global_queue_depth`, `total_busy_duration` per interval; busy duration near `elapsed * workers` = saturated executor; low busy but high latency = tasks waiting on something else.
- Never run `tokio-console` from a non-TTY harness; if you must, ask the user to run it and paste the table.

## Gotchas
- Nothing appears: missing `tokio_unstable`, missing tokio `tracing` feature, console subscriber not the global subscriber (another `tracing_subscriber::...init()` ran first), filter lacks `tokio=trace,runtime=trace`, or a compile-time max level feature set.
- `tokio_unstable` is a build-wide cfg (`RUSTFLAGS` change recompiles everything); setting RUSTFLAGS in the environment overrides `build.rustflags` from config.toml.
- Console shows only Tokio-instrumented tasks and resources (not `futures::executor` tasks or plain threads).
- With 1 h retention and many short tasks, memory grows; with a short `--retain-for` you cannot inspect finished tasks.
- Tokio version limits: waker data 1.7+, block_on tasks 1.12+, time resources 1.13+, sync resources 1.15+, future size lints 1.41+.
- The recording format is versioned and marked as unstable in `record.rs`; do not rely on it long-term.

## Related
rust-bench (microbenchmarks of the code in a poll), samply/perf flamegraph in ../native.md (CPU inside long polls), go-pprof (goroutine analogue), py-spy `--idle` for async Python.
