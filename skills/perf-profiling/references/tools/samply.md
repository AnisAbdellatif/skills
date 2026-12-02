# samply
samply is a command-line sampling CPU profiler written in Rust that records on Linux, macOS and Windows and uses
the Firefox Profiler (profiler.firefox.com) as its UI. It serves symbols and source from a local web server, so
profiles stay on disk until you upload them. License MIT or Apache-2.0. Install: `cargo install --locked
samply`, or the prebuilt installer script from GitHub releases (https://github.com/mstange/samply/releases).
Checked against: samply 0.13.1 (latest release, 2025-02-01) plus `main` source (unreleased: config file, profile
store, `--presymbolicate`), read July 2026. Sources: https://github.com/mstange/samply (README.md, RELEASES.md,
API.md, `samply/src/{cli,config,main}.rs`, `samply/src/linux/perf_event.rs`), Firefox Profiler docs
https://github.com/firefox-devtools/profiler/tree/main/docs-user and docs-developer.

## How it works
- **Linux**: opens `perf_event_open` itself (no `perf` binary needed). Samples a CPU-time clock (hardware
  cycles, falling back to software `cpu-clock`), copies registers plus up to 63 KB of user stack per sample, and
  unwinds offline with the `framehop` crate using DWARF/eh_frame CFI. So frame pointers are NOT required. Only
  on-CPU samples on Linux.
- **macOS**: spawns the target with `DYLD_INSERT_LIBRARIES` to obtain its Mach task port and samples threads
  from a timer; collects both on- and off-CPU samples (you see the stack where a thread blocked). System-signed
  binaries (`sleep`, system python) block the injection: profile your own/Homebrew/cargo binaries.
- **Windows**: ETW through `xperf`, needs Administrator (UAC prompt); both on- and off-CPU; `samply record -a`
  records all processes.
- Default 1000 Hz (1 ms), per thread. Output is a Firefox-Profiler "processed profile" JSON (gzip). By default
  the file holds raw addresses plus library ids; the UI asks the local server (`/symbolicate/v5`, `/source/v1`,
  `/asm/v1`) for names, source lines and disassembly at view time.
- JIT: reads `/tmp/perf-<pid>.map` and jitdump files (`jit-<pid>.dump`) automatically, no `perf inject --jit`.

## Use it for / not for
- Use: quick "where does CPU time go" for native code on any desktop OS, especially Rust/C/C++/Go with debug
  info; interactive call tree, flame graph, per-thread timeline, source and asm view; sharing a profile via URL;
  viewing `perf.data` or Android simpleperf output in a nicer UI.
- Not for: hardware counters / cache-miss analysis (use perf), off-CPU analysis on Linux (perf/bpf-tools),
  allocation profiling, headless numeric output (the JSON is big and unsymbolicated by default; prefer perf or
  `--presymbolicate`), tight CI gates.

## Setup and permissions
- Linux: `echo '1' | sudo tee /proc/sys/kernel/perf_event_paranoid` (or `sysctl kernel.perf_event_paranoid=1`;
  the README also shows `-1`). Needs a user decision, do not change it silently. `sudo setcap 'cap_perfmon+ep'
  $(which samply)` on Linux 5.8+ (mixed reports). If you get `mmap failed` (EPERM): `sudo sysctl
  kernel.perf_event_mlock_kb=2048`.
- macOS attach-to-PID needs a one-time self-codesign: `samply setup` (repeat after each samply update; `-y`
  skips confirmation).
- Windows: administrator rights; the Microsoft symbol server is preconfigured in the generated config (main
  branch). Otherwise add `--windows-symbol-server https://msdl.microsoft.com/download/symbols`.
- Build target with symbols: Rust `[profile.profiling] inherits="release" debug=true` in `~/.cargo/config.toml`,
  then `cargo build --profile profiling`; C/C++ `-g` (keep optimization on).

## Core usage
- `samply record ./prog args` : run, sample, open the UI when it exits.
- `samply record -p PID` (Linux, macOS after `setup`) / `samply record -a` (Windows; system-wide) : attach.
- `samply record --save-only -o prof.json.gz ./prog` : headless, no server/browser.
- `samply load prof.json.gz` : serve and open a saved profile later (or on another machine).
- `samply import perf.data` : convert Linux perf (and Android simpleperf) profiles, ETL files on Windows.
- `samply record -r 4000 -d 20 ./prog` : sample rate in Hz, limit duration in seconds.

