# perf (Linux perf_events tooling)
`perf` is the profiler shipped in the Linux kernel tree (`tools/perf`, distro packages `linux-tools-*` /
`perf`). It is a front end to the kernel `perf_event_open(2)` interface: hardware PMU counters, software events,
tracepoints, kprobes/uprobes, plus AUX-area tracers (Intel PT, CoreSight). Linux only; the perf binary should
match the running kernel version. GPL-2.0.
Checked against: perf man pages dated 2026-01-13 (Linux tree, ~6.19; man7.org), no local perf available on this
Mac. Sources:
https://man7.org/linux/man-pages/man1/perf-{record,report,script,stat,annotate,c2c,mem,diff,sched,trace,list,config,data,inject,lock,ftrace,probe,archive}.1.html

## How it works
- **Counting** (`perf stat`): kernel PMU counters read at exit/interval; no samples, near-zero overhead. When
  more events are requested than hardware counters, the kernel multiplexes and perf scales the value (shown as
  `(xx.xx%)` of time the event was live; `--no-scale` disables scaling).
- **Sampling** (`perf record`): a counter overflows every N events (`-c N`) or at a target rate (`-F hz`, kernel
  adapts the period; `--strict-freq` makes perf fail rather than throttle). Each sample (ip, tid, time, optional
  callchain/regs/stack) goes into a per-CPU (or per-thread) mmap ring buffer (`-m` pages) that perf drains to
  `perf.data`. Full ring buffer = `LOST` events (a "lost samples" warning means incomplete data).
- **Skid**: the reported ip is where the interrupt landed, not the guilty instruction. Event modifier `:p` /
  `:pp` / `:ppp` (or `:P` = max detected) requests PEBS (Intel) / IBS (AMD) precise sampling. Levels: 0
  arbitrary skid, 1 constant skid, 2 zero skid requested, 3 zero skid guaranteed.
- **Call graphs** (`--call-graph`): `fp` (frame pointers, default, cheap, needs `-fno-omit-frame-pointer` for
  user code; kernel uses its own unwinder FP or ORC), `dwarf[,size]` (copies N bytes of user stack per sample,
  default 8192, unwound offline from .eh_frame/DWARF; big files, truncated deep stacks), `lbr` (Intel hardware
  branch records; user stack only, shallow, cannot combine with branch-stack sampling), `fp,defer` (new:
  deferred user callchains collected on return to user space).
- **Off-CPU**: normal CPU sampling never sees blocked time. Use `--off-cpu` (BPF) or `perf trace`/`perf
  sched`/tracepoints.
- **Data model**: `perf.data` is a header plus event records (SAMPLE, MMAP2, COMM, FORK, ... ). Symbolization
  happens at report time using build-ids recorded in the file and the local buildid cache `~/.debug`; a binary
  replaced after recording gives wrong or missing symbols.
- Inlined frames are shown only with `--inline` (needs DWARF + addr2line); JIT code needs `/tmp/perf-<pid>.map`
  or `perf inject --jit` with jitdump.

## Use it for / not for
- Use: CPU hotspots on any native/JIT code, hardware-counter questions (IPC, cache and branch misses, top-down),
  kernel time, scheduler latency, syscalls, false sharing (c2c), lock contention, tracepoint/uprobe questions,
  before/after comparison (diff).
- Not for: wall-clock timing of whole commands (hyperfine), allocation tracking (heaptrack), exact instruction
  counts independent of noise (valgrind callgrind), macOS/Windows (use samply or platform tools). Inside
  VMs/containers PMU events are often absent (`<not supported>`); fall back to `-e cpu-clock`.

## Setup and permissions
- `kernel.perf_event_paranoid` (kernel docs): `-1` all allowed, `0` no raw tracepoints without CAP, `1` no
  CPU-wide events for unprivileged, `2` default on most distros (user-space only for unprivileged), `3`/`4`
  distro patches deny everything. Changing it needs root: ask the user first.
- Kernel symbols need `kernel.kptr_restrict=0` or root, else kernel frames are unresolved addresses.
- Containers: need `--cap-add=PERFMON` (or `SYS_ADMIN`) and a seccomp profile allowing `perf_event_open`.
- `perf record --setup-filter=pin` (root, once) pins a BPF filter so regular users can later use `--filter` BPF
  expressions.
