# go-pprof: pprof, runtime/pprof, net/http/pprof, go tool trace, benchstat, PGO
The Go diagnostics stack: sampling profiles (CPU, heap, goroutine, block, mutex, threadcreate) collected by the runtime and analysed with `go tool pprof`; the execution tracer (`runtime/trace`, `go tool trace`) for latency and scheduling; `benchstat` for statistically sound before/after benchmark comparison; and profile-guided optimization (PGO), which feeds a CPU profile back into the compiler.
Checked against: Go docs as rendered on pkg.go.dev for Go 1.27.x (source links go1.27.4), google/pprof main (README + internal/driver), golang.org/x/perf benchstat (master), Go 1.25 flight recorder post. Go and these tools are NOT installed locally: nothing here was run; flags come from docs and source. Sources: https://go.dev/doc/diagnostics, https://pkg.go.dev/runtime/pprof, https://pkg.go.dev/net/http/pprof, https://pkg.go.dev/runtime/trace, https://pkg.go.dev/cmd/trace, https://pkg.go.dev/cmd/go (go test flags, `-pgo`), https://github.com/google/pprof/blob/main/doc/README.md, https://github.com/google/pprof/tree/main/internal/driver (cli.go, commands.go), https://pkg.go.dev/golang.org/x/perf/cmd/benchstat, https://go.dev/doc/pgo, https://go.dev/blog/execution-traces-2024, https://go.dev/blog/flight-recorder.

## How it works
- CPU profile: runtime samples via SIGPROF (about 100 Hz; rate is a runtime default, not verified here) and records stacks of on-CPU goroutines; sleeping or blocked time is NOT in it. `StartCPUProfile(w)`/`StopCPUProfile()` stream a gzipped `profile.proto`.
- Heap/allocs: statistical sampling of allocations (rate `runtime.MemProfileRate`). The heap profile reports statistics as of the most recently completed GC, so garbage after that is elided; it holds both in-use and cumulative-since-start values (`inuse_space`, `inuse_objects`, `alloc_space`, `alloc_objects`). `allocs` is the same data with default view `alloc_space`.
- block: time goroutines spent blocked on sync primitives and channels (`sync.Mutex`, `WaitGroup`, `Cond`, channel send/recv/select), time-sampled via `runtime.SetBlockProfileRate`. mutex: contention, reported at the unlock site (the end of the critical section), value = cumulative wait of other goroutines, sampled via `runtime.SetMutexProfileFraction`. Both are off by default.
- goroutine: stacks of all current goroutines; `threadcreate`: stacks that created OS threads. `goroutineleak` (stacks of leaked goroutines) is listed in the runtime/pprof docs; its maturity/flags were not checked.
- Execution trace: nanosecond-stamped events (goroutine create/block/unblock, syscalls, GC, heap size, proc start/stop) with stacks, plus CPU samples when CPU profiling is active. Since Go 1.21 overhead is about 1-2% CPU for many apps (was 10-20%); since 1.22 the format is splittable, which enabled the flight recorder (Go 1.25).
- Everything is process-internal and in-band: no ptrace or privileges. Output goes to a file or an HTTP endpoint.

## Use it for / not for
- CPU hotspots (pprof CPU), allocation pressure and leaks (heap/allocs diffs), goroutine leaks/pile-ups (goroutine), lock contention (mutex), blocking on channels/locks (block), scheduling latency, GC and parallelism gaps, "why is this request slow" (trace tasks/regions), regression detection (benchstat), 2-14% free speedups (PGO, per Go 1.22 benchmarks).
- Not for: native/cgo/kernel hot spots (use Linux perf or Instruments, per go.dev/doc/diagnostics), off-CPU time in a CPU profile (use trace or block), counting precisely (all profiles are samples), anything needing a debugger (delve).
- Profiling interacts: memory profiling skews CPU profiles and block profiling affects the scheduler trace; collect one kind at a time (diagnostics page).

