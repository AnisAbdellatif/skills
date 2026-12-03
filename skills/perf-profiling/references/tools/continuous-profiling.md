# Continuous profiling: Grafana Pyroscope, Parca, OpenTelemetry profiles
Always-on, low-overhead sampling profilers that ship profiles to a database so you can query "what was the CPU doing in service X at 03:12 last Tuesday" and diff two time windows or versions. Pyroscope and Parca are the two open source backends; the OpenTelemetry profiles signal is the emerging standard they both interoperate with (via pprof).

Checked against: Grafana Pyroscope v2.5.0, Grafana Alloy v1.22.0, Parca v0.30.0, Parca Agent v0.52.0 (release tags read from github.com `releases/latest` redirects), OpenTelemetry profiles spec page (Status: Alpha) and the "OpenTelemetry Profiles Enters Public Alpha" post (2026-03-26), all read Dec 2026. Docs read: grafana.com/docs/pyroscope/latest (latest = docs for the current release; I could not confirm which doc build matches v2.5.0), parca.dev/docs, opentelemetry.io. No tool here was installed or run. Sources: https://grafana.com/docs/pyroscope/latest/{configure-client,configure-client/grafana-alloy/ebpf,configure-client/grafana-alloy/ebpf/configuration,configure-client/grafana-alloy/ebpf/troubleshooting,configure-client/trace-span-profiles,configure-client/profile-types,configure-client/language-sdks/go_push,view-and-analyze-profile-data/pyroscope-ui,reference-server-api}/, https://parca.dev/docs/{overview,ingestion,storage,querying-parca,parca-agent,parca-agent-design,parca-agent-language-support,parca-agent-security}, https://opentelemetry.io/docs/specs/otel/profiles/, https://opentelemetry.io/blog/2026/profiles-alpha/, https://opentelemetry.io/docs/specs/status/.

## How it works
- **Sampling, not tracing**: the profiler interrupts at a fixed frequency, records the stack, and the backend aggregates stacks per (series labels, profile type, time). Cost is roughly constant per second regardless of load.
- **Pyroscope**: server stores profiles as series identified by labels (`service_name`, `__name__` profile type, your labels). Three ways to get data in (docs "Configure the client"): (1) auto-instrumentation via Grafana Alloy (eBPF, plus Java and Go in pull mode); (2) language SDKs pushing directly (Go, Java, Python, Ruby, Node.js, .NET, Rust, plus an eBPF entry in the SDK list); (3) SDKs pushing to Alloy's `pyroscope.receive_http`, which forwards with auth/routing in Alloy config.
- **eBPF in Alloy** (`pyroscope.ebpf` component): runs on the host, samples CPU stacks of discovered processes/containers, aggregates per target. Docs: native languages (C/C++, Go, Rust, Zig) unwind via `.eh_frame` so frame pointers are not required (see Gotchas: another page says otherwise); Java (HotSpot), .NET, Python, Ruby, PHP, Node.js, Perl can each be toggled in the component.
- **Parca**: server (label-selector queries modelled on Prometheus; samples in FrostDB columnar store, metadata in badger) plus **Parca Agent**: an eBPF whole-system CPU profiler that attaches to `PERF_COUNT_SW_CPU_CLOCK`, samples **19 Hz per logical CPU**, reads BPF maps every 10 s, converts to pprof, symbolizes kernel stacks locally (from `/proc/kallsyms`) and uploads application debug symbols so the server symbolizes at read time. Parca can also scrape pprof HTTP endpoints (pull).
- **OpenTelemetry profiles**: a data format (a superset of pprof with resource/scope context, shared dictionary tables, attributes, and optional span links) plus an OTel Collector eBPF profiler receiver.

## Use it for / not for
- Use for: finding which functions cost CPU/memory in production over time, before/after-deploy comparison, incident forensics ("what ran at that spike"), cost reduction, linking a slow trace span to code (span profiles).
- Not for: precise per-call latency (sampling misses short events), memory-leak proof (docs: eBPF does not support memory or lock profiles; use SDK/pprof for those), non-Linux hosts for eBPF.
- Pyroscope's own page says eBPF is a poor fit when the app is not in a supported language, not on Linux, or you need memory/contention profiles, and it requires root.

