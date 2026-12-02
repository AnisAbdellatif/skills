# Perfetto on Android (recording)

Perfetto is the system-wide tracing stack built into Android 9+ (`traced`, `traced_probes`, `perfetto` cmd, `heapprofd`, `java_hprof`). A `TraceConfig` protobuf (text or binary) selects data sources (ftrace, atrace, process stats, power, heap profiles, frame timeline, logcat, perf sampling) and buffers; the result is a `.pftrace`/`.perfetto-trace` file opened in ui.perfetto.dev or queried with `trace_processor`. Apache-2.0; host helper scripts (`record_android_trace`, `heap_profile`, `cpu_profile`, `java_heap_dump`) come from `get.perfetto.dev` / `tools/` in the repo. No install on the device on Android 9+ (Pixel; non-Pixel 9/10 need `adb shell setprop persist.traced.enable 1`).

Checked against: Perfetto v59.1 (docs + `protos/perfetto/config/*.proto`, Oct 2026), CHANGELOG up to unreleased main, Dec 2026. Sources: https://perfetto.dev/docs/quickstart/android-tracing, /docs/concepts/config, /docs/reference/trace-config-proto, /docs/data-sources/{memory-counters,native-heap-profiler,java-heap-profiler,cpu-scheduling,frametimeline,battery-counters}, /docs/case-studies/memory, /docs/learning-more/triggers, https://github.com/google/perfetto/blob/main/CHANGELOG, https://github.com/google/perfetto/blob/main/tools/record_android_trace

## How it works
- `traced` (service) owns the central buffers; producers (`traced_probes` for ftrace/procfs, `heapprofd`, `perfetto_hprof`, SurfaceFlinger, apps via the SDK/atrace) write into shared memory, `traced` copies into buffers, `perfetto` cmd (consumer) reads them out and writes the file.
- ftrace: kernel tracing ring buffers per CPU, drained by `traced_probes`. atrace categories (`gfx view wm am ss binder_driver sched freq idle disk ...`) are userspace slices written via `trace_marker` plus enabled ftrace events. Overhead low (<~1-3% CPU typical) unless raw syscalls/function_graph are enabled.
- Data are time-ordered packets on one clock (`primary_trace_clock`, default BOOTTIME); lost data shows up in the `stats` table of the trace (see Reading the output).
- Buffers: `buffers { size_kb fill_policy }`. RING_BUFFER overwrites oldest (flight recorder), DISCARD stops at full. With `write_into_file: true` the service streams to disk periodically so the buffer can be small for long traces.
- Android 9: no `--txt`; Android 10+ accepts `--txt` text configs. Before Android 12, SELinux blocks reading configs outside `/data/misc/perfetto-configs`, so pipe: `cat cfg.pbtxt | adb shell perfetto -c - --txt -o ...` (what `record_android_trace` does).
- Not seen: userspace code without trace points (use simpleperf, `linux.perf` or heapprofd); no per-instruction view; kernel function tracing only on userdebug.

## Use it for / not for
- For: jank/startup/ANR timelines (sched + frame timeline + atrace), binder/lock contention, CPU frequency/idle, memory (counters, heapprofd native, java_hprof object graph), power rails, long flight-recorder captures with triggers, boot traces.
- Not for: precise CPU hotspots in native/Java code at function granularity (simpleperf, or `linux.perf` callstack sampling on Android 15+), per-app battery attribution on its own (batterystats), JVM method timings (Studio method trace).

## Setup and permissions
- Device: Android 9+ for system tracing, 10+ heapprofd, 11+ java_hprof, 12+ frame timeline and ART heap `com.android.art`, 14+ clone/snapshot features, 15+ `linux.perf` callstacks.
- Profiling another app's heap/callstacks needs the app to be `debuggable` or `<profileable android:shell="true"/>`; otherwise only root/userdebug images. Non-debuggable user builds: only system data sources work.
- `adb` over USB/wifi; `adb root` not required for normal use. `record_android_trace` is a self-updating python script: `curl -O https://raw.githubusercontent.com/google/perfetto/main/tools/record_android_trace; chmod +x record_android_trace`.
- Sideload (device lacks a new enough perfetto): `--sideload` downloads the matching prebuilt `tracebox` to `/data/local/tmp` (`--sideload-path DIR` for a local one). Linux hosts: `tracebox` from get.perfetto.dev plus `sudo chown -R $USER /sys/kernel/tracing`.
- Multi-user: `-u/--user`; multi-device: `-s/--serial`.

