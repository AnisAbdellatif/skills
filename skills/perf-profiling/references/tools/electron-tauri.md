# Electron and Tauri profiling
Electron bundles Chromium plus Node.js (main process, renderers, GPU and utility processes); Tauri uses a Rust core
and the OS webview (WebView2 on Windows, WKWebView on macOS/iOS, WebKitGTK on Linux, Android System WebView).
Profiling is a split job: web-engine tools for the UI, Node/V8 tools for Electron's main process, Rust tools for
Tauri's core. Both are open source (Electron MIT, Tauri MIT/Apache-2.0).
Platforms: Electron and Tauri apps on Windows, macOS and Linux (Tauri 2 also Android and iOS); tools run on the same hosts (iOS Tauri builds and Safari Web Inspector for iOS/macOS webviews need a macOS host).
Checked against: Electron 45.x (latest release v45.6.0; docs from `main`, Dec 2026), Tauri 2.13.0 (`tauri-v2.13.0`),
tauri-docs `v2` branch, WebView2 docs (Learn, 2026), WebKit Web Inspector docs. Sources:
https://www.electronjs.org/docs/latest/api/{content-tracing,command-line-switches,app,process,debugger},
https://www.electronjs.org/docs/latest/tutorial/{performance,debugging-main-process},
https://github.com/electron/electron/blob/main/docs/breaking-changes.md, https://v2.tauri.app/develop/debug/
(tauri-docs `src/content/docs/develop/Debug/*`), `crates/tauri/Cargo.toml` and `crates/tauri/src/ipc/protocol.rs`,
https://webkit.org/web-inspector/{enabling-web-inspector,timelines-tab}/,
https://learn.microsoft.com/microsoft-edge/webview2/reference/win32/webview2-idl,
https://developer.chrome.com/docs/devtools/remote-debugging/webviews.

## How it works
- **Electron** has one Chromium *Browser* (main) process with Node, one renderer per window/frame, GPU, network and
  other utility processes. Same V8 and Blink as Chrome, so Chrome DevTools, Chrome tracing and Perfetto categories
  all apply. Main-process JS is not in any window's DevTools: attach through the V8 inspector (`--inspect`).
