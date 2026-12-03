# py-spy
Out-of-process sampling profiler for CPython (Rust, MIT). Linux, macOS, Windows, FreeBSD; CPython 2.3-2.7 and 3.3-3.15, free-threaded builds since 0.4.4. Install: `pip install py-spy`, `brew install py-spy`, `cargo install py-spy` (needs libunwind on Linux/Windows), or a release binary (musl build for Alpine).
Checked against: v0.4.4 (Nov 2026), README, `src/config.rs` (clap definitions), GitHub release notes. Sources: https://github.com/benfred/py-spy (README.md, src/config.rs, CHANGELOG.md, releases), https://www.benfrederickson.com/profiling-native-python-extensions-with-py-spy/. py-spy was not installed locally; flags come from `config.rs` of the master branch.

## How it works
- Reads the target's memory (`process_vm_readv` on Linux, `vm_read` on macOS, `ReadProcessMemory` on Windows). Finds `PyInterpreterState` through `interp_head`/`_PyRuntime` symbols, or by scanning the BSS section for something that looks like an interpreter state when the binary is stripped. Walks every thread's frame chain using bindgen-generated per-version struct layouts. Nothing runs inside the target, so no code change, no import, no restart.
- By default it pauses the target (ptrace) for each sample, reads the stacks, resumes. Overhead is tiny at the default 100 Hz. `--nonblocking` skips the pause, so reads can be torn (higher error rate, partial stacks).
- Sampling, wall-clock by default but idle threads are dropped. Idle detection uses `/proc/PID/stat` (Linux), `thread_basic_info` (macOS), a known-idle syscall list (Windows), plus a heuristic list of known blocking Python calls. It reads the OS state before pausing (a paused thread always looks idle).
- Sees: Python frames (file, function, line) for all threads, thread names, GIL holder, optional native frames (`--native`), optional locals (`dump --locals`).
- Cannot see: time inside C code unless `--native`, JIT-compiled frames (PyPy unsupported), off-CPU reasons (only "idle or not"), memory/allocations. CPU vs wall: it is neither exactly; active-thread stacks at fixed intervals, so blocked time is invisible unless `--idle`.

## Use it for / not for
- For: "why is this running Python process slow/stuck right now", production attach with no restart, flame graph of a script, finding which thread holds the GIL, hung-process stack, subprocess/gunicorn/multiprocessing fleets.
- Not for: allocation/leak analysis (memray), per-line Python-vs-native split with memory (scalene), exact call counts (cProfile), async task attribution (a coroutine shows as the event-loop frames plus whichever task is running).

## Setup and permissions
- Needs permission to ptrace the target. Linux: attaching by PID to a non-child needs root or `kernel.yama.ptrace_scope=0` (ask before changing). Launching through py-spy (`py-spy record -- python app.py`) works without root as the process is a child.
- macOS always needs root (`sudo py-spy ...`), and cannot read binaries under `/usr/bin` (SIP), so the system Python needs a venv/other distro. Homebrew/pyenv/uv Pythons are fine.
- Docker: `--cap-add SYS_PTRACE` (compose: `cap_add: [SYS_PTRACE]`). Kubernetes: `securityContext.capabilities.add: [SYS_PTRACE]`, or an ephemeral container: `kubectl debug --profile=general -n NS --target=CONTAINER POD --image=python:3.12-slim -it -- bash`. Or run py-spy from the host against the container PID.
- Error text "Permission Denied: Try running again with elevated permissions by going 'sudo env "PATH=$PATH" !!'" = the ptrace permission problem.

## Core usage
- `py-spy record -o prof.svg -- python app.py`: flame graph of a run (default `-f flamegraph`, 100 Hz).
- `py-spy record -p PID -d 30 -f speedscope -o prof.json`: attach 30 s, open in speedscope.app.
- `py-spy top -p PID`: live per-function table (OwnTime/TotalTime, %GIL, thread count).
- `py-spy dump -p PID`: one snapshot of all thread stacks (hang diagnosis).
- `py-spy dump -p PID --locals`: the same with frame locals; repeat `-ll` for more verbose values.
- `py-spy record -f raw -o stacks.txt -- python app.py`: folded stacks (`a;b;c N`) for flamegraph.pl/grep/diff.

## Lesser-known features
### Output formats (`-f`, `--format`)
- `flamegraph` (SVG, default), `speedscope` (JSON, time unit set since 0.3.8), `raw` (collapsed stacks, one line per unique stack with count; feed to `flamegraph.pl`, `inferno-flamegraph`, `difffolded.pl`, or just `sort -k2 -n | tail`), `chrometrace` (Chrome/Perfetto trace JSON; open at ui.perfetto.dev).
- `-o` is optional (0.3.5+); default filename is generated (0.4.3 removed colons from it).
- The SVG embeds the command line that produced it (0.3.5+).