## Setup and permissions
- Pyroscope server has no authentication layer (docs); put an authenticating reverse proxy in front. Multi-tenant mode requires the `X-Scope-OrgID` header.
- `pyroscope.ebpf` needs Alloy running as root in the host PID namespace.
- Parca Agent needs root or `CAP_SYS_ADMIN`; uses BPF CO-RE with precompiled programs, so no clang or kernel headers on the host, only a BTF-capable kernel. Kernel version is stated two ways in the docs (see Gotchas).
- Grafana Agent is deprecated (docs say EOL 2025-11-01); new installs use Alloy.
- Release artifacts of Parca Agent are signed via sigstore (security page).

## Core usage
```alloy
// Alloy: eBPF profiling of containers/processes on the host
discovery.process "all" { }   // or discovery.kubernetes / discovery.docker
pyroscope.ebpf "local" {
  forward_to = [pyroscope.write.backend.receiver]
  targets    = discovery.process.all.targets
}
pyroscope.write "backend" { endpoint { url = "http://pyroscope:4040" } }
```
(Argument names `targets`, `forward_to`, `sample_rate`, `collect_interval` are from the component reference; the surrounding wiring is illustrative, not run.)
```go
// Go SDK push mode (pyroscope-go)
pyroscope.Start(pyroscope.Config{
  ApplicationName: "simple.golang.app",
  ServerAddress:   "http://pyroscope-server:4040",
  Tags:            map[string]string{"hostname": os.Getenv("HOSTNAME")},
})
```

## Lesser-known features

### Pyroscope eBPF component details
- Defaults: `sample_rate` 97 Hz, `collect_interval` 15 s, `collect_user_profile` and `collect_kernel_profile` both true, `demangle` none (`none|simplified|templates|full`). Several LRU cache sizes are tunable (`pid_cache_size` 32, `build_id_cache_size` 64, `same_file_cache_size` 8, `container_id_cache_size` 1024).
- Targets are matched to processes by `__container_id__`, `__meta_docker_container_id`, `__meta_kubernetes_pod_container_id`, or `__process_pid__`; a process matching no target is not profiled. Stacks aggregate per target (per container id, or pid).
- Auto labels if you do not set them: `service_name` (inferred from `pyroscope.io/service_name` pod annotation, then namespace + container name, docker name, or swarm labels; falls back to `unspecified`), `__name__` = `process_cpu`, `__container_id__`.
- Self metrics: `pyroscope_ebpf_active_targets`, `pyroscope_ebpf_profiling_sessions_total`, `pyroscope_ebpf_profiling_sessions_failing_total`, `pyroscope_ebpf_pprofs_total`, `pyroscope_fanout_latency`.
- Symbols come from ELF `.symtab`/`.dynsym`, the debug file, and Go's `.gopclntab`; debug files are searched like gdb (`.build-id/xx/<id>.debug`, then `.gnu_debuglink` paths). Flat 1-2 frame stacks hint at binaries built without frame pointers (docs: `-fno-omit-frame-pointer`). Unknown symbols appear when the process died, ELF is corrupt, or no `/proc/pid/maps` entry exists; module-name-only frames mean a stripped binary or missing debug file (fix: `objcopy --only-keep-debug`, `--add-gnu-debuglink`, or install e.g. `libc6-dbg`). Interpreted languages show the interpreter's function names in this implementation. A Python error mentions missing `pyRuntimeAddr`/`autoTLSkeyAddr` when libraries are named nonstandardly.

### Labels (tags) and queries
- Pyroscope query language is a Prometheus-style label selector, e.g. `{service_name="checkout", namespace="production"}`; the UI autocompletes label names/values scoped to the time range and other filters.
- Go SDK: `pyroscope.TagWrapper(ctx, pyroscope.Labels("controller","slow_controller"), func(ctx){...})`; docs say it is equivalent to the standard `pprof.Do` with `pprof.Labels`. Mutex and block profiles need `runtime.SetMutexProfileFraction(n)` and `runtime.SetBlockProfileRate(n)`; mutex rate means on average 1/rate events reported.
- Go SDK profile types enabled by default: CPU, alloc objects/space, inuse objects/space; optional: goroutines, mutex count/duration, block count/duration. `profiler.Stop()` flushes the last profile on exit.
- Server API UTF-8 label names need header `Accept: */*; allow-utf8-labelnames=true` on `LabelNames`/`Series`, and non-legacy names are quoted in selectors (`{"service.name"="checkout"}`).