- **`contentTracing`** (main process) starts a Chromium trace across all processes (Chromium's tracing service,
  TRACE_EVENT categories, an extra `"electron"` category). Child processes buffer and flush on stop to keep overhead
  low. Since Electron 45 recordings are written as **Perfetto protobuf** (JSON no longer produced; convert with
  Perfetto's `traceconv` if needed).
- **Tauri** runs your Rust core (commands, plugins, event loop via `tao`/`wry`) in-process with a webview from the
  OS; the frontend runs in that webview's JS engine (JavaScriptCore on macOS/iOS/Linux, V8 on WebView2/Android).
  Native profilers see the Rust process; the webview content runs in separate OS-managed processes (WebView2 spawns
  msedgewebview2.exe children, WebKit has WebContent/Networking processes).
- Sampling vs instrumentation: DevTools Performance, V8 `--cpu-prof` and `samply` sample stacks; Chromium tracing
  and Rust `tracing` spans are instrumentation (events/spans you or the engine emit).

## Use it for / not for
- Electron: UI jank and layout/paint (renderer DevTools Performance), main-process stalls (inspector CPU profile),
  startup (tracing + module cost), memory growth per process (`app.getAppMetrics`, heap snapshots), cross-process
  questions (contentTracing).
- Tauri: webview UI time via the OS inspector, IPC command latency via `tracing` spans, Rust CPU time via
  `samply`/`perf`/Instruments, memory per process via OS tools.
- Not for: comparing Electron and Tauri frontend numbers (different engines per OS), anything in dev mode (`electron
  .` unpacked, `tauri dev` with HMR) for absolute timings.

## Setup and permissions
- Electron: no install; use `electron .` or the packaged binary. Open renderer DevTools with
  `win.webContents.openDevTools()` (or Ctrl/Cmd+Opt+I menu you add). Main process: `electron --inspect=9229 app` or
  `--inspect-brk[=port]`, then Chrome `chrome://inspect` -> Configure -> Inspect, or VS Code. Inspector binds
  `127.0.0.1` by default; do not expose publicly.
- Tauri devtools: `tauri dev` and `tauri build --debug` enable the inspector (right click > Inspect Element, or
  Ctrl+Shift+I on Windows/Linux, Cmd+Opt+I on macOS). For **release builds** add the `devtools` Cargo feature on
  `tauri`; the docs warn the devtools API is private on macOS and blocks App Store acceptance.
- Run the built app from a terminal to see Rust `println!`; `RUST_BACKTRACE=1` for backtraces.
- Rust symbols: build with debug info (`[profile.release] debug = true` or a `profiling` profile with `inherits =
  "release"`); see `samply`.

## Core usage
- Renderer: DevTools Performance (record, interact, stop), Memory (heap snapshot / allocation sampling).
- Electron main CPU: `electron --inspect-brk app`, Chrome `chrome://inspect`, Profiler tab > Start/Stop. 
- Electron cross-process trace: `await contentTracing.startRecording({included_categories:['*']})` ... `const path =
  await contentTracing.stopRecording()`; open path in https://ui.perfetto.dev.
- Electron metrics: `app.getAppMetrics()` polled on an interval (CPU %, memory per process).
- Tauri webview: Inspect Element (platform inspector, table below).
- Tauri Rust CPU: `samply record ./src-tauri/target/release/<app>` (see `samply`).
- Tauri IPC/spans: `cargo add tauri-plugin-devtools@2.0.0` (CrabNebula DevTools) and init it first in `main()` under
  `#[cfg(debug_assertions)]`.

## Lesser-known features
### Electron: contentTracing
- **TraceConfig vs TraceCategoriesAndOptions** — `startRecording` accepts either. `TraceConfig`: `recording_mode`
  (`record-until-full` default, `record-continuously`, `record-as-much-as-possible`, `trace-to-console`),
  `trace_buffer_size_in_kb` (default 100 MB), `trace_buffer_size_in_events`, `included_categories` /
  `excluded_categories` (trailing `*` globs), `included_process_ids` (trace only some pids),
  `enable_argument_filter` (strips event args not on a PII-vetted allowlist), `histogram_names`,
  `memory_dump_config`. Legacy shape: `{categoryFilter, traceOptions:
  'record-continuously,enable-sampling,enable-systrace'}`; the first three options are mutually exclusive recording
  modes.
- **DevTools-equivalent trace** — docs give a TraceConfig matching what Chrome DevTools records:
  `included_categories:
  ['devtools.timeline','disabled-by-default-devtools.timeline','disabled-by-default-devtools.timeline.frame','disabled-by-default-devtools.timeline.stack','v8.execute','blink.console','blink.user_timing','latencyInfo','disabled-by-default-v8.cpu_profiler','disabled-by-default-v8.cpu_profiler.hires']`,
  `excluded_categories: ['*']`. Gives per-frame and JS-sample data for all renderers in one file.
- **Ring-buffer capture** — `recording_mode: 'record-continuously'` keeps the last N MB; start at app launch,
  `stopRecording()` from a hotkey/IPC when a hitch is reported. `getTraceBufferUsage()` returns `{value,
  percentage}` (max across processes) to avoid overflow.
- **Category discovery** — `await contentTracing.getCategories()` lists category groups, including Electron's own
  `electron` category; names come from Chromium `builtin_categories.h`.
- **Native heap profiling (experimental, 45+)** — `startRecording({nativeHeapProfiling: {samplingInterval: 131072,
  dumpInterval: 0}})`: samples C/C++ allocations of Chromium and native addons (not JS). Defaults: 128 KiB average
  bytes between samples, one snapshot at stop; `dumpInterval` (ms) writes full live-allocation snapshots (can fill
  the buffer). Frames are raw addresses + build ids: symbolize with Chromium's `symbolize_trace` and the symbols for
  the exact Electron release. It replaces the removed `contentTracing.enableHeapProfiling()` (`samplingRate` ->
  `samplingInterval`). A second `startRecording` while recording is a no-op, but rejects if `nativeHeapProfiling` is
  set.
- **Memory-infra** — include `disabled-by-default-memory-infra` and set `memory_dump_config` to get periodic memory
  dumps per process (Chromium memory-infra docs).
- **Startup trace** — Chromium switches work on the Electron binary: `electron --trace-startup="*"
  --trace-startup-file=/tmp/trace.json --trace-startup-duration=7 app` (switch names from Chromium docs; the
  Electron issue tracker shows them in use and a macOS startup-tracing regression in v32 alpha that was fixed; not
  listed on Electron's switches page). Use it to trace before `app.ready`, which `contentTracing` cannot. Output
  format may follow the Chromium version; check the first bytes.
- **Heap snapshots** — `process.takeHeapSnapshot(path)` / `contents.takeHeapSnapshot(path)` write `.heapsnapshot`
  for Chrome DevTools Memory.
### Electron: runtime metrics and flags
- **`app.getAppMetrics()`** — per-process `{pid, type (Browser, Tab, GPU, Utility...), name/serviceName (Network
  Service, Audio Service...), cpu.percentCPUUsage, cpu.idleWakeupsPerSecond, memory, creationTime, sandboxed,
  integrityLevel}`. CPU values average over the time since the previous call and each call resets the interval for
  every process, so poll from ONE place at a fixed interval. Key by `pid` + `creationTime` (pids get reused). Idle
  wakeups matter for battery.
- **Per-process Node-style stats** — `process.getCPUUsage()` (same shared-interval caveat),
  `process.getHeapStatistics()` (KB; V8 heap), `process.getBlinkMemoryInfo()` (DOM/rendering memory, KB),
  `process.getProcessMemoryInfo()`, `process.getSystemMemoryInfo()`. In a renderer, run them with Node integration
  or expose via preload.
- **`--js-flags="..."`** — V8 flags, applied at startup (main process: pass on the command line). Examples from
  docs: `--trace-opt --trace-deopt`; `electron --js-flags="--help"` lists all. Use for GC tracing (`--trace-gc`, V8
  flag, check `--help`), not for production.
- **`--remote-debugging-port=<port>`** — HTTP CDP endpoint to attach Chrome DevTools or Puppeteer/Playwright to
  renderers; scripting Performance/Tracing CDP domains gives headless profiles. In-app alternative:
  `win.webContents.debugger.attach('1.1')`, `sendCommand('Domain.method')`, `on('message')`.
- **Inspector switches (Node-level)** — `--inspect[=[host:]port]` (default `127.0.0.1:9229`), `--inspect-brk`,
  `--inspect-port` (for SIGUSR1-activated inspector), `--inspect-publish-uid=stderr,http`,
  `--experimental-network-inspection` (shows Node `http/https` requests in DevTools Network).
- **Logging** — `--enable-logging[=file]`, `--log-file`, `--log-level`, `--v`/`--vmodule` (need `--enable-logging`);
  env `ELECTRON_ENABLE_LOGGING`.
- **GPU state** — `app.getGPUFeatureStatus()`, `app.getGPUInfo('basic'|'complete')` tell if raster/WebGL are
  hardware accelerated; software fallback explains slow canvas.
- **Module cost** — `node --cpu-prof --heap-prof -e "require('pkg')"` from the Electron performance tutorial
  isolates what a dependency costs at load; open `.cpuprofile`/`.heapprofile` in Chrome DevTools. Its checklist:
  avoid carelessly including modules, defer startup work, do not block main/renderer, drop polyfills, bundle code,
  `Menu.setApplicationMenu(null)` if no default menu is needed.
### Tauri
- **Inspector per OS** — Windows: Microsoft Edge DevTools (Chromium-based, same panels as Edge). macOS and iOS:
  Safari Web Inspector (WKWebView; Timelines tab with Network Requests, Layout & Rendering, JavaScript & Events,
  CPU, Memory, JS Allocations, Screenshots; Memory and Media timelines start disabled because of overhead; heap
  snapshots auto-captured at start, end and every 10 s). Linux: WebKitGTK WebInspector (same frontend as WebKit).
  Android: Chrome `chrome://inspect` (the app must call `WebView.setWebContentsDebuggingEnabled(true)`;
  debuggable-flag independent). iOS: Safari Develop menu with the device's Settings > Safari > Advanced > Web
  Inspector on, content must be inspectable.
- **Open programmatically** — `window.open_devtools()` / `close_devtools()` on `WebviewWindow`, usually under
  `#[cfg(debug_assertions)]`.
- **Remote webview inspector, Windows** — launch with
  `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9222`, then attach a CDP client (Chrome/Edge
  DevTools or Puppeteer/Playwright over CDP); the same env var appends args in every WebView2 host.
  `WEBVIEW2_WAIT_FOR_SCRIPT_DEBUGGER` pauses scripts until a debugger attaches. Note the docs' warning: exposing
  both pipe and port can expose your WebViews to other apps. Visual Studio can debug WebView2 JS only if it launches
  the app (no attach).
- **Remote webview inspector, Linux** — `WEBKIT_INSPECTOR_SERVER=127.0.0.1:5000` (WebKit GTK-based browser at
  `inspector://127.0.0.1:5000`) or `WEBKIT_INSPECTOR_HTTP_SERVER=127.0.0.1:5000` (any browser); needs developer
  extras enabled in WebKitSettings.
- **Rust tracing spans** — enable the `tracing` cargo feature on `tauri` (`features = ["tracing"]`, also pulls
  `tauri-runtime-wry/tracing` and `wry/tracing`); Tauri then emits `trace_span!` spans such as `ipc::request`
  (`kind=custom-protocol` or `post-message`), `ipc::request::handle` (`cmd=...`), `ipc::request::deserialize`,
  `ipc::request::respond`, `ipc::request::response`, `ipc::request::decrypt_isolation_payload`. Collect with any
  `tracing` subscriber (`tracing-subscriber` fmt, `tracing-chrome` for a Perfetto/Chrome JSON trace,
  `tracing-flame`; these crates I did not verify in this pass).
- **CrabNebula DevTools** — `tauri-plugin-devtools` (v2) instruments the app: logs including dependencies, spans,
  Tauri events/commands with payloads, responses and timing, embedded assets and config, in a real-time web UI. Docs
  say to register it as early as possible and only in debug builds.
- **Dev vs release flags** — `cfg!(dev)` / `tauri::is_dev()` (started by `tauri dev`) and `debug_assertions` (`tauri
  dev` and `tauri build --debug`) to gate instrumentation. `tauri build --debug` output is in
  `src-tauri/target/debug/bundle`.
- **Linux graphics** — WebKitGTK on NVIDIA may blank, flicker or crash: `__NV_DISABLE_EXPLICIT_SYNC=1`,
  `WEBKIT_DISABLE_DMABUF_RENDERER=1`, `WEBKIT_DISABLE_COMPOSITING_MODE=1` (last resort). WebGL can silently use a
  software or slow path and the renderer string is masked (`Apple GPU` on all Linux machines), so measure frame rate
  instead of asking the context.
- **`tauri-plugin-log`** — official logging plugin (`plugins-workspace`); use for JS+Rust logs in one stream; no
  profiling features.

## Reading the output
- Electron `contentTracing` Perfetto file: one track group per process, threads under each (names are Chromium's,
  e.g. `CrBrowserMain`, `CrRendererMain`; not verified in this pass); look at main-thread long tasks; frame events
  need the `disabled-by-default-devtools.timeline.frame` category.
- `getAppMetrics`: `Tab` = renderer; high `idleWakeupsPerSecond` while idle points to timers/polling. Memory from
  `MemoryInfo` is working set (check units in the structure doc).
- Renderer DevTools only shows that window; Electron main-process JS is visible only through the inspector Profiler.
- Tauri: the webview inspector shows only frontend time; IPC latency = time between frontend `invoke` and
  `ipc::request::response` span; Rust compute shows only in native profiles.
- Engine differences: Safari/WebKitGTK profilers use different metrics and units than Chrome's.

## Headless and agent use
- Electron: write a tiny main-process harness: `startRecording` -> drive a scenario (`webContents.executeJavaScript`
  or Playwright) -> `stopRecording('/tmp/t.pftrace')`; then query with `trace_processor_shell -q` (see
  `trace-processor`) for long tasks or per-thread CPU. `app.getAppMetrics()` printed as JSON every 5 s gives a
  compact memory/CPU time series (`jq`).
- `--remote-debugging-port` with a CDP client (Playwright also has an Electron launcher, not verified here)
  `Performance.getMetrics`, `Profiler.start/stop`, `HeapProfiler.takeHeapSnapshot` gives scripted profiles without
  the GUI (CDP domain names from the Chrome DevTools Protocol, not verified against Electron docs here).
- Tauri: run the app with a `tracing` subscriber writing JSON lines to a file; grep span names
  `ipc::request::handle` for per-command durations. For the webview, WebView2 and Chromium-based Android allow CDP;
  WKWebView/WebKitGTK need the WebKit inspector protocol (remote inspector server).
- Keep outputs small: print only the top N processes/spans, or summarize with SQL over the trace.

## Gotchas
- `contentTracing` before `app.ready` is invalid; use `--trace-startup` for early startup. Only one recording at a
  time. Pre-45 versions wrote JSON; do not assume the format.
- `getAppMetrics()` and `process.getCPUUsage()` share a reset interval with every caller (including libraries);
  readings from two callers corrupt each other.
- Renderer `--js-flags` and security: enabling `--remote-debugging-port` or `--inspect` on production builds opens a
  debugging endpoint; keep dev-only.
- Tauri `devtools` feature in release builds on macOS uses a private API: App Store risk.
- WebView2 children are separate processes: sum them for the app's real memory; Task Manager "Microsoft Edge
  WebView2" entries belong to your app.
- `tauri dev` serves from a dev server with HMR and debug Rust: timings are not representative; profile `tauri
  build` output, optionally `--debug` for symbols and inspector.
- Different webview engines per OS mean a perf bug can be OS-specific (WebKitGTK compositing, old WebView2 runtime):
  record which runtime version (`tauri info`).

## Related
`devtools-performance-panel` (Chrome DevTools Performance panel), `perfetto-recording` / `trace-processor` (Electron
traces), `node-profiling` (main process V8 profiles), `samply` (Tauri Rust core), `instruments` (Safari/WKWebView,
macOS process), `etw-basics`/`wpa` (Windows native), `rust-bench`, `flamegraphs`.
