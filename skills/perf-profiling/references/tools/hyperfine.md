# hyperfine

hyperfine is a command-line benchmarking tool: it runs one or more commands repeatedly, measures them as black
boxes, and reports statistics across runs with outlier warnings, parameter sweeps and machine-readable export. It is
the "did it really get faster, end to end" tool, the confirmation step after a profiler finds a hotspot. It does not
show why a command is slow.

Checked against: hyperfine 2.0.0 (released 2026-10-07), December 2026. Sources: https://github.com/sharkdp/hyperfine
(`README.md`, `doc/hyperfine.1` man page, `CHANGELOG.md`, `scripts/README.md`, `src/benchmark/mod.rs`,
`src/outlier_detection.rs`, `src/output/warnings.rs`). hyperfine was not installed locally, so flags come from the man
page and README, not a local `--help`.

**2.0 broke 1.x habits.** Many commands, blog posts and training data still assume 1.x. See "Version 2.0 changes" below
before copying any older invocation.

## How it works
- For each command it first does a timing run, then picks a run count: at least `--min-runs` (default 10), aiming at
  roughly 3 seconds total including shell, prepare and conclude time, unless `--runs`/`-r` fixes it exactly.
- Each run spawns the command as a child, measures wall-clock time (and user/system CPU and peak RSS from the child's
  resource usage), and discards stdout/stderr (`/dev/null`) and stdin (`/dev/null`) by default.
- Statistics per command: mean, standard deviation, median, min, max. Exports carry all five.
  The first command is the reference; later commands show relative change and a "N.NN times faster" summary.
- Since 2.0 commands run directly (no shell). With a shell (`-S`), hyperfine measures the shell's empty-command
  startup several times and subtracts it from each measurement.
- Warnings it can print: command completed in under 5 ms (measurement noise, use `-N`/`--shell=none`, which is the
  2.0 default, or loops inside the program); non-zero exit code ignored; the first run was an outlier compared with
  the rest (modified z-score above 1.4826 x 10 based on the median absolute deviation), usually a cold cache, with a
  hint to add `--warmup` or `--prepare`.

## Use it for / not for
- Use it for: end-to-end A/B timing of whole commands (CLI tools, build steps, scripts), comparing implementations
  or compiler flags, sweeping a parameter (threads, input size), cold-versus-warm cache comparisons, peak-RSS and
  instruction-count comparison across builds, and producing a JSON record for CI or plots.
- Not for: finding hotspots (use perf/samply), microbenchmarks inside one process (use the language's benchmark
  harness: Criterion, Google Benchmark, testing.B), long-running services or latency percentiles (it measures process
  lifetime, not request distributions), and sub-millisecond commands where process spawn dominates.

## Setup and permissions
- Install: `brew install hyperfine`, `apt install hyperfine`, `dnf install hyperfine`, `pacman -S hyperfine`,
  `cargo install --locked hyperfine` (Rust 1.97 or newer), or a release binary. Linux, macOS, Windows, BSDs.
- No privileges for timing. Dropping the Linux page cache in `--prepare` needs root:
  `sync; echo 3 | sudo tee /proc/sys/vm/drop_caches` (README example; run `sudo -v` first so no password prompt
  appears mid-benchmark).
- Hardware-counter metrics (`cpu_cycles`, `instructions`, `cache_*`, `branch_misses`) exist only on Linux (all) and
  macOS (`cpu_cycles`, `instructions`), not Windows, and not when a shell is enabled. The docs do not say whether
  they need relaxed `perf_event_paranoid` on Linux (unverified): try `hyperfine -N --metrics instructions 'true'`.
- Peak RSS (`memory_peak_resident`) is not available on Windows.

## Core usage
- `hyperfine 'cmd args'` one command; `hyperfine 'old args' 'new args'` compares (first is the reference).
- `-w N` warmup runs, `-r N` exact runs, `-m N`/`-M N` min/max runs.
- `-n NAME` names a command (repeat once per command); otherwise the command string is the label.
- `-N` or default: no shell. `-S`: use `sh` (or `cmd.exe`) for pipes, `&&`, `*`, redirections, `~`, `$VAR`.
  `--shell zsh` or `--shell 'bash --norc'` chooses a specific shell.
