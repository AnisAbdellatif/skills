# Scalene
Python profiler (University of Massachusetts, Apache-2.0) that reports per-line and per-function CPU (Python vs native vs system time), memory (growth, Python vs native share, leak detection), copy volume, GPU (NVIDIA only), async `await` time, and stitched Python+native stacks. Linux, macOS, Windows (full memory profiling since 2.0), WSL2. Install: `python3 -m pip install -U scalene` or conda-forge. A GUI (web) and VS Code extension exist; the CLI changed in 2.x to verb commands (`scalene run`, `scalene view`, `scalene config`).
Checked against: Scalene 2.4.0 (PyPI, 23 Oct 2026), README and `scalene/scalene_parseargs.py`, `scalene_arguments.py` on master. Sources: https://github.com/plasma-umass/scalene (README.md, scalene/scalene_parseargs.py, scalene_arguments.py, scalene_profiler.py), PyCon US 2021 talk linked there. Scalene was not installed locally; flags are from the argparse source.

## How it works
- CPU: signal-based sampling (timer signal, `ITIMER_VIRTUAL`/SIGVTALRM for CPU time, SIGALRM for real time; default interval 0.01 s). Because Python only runs signal handlers between bytecodes, the delay between the signal and its delivery tells Scalene how much time the interpreter spent inside native code (time in "native") versus Python; time blocked/sleeping is "system". On 3.12+ it uses `sys.monitoring` for line tracking (`--use-legacy-tracer` falls back to `PyEval_SetTrace`).
- Memory: a preloaded native allocator shim (libscalene) intercepts malloc/free and Python's allocators; it samples by volume (window 1 MiB = `--allocation-sampling-window 1048576`), not every allocation, so overhead stays modest and sizes are statistical. It attributes growth to Python or native by which allocator saw it. It also detects likely leaks (monotone growth on a line) and measures memcpy volume (MB/s) at the Python/native boundary.
- Per-thread stacks via SIGPROF on worker threads; GIL, GC and I/O tracks feed the timeline; coroutine suspension is attributed to the `await` line (mean/peak concurrent waiters).
- Overhead: README claims ~10-20% typical, 35% on pyperformance; memory + stacks cost more, `--cpu-only` is the fast mode. Sees: Python lines, native time as a lump (stitched native frames only in the stack views), memory per line. Cannot see: native function names in the per-line table, memory allocated outside interposed allocators, other processes (child processes: see multiprocessing below).

## Use it for / not for
- For: "is it Python or native?", spotting accidental array copies (numpy <-> list), per-line memory growth, `await` serialization, line-level hotspots with little setup.
- Not for: precise allocation call stacks at the peak (memray), attaching to an already running process (py-spy), exact call counts (cProfile), non-CPython.

## Setup and permissions
- No root needed. Profile the file you run (`scalene run prog.py`); the program must be run under Scalene (it preloads the allocator), so you cannot attach later; use `--off`/`--on` to defer profiling inside a running Scalene session.
- Code must be a script or `-m`-style run; Jupyter: `%load_ext scalene`, `%scrun [options] statement`, `%%scalene [options]` in a cell.
- GPU profiling needs NVIDIA tooling; otherwise ignore the GPU columns.

## Core usage
- `scalene run prog.py` writes `scalene-profile.json` (CPU, memory, GPU, stacks, async all on by default; `python3 -m scalene run prog.py` is equivalent).
- `scalene run --cpu-only prog.py`: CPU-only, faster; first thing to try for long programs.
- `scalene run -o out.json prog.py --- --arg1 --arg2`: output file, and program args after the `---` separator.
- `scalene view` (browser), `scalene view --cli` (terminal table), `scalene view --html`, `scalene view --standalone` (single self-contained HTML), `scalene view out.json` for a specific file; `--reduced` with `--cli` shows only lines with activity.
- `pytest --scalene` (+ `--scalene-memory`): profile a test session.
- `scalene run -c scalene.yaml prog.py`: options from a YAML file.

## Lesser-known features
### Scope and filtering
- By default only the target program's files are profiled. `--profile-only mod_a,mod_b` (comma-separated substrings of file paths), `--profile-exclude tests,venv`, `--profile-all` (every file loaded), `--profile-system-libraries` (stdlib and site-packages, off by default; needed to see time inside a third-party package line-by-line), `--program-path DIR` (root directory of code to profile).
- `@profile` decorator on functions (do not import it; Scalene injects it) restricts reporting to those functions when used.
- `--cpu-percent-threshold N` (default 1) and `--malloc-threshold N` (default 100 allocations) hide lines below the threshold; lower them to see small contributors. `--reduced-profile` is the report-side equivalent.
- `--use-virtual-time`: CPU time only, excluding I/O and blocking (default off = wall-clock timer). Use it to isolate compute from waiting.

### Controlling when profiling happens
- `scalene run --off prog.py`, then from another terminal `python3 -m scalene.profile --on --pid PID` and `--off --pid PID`: start suspended and toggle around the window of interest (works for background `&` runs; POSIX signals).
- In code: `from scalene import scalene_profiler; scalene_profiler.start(); ...; scalene_profiler.stop()` or `with scalene_profiler.enable_profiling(): ...` (`from scalene.scalene_profiler import enable_profiling`). Combine with `--off` to profile only a region.
- `--profile-interval N`: emit a profile every N seconds (default infinity = at exit), useful for long runs you may kill.

