# bpf-tools: bpftrace and BCC (and libbpf-tools)
eBPF-based dynamic tracing on Linux. **bpftrace** is a high-level awk-like language (`probe /filter/ { action
}`) for one-liners and short scripts. **BCC** (BPF Compiler Collection) ships ~100 ready-made Python tools
(`offcputime`, `profile`, `funclatency`, `biolatency`, `runqlat`, `trace`, `argdist`, `memleak`, ...) and a
Python/Lua framework. **libbpf-tools** (in the BCC repo, `libbpf-tools/`) are the same tools rewritten in C with
CO-RE: single static binaries, no compiler at runtime. Linux only, needs root (or CAP_BPF + CAP_PERFMON).
Apache-2.0.
Checked against: bpftrace v0.27.1 (2026-10-24, master docs/man page), BCC v0.37.0 (2026-07-02) man pages and
INSTALL.md. Sources: https://github.com/bpftrace/bpftrace (`man/adoc/bpftrace.adoc`, `docs/language.md`,
`docs/stdlib.md`, `docs/migration_guide.md`, `CHANGELOG.md`, `tools/*.bt`), https://github.com/iovisor/bcc
(`man/man8/*.8`, `INSTALL.md`, `libbpf-tools/README.md`).

## How it works
- The tool compiles a small program to eBPF bytecode, the kernel verifier checks it (bounded loops,
  memory-safe), JIT compiles it, and it attaches to events: kprobes/kretprobes, fentry/fexit (BTF), tracepoints,
  uprobes/uretprobes, USDT, perf-event timers (`profile:hz:99`), software/hardware events, watchpoints,
  iterators. Aggregation (counts, histograms, stack counts) happens IN KERNEL in maps; user space reads the map
  at interval/exit. This is why it can trace very hot events cheaply.
- bpftrace uses LLVM at start-up (compile cost ~100s of ms; needs kernel BTF or headers for struct access); BCC
  compiles C with LLVM/clang at start-up (needs kernel headers/BTF, `linux-headers-$(uname -r)`); libbpf-tools
  are precompiled CO-RE (needs kernel BTF only).
- **Stacks**: `kstack`/`ustack` (bpftrace) or `-U/-K` flags (BCC) use frame-pointer walking in the kernel; user
  stacks need frame pointers in the target, otherwise they are truncated or bogus. `stack_mode` and
  `show_debug_info` control symbolization (bpftrace).
- Event delivery to user space (`printf`, `print`) is asynchronous through a ring/perf buffer: it can drop
  events and `exit()` is not instantaneous. Map updates are synchronous.
- Overhead scales with event rate x work per event, not with time. Tracing `sched_switch`, `malloc`, or
  per-packet functions can slow the target a lot (memleak: up to 100x in pathological cases per its man page);
  sampling (`profile`) costs almost nothing.

## Use it for / not for
- Use: off-CPU time and blocking stacks, run-queue and block-I/O latency histograms, per-function latency
  (`funclatency`), syscall/file/TCP tracing, who-calls-what counts (`stackcount`), lock contention
  (`klockstat`), custom questions on running production systems without restart, quick allocation leak triage
  (`memleak`).
- Not for: whole-program CPU profiling with rich UI (perf/samply), exact reproducible counts (valgrind),
  macOS/Windows (no eBPF; use dtrace/xctrace/ETW). Containers need privileged mode or
  `CAP_BPF`+`CAP_PERFMON`+`CAP_SYS_ADMIN`, host `/sys/kernel/debug`/tracefs mounts, and often host BTF.

## Setup and permissions
- Root or capabilities; kernel >= 4.1 for BCC basics (BCC INSTALL.md), ~5.x+ for fentry/BTF/CO-RE and ring
  buffer. Kernel config: `CONFIG_BPF_SYSCALL`, `CONFIG_BPF_JIT`, `CONFIG_BPF_EVENTS`, `CONFIG_DEBUG_INFO_BTF=y`
  recommended .