### Attributing time
- `-F`, `--function`: aggregate samples by the function's first line instead of the current line. Use when line-level splitting hides a hot function across many lines.
- `--nolineno`: drop line numbers entirely (merges more stacks; smaller raw output).
- `--full-filenames`: full paths instead of the package-relative short form (disambiguates same-named modules).
- `-t`, `--threads`: show thread ids as a root frame per thread; separates worker threads in the flame graph. Thread names are included in record output (0.3.4+).
- `-g`, `--gil`: keep only stacks of the thread holding the GIL. Shows who monopolizes the GIL; misses time in extensions that released it. `top` shows %GIL live. Fails hard if GIL addresses cannot be found (symbols stripped).
- `-i`, `--idle`: include threads py-spy considers idle. That turns it into a wall-clock view (sleeping, `select`, lock waits show up). Use with `--threads` to see what each thread waits on.

### Native and subprocesses
- `-n`, `--native`: merge C/C++/Cython/Rust frames from libunwind into Python stacks. Linux x86-64/ARM/aarch64 and Windows x86-64 only (the flag is hidden in builds without the `unwind` feature). Build extensions with symbols; for Cython py-spy needs the generated `.c/.cpp` to map to `.pyx` lines. Not combinable with `--nonblocking` (hard exit) nor with `--subprocesses` on Windows.
- `-s`, `--subprocesses`: follow children (multiprocessing, gunicorn workers); new processes are auto-attached; record shows PID and cmdline as frames, children under parents. Works with `top` too.
- `-p` accepts hex (`-p 0x1f4a`).

### Non-intrusive and robust modes
- `--nonblocking`: never pauses the target. Trade accuracy (errors, partial stacks) for zero interruption. Not on FreeBSD.
- `--type-check` (new in 0.4.x): validate that code/str/dict objects read from the target have the expected type; use when output is garbled/corrupted-looking or on unusual interpreter builds. Accepts subclasses of str/dict.
- `dump --core core.1234`: stack traces from a core dump, with no live process. Combine with `--locals`.
- `dump --json` (`-j`): machine-readable stacks, good for scripting a watchdog that dumps on a latency alarm.
- Free-threaded CPython (3.13t/3.14t) supported from 0.4.4; Python 3.15 from 0.4.3; Windows ARM64 wheels 0.4.3; function names use qualname on 3.11+ (0.4.3), so methods read `Class.method`.

### Rate and duration
- `-r`/`--rate N` (default 100/s). 100 Hz is enough for seconds-long runs; 250-500 for short ones; higher raises pause overhead and error rate. `-d`/`--duration SECS` (default unlimited; Ctrl-C also finishes and writes the file).
- `top --delay SECS` refresh interval (default 1.0); top has `--gil`, `--idle`, `--rate`, `--subprocesses`, `--native` too. Keys in top: `1`-`4` sort by column, `r` reset counts, `l` toggle line numbers, `x` hide the help box (the in-UI shortcut box lists the rest).

### Shell and display
- `py-spy completions bash|zsh|fish|...` prints shell completions (0.3.9+).
- `CLICOLOR_FORCE=1` forces colored output through a pager (follows CLICOLOR spec).
- `--hideprogress` (record): hide the progress bar so errors are readable in logs/CI.
- Subcommands may be abbreviated (`infer_subcommands`): `py-spy rec`, `py-spy d`.

## Reading the output
- Flame graph width = share of samples of that stack, not time proportional if idle threads are excluded. Samples count recorded stacks (per thread), so a 4-thread busy process yields ~4x the stack count per second.
- `top`: OwnTime = time with the function on top of stack; TotalTime = on the stack anywhere. Header shows Active/Idle thread counts and %GIL; %GIL near 100 with many active threads = GIL contention.
- Many `<module>`/`_bootstrap` roots at the bottom are normal. A flat profile dominated by one C function name (e.g. `sleep`, `recv`) without `--native` hides what called it from C.
- Line numbers in a frame are the currently executing line; for `-F` it is the def line.

## Headless and agent use
```
py-spy record -f raw -d 30 -r 200 --hideprogress -o s.txt -p PID
# top 15 leaf functions (leaf = last ;-field)
awk '{n=$NF; $NF=""; split($0,a,";"); l=a[length(a)]; c[l]+=n} END{for(k in c) print c[k],k}' s.txt | sort -rn | head -15
```
- Inclusive time for one function: `grep 'my_func' s.txt | awk '{t+=$NF} END{print t}'`, divide by total.
- `py-spy dump -p PID --json | jq` for stacks; run it 3-5 times a few seconds apart for a stuck process (same stack each time = stuck there).
- Never print the SVG; summarize `raw` output. Diff two `raw` runs with `difffolded.pl`.

## Gotchas
- Idle-detection misfires: ptrace attach may briefly wake sleepers (false active); Windows blocking stdin reads not marked idle.
- If your program shows little CPU in py-spy but is slow: it is waiting (retry with `--idle`), or the time is in native code (`--native`), or in another process.
- Output with garbage frames or "Failed to find python version"/"Failed to get thread state" usually means a stripped/odd interpreter (PyInstaller, embedded) or unsupported version; update py-spy first (new Python releases need new py-spy).
- FreeBSD attach needs `PYSPY_ALLOW_FREEBSD_ATTACH=1` (can raise exceptions in the target during `socket.connect`).
- Sampling a container from the host: the PID differs from the in-container PID; use the host PID.

## Related
scalene (line-level CPU/memory and Python-vs-native), memray (allocations), `perf`/samply (native-heavy code; py-spy `--native` for mixed), cProfile (exact call counts).