### Span profiles (trace to profile)
- Not a separate profile type: the instrumentation tags each sample with the active span: labels `span_id` (legacy alias `profile_id`) and `trace_id`; optional span name label. By default only the **local root span** is labelled (child-span samples roll up into it); Go and Java integrations can label every span.
- Spans that can have a profile get the span attribute `pyroscope.profile.id` (its value is the span ID). It marks eligibility, not that samples exist. A short span may have zero samples at the profiler's sampling rate.
- Avoid dynamic span names with request-specific values (URLs, SQL): docs say this can significantly degrade performance.
- Client-side packages exist for Go, Java, Ruby, .NET, Python; Grafana's Tempo data source is configured to link traces and profiles. Docs disagree on profile type: the profile-types page says only CPU is supported for span profiles, the span-profiles page says it depends on language/profiler.
- API: `SelectMergeSpanProfile`, plus `traceIdSelector` (32 hex) and `spanSelector` (16 hex) filters on query requests.

### Diffing
- Pyroscope server API `querier.v1.QuerierService/Diff` takes `left` and `right` windows, each with start/end ms, `labelSelector`, `profileTypeID` (format `process_cpu:cpu:nanoseconds:cpu:nanoseconds`), and optionally `format` (flamegraph, tree, dot, pprof), `maxNodes`, span/trace selectors.
- Docs state the OSS Pyroscope UI has no comparison or differential flame graph view; Grafana's Profiles Drilldown has them.
- Parca: "Compare" takes two queries (point-in-time or merged ranges) and renders a differential flame graph where size follows the second selection and color shows change (darker red = worse, darker green = better); works across any label (version, region, datacenter).
- Merge over time: Parca's "Merge" button aggregates a time range to see where the process spends time overall; Pyroscope's UI timeline zoom (drag) re-aggregates the flame graph for the selected window.

### Pyroscope server API (Connect protocol, curl-able)
- Ingest: `POST /push.v1.PusherService/Push` with `series[].labels[]`, `series[].samples[].ID` and `rawProfile` (base64 pprof). Legacy `POST /ingest?name=...&from=...&until=...` accepts folded text (default), `lines`, pprof (`format=pprof`) and JFR; with pprof, `units`/`aggregationType`/`sampleRate` params are ignored and `name` is a prefix (`my-app{}` becomes `my-app.cpu{}`). Custom pprof sample types need explicit unit/aggregation configuration in the request.
- Query: `SelectMergeStacktraces` (flame graph; `PROFILE_FORMAT_PPROF` for pprof), `SelectSeries` (timeseries), `SelectHeatmap`, `LabelNames`, `LabelValues`, `ProfileTypes`, `Series`, `Diff`. `SelectMergeProfile` is deprecated in favour of `SelectMergeStacktraces` with the pprof format. Public API scope is stable; internal scope may change without notice.
- Legacy `/pyroscope/render` returns a timeline with a minimum step of 10 s.

### Parca specifics
- 19 Hz is deliberate: a prime number avoids lock-step with periodic work (100 Hz = every 10 ms can alias with user code and skew the profile); roughly 80 samples/s on a 4-CPU box.
- Push and pull together double-count CPU: if Parca Agent and scrape of a Go pprof endpoint both run, disable CPU in the scrape config (`profiling_config.pprof_config.process_cpu.enabled: false`). fgprof can be scraped by enabling `fgprof` with `path: /debug/pprof/fgprof` (and a longer `scrape_timeout`).
- Any perf profile can be converted to pprof with `perf_data_converter` and ingested.
- Agent language support (docs): AOT-compiled languages with debug info and frame pointer or DWARF unwind info (C, C++, Go, Rust, Rust heap usage); JIT languages with frame pointers and perf map or jitdump (.NET, Deno, Erlang, Java, Julia, Node.js, PHP 8+, Wasmtime); Ruby and Python as "interpreted". Agent profile type: CPU only (memory and network "soon"); Go goroutines etc. need manual instrumentation.
- Pull-mode pprof client support table in docs: Go (CPU, heap, allocations, blocking, mutex, plus goroutine and fgprof), Rust (CPU only), Python (CPU, heap), Node.js (CPU, heap), JVM (CPU).