- Install: BCC Ubuntu/Debian `apt install bpfcc-tools linux-headers-$(uname -r)` then tools are named
  `<tool>-bpfcc` (e.g. `sudo opensnoop-bpfcc`); Fedora/RHEL `bcc-tools` puts them in `/usr/share/bcc/tools`.
  bpftrace from the distro package or release binaries (x86_64 and arm64 builds are published). libbpf-tools:
  `cd bcc/libbpf-tools && make`.
- Check support: `bpftrace --info` (kernel features, probe types, BTF, helpers) and `bpftrace -l
  'tracepoint:sched:*'`.
- Changing sysctls or loading kernel headers is a system change: ask the user.

## Core usage
- `sudo bpftrace -e 'profile:hz:99 /pid == 1234/ { @[ustack] = count(); }'` : CPU stack sampling, printed as a
  map on exit.
- `sudo bpftrace -e 'kprobe:vfs_read { @s[tid] = nsecs; } kretprobe:vfs_read /@s[tid]/ { @ns = hist(nsecs -
  @s[tid]); delete(@s, tid); }'` : latency histogram.
- `sudo offcputime -df -p PID 30 > out.folded` : blocked-time folded stacks (-> flamegraph).
- `sudo profile -af -p PID 30 > cpu.folded` : sampled CPU stacks, folded.
- `sudo funclatency -u -p PID 'c:read'` / `biolatency -D 10` / `runqlat -P 10` : latency histograms.
- `sudo trace -p PID 'r:c:malloc (retval == 0) "malloc failed, size=%d", arg1'` : conditional event print.
- `sudo bpftrace -l 'tracepoint:syscalls:*openat*'` (add `-v` for arguments) : discover probes.

## Lesser-known features
### bpftrace invocation
- **Program from `-e`, file, or stdin; child process** — `-c CMD` runs CMD, stops it after `execve` until USDT
  probes are attached, exits when it ends; `cpid` builtin and predicate `/pid == cpid/` filter to it. `-p PID`
  attaches and filters by PID (uprobes/USDT/hardware/profile attach only to that process).
- **JSON / file output** — `-f json` emits NDJSON (one JSON object per line) for machine parsing, `-o FILE`
  writes output to a file, `-B none|line|full` sets buffering, `-q` quiet. Compile-time warnings go to stderr
  (not stdout) since 0.27.1 so JSON stays clean.
- **Script parameters** — `bpftrace s.bt p1 -- --name=val --flag`; positional `$1`, `$2` and `getopt("name",
  default)` inside the script.
- **Dry run / probe filter** — `--dry-run` (parse, load, attach, exit), `--probe-filter REGEX` (only load
  matching probes from a big script), `-k` (log probe_read/map-lookup errors with source location), `--unsafe`
  (enable `system()` and `override()`; relaxes kprobe checks), `-v` / `-d verifier` (verifier log), `-d
  ast|codegen|codegen-opt|libbpf|dis`, `--no-feature uprobe_multi,kprobe_multi,kprobe_session`, `--debuginfo
  DIR[:DIR]` (extra DWARF search paths, uses build id, may use debuginfod), `--traceable-functions FILE`, `--fmt
  FILE` (reformat a script), `--usdt-file-activation`.
- **Config block and env vars** — put `config = { stack_mode = perf; max_map_keys = 16384; missing_probes =
  warn; }` at the top of a script, or set `BPFTRACE_<NAME>` env (env wins). Useful keys: `max_map_keys` (default
  4096), `max_strlen` (1024), `perf_rb_pages` (event drops), `stack_mode` (`bpftrace|perf|raw|build_id`),
  `cache_user_symbols` (`PER_PROGRAM|PER_PID|NONE`; ASLR + many processes), `lazy_symbolication`,
  `print_maps_on_exit`, `missing_probes` (`error|warn|ignore`: default error since 0.24), `show_debug_info`
  (file:line in stacks via blazesym), `unstable_dw_ustack` (DWARF user stack unwinding, unstable),
  `unstable_tseries`. Env-only: `BPFTRACE_BTF` (custom BTF file; required for `args` in tracepoints on BTF-less
  kernels since 0.25), `BPFTRACE_VMLINUX`, `BPFTRACE_KERNEL_SOURCE`, `BPFTRACE_COLOR`.

