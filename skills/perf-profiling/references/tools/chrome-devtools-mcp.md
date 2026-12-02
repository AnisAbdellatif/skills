# Chrome DevTools MCP (chrome-devtools-mcp)
MCP server plus `chrome-devtools` CLI from the Chrome DevTools team ("Chrome DevTools for agents"). It drives Chrome through Puppeteer/CDP and embeds the real DevTools frontend code (trace engine, insights, CrUX manager, heap snapshot parser), so an agent gets summarized traces, insights and heap-snapshot queries instead of raw files. Apache-2.0, `npx chrome-devtools-mcp@latest`; needs Node ^20.19 / ^22.12 / >=23 and Chrome stable (or `--channel`).
Checked against: v1.15.0 (repo docs/source clone, released 2026-12-02), December 2026. Sources: https://github.com/ChromeDevTools/chrome-devtools-mcp (README, docs/tool-reference.md, configuration.md, cli.md, advanced-usage.md, troubleshooting.md, src/tools/performance.ts, skills/memory-leak-debugging, skills/debug-optimize-lcp), https://developer.chrome.com/blog/new-in-devtools-november-2026

## How it works
- One server per MCP client conversation launches Chrome (persistent profile `~/.cache/chrome-devtools-mcp/chrome-profile`, `-<channel>` suffix for non-stable) or attaches to a running one. Tools are page-scoped: every page tool takes `pageId` (from `list_pages` / `new_page`); page-ID routing is on by default (`--no-page-id-routing` for selected-page-only).
- **Trace** (`performance_start_trace`): Puppeteer `tracing.start` with categories `-*` + DevTools default categories + `JsSampling` + `Screenshot`, buffer 1.2M events. With `reload:true` it first navigates to `about:blank`, starts tracing, then `goto(url)` and waits for `load`. `autoStop:true` then waits a fixed 5 s more and stops. The raw buffer is parsed by the DevTools trace engine; the tool returns a text summary (CWV, insight sets, top-level findings) and stores the parsed recording in memory for `performance_analyze_insight`. CPU/network throttle values from `emulate` are recorded into the parse metadata.
- **Field data**: after a trace, URLs found in the trace are sent to the CrUX API and p75 field data is appended to the summary (local vs real-user comparison). Disable with `--no-performance-crux` (default on; Google receives the URLs).
- **Heap snapshots**: `take_heapsnapshot` writes a `.heapsnapshot` file; the `get_heapsnapshot_*` / `query_heapsnapshot_objects` / `compare_heapsnapshots` tools load and cache it server-side and return paged summaries. Needs `--memoryDebugging` for everything except `take_heapsnapshot`.
- Sees: main thread, network, console, CWV, V8 heap. Does not see: OS-level CPU, other processes, native memory (use native tools), real device GPU/thermals (unless you attach to Android Chrome, see below).

## Use it for / not for
- For: page-load and interaction traces with insights, LCP/INP/CLS root cause, network waterfall and header inspection, throttled lab runs, JS heap leaks (browser and Node targets), a11y/SEO/best-practices Lighthouse audits, cheap screenshots.
- Not for: performance score from Lighthouse (the `lighthouse_audit` tool EXCLUDES performance; use `performance_start_trace` or the lighthouse CLI), multi-run statistics (one trace = one sample), load testing, native/Node CPU profiles (use `node --cpu-prof`, see web.md), field RUM (use web-vitals).

## Setup and permissions
- Claude Code: `claude mcp add chrome-devtools --scope user npx chrome-devtools-mcp@latest` (or the plugin). JSON config: `{"command":"npx","args":["-y","chrome-devtools-mcp@latest","--headless","--isolated"]}`.
- Check it runs: `npx chrome-devtools-mcp@latest --help`. Debug logs: `NODE_DEBUG=* npx chrome-devtools-mcp@latest --log-file=/tmp/cdm.log`.
- Telemetry: `--no-usage-statistics`; auto-off when env `CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS` or `CI` is set.
- File tools are limited to the OS temp dir unless the client negotiates MCP roots; widen with `--filesystemRoot <dir>` (alias `--workspace`, repeatable) or `--allow-unrestricted-paths`. Save traces/snapshots under /tmp or an allowed root, else the call is rejected.
- Default Chrome user-data-dir allows ONE browser at a time: a second server using the same dir cannot start its browser ("only one browser can use it at a time"). Use `--isolated` (temp profile, cleaned on close) or `--userDataDir`.

