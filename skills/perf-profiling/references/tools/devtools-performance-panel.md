# Chrome DevTools Performance panel and trace features
The Performance panel records Chromium's trace events (browser, renderer, GPU, V8 CPU samples, screenshots), shows them as tracks plus a flame chart, and runs "insights" over them. The same trace engine powers chrome-devtools-mcp, Lighthouse insights and PageSpeed. A trace can be saved as JSON (Trace Event Format) and opened in Perfetto UI or `trace_processor`. Chromium browsers on any OS; DevTools ships with Chrome.
Checked against: Chrome DevTools docs and devtools-frontend `main` (Chrome 155/156 era), December 2026. Sources: https://developer.chrome.com/docs/devtools/performance/{reference,extension,annotations,save-trace,selector-stats,overview}, https://developer.chrome.com/docs/performance/insights, https://developer.chrome.com/docs/web-platform/long-animation-frames, https://developer.chrome.com/blog/new-in-devtools-{october,november}-2026, https://perfetto.dev/docs/getting-started/other-formats, devtools-frontend front_end/models/trace/types/{Extensions,TraceEvents}.ts

## How it works
- Recording = CDP `Tracing.start` with categories (below), plus the V8 sampling profiler (`disabled-by-default-v8.cpu_profiler`; the default set also has `...cpu_profiler.hires`) unless "Disable JavaScript samples" is set. Events are trace-event JSON: `ph` phase (`X` complete, `B`/`E`, `b`/`e` async, `I`/`i` instant, `P` samples, `M` metadata), `ts`/`dur` in microseconds, `pid`/`tid`, `cat`, `name`, `args`. The panel builds tracks from them: Main thread flame chart, Network, Frames, Interactions, Layout shifts, Animations, Timings, GPU, Thread pool, Raster.
- Default categories the panel enables: `blink.console`, `blink.user_timing`, `loading`, `devtools.timeline`, `disabled-by-default-devtools.timeline`, `...timeline.frame`, `...timeline.stack`, `disabled-by-default-v8.inspector`, `disabled-by-default-v8.cpu_profiler.hires`, `disabled-by-default-layout_shift.debug`, `disabled-by-default-lighthouse`, `v8.execute`, `v8`, `cppgc`, `navigation,rail`, source rundowns. Optional adds: `disabled-by-default-v8.cpu_profiler` (JS samples), `disabled-by-default-devtools.screenshot`, advanced paint (`...timeline.layers`, `...timeline.picture`, `blink.graphics_context_annotations`), invalidation tracking, CSS selector stats (`disabled-by-default-blink.debug`).
- Sees: main-thread tasks, JS call stacks (sampled), style/layout/paint, network timing, compositor frames, interactions (INP phases), layout shifts, GC, user timings. Does NOT see: native heap, other processes, OS scheduler, anything off the page's own processes; off-CPU shows only as idle/waiting gaps.
- Overhead: sampling plus screenshots plus 1.2M-event buffer means timings inflate; "advanced paint instrumentation" and "CSS selector stats" are labelled slow. DevTools open and extensions add noise.

## Use it for / not for
- For: why one interaction or load is slow (long tasks, forced reflow, style recalc, layout thrash), visual jank (Frames, Animations, non-composited animations), third-party cost, network waterfall with render-blocking and priority, correlating your own spans with browser work (custom tracks).
- Not for: statistical comparison across many runs (use lighthouse / web-vitals / WebPageTest), memory (Memory panel or chrome-devtools-mcp heap tools), server work, a single trace as proof of a regression (variance 5-20%).

## Setup and permissions
- Run in an incognito or clean profile (no extensions: they show as `Extension` entities and add scripts), close other tabs, fixed window size, plugged in power. Use Canary only if you need unreleased features.
- Headless equivalents: chrome-devtools-mcp (`performance_start_trace`), Puppeteer `page.tracing.start({categories})`, Playwright `browser.startTracing`, `chrome --trace-startup`.

## Core usage
- Record runtime (interaction) or "Record and reload" (load: goes to `about:blank` first, reloads, auto-stops a couple of seconds after load).
- Set throttling in Capture settings: CPU slowdown (relative to your machine, not a real phone) and network preset. The panel may recommend presets from CrUX field data.
- Read order: Insights tab (left) -> Interactions/Layout shifts/Network tracks -> Main track flame chart -> Bottom-up (self time) -> Call tree (root causes).
- Save: download button, "Save trace" with options Include annotations / Include resource content / Include script source maps / Compress with gzip (gzip default since Chrome 142).
- Share/debug later: upload button loads a trace; with resource content+source maps it opens a tab with Performance and Sources panels.

