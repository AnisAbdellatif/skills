# 0x and Clinic.js

Two npm-based Node.js profiling front ends. 0x produces a single-command interactive flamegraph; Clinic.js (`doctor`, `flame`, `bubbleprof`, `heapprofiler`) adds diagnosis and async/IO views. Both have stalled maintenance: prefer `node --cpu-prof` (node-profiling.md) first, use these when you want their specific views.

Checked against: 0x 6.0.0 (npm, 2025-07-07), clinic 13.0.0 (npm, 2023-06-28), @clinic/doctor 11.0.0, @clinic/flame 13.0.0, @clinic/bubbleprof 10.0.0, @clinic/heap-profiler 5.0.0 (all published June 2023), Dec 2026. Sources: npm registry metadata and READMEs for `0x`, `clinic`, `@clinic/flame` (github.com/davidmarkclements/0x, github.com/clinicjs/node-clinic). Not run locally. GitHub API was rate limited: archive status and last commit date were not verified.

## How it works
- 0x: runs your script under V8 profiling, on SIGINT/SIGTERM processes the stacks and writes `<pid>.0x/flamegraph.html` (self-contained). On Linux `--kernel-tracing` uses `perf` to include native frames.
- Clinic.js: `clinic <tool> -- node app.js` injects collection, you apply load, stop the server, and it writes `.clinic/<pid>.clinic-<tool>` data plus an HTML report. `clinic flame` is built on 0x (`@clinic/flame` calls 0x for collection).
- Doctor samples CPU, memory, event loop delay, active handles and recommends a problem class. Bubbleprof traces async operations to show where time is spent between async boundaries. Heapprofiler is allocation sampling.

## Maintenance status (decision-relevant)
- clinic README carries an explicit note: "Clinic.js is not being actively maintained. Due to its strong ties to Node.js internals, it may not work or the results you get may not be accurate." Last sub-package releases June 2023; README states supported Node `>= 16`.
- 0x: last release 6.0.0, July 2025, declares Node `>=8.5.0` in package metadata, README says Node v20+. Not archived per the npm record; activity low.
- Treat both as best-effort on current Node (26.x here). If output looks wrong or install fails, fall back to `--cpu-prof` + speedscope/DevTools, or `perf` with `--perf-basic-prof`.

## Use it for / not for
- Use: quick flamegraph of a server under load (0x); "is it CPU, event loop, IO or GC?" triage (doctor); async wait structure (bubbleprof); a pretty HTML artifact to share.
- Not for: production, CI gating, current-Node-version precision, native-heavy workloads (limited native view), non-Node runtimes.

## Setup and permissions
- `npm install -g 0x` or `npx 0x ...`; `npm install -g clinic` or `npx clinic ...`. No root needed except `--kernel-tracing` (Linux `perf`).
- PowerShell: quote or escape the `--` separator (clinic README); for 0x use `npx` or cmd.
- Containers: clinic asks an interactive anonymous-usage-statistics question; if non-interactive it exits immediately with code 0. Set `NO_INSIGHT=true` (clinic README, Podman section; applies to Docker too).

## Core usage
```
0x app.js                                        # Ctrl+C -> <pid>.0x/flamegraph.html
0x -P 'autocannon localhost:$PORT' app.js        # run load on first opened port, then auto-stop and render
0x --collect-only app.js ; 0x --visualize-only 1234.0x
0x --visualize-cpu-profile CPU.123.cpuprofile    # render a node --cpu-prof file
clinic doctor --autocannon [ / --method POST ] -- node server.js
clinic flame --on-port 'wrk http://localhost:$PORT' -- node server.js
clinic bubbleprof --collect-only -- node server.js ; clinic bubbleprof --visualize-only .clinic/1234.clinic-bubbleprof
clinic heapprofiler -- node server.js
```

## Lesser-known features