- `--export-json out.json`, `--export-markdown out.md`, `--export-csv out.csv`, `--export-asciidoc`, `--export-orgmode`.
- `--style basic|full|nocolor|color|none` (default auto: use `basic` or `none` in logs and for agents to avoid the
  progress bar).

## Lesser-known features
### Lifecycle hooks
- `--setup CMD` runs once before each benchmark's set of runs (compile with the parameters, switch git branch);
  `--prepare CMD` before every timing run (clear caches, reset state); `--conclude CMD` after every run; `--cleanup CMD`
  once after the set. Hooks are always shell commands, even with `--shell=none`. `--prepare` and `--conclude` can be
  given once for all commands or once per command, in order.
- Print the exact order with the man page's demonstration: `hyperfine -L n 1,2 -r 2 --show-output --setup 'echo
  setup n={n}' --prepare 'echo prepare={n}' --conclude 'echo conclude={n}' --cleanup 'echo cleanup n={n}'
  'echo command n={n}'`. Use it rather than assuming whether warmup runs get a prepare.
- `$HYPERFINE_ITERATION` is the zero-based run number inside the benchmarked command (needs `-S`) and the prepare and
  conclude hooks: `hyperfine -S 'cmd > out-${HYPERFINE_ITERATION}.log'` gives one log per run.

### Parameters
- `-P var min max [-D step] 'cmd {var}'` numeric scan (inclusive range, decimals allowed with `-D`). Non-linear
  sequences via shell arithmetic: `--shell=bash -P size 0 3 'sleep $((2**{size}))'`.
- `-L var a,b,c` list substitution; repeat `-L` for the cross product. Branch comparison with no measured switch
  cost: `hyperfine -L branch main,topic --setup 'git switch {branch}' 'python main.py'`.
- `--env 'A=1 B="x y"'` sets environment variables for the command and its hooks, once for all commands or once per
  command; placeholders work in values: `-P threads 1 8 --env 'OMP_NUM_THREADS={threads}' ./bench`.
  Space-separated, shell-style quoting, no expansion. This is also how you benchmark with a different `RUST_LOG`,
  `MALLOC_*` or locale without a shell.

### Metrics (new in 2.0)
- `--metrics LIST` where LIST is comma-separated `name[:unit]` or a preset: `default` (wall clock + peak RSS),
  `time` (wall, cpu, user, system), `all`. Names: `time_wall_clock`, `time_user`, `time_system`, `time_cpu`,
  `memory_peak_resident`, `cpu_cycles`, `instructions`, `cache_references`, `cache_misses`, `branch_misses`.
- Units: time `ns us ms s min h`; memory `B kB MB GB TB KiB MiB GiB TiB`; counters `count k M B`.
- The first metric is the "primary" one: Markdown/AsciiDoc/org-mode tables and the plot scripts use it. Example:
  `hyperfine --metrics instructions,time_wall_clock,memory_peak_resident:MiB ./base ./cand`.
- **Instruction counts make timing comparisons robust on noisy machines** (CI runners, laptops): compare
  `instructions` as well as time; they are far less noisy, though not equal to speed.
- Peak RSS caveat: it is the largest single-process peak among the command and children it waited for, not the sum
  of the process tree. On Linux, commands whose peak is below what hyperfine itself inherited (a few MiB) report the
  inherited value.
- `time_user`/`time_system`/`time_cpu` sum threads, so CPU time can exceed wall time. Wall clock includes waiting; compare it with `time_cpu` to see parallelism or blocking.

### Output handling
- `--output null|pipe|inherit|FILE` (default null) and `--show-output` (= `inherit`). **`--output=pipe`** matters
  for programs like `grep` that detect `/dev/null` and take a shortcut. It can be given once per command.
- `--input null|FILE` feeds stdin from a file.
- `-i/--ignore-failure[=all-non-zero|1,2,...]` keeps benchmarking when the exit code is non-zero (e.g. `grep` returning
  1 for no match). The value must be attached with `=`. Without it a failing command aborts the benchmark.

### Analysis scripts
- `scripts/` ships Python tools for the JSON export, runnable without installing via uv:
  `uvx --from 'git+https://github.com/sharkdp/hyperfine' plot_whisker results.json`. Commands: `plot_whisker`,
  `plot_histogram`, `plot_parametrized`, `plot_progression` (measurements in run order),
  `plot_benchmark_comparison`, `advanced_statistics` (percentiles), `welch_ttest` (are two commands significantly
  different). `--metric NAME` picks a different metric than the primary.

## Version 2.0 changes (breaking, verify before using old recipes)
- Default is now `--shell=none`. Pipes, redirects, globs and `&&` need `-S`. Unquoted standalone operators like `&&`
  or `>` in a no-shell command are rejected: choose `-S` (interpret) or `-N` (literal).
- `--time-unit/-u`, `--sort`, `--reference`, `--reference-name` are removed. Use `--metrics time_wall_clock:ms`; the
  first command is the reference.
- `--export-json` is schema version 2: `results[i].mean` became `results[i].summary.time_wall_clock.mean`;
  `results[i].times` became `results[i].measurements[j].time_wall_clock.value`. JSON always uses base units (seconds,
  bytes, plain counts). Top level keys: `schema_version`, `primary_metric`, `metadata`, `results`. Each result has
  `command` (after substitution), `name`, `parameters` (objects with `value`), optional `environment`, `measurements`
  (excludes warmup, one per run, with `exit_code`) and `summary` (`unit, count, mean, stddev, median, min, max`;
  `stddev` is `null` for one run).
- Markdown, AsciiDoc and org-mode export only the primary metric; CSV exports every metric, one row per command, columns
  `<metric>_unit`, `_mean`, `_stddev`, `_median`, `_min`, `_max`.

## Reading the output
- Terminal (2.0): an overview of all selected metrics per command with the change relative to the first (reference)
  command, plus the warnings above; exact layout changed from 1.x, so parse JSON, not the screen. A stddev close to the mean means a noisy
  result: collect more runs or fix the environment before concluding.
- Judge with the distribution: a speedup smaller than the combined stddevs is not a result. Use `welch_ttest` or compare
  `instructions`.
- Warmups are excluded from the statistics. `user + system` above the wall time means multithreaded; wall above both means
  waiting on I/O or sleeping.

## Headless and agent use
- Use `--style basic` (or `none` plus `--export-json file`) so output is plain text; parse JSON with `jq`, e.g.
  `jq '.results[] | {command, mean: .summary.time_wall_clock.mean}' out.json`.
- Bound the runtime: `-r 10` or `-m 5 -M 20` for slow commands; the default aims for about 3 s per command but always at
  least 10 runs, so a 60 s command takes 10 minutes unless you set `-r`.
- For CI, store JSON and compare `summary.instructions.mean` or `time_wall_clock.median` between commits, tolerating
  noise. Bencher (bencher.dev) and Chronologer integrate hyperfine output (named in the README).
- A/B in one invocation (`hyperfine 'old' 'new'`), not two separate runs, so both see the same machine state; put the
  baseline first.
- Quote the whole command in single quotes; with `-S` mind the outer shell's expansion versus the benchmark shell's.

## Gotchas
- Warm vs cold: the first run after a build is often cold. Choose deliberately: `--warmup N` for warm cache,
  `--prepare 'sync; echo 3 | sudo tee /proc/sys/vm/drop_caches'` (with `-S`) for cold.
- The shell-correction logic cannot fix commands under about 5 ms; use `-N`/default no-shell, or benchmark a loop.
- Shell builtins and functions are not executables: `--shell=bash` plus `export -f fn`, or inline the function with `-S`.
- `--show-output` and `--output=FILE` change timing (I/O cost); use only for debugging.
- Peak RSS is not a memory profiler: use heaptrack or massif to see where memory goes.
- CPU frequency scaling, turbo, thermals and background load add noise on laptops (general advice, not from the
  docs): close other work and prefer many runs or instruction counts.
- Hardware counters are unavailable with a shell; asking for them plus `-S` gives no data.

## Related
`perf.md` (explain the difference once hyperfine shows one), `valgrind.md` (exact instruction deltas via
cachegrind/callgrind), `heaptrack.md` (memory), `samply.md` and `flamegraphs.md` (where the time goes).