## Core usage
```
./record_android_trace -o t.pftrace -t 10s -b 64mb sched freq idle am wm gfx view binder_driver     # 10s system trace, opens the UI
./record_android_trace -c cfg.pbtxt -o t.pftrace -n                    # custom text config, do not open browser/UI
./record_android_trace -t 15s -a com.example.app gfx view ss          # -a app: its atrace userspace slices; -a '*' = all apps
./record_android_trace --list                                          # list atrace categories on the device;  --list-ftrace: ftrace events
adb shell perfetto -c - --txt -o /data/misc/perfetto-traces/t.pftrace < cfg.pbtxt       # raw invocation (Android 10+ for --txt)
tools/heap_profile -n com.example.app -d 20 -i 4096                    # native heap profile, then open output dir's .pb in the UI/pprof
```
`-o` defaults to a timestamped name; the script pulls the file and (unless `-n`) opens ui.perfetto.dev with the trace via a local postMessage server. `--no-open-browser` keeps the UI step but does not launch a browser; `--origin` points to a self-hosted UI; `--ui-url-params` and `--ui-startup-commands` pre-set UI state;

## Lesser-known features

### Recording control
- **Background and stop-by-file** — `adb shell perfetto -d ...` (`--background`) returns the pid; `-D/--background-wait` waits (up to 30 s) until tracing really started. Stop with `kill <pid>` and wait for the file to be finalised: `inotifyd - trace.pftrace:w | head -n0` (Android) or `inotifywait -e close_write` (Linux). Ctrl-C is not propagated through `adb shell perfetto` on old Android: use the background form.
- **Detach / attach** — `--detach=KEY` leaves the session alive after the cmd exits; later `--attach=KEY [--stop]`, `--is_detached=KEY`. Survives the adb session dropping (device unplugged for power tests).
- **`--notify-fd`, `--no-clobber`** — notify a parent process when tracing starts; refuse to overwrite an existing output.
- **Clone and snapshot** — `perfetto --clone TSID` / `--clone-by-name NAME` takes a read-only snapshot of a running session without stopping it (Android 14+, v49+). Pair a RING_BUFFER config with `unique_session_name: "bg"` and run `perfetto --clone-by-name bg -o snap.pftrace` when the bug reproduces. Buffer flags: `transfer_on_clone: true`, `clear_before_clone: true`. `--clone-for-bugreport`, `--save-for-bugreport` hand the trace to bugreports. `--add-attribute k=v` tags a clone.
- **Query the service** — `perfetto --query` (human) / `--query-raw` (protobuf) lists live sessions, buffer stats; `--long` for detail.
- **Session semaphores / exclusivity** — `exclusive_prio` (v52, Android 25Q3+, shell/root only) preempts other sessions; `session_semaphores { name; max_other_session_count }` limits concurrent tracers (e.g. at most N other background sessions); `priority_boost` raises traced's scheduling priority for busy traces.
- **Deferred start** — `deferred_start: true` creates the session and waits for an explicit start or a trigger.

### Long traces and flight recorders
- **Stream to file** — `write_into_file: true`, `file_write_period_ms` (min 100), `max_file_size_bytes`, so a 64 MB buffer can produce GBs of trace. Combine with `flush_period_ms: 30000` to bound data loss on crash.
- **Compression** — `compression { zstd { level: N } }` (v58+, deflate fallback on older services) shrinks traces 5-10x; trace_processor reads them directly; `trace_processor util decompress_packets in out` to expand.
- **Persist across reboot** — `persist_trace_across_reboots: true` (v59, Android 26Q4+) keeps the trace of a session that was ended by reboot/crash.
- **Triggers** — `trigger_config { trigger_mode: START_TRACING|STOP_TRACING|CLONE_SNAPSHOT; triggers { name: "x" stop_delay_ms: 5000 max_per_24_h: 10 skip_probability: 0.0 } trigger_timeout_ms }`; fire from shell with `adb shell trigger_perfetto x`, from apps via the SDK `Trigger` API; `CLONE_SNAPSHOT` is Android V+. START_TRACING = run only after trigger (always-on low-cost sessions), STOP_TRACING = flight-recorder, trace kept N ms after the trigger.
- **Boot traces** — put the text config at `/data/misc/perfetto-configs/boottrace.pbtxt`, `adb shell setprop persist.debug.perfetto.boottrace 1`, `adb reboot`, then `adb pull /data/misc/perfetto-traces/boottrace.perfetto-trace`. One-shot: the property is cleared after use; tracing starts after `/data` mounts, so very early boot is missed. For earlier: kernel cmdline `reserve_mem=20M:2M:trace trace_instance=boot_mapped^traceoff@trace` plus the `linux.frozen_ftrace` data source reads the persisted kernel buffer.
- **Periodic aggregate dumps** — `builtin_data_sources { snapshot_interval_ms }` re-emits clock snapshots; heapprofd/java_hprof have `continuous_dump_config { dump_phase_ms dump_interval_ms }`.
- **Data loss controls** — `flush_timeout_ms`, `data_source_stop_timeout_ms` (data source gets time to finish before stop), `write_flush_mode` / `fflush_post_write` (v54, Android 26Q1+: fsync-like behaviour for crash-safe files).