## Setup and permissions
- Tests/benchmarks: `go test -bench . -cpuprofile cpu.out -memprofile mem.out -blockprofile block.out -mutexprofile mutex.out -trace trace.out`. Also `-blockprofilerate n` (default 1 = every event when -blockprofile set), `-mutexprofilefraction n`, `-memprofilerate n` (1 = every allocation), `-outputdir`. The test binary is kept (as with `-c`) so symbols resolve.
- Service: `import _ "net/http/pprof"` and serve on a non-public address, e.g. `go func(){ log.Println(http.ListenAndServe("localhost:6060", nil)) }()`. It registers on DefaultServeMux only; with a custom mux, register handlers yourself. As of Go 1.22 all paths need GET. Do not expose it publicly (it leaks internals and can be used to burn CPU).
- Standalone program: `pprof.StartCPUProfile(f)`; `defer pprof.StopCPUProfile()`; at the end `runtime.GC()` then `pprof.Lookup("allocs").WriteTo(f, 0)` (use "heap" for inuse_space default).
- Enable block/mutex in code: `runtime.SetBlockProfileRate(1)`, `runtime.SetMutexProfileFraction(5)` (values: your choice; docs say block rate is nanoseconds blocked per sample, mutex fraction is 1 in n).
- Graph views need Graphviz `dot` on PATH (`-web`, `-svg`, `-png`, web UI graph). Source/disassembly need the binary and source locally; binaries are looked up in `$PPROF_BINARY_PATH` (default `$HOME/pprof/binaries`); disassembly uses binutils (`$PPROF_TOOLS` for a custom dir).
- Production safety: profiling is safe in production but CPU profiling adds cost (diagnostics page). 

## Core usage
```
go tool pprof cpu.out                          # interactive shell: top, list, web, peek, help
go tool pprof -http=localhost:8080 cpu.out     # web UI (flame graph, graph, top, peek, source, disasm)
go tool pprof -top -nodecount=30 cpu.out       # one-shot text report
go tool pprof -list 'pkg\.Func' cpu.out        # annotated source, flat/cum per line
go tool pprof http://localhost:6060/debug/pprof/profile?seconds=30
go tool pprof http://localhost:6060/debug/pprof/heap
go tool trace trace.out                        # web UI on a random localhost port (-http addr)
```
- Pass the binary first when symbols are missing: `go tool pprof ./bin cpu.out`.
- flat = the entry's own cost, cum = entry plus descendants; recursive calls are counted once per location.
- Heap view selection: `-sample_index=alloc_space` (or flags `-alloc_space`, `-alloc_objects`, `-inuse_space`, `-inuse_objects`). `-sample_index` takes a name or index; default is the last value. Block/mutex: `-total_delay`, `-contentions`, `-mean_delay` (cli.go).