## Core usage
1. Load trace: `navigate_page {pageId,url}` then `performance_start_trace {pageId, reload:true, autoStop:true, ignoreCache:true, filePath:"/tmp/t.json.gz"}`. `ignoreCache` = cold load (disables HTTP cache around the reload). `.gz` suffix gzips the saved raw trace.
2. Interaction trace: `performance_start_trace {reload:false, autoStop:false}`, drive with `click`/`fill`/`press_key`/`wait_for`, then `performance_stop_trace {pageId}`.
3. Drill: `performance_analyze_insight {pageId, insightSetId, insightName}`; ids come only from the "Available insight sets" list in the summary. Known names: `LCPBreakdown`, `DocumentLatency`, `RenderBlocking`, `LCPDiscovery` (others follow the DevTools insight list, see devtools-performance-panel).
4. Throttle (ONE call, it replaces all prior emulation except `extraHttpHeaders`): `emulate {pageId, networkConditions:"Slow 4G", cpuThrottlingRate:4, viewport:"390x844x3,mobile,touch"}`.
5. Network: `list_network_requests {pageId, resourceTypes:["script"], pageSize:20, pageIdx:0}` then `get_network_request {pageId, reqid, responseFilePath:"/tmp/r.network-response"}`.
6. Leaks: `take_heapsnapshot {pageId, filePath}` x3 (baseline, after N repeats, after revert), then `compare_heapsnapshots`.
7. Audit: `lighthouse_audit {pageId, mode:"navigation", device:"mobile", outputDirPath:"/tmp/lh"}`.