### bpftrace probes and functions
- **Probe types** (short names): `kprobe`/`kretprobe` (`k`/`kr`), `fentry`/`fexit` (`f`/`fr`, BTF typed `args`,
  lower overhead), `tracepoint` (`t`), `rawtracepoint` (`rt`), `uprobe`/`uretprobe` (`u`/`ur`, supports
  wildcards, `uprobe:/lib/x86_64-linux-gnu/libc.so.6:malloc`), `usdt`, `profile:hz:99|us:N|ms:N|s:N` (per-CPU
  timer), `interval:s:5` (one CPU, for periodic output), `software:`/`hardware:` (perf events with sample
  counts), `watchpoint:0xADDR:8:rw` (hardware memory watch, experimental), `iter:` (task/file iterators),
  `begin`/`end` (older docs: `BEGIN`/`END`), `self`, plus `test` / `bench` probes run via `bpftrace
  --test`/`--bench`.
- **Maps and aggregations** — `count()`, `sum()`, `avg()`, `min()`, `max()`, `stats()` (count/total/avg; fields
  `.count .total .avg` addressable in newer versions), `hist(x[,k])` (log2, k = sub-buckets 0..5),
  `lhist(x,min,max,step)`, `tseries(x, interval, n[, "avg|max|min|sum"])` (time series; unstable flag).
  `print(@m, top, div)` prints only the top N and scales values. `clear(@m)`, `delete(@m, key)`, `zero(@m)`;
  `delete(@m)` clears an explicit-key map. Maps print automatically on exit; `print_maps_on_exit=false`
  disables.
- **Stacks and symbols** — `kstack(N)`, `ustack(N)` (limit depth), `kstack(perf)` / `ustack(raw)` (override
  mode), `ksym()`, `usym()`, `dw_ustack` (DWARF-unwound user stacks, unstable), `-p PID` helps user symbol
  resolution. `@[kstack] = count()` plus `stackcollapse`-style post-processing (or use BCC `-f`).
- **Handy builtins** — `comm`, `pid`/`tid` (namespace-aware since 0.24; `pid(init)` for host ids), `cpu`,
  `nsecs`, `elapsed`, `cgroup`, `cgroup_path()`, `uid`, `retval`, `args` (tracepoint/fentry; `args.name` on
  current versions, `args->name` in older ones), `arg0..argN`, `probe`, `func`, `str(ptr)`, `buf()`, `path()`,
  `strftime()`, `ntop()`, `kaddr()`, `offsetof()`, `printf()`, `signal(SIGUSR1)` (send a signal), `override(rc)`
  (fault injection, needs `--unsafe` and kernel support), `system()` (unsafe), `skboutput()` (pcap dump),
  `exit()`.
- **Kernel/user function calls** — newer: `kfunc::name(...)`, `helper::name(...)`; `for` loops over maps and
  open-coded iterators (`iter_task`, `iter_threads`...), macros, `import` of script libraries.
- **Per-thread scratch variables and maps** — `$x` (block scoped since 0.22), `@x` global map, `@x[tid]`
  per-thread state; the classic entry/return latency pairing needs `delete(@start, tid)` to avoid leaks (maps
  are bounded by `max_map_keys`).
- **Ready-made scripts** — `tools/*.bt` in the repo: `biolatency`, `biosnoop`, `biostacks`, `runqlat`,
  `runqlen`, `opensnoop`, `execsnoop`, `tcpconnect`, `tcplife`, `tcpretrans`, `syscount`, `vfsstat`, `cpuwalk`,
  `ssllatency`, `sslsnoop`, `undump`, `writeback`, `xfsdist`... Distro packages usually install them under a
  `tools/` dir (path varies; check the package file list).