### OpenTelemetry profiles
- Status: Alpha (spec page; public alpha announced 2026-03-26). Alpha means not for critical production workloads (post). The separate OTel "status" page lists Profiles protocol as "development", which looks stale against the spec page; I did not resolve this.
- Data model: pprof superset, dictionary tables deduplicate strings and other messages, attributes with units, optional per-sample span links (trace_id/span_id), `original_payload_format` (pprof, jfr, linux_perf) for lossless conversion. The post claims pprof round-trips with no loss, with a native translator and a conformance checker.
- Collector: eBPF profiler runs as a Collector receiver and ships as an official distribution; a pprof receiver, `k8sattributesprocessor` and OTTL work on profiles; the post says test with Collector v0.148.0 or newer.
- No production backend exists yet per the post; Elastic's `devfiler` desktop app is for experiments only. async-profiler is cited as already exporting OTel profiles.

## Reading the output
- Flame graph width = share of samples in that function and its callees; for CPU profile the unit is CPU time. Pyroscope's UI offers Top Table, Flame Graph, or Both; color by package name or by value; Sandwich view for callers/callees of one frame.
- Parca draws icicle graphs (flame graphs upside down).
- Compare relative widths, not absolute counts: sample counts depend on duration, sample rate and number of processes.
- Check `unspecified` service names and "unknown" frames before trusting a graph.

## Headless and agent use
- Everything is queryable over HTTP: Pyroscope Connect endpoints (JSON or protobuf) and legacy `/ingest`, `/pyroscope/render`; Parca has gRPC APIs.
- `profilecli` (Pyroscope docs "Profile CLI"; Homebrew `pyroscope-io/brew/profilecli`; env `PROFILECLI_URL`, `PROFILECLI_USERNAME`, `PROFILECLI_PASSWORD`): `query series --query='{service_name="checkout"}'` (`--output=table|json`), `query profile --profile-type=process_cpu:cpu:nanoseconds:cpu:nanoseconds --query=... --from=now-30m --to=now --output=pprof=./checkout-cpu.pprof` (merged profile, saved as pprof for offline analysis; `--function-names-only` is faster), `query exemplars` (pointers from an aggregate back to one profile or span; pass an ID to `query profile` to fetch just that one), `upload --extra-labels=k=v file.pprof`. The docs describe `query profile` as usable in scripts and CI to compare windows. I read the docs only for these commands; the page also has a replay feature not covered here.

## Gotchas
- Docs conflict on eBPF unwinding: the Pyroscope eBPF overview says frame pointers are not required (`.eh_frame`), while the `pyroscope.ebpf` reference page lists Go/Rust/C/C++ "with frame pointers enabled". Test with your binary.
- Docs conflict on Parca Agent kernel requirement: overview says Linux 4.18+, design/security pages say 5.3+ with BTF.
- eBPF profilers see CPU time only; memory/lock profiles need SDKs (Pyroscope) or manual instrumentation (Parca).
- Interpreted and JIT languages: JIT methods are not ELF symbols; extra steps are needed (perf map, frame pointers for Java).
- With `pyroscope.ebpf` and an SDK both on, you can double-collect CPU for the same service.
- Dynamic span names or high-cardinality labels degrade performance (span doc warns about span names).
- Pyroscope eBPF defaults 97 Hz at 15 s intervals; short spans/tests will have few samples.

## Related
- ../SKILL.md, ../method.md; server.md (host-level tools); flamegraphs.md and perf.md for the one-shot equivalents; async-profiler.md and jfr.md (JVM, also feed these backends); load-generators.md to produce comparable load windows.