## Lesser-known features
**Server flags and config**
- **Config file** — flags as camelCase JSON keys. Discovery order (first found wins, not merged): `--config <path>`, `$PLUGIN_DATA/cd4a.config.json`, `$XDG_CONFIG_HOME/cd4a/config.json` (fallback `~/.config/cd4a/config.json`; Windows `%LOCALAPPDATA%/Google/cd4a/config.json`). CLI flags override file values. `CHROME_DEVTOOLS_MCP_NO_CONFIG_DISCOVERY=1` disables discovery. Keep it unwritable by the agent (it can set `executablePath`, `chromeArg`, URL allow-lists).
- **`--watchConfig`** — hot-reload the config: tool categories and URL restrictions apply immediately and the server sends `tools/list_changed`; launch options (`headless`, `channel`, `viewport`, `categoryExtensions`) need a restart; invalid file keeps the old config.
- **Tool categories** — `--no-category-input`, `--no-category-navigation`, `--no-category-emulation`, `--no-category-performance`, `--no-category-network`, `--no-category-debugging`, `--no-category-memory` shrink the tool list (saves context). Opt-in: `--categoryNetworkMocks` (`mock_network`, `remove_network_mock`), `--categoryExtensions`, `--categoryPwa` (pipe launch only), `--categoryWebauthn`, `--experimentalVision` (`click_at` x,y), `--experimentalScreencast` (legacy ffmpeg; the built-in recorder `screencast_start`/`screencast_stop` writes .mp4, FPS via `--screencastFps`).
- **`--slim`** — only 3 tools (`navigate`, `evaluate`, `screenshot`); for plain browsing, useless for profiling.
- **`--memoryDebugging`** (aliases `--memory-debugging`, `--experimentalMemory`) — unlocks all heap analysis tools below.
- **Attach instead of launch** — `--autoConnect` (Chrome 144+, user enables `chrome://inspect/#remote-debugging` and approves a dialog; shares the user's real profile/state), `--browserUrl http://127.0.0.1:9222` (start Chrome with `--remote-debugging-port=9222 --user-data-dir=/tmp/x`; Chrome refuses the default profile), `--wsEndpoint ws://…/devtools/browser/<id>` + `--wsHeaders '{"Authorization":"Bearer …"}'` (get the URL from `/json/version` `webSocketDebuggerUrl`). `--executablePath` / `--channel` / `--chromeArg` apply only when the server launches Chrome; `--executablePath` cannot combine with `--channel/--autoConnect/--browserUrl/--wsEndpoint`.
- **`--idleTimeout 30m`** — closes a launched browser (or disconnects an attached one) after inactivity; next tool call relaunches. Stops forgotten Chromes eating RAM.
- **`--maxNavigationSaved N`** (1-25, default 3) — navigations whose network/console are kept per page; older ones keep only URL/status/headers. `list_network_requests {includePreservedRequests:true}` returns the last 3.
- **Safety** — `--blockedUrlPattern` / `--allowedUrlPattern` (URLPattern syntax; allowed needs Chrome 149+; regexp groups and partial IPv4 wildcards rejected), `--no-javascript-evaluation` (disables `evaluate_script`, `set_logpoints`, `initScript`, `javascript:`/`data:` navigation), `--no-file-navigations`, `--redactNetworkHeaders`, `--acceptInsecureCerts` for local self-signed servers.
- **Token savers** — `--screenshotFormat webp --screenshotQuality 60 --screenshotMaxWidth 800` (image tokens scale with dimensions, not bytes), `--no-source-maps` (avoids big memory on huge sites), `--backgroundNewPages`.
- **Built-in AI testing** — Puppeteer launches with `--disable-features=OptimizationHints`; add `--chromeArg=--enable-features=…` (and no `--isolated`) to un-disable.

**Performance tools**
- **`performance_start_trace` param `filePath`** — save the raw trace (`.json` / `.json.gz`) to reopen in the DevTools Performance panel (upload button), Perfetto UI, or `trace_processor` for SQL. Use it whenever the summary is not enough.
- **Failed setup unwinds** — if navigation throws mid-start, the tool stops tracing and clears the running flag; only one trace may run at a time (error says which page owns it).
- **Mocks vs traces** — active `mock_network` rules disable the HTTP cache and intercept all requests, and mock changes are rejected during a trace. Remove mocks before measuring.
- **`navigate_page {initScript}`** — runs JS on every new document before page scripts for the next navigation: install `PerformanceObserver`s (`long-animation-frame`, `layout-shift`, `largest-contentful-paint` with `buffered:true`) or `performance.mark`s before load, read them later with `evaluate_script`. Disabled by `--no-javascript-evaluation`.
- **`evaluate_script`** — `format:"script"` for classic JS, `"function"` for `async () => …` with `args` as snapshot uids; `filePath` writes large output to disk. Return only JSON-serializable values.
- **`set_logpoints`** — non-pausing logpoints (`src/cart.ts:42 'total', cart.total`), resolved through source maps, output via `list_console_messages`; replaces the whole set each call, empty list clears. Cheap way to count calls of a hot function.
- **`emulate`** — also `userAgent`, `geolocation`, `colorScheme`, `prefersReducedMotion`, `extraHttpHeaders` (persists across navigations, `""` clears), `viewport` string `WxHxDPR[,mobile][,touch][,landscape]`. Network presets: Offline, Slow 3G, Fast 3G, Slow 4G, Fast 4G. `cpuThrottlingRate` is a slowdown factor (1 = off). Trace summary records the values; do not compare traces with different emulation.
- **`take_screenshot`/`take_snapshot`** — `take_snapshot` (a11y-tree text with `uid`s) is far cheaper than screenshots for locating elements.

**Heap snapshot tools (need `--memoryDebugging`)**
- **`compare_heapsnapshots {baseFilePath,currentFilePath[,classIndex]}`** — summary diff per class; add `classIndex` for per-object diff of one class.
- **`query_heapsnapshot_objects`** — filter by `className` (regex), `propertyName` (regex over outgoing edge names), `nodeType` (object, closure, string, array, code), `retainedSize`/`selfSize` ranges (`"1MB-"`, `"-1MB"`, single value = minimum), `isDetached`, `sortBy`. Finds a retaining class without paging whole summaries.
- **`filterName`** on `get_heapsnapshot_details` / `get_heapsnapshot_class_nodes` — `objectsRetainedByDetachedDomNodes`, `objectsRetainedByEventHandlers`, `objectsRetainedByContexts`, `objectsRetainedByConsole`, `sharedNativeContext`, `noNativeContext`, `attributedToSpecificNativeContext` (+ `objectId`): jump straight to common leak causes.
- **`get_heapsnapshot_retaining_paths {nodeId,maxDepth,maxNodes,maxSiblings}`**, `_dominators`, `_retainers`, `_edges {sortBy,retainedSize,excludePrimitives}`, `_object_details`, `_duplicate_strings {maxNodeIds}` (string bloat), `_summary` (native contexts, retained-by-context).
- **`analyze_heapsnapshot_contexts`** — ranks closure contexts holding dead captured variables (fields no live closure can read) by retained size; heuristic, not exact reclaimable bytes. Page with `pageIdx/pageSize`, narrow with `retainedSize` or `scopeInfoNodeId`.
- **`close_heapsnapshot`** — frees the server-side cache; call it when done, snapshots are large.

**CLI (`chrome-devtools`)**
- `npm i -g chrome-devtools-mcp@latest`; first tool call auto-starts a background daemon (unix socket / named pipe) and a headless, isolated browser that persist across commands. `chrome-devtools start [server flags]`, `status`, `stop`. Page tools take `<pageId>` positionally: `chrome-devtools performance_start_trace 1 --reload --autoStop --filePath /tmp/t.json.gz`, `chrome-devtools lighthouse_audit 1 --mode snapshot`.
- `--output-format=json` for machine-readable results; exits non-zero when a tool returns an error. `--sessionId <uuid>` / `CHROME_DEVTOOLS_SESSION_ID` gives each agent its own daemon+browser. `--idleTimeout` also ends the daemon. `start --workspace=<dir>` restricts file tools (CLI is unrestricted by default). `wait_for` and `fill_form` are not exposed in the CLI.
- Makes scripted, repeatable runs (loop of N traces into files) possible from bash without an MCP client.

**Android**
- Debugging Chrome on a USB device: `adb forward tcp:9222 localabstract:chrome_devtools_remote` then `--wsEndpoint=ws://127.0.0.1:9222/devtools/browser/` (experimental; see docs/debugging-android.md). Real-device CPU is the point; combine with lower or no `cpuThrottlingRate`.

## Reading the output
- Summary lists LCP (with subparts), INP, CLS, the insight sets (one per navigation or interaction window; pick the set matching your URL) and a field-vs-lab line when CrUX had data. Lab LCP far below CrUX p75 means the lab setup is too fast: add throttling or a mobile viewport, not a code change.
- Insight output names the culprit resources/events; follow with `list_network_requests`/`get_network_request` for the URL it names.
- Heap: `retainedSize` (freed if the node died) vs `selfSize`; a big retainedSize on a small node is a root cause, sort by it. Compare diffs show growth per class; confirm growth repeats per action cycle (repeat the action ~10x to amplify a leak).

## Headless and agent use
```
chrome-devtools start --headless --isolated --memoryDebugging --idleTimeout=30m
chrome-devtools new_page https://localhost:3000            # prints pageId
chrome-devtools emulate 1 --networkConditions "Slow 4G" --cpuThrottlingRate 4
chrome-devtools performance_start_trace 1 --reload --autoStop --ignoreCache --filePath /tmp/run1.json.gz --output-format=json | jq -r '.. | strings' | head -60
chrome-devtools stop
```
Page results: use `pageSize`, `resourceTypes`, `filePath`; `includeSnapshot:false` on input actions. Never print `.heapsnapshot` or raw trace JSON; query them.

## Gotchas
- `lighthouse_audit` has no performance category by design; do not report a "Lighthouse performance score" from it.
- `emulate` is replace-all: calling it with only `cpuThrottlingRate` drops previously set network throttling and viewport.
- A trace taken without `reload` has no navigation-start; LCP/TTFB insights are absent. Navigate to the right URL BEFORE `performance_start_trace` when `reload`/`autoStop` is true (it reloads the page's current URL).
- `autoStop` ends 5 s after load, so late LCP/long tasks may be missed; stop manually for SPAs.
- Debug-profile Chrome with extensions, DevTools open, or a heavy profile distorts timing; `--isolated` + headless is cleanest. macOS `--autoConnect` can fail with `Could not find DevToolsActivePort`/`EPERM` (see troubleshooting.md); VM-to-host debugging needs port forwarding.
- CrUX field data only exists for URLs/origins with enough traffic; localhost shows none.
- One run is one sample: repeat 3-5 times, compare medians, same emulation.
- Chrome refuses to start as root (containers/CI): run the server as an unprivileged user (troubleshooting.md, Running as root).

## Related
- devtools-performance-panel: how to read the same trace in the UI, custom tracks, annotations.
- lighthouse: scored performance audits and CI budgets; web-vitals: field measurement; load-generators for server side.