## Lesser-known features
### Recording
- **Environment variables inline** — `samply record RUST_LOG=info FOO=1 ./prog args`: leading `NAME=value` words
  are set for the child (error "every item looks like an environment variable" if no command follows).
- **Repeat runs into one profile** — `--iteration-count N` (`-i`/`--ignore-exit-code` keeps going if a run
  fails) plus `--reuse-threads` (merge non-overlapping same-name threads) turns N short runs of a fast CLI into
  enough samples; see "short programs" below.
- **Shape the profile** — `--main-thread-only` (smaller, lower overhead; honoured on macOS/Windows),
  `--per-cpu-threads` (one track per CPU, Linux/Windows; shows migrations), `--fold-recursive-prefix` (fold
  repeated frames at stack base), `--include-args[=N]` (put up to N command-line args into the process name to
  tell apart same-binary processes), `--profile-name NAME`, `--cswitch-markers` (context-switch markers),
  `--jit-markers`, `--unknown-event-markers` (ETW), `--gfx`, `--browsers` (Windows ETW graphics/browser events),
  `--keep-etl` (Windows: keep the raw ETL), `--coreclr` (CoreCLR event conversion; on Windows
  `--coreclr=gc-markers,gc-suspended-threads,gc-detailed-allocs,event-stacks`; implies `--unlink-aux-files`).
- **JIT cleanup** — `--unlink-aux-files` deletes jitdump/marker files after the run (keeps `/tmp` clean but
  loses JIT disassembly and line numbers); `--aux-file-dir DIR` (import) tells it where to look for jitdump and
  marker files.
- **Custom markers from any language** — unstable: a process writing `marker-<pid>.txt` (one line per span:
  `<start_raw> <end_raw> <name>`, start/end are raw timestamps of the same clock as the profile; tid-suffixed
  variants exist) while samply records produces labelled marker spans in the Marker Chart. Format is internal
  (`samply/src/shared/marker_file.rs`) and may change.
- **`--presymbolicate`** (was `--unstable-presymbolicate` in 0.13.x) — resolve symbols before writing the file
  so the JSON contains function names and can be shared or parsed without samply's server. Off by default
  because it is slow. Affects `record` and `import`.

### Output location and config
- **Profile store (main branch)** — profiles go to `~/.local/share/samply/profiles/`
  (`%LOCALAPPDATA%\samply\profiles\` on Windows), auto-deleted after 30 days or when the store exceeds 5 GB
  (profiles opened within a day are kept); 0.13.1 instead wrote `profile.json.gz` in the cwd. Always pass `-o
  FILE` when a script needs the path.
- **Config file** `~/.config/samply/config.toml` (`%APPDATA%\samply\config.toml`), override with `--config PATH`
  or `SAMPLY_CONFIG`. TOML with `[profiles]` (`dir`, `max_age`, `min_age`, `max_total_size`: strings like
  `"30d"`, `"5GB"`, or `"none"`) and `[symbols]` (`cache_dir`, `max_age`, `min_age`, `max_total_size`,
  `symbol_dirs`, `windows_symbol_servers`, `windows_symbol_cache`, `breakpad_symbol_servers`,
  `breakpad_symbol_dirs`, `breakpad_symbol_cache`, `simpleperf_binary_cache`, `use_debuginfod`,
  `respect_nt_symbol_path`). Unknown keys are an error (`deny_unknown_fields`). CLI list flags append to config
  lists; single flags override.
- **Symbols** — `--symbol-dir DIR`, `--breakpad-symbol-server URL`, `--breakpad-symbol-dir DIR`,
  `--simpleperf-binary-cache DIR`, `--windows-symbol-server URL`, debuginfod via config `use_debuginfod = true`
  or env `SAMPLY_USE_DEBUGINFOD`. Linux also resolves `.dwo`/`.dwp` split debug info, debuglink, VDSO frames,
  kernel symbols for imported `perf.data` when `kptr_restrict=0`.

### Serving and remote
- `--no-open` / `-n` (do not open a browser; `$BROWSER` chooses which one), `--address 0.0.0.0`, `-P 3000+`
  (port; `+` = pick the next free port from 3000). Remote box workflow: `samply record --save-only -o p.json.gz
  ./prog` on the server, `scp` it, `samply load p.json.gz` locally. Or `samply load --address 0.0.0.0 -P 4000
  --no-open p.json.gz` plus an SSH tunnel `-L 4000:localhost:4000`.
- Symbolication API is plain HTTP (POST `/<token>/symbolicate/v5`, Tecken-compatible JSON
  `{"jobs":[{"memoryMap":[[debugName,debugId]],"stacks":[[[moduleIndex,offset],...]]}]}`) so scripts can
  symbolicate addresses against the same local libraries.

### `samply import`
- Reads `perf.data` from `perf record` (use `-g` or `--call-graph dwarf` there), jitdump without `perf inject
  --jit`, simpleperf data (also `--trace-offcpu`), Windows ETL (`samply import trace.etl [user.etl...]`).
- Filters: `--name SUBSTR` / `--pid N` (repeatable) to include only some processes, `--time-range 5s-` / `-10s`
  / `1s-10s` / `1s+9s`, `--override-arch`.
- Alternative path without samply: `perf script -F +pid > t.perf` and drop `t.perf` into profiler.firefox.com
  (auto-detected).

### Firefox Profiler UI features that matter for analysis
- **Call tree transforms** (right click or shortcuts): merge function/node (self time moves to parent), focus
  subtree / focus function / focus on function self / focus category, collapse (combine nodes into one), drop
  samples with this function. They stack (shown as a breadcrumb); use for "ignore the allocator" or "only this
  subsystem".
- **Search box** drops samples whose stack lacks the term; matches function, library or file; comma-separated
  multiple terms. **Invert call stack** = bottom-up (self-time roots). **Implementation filter**: native vs JS.
- **Range selection**: drag in the timeline, click the magnifier to commit (nested zoom); Ctrl/Cmd-click threads
  to merge threads in one panel; Ctrl/Cmd+A selects all visible threads; right-click thread to hide; the
  activity graph height is CPU usage.
- **Panels**: Call Tree (with sidebar category breakdown), Flame Graph (stable order, good for comparing
  ranges), Stack Chart (chronological, can fake long calls from short ones), Marker Chart/Table (filter:
  `DOM,cat:GC,-name:CSS`, `key:substring`; negative needs a key), Network.
- **Source/asm view**: double click a function: per-line sample counts (needs debug info) and per-instruction
  counts (disassembly served by samply).
- **Load by URL**: `https://profiler.firefox.com/from-url/<urlencoded-https-url>` (the file must be served over
  https with `Access-Control-Allow-Origin`), `/public/<token>` for uploads (uploading is a public, explicit
  step).