### ftrace and atrace tuning (`data_sources { config { name: "linux.ftrace" ftrace_config { ... } } }`)
- **Events** — `ftrace_events: "sched/sched_switch" "sched/sched_waking" "sched/sched_blocked_reason" "power/cpu_frequency" "power/suspend_resume" "ftrace/print"`; `atrace_categories: "gfx" ...`; `atrace_apps: "com.example"` (or `"*"`); `atrace_userspace_only` (v52, skip enabling kernel events per category); `atrace_categories_prefer_sdk` (use the SDK path when the process supports it).
- **`sched_blocked_reason`** — adds `blocked_function` to `thread_state` rows for uninterruptible sleep (D state): tells you the kernel function a thread was stuck in. Must be listed explicitly.
- **Kernel buffer and drain** — `buffer_size_kb` (per CPU), `buffer_size_lower_bound` (v43: accept smaller on memory pressure), `drain_period_ms`, `drain_buffer_percent` (v48, kernel 6.9+: wake reader only at N% full, fewer wakeups).
- **Overhead cuts** — `compact_sched { enabled: true }` (compact encoding of sched events, big size win), `throttle_rss_stat: true`, `print_filter` (filter `ftrace/print` by prefix to drop noisy atrace strings), `tids_to_trace`, `tracing_cpumask`, `use_monotonic_raw_clock`, `instance_name` (separate tracefs instance so you do not collide with another session), `tracefs_options`.
- **Symbols** — `symbolize_ksyms: true` (kernel stack frames in `kmem`/`binder` events), `ksyms_mem_policy: KSYMS_RETAIN` keeps the table cached for repeated traces.
- **Syscalls** — `syscall_events: "openat" "read" ...` (raw_syscalls enter/exit filtered).
- **Function graph** (userdebug only) — `enable_function_graph: true`, `function_filters: "..."`, `function_graph_roots`, `function_graph_max_depth`; `kprobe_events { ... }` for custom probes.
- `preserve_ftrace_buffer` keeps buffer contents across sessions (debugging boot or crash).

### Other data sources worth knowing
- **`linux.process_stats`** — `scan_all_processes_on_start: true` (needed to name every pid/uid), `record_thread_names`, `proc_stats_poll_ms: 1000` (RSS/oom_score_adj counters), `scan_smaps_rollup`, `record_process_age`.
- **`linux.sys_stats`** — `meminfo_period_ms`, `vmstat_period_ms`, `stat_period_ms`, `cpufreq_period_ms`, `psi_period_ms` (pressure stall), `thermal_period_ms`, `cpuidle_period_ms`, `gpufreq_period_ms`, `slab_period_ms`.
- **`android.power`** — `battery_poll_ms: 1000`, `battery_counters: BATTERY_COUNTER_CHARGE|CAPACITY_PERCENT|CURRENT`, `collect_power_rails: true` (ODPM rails on supported devices).
- **`android.surfaceflinger.frametimeline`** — fills `actual_frame_timeline_slice` / `expected_frame_timeline_slice` (jank_type, present_type, on_time_finish). Android 12+. Use for authoritative jank classification instead of guessing from slices.
- **`android.log`** — `log_ids: LID_DEFAULT|LID_EVENTS`, `min_prio: PRIO_INFO`, `filter_tags: "ActivityManager"`. **`android.packages_list`** maps uid to package name and debuggable flag.
- **`linux.perf`** (Android 15+/recent kernels): `perf_event_config { timebase { frequency: 100 } callstack_sampling { scope { target_cmdline: "com.example" } kernel_frames: true } }`; helper `tools/cpu_profile -n com.example -f 100` writes pprof-ready output. Stay below 200 Hz/CPU.
- **`track_event`** — app/SDK slices and counters (Compose composition tracing, `androidx.tracing:tracing-perfetto`); needs `incremental_state_config { clear_period_ms: 5000 }` for long traces.