- Debug info: `perf report --symfs DIR` for a copied sysroot; `--debuginfod[=URLs]` (record/report) fetches
  missing debug files; `perf archive` bundles build-id files so `perf.data` can be analysed on another machine.

## Core usage
- `perf stat -d -r 5 -- ./prog` : counters with repeats (+ mean and variance); `-d -d -d` adds more
  cache/TLB/prefetch events.
- `perf record -F 999 --call-graph dwarf,16384 -o p.data -- ./prog` : CPU profile of a command (or `-p PID --
  sleep 30`, or `-a` system wide).
- `perf report -i p.data --stdio --no-children -s comm,dso,sym --percent-limit 1 | head -80` : text report.
- `perf annotate --stdio -s SYMBOL` : per-instruction heat (with source if DWARF).
- `perf script -F comm,tid,time,ip,sym | stackcollapse-perf.pl | flamegraph.pl > fg.svg` : export for flamegraphs.
- `perf trace -s -p PID` : syscall summary (cheaper than strace). `perf sched record/timehist`, `perf c2c
  record/report`, `perf diff old.data new.data`.

## Lesser-known features
### Capturing: control, scope, rotation
- **Start disabled, toggle from a script** — `perf record -D -1 --control fifo:ctl.fifo,ack.fifo -e cycles --
  cmd`; write `enable`, `disable`, `snapshot`, `stop`, `ping`, `evlist [-v|-g|-F]`, or `enable <event>`/`disable
  <event>` into the fifo (`--control fd:N,M` for inherited fds). Same flag exists in `perf stat`. Lets a
  benchmark harness profile only the measured region.
- **Time-window sampling** — `-D 10-20,30-40` (msecs): wait 10, record 10, wait 10, record 10...; `-D N` plain =
  skip startup N ms.
- **Ring-buffer / continuous capture** — `--overwrite` (flight-recorder, newest data overwrites oldest) with
  `--switch-output=signal|SIZE|TIME` (e.g. `--switch-output=2G`, `=10m`); SIGUSR2 dumps a timestamped
  `perf.data.<ts>`. `--switch-max-files=N` keeps only N files; `--switch-output-event EVENT` dumps when a
  (non-recorded) event fires, e.g. a tracepoint for an error. `--switch-output` implies `--timestamp-filename
  --no-buildid --no-buildid-cache`.
- **Size and file hygiene** — `--max-size=2G` stops recording at a size; `-z[N]` (`--compression-level`)
  compresses records (zstd); `--timestamp-filename`; `-n` (`--no-samples`) for counting-only side data.
- **Parallel streaming** (large machines) — `--threads=cpu|core|package|numa` or explicit `0,2-4/2-4:1,5-7/5-7`
  (cpumask/affinity per writer thread); output becomes a directory of per-thread files; avoids LOST records.