### 0x
- `--visualize-cpu-profile <file>` turns a `.cpuprofile` from `node --cpu-prof` (or Chrome DevTools) into a 0x flamegraph without re-running the app. Fastest way to use 0x on modern Node.
- `-P/--on-port 'cmd'`: `$PORT` is the first port the process opens (single quotes needed; on Windows still `$PORT`); the profiled process receives SIGINT when the command finishes.
- `--output-dir/-D` and `--output-html/-F` accept templates `{pid}`, `{timestamp}`, `{name}`, `{outputDir}`. `--name=-` or `--output-html=-` writes the HTML to stdout (must use `=`), good for pipelines.
- `--collect-delay <ms>` skips startup/warmup stacks; `--collect-only` + `--visualize-only` split capture from rendering (render on another machine); `--tree-debug` saves the intermediate JSON stack tree.
- `--kernel-tracing` (Linux perf): includes C++ and libuv frames but may lose JS frames because of the optimizing compiler; `--kernel-tracing-debug` shows perf output. Details in the repo's docs/kernel-tracing.md (not read).
- Programmatic: `const zeroEks = require('0x'); await zeroEks({ argv: [...], workingDir })` returns the path of the flamegraph.
- Custom node: `0x -- /path/to/node app.js`; extra node args: `0x -- node --zero-fill-buffers app.js`.
- Very large profiles run out of memory: `node --stack-size=8024 $(which 0x) app.js`, and open Chrome with `--js-flags="--stack-size 8024"` (README).
- `DEBUG=0x* 0x app.js` enables debug logging. `-q` / `-s` reduce output (`-q` prints only the HTML path).

### Clinic.js (shared flags)
- `--collect-only` (skip analysis on exit), `--visualize-only <datapath>` (rebuild report from data), `--dest <dir>` (default `.`; data lands in `.clinic/`), `--name <name>` fixed name to overwrite old reports (e.g. `.clinic/node-19-test.clinic-flame`), `--stop-delay <ms>` (grace before closing after autocannon/on-port).
- `--autocannon [ / opts ]` uses subarg syntax to pass options to autocannon; `--on-port 'cmd'` runs any load tool with `$PORT`.
- Programmable interfaces per tool: `new ClinicFlame({dest, kernelTracing, debug, detectPort})`, `.collect(['node','script.js'], cb)`, `.visualize(data, out.html, cb)` (`@clinic/flame` README); similar packages for doctor, bubbleprof, heap-profiler.
- CPU percentage in doctor's chart can exceed 100: it sums all cores because V8 GC/optimizer threads and worker threads count (README).
- `clinic <tool> --help` is the source for per-tool flags (not run locally).

### Doctor / Bubbleprof / Heapprofiler (what to read)
- Doctor recommendation classes: CPU (blocking loop), event loop delay, memory/GC, IO. It suggests the next tool: CPU problem -> `flame`, IO/async -> `bubbleprof`.
- Bubbleprof: bubbles are async groups, line length is delay; look for long lines and large bubbles in your own code vs node core/modules (the UI separates "user code" from "node core").
- Heapprofiler: allocation flamegraph by sampled bytes (per-function allocation), not a snapshot diff.

## Reading the output
- 0x flamegraph: width = share of samples, y = stack depth; the UI offers merge/hide of node internals and "optimized vs not" coloring (see docs/ui.md, not read). Use search for function names and compare shapes between runs.
- clinic flame: same view embedded (built on 0x). Doctor: charts for CPU, memory, delay, handles plus a recommendation text.

## Headless and agent use
- Use `--collect-only` in CI or remote boxes, copy `.clinic/` or `<pid>.0x/` back, then render. HTML output is large and interactive: not agent-readable. Prefer extracting self time from a `.cpuprofile` (see node-profiling.md) and only use these to produce a human artifact.
- Exiting forcibly (kill -9) can leave no or broken data (clinic README). Stop with SIGINT.

## Gotchas
- Stalled upstream: expect breakage on new Node majors (internals-dependent), no fixes soon. Verify results against `--cpu-prof`.
- Load needs to run while profiling: `doctor`/`flame` of an idle server shows nothing useful.
- `clinic` pulls many dependencies and native modules; install failures on new Node are plausible.
- Profiling inside a Docker `CMD` exits instantly without `NO_INSIGHT`.
- Overhead: tracing adds noticeable cost; do not compare absolute latency with unprofiled runs.

## Related
- node-profiling.md (built-in, current), ../web.md, ../native.md (perf flamegraphs), speedscope as a viewer.
