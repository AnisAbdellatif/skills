# Web (browser) and Node.js

Deep dives (`tools/<slug>.md`): `chrome-devtools-mcp`, `devtools-performance-panel`, `lighthouse`, `web-vitals`, `node-profiling`, `node-flame-tools`.

## Chrome DevTools MCP (preferred for agents)
Server: `npx chrome-devtools-mcp@latest` (add `--memoryDebugging` for the heap-snapshot analysis tools). Lets the agent drive Chrome and read summarized traces and heap snapshots without loading raw files.

- **Page load / interaction trace:** `navigate_page`, then `performance_start_trace` with `reload: true, autoStop: true` (load) or start, interact (`click`, `fill`), `performance_stop_trace`. The result lists Core Web Vitals and insight set IDs; drill in with `performance_analyze_insight` (LCP breakdown, render-blocking requests, layout shift culprits, long tasks, third parties, document latency).
- **Throttle like a real user:** `emulate` with `networkConditions: "Fast 3G"` (or Slow 4G) and `cpuThrottlingRate: 4`. Lab numbers on a fast desktop hide most problems.
- **Network:** `list_network_requests` / `get_network_request` for the waterfall: what starts late, what blocks render, what's uncompressed or uncached.
- **Lighthouse:** `lighthouse_audit` (or CLI below).
- **Memory leaks:** `take_heapsnapshot` before, repeat the suspect action several times, take another, then `compare_heapsnapshots`, `get_heapsnapshot_dominators`, `get_heapsnapshot_retaining_paths` on the growing class. Detached DOM nodes and growing listener/closure counts are the usual leaks. Never read `.heapsnapshot` files directly.

## LCP (Largest Contentful Paint) breakdown
LCP = TTFB + resource load delay + resource load duration + element render delay. Rough healthy shares: TTFB ~40%, load delay <10%, load duration ~40%, render delay <10%. Fix the subpart that's out of proportion: late discovery (lazy-loaded hero image, image only referenced from CSS/JS → preload, `fetchpriority="high"`), big resource (format, size, CDN), slow server (TTFB), render blocked by CSS/JS or client rendering.
Thresholds (p75 of real users): LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1.

## CLI tools
- **Lighthouse:** `npx lighthouse <url> --only-categories=performance --output=json --output-path=lh.json --chrome-flags="--headless=new"`. Run 3–5 times and take the median; scores swing between runs. Lab data only.
- **Field data:** the `web-vitals` library in the app, or CrUX (PageSpeed Insights) for public sites. Field p75 is what users feel.
- **Bundle size:** `npx source-map-explorer dist/*.js`, `webpack-bundle-analyzer`, `vite-bundle-visualizer` / `rollup-plugin-visualizer`, `npx esbuild --analyze` metafile. Look for duplicated libraries, whole-library imports, and code that could be split per route.
- **WebPageTest** (public URLs): filmstrip, connection view, real devices and locations.

## React and frameworks
- React DevTools Profiler: commit durations and "why did this render". Look for components re-rendering on every keystroke, context values recreated each render, lists without stable keys.
- Long tasks (>50 ms) on the main thread delay input → INP. Break up work (`scheduler.yield()`, `requestIdleCallback`, web workers).

## Node.js
- `node --cpu-prof app.js` → `.cpuprofile` (open in DevTools Performance or speedscope); `node --heap-prof` for allocation sampling; `node --inspect` + `chrome://inspect` for live CPU and heap profiles (Chrome DevTools MCP memory tools work on Node targets too).
- **0x** (`npx 0x app.js`): flamegraph from a run. **clinic.js** (`clinic doctor|flame|bubbleprof -- node app.js`): event-loop delay, IO and async waiting diagnosis.
- Event-loop health: `perf_hooks.monitorEventLoopDelay()`; p99 delay over ~50 ms means something blocks the loop (sync crypto, JSON on big payloads, sync fs).
- Benchmarks: `tinybench`, `mitata`, or `hyperfine` for whole scripts. Load: server.md.