## Reading the output
- Call tree columns: running time (inclusive) and self (exclusive), in ms; with samples-based data the value is
  samples x interval, not exact time.
- Colours: yellow = user stack, orange = kernel stack (Linux), consistent on macOS. Idle/blocked time on
  macOS/Windows shows as samples with the blocking stack; Linux profiles have no off-CPU samples.
- The sampler follows CPU time per thread: a thread that sleeps contributes nothing on Linux. Do not read the
  timeline's absence of a function as "it was fast".

## Headless and agent use
- `samply record --save-only --presymbolicate -o /tmp/p.json.gz -d 15 ./prog`, then parse the processed-profile
  JSON: `profile.threads[i]` holds `samples.stack` (index into `stackTable.frame` / `stackTable.prefix`),
  `frameTable.func`, `funcTable.name` (index into `stringArray`) and the sampling interval in `meta`. A short
  script can sum self-samples per function name and print the top 30. Without `--presymbolicate` names are
  missing (addresses only), so a raw read yields nothing useful.
- Documented format: docs-developer/processed-profile-format.md in the profiler repo. Keep outputs small: print
  only the top N per thread.
- For text-only hot-spot analysis when `perf` exists, `perf report --stdio` is simpler; use samply when the user
  wants the UI or the platform lacks perf.

## Gotchas
- 0.13.1 vs main differ (profile store, config file, `--presymbolicate` vs `--unstable-presymbolicate`,
  `--no-open`); check `samply record --help` first.
- Short programs (<100 ms) produce a handful of samples at 1 kHz: raise `-r`, loop the workload, or use
  `--iteration-count`.
- No symbols in the UI: missing debug info, or the binary was rebuilt after recording (local server resolves
  libraries at view time); keep the original binaries, or pass `--symbol-dir`.
- macOS: profiling `/usr/bin/*` fails (hardened runtime).
- Linux: only on-CPU; perf paranoid setting; containers may lack `perf_event_open` and then software clock only.
- Deep recursion and huge stacks: user-stack copy capped (63 KB), so very deep stacks are truncated.
- A profile uploaded to profiler.firefox.com is public to anyone with the link; never upload unless asked.

## Related
`perf` (counters, off-CPU, headless text), `flamegraphs` (static SVG output; `perf script` or cargo-flamegraph),
`hyperfine` (timing a whole command), `valgrind` (exact, instrumented counts).