## Lesser-known features
- Diff two profiles: `-diff_base=old.pprof new.pprof` (percentages relative to the base; negative values appear, in graphs green = decrease, red = increase). `-base` subtracts a cumulative profile (block/mutex/allocs) collected earlier from the same process, so all values stay positive. `-normalize` rescales the source so totals match the base, to compare shapes between runs of different length. In `-proto` output the base samples carry label `pprof::base=true`.
- Delta profiles from a live server: `?seconds=N` on allocs, block, goroutine, heap, mutex, threadcreate returns the change over N seconds (net/http/pprof docs); `?gc=1` on heap runs a GC first; `?debug=1` is human-readable text with function names, `?debug=2` on goroutine prints full stacks like a panic dump (use this to read stuck goroutines without any tool); `debug=0` is the binary proto (default). CPU/trace: `?seconds=N` (cpu default 30).
- Merge profiles by listing several sources: `go tool pprof -proto a.pprof b.pprof > merged.pprof`. They must be of compatible kinds. Merge is a plain sum, so give them equal wall duration. URLs can be mixed in: pprof fetches and merges them (fleet-wide view).
- Labels: `pprof.Do(ctx, pprof.Labels("tenant","a","route","/x"), func(ctx){...})`; child goroutines inherit them. Only the CPU and goroutine profiles use labels (docs). Slice by label: `-tagfocus=tenant=a`, `-tagignore=...`, list with `-tags`, `-tagroot=route` / `-tagleaf=...` turn a tag into pseudo stack frames, `-tagshow/-taghide` choose which tags appear. Numeric tag ranges, e.g. `-tagfocus bytes=128kb:512kb` (README).
- Focus/filter: `-focus=re` (keep samples touching a match), `-ignore=re`, `-show=re`, `-hide=re`, `-show_from=re`, `-peek=re` (callers and callees of a function), `-noinlines`, `-lines|-files|-functions|-addresses` granularity, `-nodefraction`/`-edgefraction`/`-nodecount` for graph trimming, `-unit=ms`, `-divide_by`, `-trim`, `-call_tree`, `-drop_negative`, `-mean`.
- Output formats from the driver: `-top`, `-text`, `-tree`, `-peek`, `-traces` (every sample with its stack), `-raw`, `-tags`, `-comments`, `-list`, `-weblist` (source+asm in a browser), `-disasm`, `-dot`, `-svg/-png/-pdf/-gif/-ps`, `-callgrind` (KCachegrind), `-proto`/`-topproto` (re-encode/merge), `-output=file`. `-add_comment "..."` annotates a profile.
- Web UI (`-http`): Graph, Flame graph (with a caller/inverted view and diff mode when `-diff_base` is set; inlining shown by missing borders), Top, Peek, Source, Disassembly; `Config` menu saves refinements; `-no_browser` for headless/remote use (`-http=:8080` plus port forwarding).
- Remote/secure: `-seconds`, `-timeout`, `-tls_cert/-tls_key/-tls_ca`; `https+insecure://` skips verification. `-symbolize=none|local|remote` controls symbol lookup.
- Reading goroutine leaks cheaply: `curl 'localhost:6060/debug/pprof/goroutine?debug=1'` groups identical stacks with counts; `go tool pprof -base old http://.../goroutine` shows only growth.
- Trace to profile: `go tool trace -pprof=net|sync|syscall|sched trace.out > x.pprof` creates network-blocking, sync-blocking, syscall and scheduler-latency profiles analysable with `go tool pprof x.pprof`.
- Trace user annotations: `trace.NewTask(ctx,"order")` (spans goroutines via ctx; the viewer shows latency distribution per task type), `trace.WithRegion(ctx,"step",fn)` / `trace.StartRegion(ctx,"x")`+`End()` (same goroutine, nestable), `trace.Log(ctx,"category","message")`. `trace.IsEnabled()` is advisory.
- Flight recorder (Go 1.25, `runtime/trace`): `fr := trace.NewFlightRecorder(trace.FlightRecorderConfig{MinAge: 10*time.Second, MaxBytes: 1<<20}); fr.Start()`; later `fr.WriteTo(f)` snapshots the last seconds when the program detects a problem (slow request, failed health check). MinAge about 2x the window you care about; expect a few MB of trace per second (about 10 MB/s for a busy service). Open with `go tool trace snapshot.trace`.
- In the trace viewer ("View trace by proc"): STATS and PROCS rows, zoom tool (key 3), flow events show which goroutine woke which; the blog's lock-held-by-defer bug was found as a 100 ms gap with all goroutines linked to one goroutine.
- Parse traces programmatically: `golang.org/x/exp/trace` (experimental, per the 2024 blog).
- benchstat (golang.org/x/perf/cmd/benchstat; install `go install golang.org/x/perf/cmd/benchstat@latest`): input is `go test -bench` output; collect 10+ runs (ideally 20) with `go test -run='^$' -bench=. -count=10 > old.txt`, then `benchstat old.txt new.txt`. Flags (main.go): `-filter 'EXPR'`, `-table/-row/-col KEYS`, `-ignore KEYS`, `-alpha` (default 0.05), `-confidence` (0.95), `-format text|csv`. Filter syntax: `/format:json goos:linux .unit:(ns/op OR B/op)`, `.name`, `.fullname`, `.file`, `/{subname-key}`, `{file-key}`, `.unit`. Compare variants inside one file: `benchstat -col /format -row .name new.txt`. Sort: `key@alpha|num` or fixed order `/format@(gob json)` (also filters). Rename columns: `benchstat O=old.txt N=new.txt`. Stats are non-parametric (median, Mann-Whitney U-test); `assume=exact` unit metadata for noise-free metrics like binary size. `~` means no significant difference; `n=` is samples.
- benchstat tips from the docs: interleave before/after runs (build both with `go test -c` and alternate), pick a run count and stick to it, do not rerun until significant (multiple testing: about 5% of benchmarks show a "change" by chance at alpha 0.05).
- PGO: put a CPU profile at `<main package dir>/default.pgo`; `go build` uses it automatically (`-pgo=auto` is the default since Go 1.21; before that `-pgo=off`). `go build -pgo=/path/prof.pprof` to choose a file (applies to ALL main packages named in the command; build binaries separately), `-pgo=off` to disable. It rebuilds the whole program including stdlib and dependencies. Collect from production (e.g. `/debug/pprof/profile?seconds=30` from several instances at different times), merge with `go tool pprof -proto a b c > default.pgo`, commit it. Robust to source drift and to profiles taken from PGO-built binaries (iterative stability). Profiles are cross-OS/arch compatible. Microbenchmark profiles make poor PGO input.
- GODEBUG knobs (go.dev/doc/diagnostics): `gctrace=1` (GC events per collection), `inittrace=1` (package init time/allocs), `schedtrace=X` (scheduler events every X ms). Runtime stats: `runtime.ReadMemStats`, `debug.ReadGCStats`, `runtime.NumGoroutine`, `debug.WriteHeapDump`.