### Heap profiling
- **heapprofd (native)** — `tools/heap_profile -n PKG -d SECS -i BYTES` (also `-p PID`, `-c NAME@sampling`, `--heaps malloc,com.android.art`, `--all-heaps`, `--block-client`, `--idle-allocations`, `--dump-at-max`, `--shmem-size`, `--disable-selinux`, `--print-config`, `-o DIR`). Config fields: `sampling_interval_bytes` (default 4096; larger = less overhead, `1` = exact), `adaptive_sampling_*`, `heaps`, `exclude_heaps`, `stream_allocations`, `heap_sampling_intervals`, `all_heaps`, `block_client`, `block_client_timeout_us`, `no_startup`, `no_running`, `dump_at_max`, `max_heapprofd_memory_kb`, `max_heapprofd_cpu_secs`, `skip_symbol_prefix`, `continuous_dump_config`.
- **Startup profiling** — `-n PKG` (by name) catches the next process start; heapprofd must be running before launch. `no_startup: true` / `no_running: true` restrict to one case.
- **Host mode** — `heap_profile host -- ./binary args` uses LD_PRELOAD (+`PERFETTO_HEAPPROFD_BLOCKING_INIT=1`) to profile a host process or an app started by hand.
- **Manual dump** — `adb shell killall -USR1 heapprofd` dumps all active sessions now; also the way to get intermediate dumps in long sessions.
- **ART allocation churn** — `heaps: "com.android.art"` (Android 12+) traces Java allocations (counts/bytes) with callstacks, cheaper than Studio Java allocation tracking.
- **`java_hprof` (Java heap graph)** — data source `android.java_hprof` with `process_cmdline`, `pid`, `dump_smaps`, `min_anonymous_memory_kb`, `min_java_heap_size_kb`, `skip_frozen_processes`, `ignored_types`, `continuous_dump_config`. Android 11+; references only, no field values; native size of objects on Android 13+. Helper `tools/java_heap_dump -n PKG -o out.pftrace`.
- **OOM heap dump** — `android.java_hprof.oom` with trigger `com.android.telemetry.art-outofmemory` (Android 14+); `java_heap_dump --wait-for-oom --oom-wait-seconds N -n PKG -o out` waits for the OOM and captures the dump. `dump_oome_callstack` records the throwing stack.
- Analysis side: `heap_graph_object/class/reference` tables and stdlib `android.memory.heap_graph.*` (see trace-processor.md).

### Config recipes (text proto, `-c cfg.pbtxt --txt`)
Flight recorder with snapshots on demand (clone with `perfetto --clone-by-name bg -o snap.pftrace`):
```
unique_session_name: "bg"
buffers { size_kb: 65536 fill_policy: RING_BUFFER transfer_on_clone: true }
data_sources { config { name: "linux.ftrace" ftrace_config {
  ftrace_events: "sched/sched_switch" ftrace_events: "sched/sched_waking" ftrace_events: "sched/sched_blocked_reason"
  ftrace_events: "power/cpu_frequency" atrace_categories: "gfx" atrace_categories: "view" atrace_categories: "binder_driver"
  atrace_apps: "*" compact_sched { enabled: true } buffer_size_kb: 16384 } } }
data_sources { config { name: "linux.process_stats" process_stats_config { scan_all_processes_on_start: true proc_stats_poll_ms: 1000 } } }
data_sources { config { name: "android.surfaceflinger.frametimeline" } }
duration_ms: 0
```
Trigger-stopped capture (keeps 5 s after the app calls `trigger_perfetto jank`):
```
trigger_config { trigger_mode: STOP_TRACING trigger_timeout_ms: 600000 triggers { name: "jank" stop_delay_ms: 5000 } }
```
Native heap profile of one app (run `adb shell perfetto -c - --txt -o /data/misc/perfetto-traces/h.pftrace`):
```
buffers { size_kb: 65536 fill_policy: DISCARD }
data_sources { config { name: "android.heapprofd" heapprofd_config {
  sampling_interval_bytes: 4096 process_cmdline: "com.example.app" shmem_size_bytes: 8388608 block_client: true } } }
duration_ms: 20000
```
The same kind of config can be emitted from the UI recorder page and diffed against yours to learn field names.

