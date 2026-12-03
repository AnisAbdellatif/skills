# Flame graphs: FlameGraph scripts, inferno, cargo-flamegraph, speedscope
Flame graphs visualize aggregated stack samples. Four tools cover the ground: Brendan Gregg's Perl FlameGraph
scripts (`stackcollapse-*.pl` + `flamegraph.pl` + `difffolded.pl`, CDDL-1.0,
https://github.com/brendangregg/FlameGraph), inferno (Rust port, much faster collapsers, `cargo install
inferno`, CDDL-1.0), cargo-flamegraph (`cargo install flamegraph`, drives perf/dtrace/blondie then inferno,
Rust-centric but works on any binary via `flamegraph`), and speedscope (interactive viewer, `npm i -g
speedscope`, MIT).
Checked against: FlameGraph master scripts (read July 2026), inferno 0.12.8 source (`Cargo.toml`),
cargo-flamegraph v0.6.15 (2026-11-02), speedscope v1.25.0 (2025-12-03). Sources: the repos' READMEs and scripts
(`flamegraph.pl --help`, `src/bin/*.rs` of inferno),
https://www.brendangregg.com/FlameGraphs/{cpuflamegraphs,offcpuflamegraphs,memoryflamegraphs}.html,
https://www.brendangregg.com/blog/2014-11-09/differential-flame-graphs.html, speedscope wiki "Importing from
custom sources".

## How it works
- **Folded format** is the lingua franca: one line per unique stack, frames root-to-leaf joined by `;`, then a
  space and a count: `main;a;b;c 4`. A collapser (`stackcollapse-*`) turns profiler output into it, merging
  identical stacks. `flamegraph.pl` renders the SVG.
- **x-axis is not time**: width = share of samples containing that frame; siblings are sorted alphabetically. y
  = stack depth (root at the bottom, or top with `--inverted`/icicle). Colour is meaningless unless the palette
  says so. A wide frame whose top is flat (no children) = self time; look at plateaus.
- **Counts can be anything**: samples, microseconds off-CPU, bytes allocated, I/O counts. Use `--countname
  us|bytes|calls` so tooltips are right, and `--colors io|mem|wakeup|chain` for convention.
- **Annotations**: a frame name suffix `_[k]` kernel, `_[i]` inlined, `_[j]` JIT, `_[w]` waker is only used by
  palettes (e.g. `--colors=java`). A frame named `-` renders gray (use as a user/kernel or stack separator).
- Rendering is O(unique stacks): collapse first, `grep`/`awk` the folded file, then render. An optional third
  column (count from file 2) triggers the differential mode.
- **Flame chart** (`--flamechart`) is different: keeps time order, does not merge stacks; for traces or
  sequences, not for aggregated profiles.

## Use it for / not for
- Use: finding which call paths consume CPU, allocations, off-CPU time, or I/O at a glance; sharing a static
  SVG; before/after comparison; filtering a huge profile by subtree.
- Not for: exact timings (sampling), precise attribution of inlined code without debug info, small regressions
  below ~5% (use `perf diff`/hyperfine), time ordering (use speedscope Time Order, samply, or Chrome-trace
  tools). A flame graph of a multithreaded program mixes threads; split by process/thread name first
  (`--pid/--tid` collapse options).

## Setup and permissions
- Collapsers need text from the profiler: `perf script` (Linux perf, needs `kernel.perf_event_paranoid` low
  enough; see perf.md), DTrace/`xctrace` (macOS), bpftrace/BCC folded output (`-f`).
- FlameGraph: `git clone https://github.com/brendangregg/FlameGraph` (scripts need only Perl). inferno: `cargo
  install inferno` gives `inferno-collapse-{perf,dtrace,guess,recursive,sample,vtune,vsprof,ghcprof,xctrace}`,
  `inferno-flamegraph`, `inferno-diff-folded`. cargo-flamegraph: `cargo install flamegraph` gives `cargo
  flamegraph` and `flamegraph`; on Linux needs `perf` (match kernel tools package), env `PERF` / `DTRACE`
  override the tool path.
- Symbols and frame pointers decide quality: Rust `[profile.release] debug = true` (or
  `CARGO_PROFILE_RELEASE_DEBUG=true`, and `[profile.bench] debug = true` for benches), `-C
  force-frame-pointers=yes`, or perf `--call-graph dwarf`.

## Core usage
- `perf record -F 99 -a -g -- sleep 30; perf script | stackcollapse-perf.pl > out.folded; flamegraph.pl
  out.folded > fg.svg` : the classic CPU pipeline.
- `perf script | inferno-collapse-perf | inferno-flamegraph > fg.svg` : same, ~20x faster collapse.
- `cargo flamegraph --bin NAME -- args` / `flamegraph -o out.svg -- ./bin args` / `flamegraph --pid 1337` :
  one-shot profile.
- `difffolded.pl -n before.folded after.folded | flamegraph.pl > diff.svg` : differential.
- `grep name out.folded | flamegraph.pl` : zoom into stacks containing a function.
- `speedscope out.folded` (or `perf script | speedscope -`) : interactive viewer.

## Lesser-known features
### flamegraph.pl
- **Options beyond the basics** — `--title`, `--subtitle`, `--width N`, `--height N`, `--minwidth N|N%` (hide
  tiny frames: pixels or percent of time; default 0.1 px), `--fonttype`, `--fontsize`, `--countname`,
  `--nametype`, `--bgcolors yellow|blue|green|grey|#rrggbb`, `--colors
  hot|mem|io|wakeup|chain|java|js|perl|red|green|blue|aqua|yellow|purple|orange`, `--hash` (colour by name hash:
  stable across runs), `--cp` (consistent palette stored in `palette.map`), `--random`, `--reverse` (flip stack
  order and merge from the leaf side: "who calls the leaves"), `--inverted` (icicle), `--flamechart`,
  `--negate`, `--notes`.
- **Undocumented in `--help` but accepted** — `--total N` (override total sample count so partial graphs keep
  real percentages), `--factor F` (scale counts, e.g. convert samples to ms), `--nameattr FILE` (tab separated
  per-function SVG attributes), `--fontwidth`, `--encoding`.
- **SVG UI** — click a frame to zoom, "Reset Zoom", Ctrl-F search (highlights, shows % matched), Ctrl-I toggles
  case sensitivity. Open in a browser; image viewers drop the JS.
- **Frames with whitespace and `;`** are preserved; function names with spaces are fine.

### stackcollapse-perf.pl (and inferno-collapse-perf)
- **Flags** — `--pid` / `--tid` (add PID/TID to the root frame; `perf script` must emit pid and tid: `perf
  script -F comm,pid,tid,cpu,time,event,ip,sym,dso`), `--kernel` (`_[k]`), `--jit` (`_[j]`), `--all`, `--inline`
  (un-inline via addr2line; slow), `--context`, `--srcline` (parses `perf script -F +srcline`), `--addrs` (keep
  raw addresses when unresolved), `--event-filter EVENT` (pick one event when multiple were recorded; inferno
  default: first event seen).
- **inferno specifics** — `--nthreads N`, `--skip-after FUNC` (drop every frame below the first match: hide
  runtime plumbing such as `tokio`/`rayon`), `--event-filter`, `-q`/`-v`. `inferno-flamegraph --base SYMBOL`
  (repeatable; truncate stacks to start at SYMBOL, drop samples without it), `--colordiffusion`,
  `--deterministic`, `--truncate-text-right`, `--uicolor`, `--search-color`, `--stroke-color`, `--pretty-xml`,
  `--no-sort`, `--reverse`, `-i/--inverted`, `--flame-chart`, `--factor`, `--minwidth <percent>`, `--notes`,
  `--nameattr`, `--cp`.
- **Other collapsers** — `stackcollapse.pl` (DTrace), `-bpftrace.pl`, `-gdb.pl`, `-go.pl`, `-jstack.pl`,
  `-java-exceptions.pl`, `-instruments.pl`, `-vtune.pl`, `-vsprof.pl`, `-pmc.pl`, `-stap.pl`, `-xdebug.php`,
  `-faulthandler.pl` (Python), `-chrome-tracing.py`, `-perf-sched.awk`, `-recursive.pl` (collapse direct
  recursion), `-elfutils.pl`. inferno also: `inferno-collapse-recursive`, `-xctrace` (macOS Instruments),
  `-ghcprof`, `-sample` (macOS `sample`), `-guess` (perf or dtrace auto-detected).
- **Helpers** — `range-perf.pl START END` slices `perf script` output by time (build a series of graphs over a
  long run), `pkgsplit-perf.pl` (Java package-level graphs without `-g`), `files.pl`, `jmaps` (perf-map-agent
  symbol dumps).

### Special-purpose graphs
- **Off-CPU** — fold time-blocked stacks and render with `--colors=io --countname=us`: BCC `offcputime -f -p PID
  30 > out.stacks` (`-f` = folded output) or `perf record --off-cpu`. Wakeup: `offwaketime -f 30`,
  `--colors=chain` for off-wake/chain graphs. Block I/O with stacks and latency: `biostacks`; count-based I/O:
  `stackcollapse-perf.pl | grep do_command | flamegraph.pl --colors=io --countname=I/O`.
- **Memory** — `stackcount -p PID -U c:malloc > out.stacks` (BCC) then `stackcollapse.pl < out.stacks |
  flamegraph.pl --colors=mem --countname=calls`; byte-weighted via `mallocstacks.py`. Also page-fault and
  `brk()` stacks.
- **CPI / differential at the cycle level** — feed three columns (`stack c1 c2`) directly to `flamegraph.pl`;
  red = more, blue = less.
- **Differential** — `difffolded.pl [-n] [-s] a.folded b.folded` (`-n` normalize totals when sample counts
  differ, `-s` strip hex addresses so unsymbolized addresses do not appear as diffs). Widths follow file 2;
  stacks that vanish entirely disappear. Make BOTH: `difffolded.pl a b | flamegraph.pl > after.svg` (widths =
  after, colour = what DID happen) and `difffolded.pl b a | flamegraph.pl --negate > before.svg` (widths =
  before, colour = what WILL happen). Inferno: `inferno-diff-folded -n -s a b | inferno-flamegraph > diff.svg`
  (`--negate` flips green/red).
- **perf-sched / scheduler** — `stackcollapse-perf-sched.awk` (set awk var `record_tid=1` for command+LWP ids)
  from `perf sched record` data gives off-CPU time per stack without BPF.

### cargo-flamegraph
- Targets: `--bin`, `--example`, `--bench NAME -- --bench`, `--test NAME`, `--unit-test [CRATE] -- test::path`,
  `--package`, `--profile P`, `--dev`, `--features`, `--manifest-path`.
- `-F HZ` (default 997), `-c "record -e branch-misses -c 100 --call-graph lbr -g"` (custom perf/dtrace
  invocation: flame graph of cache or branch misses), `--root` (sudo), `--open`, `--ignore-status` (keep going
  when perf exits non-zero), `--no-inline` (skip addr2line un-inlining: big speedup; or install the gimli
  `addr2line` binary: `cargo install addr2line --features=bin`), `--post-process CMD` (filter folded stacks on
  stdin/stdout), `--skip-after FUNC` (repeatable), `--palette rust|hot|mem|io|...`, `--deterministic`, `-i`,
  `--reverse`, `--flamechart`, `--min-width`, `--image-width`, `--notes`.
- `flamegraph --completions bash|zsh|fish|elvish|powershell`; Windows uses the built-in blondie backend (or
  dtrace if installed, preferred).

### speedscope
- Reads: its own JSON (schema https://www.speedscope.app/file-format-schema.json), Gregg collapsed stacks,
  Chrome Trace Event `B`/`E`/`X`/`M` events, plus Chrome/Firefox/Safari/Node, stackprof, rbspy, py-spy,
  pyinstrument, Austin, pprof, async-profiler, JFR, Instruments, `perf script` text, .NET, GHC. `speedscope -`
  reads stdin.
- Views: Time Order (chronological, good for seeing phases), Left Heavy (merged, heaviest left: the usual flame
  graph), Sandwich (table by self/total; select a row to see caller and callee flame graphs). Keys: `1/2/3`
  views, `r` collapse recursion, `+`/`-`/`0` zoom, `w a s d`/arrows pan, double-click frame to fit.
- URL load: `#profileURL=<urlencoded>&title=<urlencoded>` (needs CORS). Everything is local in-browser; offline:
  unzip a release and open `index.html`.
- `py-spy record -f speedscope -o out.json` and `dotnet-trace ... --format speedscope` produce it directly.

## Reading the output
- Look for wide plateaus at the top edge (self time), wide towers (cumulative cost: ask whether it is called too
  often or each call is slow), and `[unknown]`/hex frames (missing symbols or frame pointers: broken stacks
  fragment into many thin towers).
- Percent in tooltips is of total samples in the file unless `--total` says otherwise; after filtering with
  `grep` the percentages are relative to the filtered set.
- Differential: widths and colours disagree by design. Dark red = grew; a growing frame can be small. A
  shrinking hot path makes everything else look bigger: compare absolute counts (use without `-n`) when the
  workload is identical.
- Off-CPU graphs include idle and background threads: filter to the thread or request path (`grep`,
  `--pid/--tid`) or you will "find" threads waiting on queues, which is normal.

## Headless and agent use
- SVGs are bulky and unreadable by an agent: read the folded file instead. Top stacks by count: `awk '{n=$NF;
  $NF=""; print n, $0}' out.folded | sort -rn | head -20`.
- Self time per leaf function: `awk '{n=$NF; sub(/ [0-9]+$/,""); k=split($0,a,";"); s[a[k]]+=n} END{for(f in s)
  print s[f],f}' out.folded | sort -rn | head -30`. Inclusive: split on `;` and sum each unique frame once per
  line.
- Subtree totals: `grep -F 'my_func' out.folded | awk '{s+=$NF} END{print s}'` / total.
- Compare two folded files numerically with `difffolded.pl -n a b | awk '{d=$3-$2; if (d>50||d<-50) print d,
  $1}' | sort -rn | head`.
- Output of flamegraph for the human: `-o /tmp/fg.svg`, mention path; do not print the SVG.

## Gotchas
- `stackcollapse-perf.pl` on `perf script` without call graphs yields one-frame stacks: record with `-g` /
  `--call-graph`.
- `--inline` / cargo-flamegraph's default un-inlining runs `addr2line` per frame and can take minutes on big
  binaries; use `--no-inline`.
- Two folded files with different sampling rates or durations: normalize (`-n`) or the diff only reflects run length.
- inferno `--minwidth` is a percent; cargo-flamegraph `--min-width` and flamegraph.pl `--minwidth` are pixels
  (flamegraph.pl also accepts `N%`).
- `grep FUNC out.folded` keeps whole stacks containing FUNC (its callers and callees included), so the graph is
  a subtree view whose percentages are relative to the filtered set.
- `--hash`/`--deterministic` make colours comparable across graphs; random colours differ per run.
- Perl scripts are slow on multi-GB `perf script` output; use inferno. macOS cargo-flamegraph uses dtrace (needs
  sudo and SIP-friendly targets).

## Related
`perf` (producer of the stacks; `perf script -F`), `bpf-tools` (folded off-CPU and memory stacks, `profile -f`),
`samply` (interactive alternative with time axis), `valgrind` (callgrind output via
`callgrind_annotate`/KCachegrind), `hyperfine` (verify the win).