## Lesser-known features
**Extensibility API (custom tracks)**
- Enable Capture settings > "Show custom tracks".
- `console.timeStamp(label, start?, end?, trackName?, trackGroup?, color?)` — low-overhead; `start`/`end` are either a previously recorded timestamp name (string) or ms relative to `performance.timeOrigin` (e.g. `performance.now()`); a 7th argument is user detail (e.g. `{url, description}` deep link) shown in the Summary. Only visible to DevTools, not in the browser performance timeline. Suitable for hot paths and production builds.
- `performance.measure(name, {start, detail:{devtools:{...}}})` / `performance.mark(...)` — richer; also lands in `performance.getEntries()`.
```js
performance.measure("Image Processing", { start: t0, detail: { devtools: {
  dataType: "track-entry",            // default; "marker" for performance.mark vertical lines
  track: "Image Tasks", trackGroup: "My Tracks",   // no track => Timings track
  color: "tertiary-dark",             // primary|secondary|tertiary (+ -light/-dark), error, warning
  properties: [["Filter","Gaussian"],["Size","500x300"]],  // detail table in Summary
  tooltipText: "done" }}});
performance.mark("Upload", { detail: { devtools: { dataType: "marker", color: "secondary" }}});
```
- Anything in `detail` outside `devtools` becomes `userDetail`. Ctrl/Cmd+F in the flame chart searches custom-track entries (tooltip text, properties, user details) ("Extension track search", Chrome 153/154 notes, Oct 2026). Palette `warning` is in devtools-frontend; the doc page lists only up to `error`.
- Use cases: framework component renders, scheduler lanes, per-request phases, queue wait vs run time. Name tracks stably so traces diff well.

**Capture and analysis**
- **Live metrics screen** (first screen when opening the panel): local LCP/CLS/INP with LCP element highlight, CLS cluster, INP subparts, Interactions and Layout-shifts logs, soft-navigation badge, optional CrUX field comparison (origin vs URL, desktop vs phone) and an environment panel recommending device/CPU/network throttling matched to CrUX. "Always show field data for URL" forces a URL. Best for finding the interaction before recording.
- **Insights tab** — per-navigation findings (Document request latency, LCP breakdown, LCP request discovery, INP breakdown, Layout shift culprits, Render-blocking requests, Network dependency tree, Third parties, Forced reflow, CSS selector costs, Image delivery, Duplicated/Legacy JavaScript, Modern HTTP, Font display, DOM size, Viewport, Cache lifetimes, Character encoding). Hover highlights events; passed insights collapse at the bottom. Soft-navigation analysis supported end to end since Chrome 153-154.
- **Annotations** — double-click an item to label it, arrow to connect two events, Shift-drag a time range to label it; saved with the trace; "Hide annotations" toggle; Gemini label suggestions send trace data to Google (opt-in prompt).
- **Dim 3rd parties** and the **1st / 3rd party table** (Summary tab with nothing selected, range selected): transfer size and main-thread time per entity, Extension badge, hover to highlight, button opens Bottom-up grouped by entity.
- **Flame chart hide shortcuts**: `H` hide function, `C` hide children, `R` hide repeating children, `U` reset children, `T` reset trace, `I` add script to ignore list (regex list in Settings > Ignore list; collapsed frames marked "On ignore list").
- **Track initiators**: select an event to see arrows for style/layout invalidation, requestAnimationFrame, requestIdleCallback, timers, WebSocket, scheduler.postTask to what they caused (Summary shows Initiator / Initiated by).
- **Selector Stats** (Capture setting "Enable CSS selector stats", slow): select a long Recalculate Style event, open Selector Stats tab: Elapsed, Match Attempts, Match Count, % slow-path non-matches, selector, stylesheet. Double-click the CPU chart to select the whole recording for aggregate totals; right-click "Copy table" to a spreadsheet.
- **Network track**: priority changes (`Medium -> High`), render-blocking red triangle, `Server-Timing` header breakdown in Summary, "Reveal in Network panel".
- **Interactions track** shows input delay / processing / presentation delay whiskers; >200 ms flagged. Frames track: green, partially presented (yellow), dropped (red). Animations track marks non-composited animations with reasons. Layout shifts as purple diamonds in clusters.
- **`console.profile()` / `console.profileEnd()`** — start/stop a CPU profile from code; the panel opens on its trace.
- **Force GC** button during recording; **Disable JavaScript samples** to cut overhead when you only need high-level events.
- **CPU Performance Tier** (Chrome 155/156): Sensors panel overrides `navigator.cpuPerformance`; CDP `Emulation.setCPUPerformanceOverride` takes calibrated values (blog, Oct/Nov 2026) for reproducible tiers.
- **Keyboard**: `W/A/S/D` zoom/pan on a focused track; shortcut style "Classic" vs "Modern" in the help dialog; nested breadcrumbs while selection > 5 ms; Cmd/Ctrl+F searches activities and requests with regex and case options; "Configure tracks" reorders/hides tracks.