## Reading the output
- Check data loss first: `SELECT name, idx, value FROM stats WHERE severity IN ('data_loss','error') AND value>0`. Keys: `ftrace_cpu_overrun_*`, `ftrace_cpu_has_data_loss`, `ftrace_cpu_dropped_events_delta`, `ftrace_cpu_commit_overrun_delta` (kernel buffer too small: raise `buffer_size_kb`, `compact_sched`, drain more often), `traced_buf_chunks_overwritten`/`traced_buf_bytes_overwritten` (central buffer wrapped: raise `buffers.size_kb`), `traced_buf_trace_writer_packet_loss`, `traced_buf_patches_failed`, `traced_buf_abi_violations`, and the `traced_buf_data_loss_*` family (`read_gap`, `chunk_corrupted`, `orphan_continuation`, `reassembly_gap`, `reassembly_broken_chain`, `overwrite`, `writer_abort`, `smb_full`).
- Ring buffer: the trace starts at the oldest surviving data, not at the start of your recording. A trace that "begins late" is a wrapped buffer, not a bug.
- Process/thread names missing = process_stats scan not enabled or process started before and not scanned.
- heapprofd output counts sampled bytes scaled by the sampling interval; small allocations are estimated. Use `sampling_interval_bytes: 1` only for short runs.
- Frame timeline: `jank_type` values in the packet are authoritative; `present_type` distinguishes On-time vs Late vs Dropped.

## Headless and agent use
- Everything is scriptable: `record_android_trace -n -o t.pftrace ...` (no browser), config via `-c cfg.pbtxt`. Use `--no-open-browser` when you only want the file.
- Pipeline: record -> `trace_processor query t.pftrace "<sql>"` (see trace-processor.md). Agents should read trace-processor output, never open the UI.
- Quick sanity loop: record 10 s, then query `stats` for loss, then query the stdlib views for the target metric. Trace sizes: expect 30-100 MB for 10 s with sched+binder on a busy phone; use `compression` and `compact_sched`.
- Config generator: the UI "Record new trace" page emits a text config for the selected data sources; paste into a file and run with `-c`.
- Repro automation: start with `-D --background`, run the adb script (`am start -W`, input swipe), then `kill`; or use `--clone-by-name` after the repro.
- Example pipeline (cold-start trace, no UI):
```
adb shell am force-stop com.example.app
./record_android_trace -n -o start.pftrace -t 12s -b 64mb am wm gfx view binder_driver sched freq -a com.example.app &
sleep 3; adb shell am start -W -n com.example.app/.MainActivity; wait
trace_processor query start.pftrace "SELECT name, idx, value FROM stats WHERE value>0 AND severity!='info'"
trace_processor query start.pftrace "INCLUDE PERFETTO MODULE android.startup.startups; SELECT startup_id, package, startup_type, dur/1e6 AS ms FROM android_startups"
```
- Keep each recording to one scenario and name files by scenario/build; diff two traces by querying both with the same SQL, not by eyeballing.
- Perfetto ships an AI skill for Claude Code: `/plugin marketplace add google/perfetto@ai-agents` then `/plugin install perfetto@perfetto` (new in 2026; not verified further).

## Gotchas
- SELinux: before Android 12 config paths other than `/data/misc/perfetto-configs` fail; pipe through stdin or use `-c -`.
- Output must be under `/data/misc/perfetto-traces/` for a shell-run perfetto; other directories fail with permission errors.
- Only one heapprofd session per process; a second returns an error.
- Release app not debuggable/profileable: heapprofd/java_hprof silently produce empty results (check `stats` and `heapprofd_*` entries).
- `atrace_apps: "com.example"` only applies to processes already running or started after the session start; use `"*"` when unsure. App tracing sections need the app to call `Trace.beginSection` (or use `track_event`).
- Heavy configs (function_graph, syscalls, 1 ms polling) distort what you measure; record the cheap config first.
- `exclusive_prio` and `priority_boost` need shell/root; apps cannot use them.
- Emulators: no ODPM, limited kernel events, frame timeline usually present on API 31+.
- Not verified here: exact Android version for each recent field in `trace_config.proto` beyond what is stated above (check the proto comments).

## Related
- trace-processor: query and analyse the recorded trace.
- simpleperf: function-level CPU sampling, Java/native frames, ETM.
- android-dumpsys: no-trace quick numbers (gfxinfo, meminfo, batterystats).
- android-benchmark: Macrobenchmark records Perfetto traces for you (per-iteration).
- compose-performance: composition tracing needs `track_event` here.
- android-studio-profiler: Studio's System Trace is Perfetto underneath; export and open in the UI.