- **Scope shaping** — `--all-kernel`/`--all-user` (`-K`/`-U` on `perf mem record`, `-k`/`-u` on c2c), `-G
  cgroup1,cgroup2` (restrict to cgroups), `--all-cgroups` (record cgroup ids), `-u UID`, `-C cpus`,
  `--exclude-perf` (drop perf's own samples), `--per-thread`, `-i` (no-inherit children), `-r PRIO` realtime
  perf.
- **Faster startup on huge hosts** — `--synth=no|task|mmap|cgroup|all`, `--num-thread-synthesize N`,
  `--tail-synthesize`.
- **Kernel disassembly** — `--kcore` saves `/proc/kcore` next to the data so `perf report`/`annotate` show the
  exact running kernel code (kprobes, alternatives patched).

### New and powerful recording modes
- **Off-CPU profile (BPF)** — `perf record --off-cpu -F 999 --call-graph fp -- cmd`: software event
  `offcpu-time`, sample period = ns blocked. FP stacks only. `--off-cpu-thresh MS` (default 500) emits direct
  samples for long sleeps; the rest are accumulated and appended. Needs root for BPF.
- **Latency (wall-clock) profile for multithreaded code** — `perf record --latency ...` then `perf report
  --latency` (or `-s latency,comm`). The `Overhead` column is CPU time; the `Latency` column weights each sample
  by 1/parallelism, i.e. wall-clock. Doc example: function A 9 s on 1 thread vs B 1 s on 128 threads: CPU
  overhead says B 93%, latency says A 90%. Filter by concurrency with `perf report --parallelism 1` (sequential
  phases only) or sort key `parallelism`.
- **Sample filters (BPF)** — `perf record -e cycles --filter 'period > 1000, cpu == 1'` or `-d --filter 'mem_op
  == load, mem_lvl > l1'`; terms: ip, tid, pid, cpu, time, addr, period, weight, ins_lat, retire_lat, mem_op,
  mem_lvl, uid, gid... operators `== != > >= < <= &`; root needed unless pinned via `--setup-filter`.
- **Data addresses and types** — `-d` (data addr), `--phys-data`, `-W` (weight: memory latency / TSX abort
  cost), `--sample-cpu`, `--data-page-size`, `--code-page-size`; then `perf report --mem-mode -s
  mem,snoop,tlb,symbol_daddr` or `perf annotate --data-type[=TYPE]` / `perf mem report -T` (data-type profile
  via DWARF: which struct fields are hot). `perf annotate --code-with-type` overlays types on memory
  instructions; `--type-stat` gives coverage.
- **Branches and LBR** — `-b` / `-j any,u,...` branch stack; `perf report -b`/`--branch-history`;
  `--total-cycles` sorts basic blocks by sampled cycles; `perf script -F +brstackinsn --xed`; `--stitch-lbr`
  (record with `--call-graph lbr`) rebuilds deeper stacks.
- **Intel PT / AUX** — `-e intel_pt//u`, `-S` snapshot mode, `--aux-sample`, `perf script --itrace=i0ns
  --insn-trace=disasm` (`--call-trace`, `--call-ret-trace`) for instruction-exact traces; address filters via
  `--filter 'filter func @ ./bin'`.
- **Precise modifiers and metrics** — `-e cycles:pp`, `:P`; `perf list` shows `Metric Groups` and metrics (`perf
  list metric`, `perf list metricgroup`, `--details` to see the event formula, `-j` JSON, `--deprecated`).
- **User regs / stack** — `--user-regs=ax,bx` / `-I` (intr regs); usually only needed for custom unwinding scripts.

### Counting (`perf stat`) extras
- **Top-down** — `perf stat --topdown -a -- sleep 5`; `--td-level N` deeper levels (less accurate; drill with
  `-M tma_frontend_bound_group`). `-M metric,metricgroup` computes named metrics, `--metric-only`,
  `--metric-no-group`, `--metric-no-threshold`.
- **Interval and per-X aggregation** — `-I 1000 [--interval-count N] [--interval-clear] [--summary]`;
  `--per-core|--per-socket|--per-die|--per-cluster|--per-cache|--per-node|--per-thread`, `-A` no aggregation
  (per CPU), `--timeout MS`.
- **Machine-readable** — `-x,` CSV; `-j` JSON (see "JSON FORMAT" section); `--table` shows per-run values with
  deviation for `-r N`; `-r N --null` = timing only.
- **Hooks for repeatable runs** — `--pre 'cmd'` / `--post 'cmd'` around each run, `--sync`.
- **Cgroups** — `-G cg` and `--for-each-cgroup cg1,cg2` (regex ok) expand events per cgroup.
- **BPF counters** — `--bpf-counters` (or modifier `:b`, config `stat.bpf-counter-events=`) shares hardware
  counters between concurrent perf stat sessions; `-b PROGID` counts events for a BPF program.
- **SMI and hybrid CPUs** — `--smi-cost`; hybrid Intel: `-e cpu_core/cycles/,cpu_atom/...`, `--cputype
  core|atom`, `--hybrid-merge`.
- **Intel TPEBS** — `--record-tpebs` plus `--tpebs-mode mean|min|max|last` for `:R` retire-latency events
  (Granite Rapids+).

### Analysis views
- **Sort keys** (`perf report -s`): comm, pid, tgid, dso, symbol, srcline, srcfile, symoff, cpu, socket, cgroup,
  parallelism, latency, overhead_sys/us (kernel vs user split of overhead), sample (count), period, time
  (bucketed by `--time-quantum`, default 100ms: a timeline of hot symbols), weight/ins_lat/retire_lat,
  type/typeoff, plus branch (`symbol_from/to`, `mispredict`, `cycles`) and mem (`mem`, `snoop`, `tlb`,
  `dcacheline`, `symbol_daddr`) keys. Choosing `symbol` adds `IPC` and `IPC Coverage` columns when
  cycles+instructions were sampled.
- **Hierarchy and fields** — `-H/--hierarchy` nested dso>sym view; `-F overhead,sample,period,sym`
  selects/orders columns; `--percentage relative|absolute`;
  `--call-graph=<print_type,threshold[,print_limit],...>` call-graph shaping (e.g.
  `--call-graph=graph,0.5,callee`); `--max-stack N`; `--ignore-callees=REGEX`; `-G` inverted (caller view);
  `--children`.
- **Slicing** — `--time 10%/1,10%/2` or `--time 1234.5,1235.0` (absolute, or percent slices) to split a profile
  into phases; `--comms`, `--tid`, `--dsos`, `--symbols`, `--symbol-filter`, `-c`. Slicing around events:
  `--switch-on EVENT --switch-off EVENT` and `--show-on-off-events`.
- **perf report --tasks / --mmaps / --stats / -I / --header-only / -T** : task tree, mapping list, event counts
  (incl. LOST), build/env info, per-thread totals (record with `-s`).
- **perf diff** — `perf diff -c delta|ratio|wdiff|cycles|delta-abs [-b] [--cycles-hist] [-F] old.data new.data`;
  baseline is first file; `-o N` order; `--stream` compares hot callchain streams; `-F` shows formula. Default
  `delta-abs`; set `diff.compute`.
- **perf c2c** (false sharing, Intel/AMD/Arm SPE) — `perf c2c record -a -- sleep 5` (defaults add `-W -d
  --phys-data --sample-cpu`, events `mem-loads,ldlat=30` and `mem-stores`); `perf c2c report --stdio -NN
  --coalesce tid,iaddr` (`-d tot|rmt|lcl|peer` HITM type, `-c` coalescing, `--double-cl` for adjacent-line
  prefetchers). Look at "Shared Cache Line Distribution" sorted by remote HITM and per-offset sharing.
- **perf mem** — `perf mem record -t load|store|load,store ...` then `perf mem report -s mem,sym`; `-T`
  data-type profile.
- **perf sched** — `perf sched record -- cmd`; `latency` (per-task max/avg delay), `timehist -V -w -M -n --state
  -I` (per-event wait/sched delay/run time, CPU visual, wakeups, migrations, next task, switch-out state,
  idle-only; `-s` summary), `map`, `replay`. `timehist -P` pre-migration wait.
- **perf trace** — `-s` summary, `--summary-mode thread|total|cgroup`, `--errno-summary`, `--duration 5` (only
  syscalls over 5 ms), `--failure`, `-e 'epoll_*,!futex'` globs/negation, `-F all|min|maj` page faults,
  `--sched`, `--call-graph dwarf` per syscall, `--bpf-summary` (live-mode summary aggregated in BPF: low
  overhead).
- **perf lock** — `perf lock record`/`report`, and BPF live mode `perf lock contention -b -a -- sleep 5`
  (options `-l` lock address, `-o` owner, `-Y` type filter, `-L` lock filter, `-S` callstack filter,
  `--max-stack`, `-G` cgroup). Injectable delay `-J`.
- **perf ftrace** — `perf ftrace -G func_graph_fn -- cmd`; `perf ftrace latency -T func -b` (BPF function
  latency histogram, `-n` nsec, `--min-latency`, `--max-latency`, `--bucket-range`).
- **perf probe / SDT** — `perf probe -x ./bin func` creates uprobes; for SDT/USDT first `perf buildid-cache
  --add ./bin`, then `perf probe sdt_provider:event`. `perf data convert --to-json out.json` or `--to-ctf dir`
  (`--tod` wall-clock times) to export.

### Scripting and export
- **`perf script -F`** fields: comm, tid, pid, time, cpu, event, ip, sym, dso, symoff, srcline, period, brstack,
  brstacksym, brstackinsn, callindent, insn, disasm, srccode, ipc, iregs, uregs, cgroup, flags... Add/remove
  from defaults: `-F +srcline,-cpu`; per type: `-F sw:comm,tid,ip,sym`, `-F trace:time,trace`.
- **`perf script -s lang`** — `perf script -g python` generates a starter script; run with `perf script -s
  my.py` (Python; Perl also supported) for custom aggregation. `--dlfilter FILE` (C shared object, see
  `perf-dlfilter(1)`) filters samples natively with `--dlarg`; `--list-dlfilters`.
- **`--show-*-events`** (task, mmap, switch, lost, bpf, cgroup, text-poke), `--reltime`, `--deltatime`, `--ns`,
  `--header-only`, `-L` (latency attributes).
- **`perf inject`** — `--jit` merges jitdump files into the data with injected ELF images (for annotate on JIT
  code); `--buildids`, `--itrace` synthesizes instruction/branch samples from PT; `--strip`;
  `--convert-callchain` (turn DWARF into FP-style chains: smaller report cost).

### Config
- `perf config -l`; `~/.perfconfig` keys include `report.children`, `report.percent-limit`,
  `call-graph.record-mode`, `call-graph.dump-size`, `call-graph.print-type`, `annotate.disassembler_style`,
  `annotate.objdump`, `record.call-graph`, `record.debuginfod`, `top.call-graph`, `diff.compute`,
  `trace.show_duration`, `stat.bpf-counter-events`.

## Reading the output
- `Overhead` is percent of samples (or of event period when `-c`). With callchains, `Children` (inclusive) vs
  `Self` (exclusive): children includes callees; sorted by children, `main` is 100%. Use `--no-children` to find
  the actual burners; use children to find the subtree to cut.
- `[.]` user, `[k]` kernel; `[unknown]` = no symbols / stripped / no build-id match.
- `perf stat`: `<not counted>` = event never scheduled (multiplexing, no PMU), `<not supported>` = no event on
  this CPU/VM. `insn per cycle < 1` suggests memory stalls; > 2-3 healthy on modern cores.
- Percent in `perf annotate` is relative to the function by default; `--percent-type
  global-period|local-hits|...` changes the base. Skid makes the hot line the instruction after the stall.
- Different `-F` or `-c` between old/new runs makes diffs meaningless: record both with identical settings.

## Headless and agent use
- Text only: `--stdio`, add `-q` to drop headers, `-t,` or `--field-separator` for columns, `--percent-limit
  0.5`, `-n` show sample counts, `--header-only`, `head`.
- Compact summaries: `perf report --stdio --no-children -s sym -F overhead,sym -q --percent-limit 1 | head -30`;
  `perf script -F comm,pid,tid,sym | sort | uniq -c | sort -rn | head`.
- JSON: `perf stat -j -r 5 ... 2> out.json`; `perf data convert --to-json out.json` (large; filter with
  jq/python, `--time` slice first).
- Pipeline: `perf record -F 999 -g -o /tmp/p.data -- cmd >/dev/null; perf report -i /tmp/p.data --stdio
  --no-children -q --percent-limit 2 | head -60`.

## Gotchas
- `perf report` of a pre-existing `perf.data` needs the same binaries (build-ids): archive with `perf archive`,
  and keep default build-id caching on. `--switch-output` disables build-id collection by default.
- DWARF mode: default 8 KB stack truncates deep Rust/C++/Go stacks; raise with `dwarf,16384`; files get large
  (use `-z`, lower `-F`).
- Stripped binaries or missing frame pointers (`-fno-omit-frame-pointer`; Rust `-C force-frame-pointers=yes`)
  give broken stacks with `fp`. libc often lacks FP: stacks end at libc frames.
- `perf record -a` of the system includes perf itself: add `--exclude-perf`. Short targets: sample rate vs run
  length (`-F 999` for 50 ms = 50 samples; use higher `-F`, loop the work, or `perf stat`).
- `perf trace` is cheaper than `strace` but can drop events; `-m` bigger buffers, `--no-inherit` for threads.
- Max `-F` limited by `kernel.perf_event_max_sample_rate`; throttling messages in dmesg mean actual rate is lower.
- Virtualization/cloud: no hardware events; use `-e cpu-clock` (hrtimer sampling) and software events.

## Related
`flamegraphs` (visualize `perf script` output), `samply` (no root, cross-platform UI), `bpf-tools` (richer
off-CPU/latency histograms), `valgrind` (exact counts), `hyperfine` (wall time).