### Sampling knobs (`scalene run --help-advanced`)
- `--cpu-sampling-rate S` (default 0.01 s), `--allocation-sampling-window BYTES` (default 1048576), `--stacks/--no-stacks`, `--async/--no-async`, `--memory-leak-detector`, `--gpu`, `--memory` (explicit toggles, handy to override a config file), `--use-python-callback` (Python callback for `sys.monitoring` instead of C), `--disable-jit` (disable PyTorch and JAX JIT so Python lines are visible; may break `torch.jit.load`), `scalene run --help` shows basic options only.
- Config YAML keys mirror long option names without dashes prefix: `outfile`, `cpu-only: true`, `memory`, `gpu`, `profile-only`, `profile-exclude`, `profile-all`, `cpu-percent-threshold`, `cpu-sampling-rate`, `malloc-threshold`, `use-virtual-time`, `stacks`, `memory-leak-detector`. Command-line args override the file.

### Views and outputs
- Stack views (default on in 2.x): call-stack flame chart (stitched Python+native frames), memory-weighted flame chart (width = MB allocated along the path, not samples; the best way to see which call path owns the footprint), and a wall-clock timeline with GC, I/O and GIL tracks and `[await] task` frames.
- Per-line async: `await` column shows wall time suspended and mean/peak concurrent coroutines on that line: long await + concurrency 1 = serialized I/O.
- Copy volume (MB/s) column: copies across the Python/native boundary; high values on `np.array(list)` or `.tolist()` lines are the usual culprits.
- Memory timeline sparklines per line and "net" MB (negative = reclaimed); leak report flags lines whose allocations are likely never released.
- JSON is the canonical output (`json: true` default; `--outfile` default `scalene-profile.json`); HTML/CLI are renderings made with `scalene view`.
- `scalene config` stores AI provider keys for the GUI's optimization suggestions (`config list|set|unset|path`; `set` without value prompts hidden). `scalene view --api-keys-from-env` uses env keys. AI features send code to the provider; not needed for profiling.

### Multiprocessing, pytest, threads
- Scalene supports `multiprocessing` (it propagates its flags to child processes, `CHILD_PROPAGATED_ARGS` in scalene_arguments.py).
- Threads: all Python threads are sampled, per-thread stacks collected.
- Free-threaded Python (3.13t/3.14t) is supported for CPU and memory.
- pytest: `--scalene` (CPU, in-process), `--scalene-memory` and `--scalene-gpu` (re-run pytest under `scalene run` because the allocator must preload), `--scalene-outfile PATH`, `--scalene-args='...'` (forward e.g. `--profile-all`). `@pytest.mark.scalene` limits profiling to marked tests (others run with profiling suspended). pytest-xdist supported (`-n 4`): worker stats merged; percentages are relative to total wall-clock so are lower than serial runs. Equivalent: `scalene run -m pytest tests/x.py`.

## Reading the output
- Columns: "Time Python" (interpreter), "native" (libraries, C extensions), "system" (I/O, sleeping), "GPU"; "Memory Python" = share of allocation in Python vs native; "net" MB = allocation minus reclamation on that line; "timeline/%" sparkline = this line's memory activity over time and its share; "Copy (MB/s)".
- Lines in red are hotspots. A line with high "native" is not Python-optimizable: vectorize, change algorithm, or call the library differently. High "system" = waiting; not a CPU problem.
- Memory numbers are sampled by volume and can miss tiny allocations; do not read them as exact byte counts. Use memray if you need exact peak attribution.

## Headless and agent use
```
scalene run --cpu-only -o p.json prog.py        # no browser opens
scalene view --cli p.json | head -80            # text table
jq 'keys' p.json                                # inspect the schema first; do not assume field names
scalene view --html p.json                      # file for a human
```
- Run with `--cpu-only` unless memory is the question, and `--profile-only mypkg` to keep the JSON small. Extract top lines with `jq` after inspecting the schema; do not paste the HTML.
- In headless sessions always use `scalene view --cli|--html|--standalone`; plain `scalene view` opens a browser.

## Gotchas
- Old (pre-2.x) `scalene prog.py` flags (`--cli`, `--html`, `--web`, `--outfile`) moved to `scalene view`/`scalene run`; check `scalene --version`.
- The program arguments must come after `---`, otherwise Scalene parses them.
- Output only covers your program's files unless `--profile-all`/`--profile-system-libraries`; if a library is the hotspot you see it only as native time at the calling line.
- Scalene patches `os`/`signal` functions to block its timer signal during syscalls; code that installs its own `SIGALRM`/`setitimer` handlers can conflict.
- Memory profiling needs the native library preloaded: `pytest --scalene` alone is CPU; `--scalene-memory` re-execs.
- Windows: install the Visual C++ Redistributable if memory profiling fails.
- Do not compare profiles taken with different flags (virtual vs wall time, with/without memory).

## Related
py-spy (attach/no-restart, wall-clock stacks), memray (exact memory attribution, native stacks, leaks), cProfile (call counts).