### BCC tools: options worth knowing
- **offcputime** — `-f` folded, `-d` delimiter between kernel and user stacks, `-p PID`/`-t TID`, `-u` user
  threads only, `-k` kernel threads only, `-U`/`-K` stack side, `-m MIN_US` (e.g. `-m 1000` drop sub-ms waits),
  `-M MAX_US`, `--state 2` (only TASK_UNINTERRUPTIBLE = disk waits; bitmask see sched.h), `--stack-storage-size
  N` (if it says stack traces were lost). `offwaketime` pairs the blocked stack with the waker's stack (who woke
  me).
- **profile** — `-F HZ` or `-c COUNT`, `-f` folded, `-a` (annotate `_[k]`), `-d`, `-U`/`-K`, `-L TID`/`-p PID`
  (comma lists), `-C CPU`, `-I` include idle stacks, `--cgroupmap` (profile cgroups from a BPF map),
  `--stack-storage-size`.
- **funclatency** — pattern syntax `[lib:]func` (`c:read`, `:vfs_*` wildcards; `-r` for regex; `t:` tracepoints,
  `u:` USDT also supported): `-u` microseconds, `-m` ms, `-F` one histogram per matched function, `-i SEC -d
  SEC`, `-T` timestamps, `-l LEVEL` for recursive/nested calls, `-p PID`.
- **trace** — `[{p,r}]:[lib]:func[(signature)] [(predicate)] "fmt", args`, `t:category:event`, `u:lib:probe`;
  `arg1..arg6`, `retval`, `@user` for user strings (`arg2@user`), `-U`/`-K` stacks, `-M N` stop after N events,
  `-f`/`-n` string and name filters, `-Z N` string size, `--uid`, `-c CGROUP`, `-t -T -C` columns, offsets
  `func+0x38`, signatures `p::SyS_nanosleep(struct timespec *ts) "%lld", ts->tv_nsec`, `-s libs` build-id user
  stacks.
- **argdist** — aggregate argument/return values without events: `argdist -H 'p::__kmalloc(u64 size):u64:size'`
  (histogram), `-C 'p:c:malloc(size_t size):size_t:size:size==16'` (counts with filter), `$latency`,
  `$entry(arg)`, `$retval`, `-T TOP`, `-i`, `-n`, `-I header`.
- **stackcount** — count unique stacks that hit functions/tracepoints/USDT: `stackcount -P -U 'c:malloc'`, `-s`
  offsets, `-r` regex, `-f` folded (for flame graphs), `-D SEC`.
- **memleak** — `memleak -p PID -a`, `-c 'cmd'`, `-s N` (sample every Nth alloc: lowers overhead), `-z/-Z` size
  window, `-o MS` (only allocations older than MS: removes false positives), `-T N` top stacks,
  `--combined-only`, `--wa-missing-free`, `-O OBJ` (non-libc allocator), interval/count positional args.
- **Histogram family** — `biolatency -D` (per disk) `-F` (per IO flag) `-Q` (include queue time) `-j` (JSON
  dict) `-e` (sum/avg), `runqlat -P|-L|--pidnss` (per PID, TID, PID namespace; `--pidnss` for containers),
  `cpudist -O` (off-CPU time) `-P`, `-p`, `-m`; `biolatpcts`, `biopattern`, `runqslower` (only run-queue delays
  over a threshold), `funcslower`, `funcinterval`.
- **Others** — `klockstat` (lock hold and wait), `syscount -L` (latency) `-e ERRNO`, `tplist` (list
  tracepoints/USDT of a binary or process), `bpflist` (list BPF programs), `criticalstat` (irq/preempt-off
  sections), `deadlock`, `llcstat` (LLC misses per process), `tcptop`, `tcplife`, `tcpretrans`, `filetop`,
  `dcstat`, `cachestat`, `execsnoop`, `exitsnoop`, `sslsniff`, `threadsnoop`.