## Reading the output
- `top`: `flat flat% sum% cum cum% name`. High flat = the function itself is hot; high cum but low flat = it calls something hot (follow `-peek`/`-list`). Header shows duration and total samples; "Dropped nodes" means trimmed by `-nodecount`.
- Heap: `inuse_space` answers "who holds memory now / leak"; `alloc_space`/`alloc_objects` answer "who creates GC pressure". Compare two heaps with `-diff_base` for leaks.
- block/mutex: values are time (block: cumulative blocked time; mutex: waiting time attributed to the unlocker); mutex hot stack points at the code that held the lock too long, block hot stack points at the waiter.
- Graph: red nodes big cum, large font big flat, dashed edge = skipped nodes, solid = direct call, "(inline)" edge = inlined.
- Trace: gaps with idle procs = serialization (lock/channel); stacked "runnable" goroutines = scheduler latency; GC bands in STATS; flow events link cause to effect.

## Headless and agent use
```
go tool pprof -top -nodecount=25 -sample_index=alloc_space mem.out > top.txt
go tool pprof -top -diff_base=base.pprof new.pprof
go tool pprof -list 'hot\.Func' -output=list.txt cpu.out     # or -traces, -raw
go tool pprof -http=:8080 -no_browser cpu.out &              # then forward the port
curl -s 'http://localhost:6060/debug/pprof/goroutine?debug=2' | head -200
curl -so trace.out 'http://localhost:6060/debug/pprof/trace?seconds=5'
go tool trace -pprof=sync trace.out > sync.pprof && go tool pprof -top sync.pprof
benchstat -format csv old.txt new.txt
```
- All text reports are stable and parseable; avoid the interactive shell and `-web` in automation. `-top` prints to stdout; `-output` writes to a file.
- `go tool trace` serves HTTP only (`-http` default `localhost:0`); there is no text report except the `-pprof=` conversions.

## Gotchas
- Block and mutex profiles are empty until enabled with the runtime calls.
- Heap profile lags: it reflects the last completed GC; call `runtime.GC()` (or `?gc=1`) before dumping for accuracy. Default `MemProfileRate` samples, so small allocations can be missing; `-memprofilerate=1` in tests for exactness (slow).
- CPU profile covers on-CPU time only; a slow-but-idle service shows nothing: use trace, block, goroutine.
- CPU profile in `-buildmode=c-archive`/`c-shared` does not work by default on Unix (SIGPROF goes to the host program's handler); see StartCPUProfile docs.
- A profile too short or taken while idle is unrepresentative; for PGO use 30 s or more from several busy instances, equal durations when merging.
- `go test -cpuprofile` profiles the whole test run including setup; use `-bench` with `-run='^$'` to isolate.
- Concurrent `StartCPUProfile` calls return an error if already enabled.
- Profile names should not contain spaces when you create custom `pprof.NewProfile` profiles; `Add` panics on duplicate values.
- Inlining hides functions in text views; use `-noinlines` or `-lines`.
- The trace viewer page is tested on Chrome/Chromium only.

## Related
rust-bench (benchmark harnesses, similar compare flow), native.md (perf, Instruments for cgo/kernel), py-spy/memray for Python analogues.