**Trace files outside DevTools**
- **Format**: saved file is the Trace Event Format (`{"traceEvents":[...],"metadata":{...}}` or a bare event array), optionally `.json.gz`. Perfetto UI (ui.perfetto.dev) opens it (B/E, X, I, C, M, flow s/t/f; non-nested duration events go on an overflow track). `trace_processor_shell trace.json.gz` loads it into SQL tables (`slice`, `thread`, `process`, `counter`, `args`).
- **Perfetto deep link**: `https://ui.perfetto.dev/#!/?url=https://host/trace.json` (HTTPS plus CORS `Access-Control-Allow-Origin`).
- **chrome://tracing** — legacy viewer for the same JSON format (Perfetto's docs say it does not replicate chrome://tracing quirks); use Perfetto UI for new work.
- **Trace event names worth querying** (devtools-frontend types): `RunTask`, `EventDispatch`, `FunctionCall`, `EvaluateScript`, `UpdateLayoutTree`, `Layout`, `ResourceSendRequest/ReceiveResponse/Finish`, `ProfileChunk` (CPU samples), `LayoutShift`, `EventTiming`, `navigationStart`, `largestContentfulPaint::Candidate`, `UpdateCounters`, `TracingStartedInBrowser`, `TimeStamp` (console.timeStamp), user timings in cat `blink.user_timing`.
- **Chunked parse** — in agents/Node the trace engine parses large buffers in chunks (1.2 GB default buffer in MCP, Nov 2026).

**Long Animation Frames (LoAF) API** — field/lab attribution for jank (Chrome 123+, not Firefox/Safari):
```js
new PerformanceObserver(l => console.log(l.getEntries()))
  .observe({ type: 'long-animation-frame', buffered: true });
```
- Entry: `startTime`, `duration` (excludes presentation), `renderStart`, `styleAndLayoutStart`, `firstUIEventTimestamp`, `blockingDuration` (sum of >50 ms task excess; what matters for INP; frames with 0 blocking still feel responsive but may be janky), `scripts[]` with `invoker` (e.g. `IMG#id.onload`), `invokerType` (`user-callback|event-listener|resolve-promise|reject-promise|classic-script|module-script`), `sourceURL`, `sourceFunctionName`, `sourceCharPosition`, `forcedStyleAndLayoutDuration`, `pauseDuration`, `executionStart`. Scripts only listed when >5 ms. Buffer 200 entries; use the observer, not `getEntriesByType`.
- Beats Long Tasks API: groups many short tasks that block rendering, and attributes to script/function.

## Reading the output
- **Self time vs total time**: bottom-up Self Time aggregates leaf cost; Call tree Total shows which root activity (Event, Timer fired) caused work. Start with the longest task, then walk down.
- **Red triangle / red shading**: only the part over 50 ms of a task is shaded. A page can have many sub-50 ms tasks that still block rendering (hence LoAF).
- **Interaction = input delay + processing + presentation delay**. Large input delay = main thread busy when input arrived; large presentation delay = rendering after handlers (style/layout/paint).
- Scripting yellow, rendering purple, painting green; script colours are random to separate files.
- CPU throttling slows main thread tasks only; not network, not GPU, not a real phone's memory or thermal behaviour.

## Headless and agent use
- Prefer chrome-devtools-mcp for compact summaries. For an existing trace:
```
trace_processor_shell -q /tmp/q.sql trace.json.gz        # SQL against slice/thread tables
jq -c '[.traceEvents[]|select(.name=="RunTask" and .dur>50000)]|sort_by(-.dur)|.[0:10][]|{ts,dur,tid}' trace.json
```
(adjust the jq if the file is a bare array: drop `.traceEvents`). Never paste the trace; always filter.
- Time bases: `ts` is microseconds from an arbitrary clock; find `navigationStart`/`TracingStartedInBrowser` events to rebase.

## Gotchas
- Throttling values and "Record and reload" cache state change results; note them. Hard reload vs warm is a different test.
- Screenshots and JS sampling inflate main-thread time; compare only traces recorded with the same settings.
- The panel keeps track configuration for new traces only within a session.
- DevTools-only extensibility data disappears from `performance.getEntries()` when you use `console.timeStamp`.
- Custom tracks need "Show custom tracks" turned on in Capture settings.
- Dummy `about:blank` pre-navigation on reload can differ from a user's real navigation (service worker, prerender, bfcache).

## Related
- chrome-devtools-mcp for scripted capture of the same data; lighthouse for scored lab runs; web-vitals for field attribution; db-query-profiling / continuous-profiling for server side.