- **libbpf-tools** — same names without `.py`, e.g. `./offcputime`, `./runqlat`; faster start, lower memory,
  need BTF; some flags differ slightly from BCC: check `--help`.

## Reading the output
- **Histograms** (`hist`, BCC `|****|`): buckets are `[low, high)` powers of two (`[1M, 2M)`); read the shape
  (bimodal = two code paths or cache hit vs miss) and the tail, not the mean. `lhist` adds under/overflow
  buckets.
- `@[stack]: N` entries are sorted ascending in bpftrace map prints (hottest last). `print(@, 10)` shows only
  the top 10.
- **Off-CPU time** is cumulative per stack across threads, in microseconds (BCC) or ns (perf offcpu); idle
  threads waiting on a queue dominate unless you filter (`-p`, `--state 2`, `-m`). It is a latency source map,
  not a CPU profile.
- Units differ: BCC default microseconds (`-m` ms), bpftrace `nsecs`, `perf` offcpu-time ns.
- `Lost N events` / `Possibly lost N samples`: raise `perf_rb_pages` (bpftrace) / `-b` buffer pages (trace) or
  aggregate in kernel instead of printing per event.

## Headless and agent use
- Always bound the run: `duration`/count args (BCC `10 1`), `-d`, `-M N`, or `interval:s:30 { exit(); }` in
  bpftrace, and run under `timeout 60`. Never leave an unbounded tracer running.
- Aggregate in kernel, print small: `@[comm] = count()`, `hist()`, `print(@m, 20)`; avoid `printf` in hot probes.
- Machine-readable: `bpftrace -f json -o out.json ...`; BCC folded output `-f` to files; `biolatency -j`.
  Example pipeline: `sudo timeout 40 offcputime -f -p PID -m 1000 30 > /tmp/off.folded; awk '{n=$NF; sub(/
  [0-9]+$/,""); s[$0]+=n} END{for(k in s) print s[k], k}' /tmp/off.folded | sort -rn | head -15`.
- Probe discovery before writing programs: `bpftrace -lv 'tracepoint:sched:sched_switch'`, `bpftrace -lv 'struct
  task_struct'`, `tplist -p PID`.

## Gotchas
- Syntax drift across versions: `BEGIN`/`END` vs `begin`/`end`; `args->x` vs `args.x`; tracepoint `args` needs
  BTF from 0.25; `pid`/`tid` namespace semantics changed in 0.24; missing probes are an error since 0.24 (set
  `missing_probes = warn` for wildcards); block-scoped variables since 0.22. Check `bpftrace --version` and the
  migration guide before copying scripts from the web.
- Kernel probes: functions can be inlined or absent (kprobe attach fails); prefer tracepoints or `fentry`.
  `notrace`/blacklisted functions are refused (unless `--unsafe`).
- User-space: `uprobe` on a stripped binary has no names; USDT needs a binary built with probes; a uprobe adds a
  trap per call (heavier than kprobe); user stacks need frame pointers.
- `printf` in a probe that fires 1M/s will drop events and slow the target; aggregate instead.
- Per-`tid` start-time maps leak when the return probe never fires (exceptions, killed threads); bound with
  `max_map_keys`.
- Containers/VMs: tracefs not mounted, missing BTF, or no `CAP_PERFMON` make attach fail with confusing errors:
  run `bpftrace --info`.
- BCC tools rebuild C on each start; with missing headers they fail with compile errors: install
  `linux-headers-$(uname -r)` or use libbpf-tools. Ubuntu tool names carry the `-bpfcc` suffix.

## Related
`flamegraphs` (render `profile -f` / `offcputime -f` / `stackcount -f`), `perf` (counters, off-CPU via
`--off-cpu`, no BPF compile step, perf sched/trace), `heaptrack` (full allocation tracking vs memleak sampling),
`valgrind` (exact but slow).
