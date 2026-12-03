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
Tauri deep pass (Dec 2026): v2.tauri.app/{develop/calling-rust,concept/inter-process-communication,concept/size,
develop/debug,develop/tests/webdriver}, tauri-docs `calling-rust.mdx`, `tauri-cli` `build.rs` and `tauri-utils`
`config.rs` (dev branch), github.com/tauri-apps/{benchmark_results,tauri/issues/12724,/3921,/15891,
/discussions/5690}, github.com/MicrosoftEdge/WebView2Feedback `diagnostics/etw.md`, learn.microsoft.com
WebView2 performance best practices, developer.android.com manage-webview-memory, docs.rs `tracing-chrome` and
`tauri-plugin-tracing`, github.com/fltsci/tauri-plugin-profiling, the third-party `tauri-ipc-bench` write-up at
mechanicalrock.io. Items from forums, blogs and issues are labelled; nothing in the Tauri sections was run here.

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
- Tauri: webview UI time via the OS inspector, IPC command latency and payload cost (transport choice, see
  "Tauri: IPC transport"), Rust CPU time via `samply`/`perf`/Instruments, blocked threads, memory per process
  (app + webview children), startup and binary size via the project's own benchmark recipe.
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
  "release"`); see `samply`. Tauri's own size recipe sets `strip = true`, `panic = "abort"`, `lto`,
  `codegen-units = 1`, `opt-level = "s"`: `strip` leaves unsymbolicated hex frames, so override it for the profiling
  build. The `tauri build` CLI has `--debug` (unoptimized) and `--no-bundle` but, in the dev-branch source checked,
  no `--profile` flag; use Cargo env overrides: `CARGO_PROFILE_RELEASE_DEBUG=true CARGO_PROFILE_RELEASE_STRIP=false
  tauri build --no-bundle` (Cargo feature; not run here), binary in `src-tauri/target/release/<app>`.

## Core usage
- Renderer: DevTools Performance (record, interact, stop), Memory (heap snapshot / allocation sampling).
- Electron main CPU: `electron --inspect-brk app`, Chrome `chrome://inspect`, Profiler tab > Start/Stop. 
- Electron cross-process trace: `await contentTracing.startRecording({included_categories:['*']})` ... `const path =
  await contentTracing.stopRecording()`; open path in https://ui.perfetto.dev.
- Electron metrics: `app.getAppMetrics()` polled on an interval (CPU %, memory per process).
- Tauri webview: Inspect Element (platform inspector, see "Tauri: webview inspectors and devtools").
- Tauri Rust CPU: `samply record ./src-tauri/target/release/<app>` (see `samply`); build per "Rust symbols" above.
- Tauri slow UI with idle CPU or big payloads: check the IPC transport first ("Tauri: IPC transport"); frozen UI
  with ~0% CPU: all-thread stacks ("Tauri: threads, blocking and deadlocks").
- Tauri startup/size/memory: `hyperfine` the release binary with a defined ready marker, sum app + webview
  processes ("Tauri: startup", "Tauri: memory across processes").
- Tauri Rust spans on a timeline: `tauri` `tracing` feature + `tracing-chrome` layer, open in Perfetto.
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
### Tauri: webview inspectors and devtools
- **Inspector per OS** — Windows: Microsoft Edge DevTools (Chromium-based, same panels as Edge). macOS and iOS:
  Safari Web Inspector (WKWebView; Timelines tab with Network Requests, Layout & Rendering, JavaScript & Events,
  CPU, Memory, JS Allocations, Screenshots; Memory and Media timelines start disabled because of overhead; heap
  snapshots auto-captured at start, end and every 10 s). Linux: WebKitGTK WebInspector (same frontend as WebKit).
  Android: Chrome `chrome://inspect` (the app must call `WebView.setWebContentsDebuggingEnabled(true)`;
  debuggable-flag independent; wry's own devtools API is unsupported on Android). iOS: Safari Develop menu with the
  device's Settings > Safari > Advanced > Web Inspector on, content must be inspectable.
- **Open programmatically** — `window.open_devtools()` / `close_devtools()` on `WebviewWindow`, usually under
  `#[cfg(debug_assertions)]`.
- **Remote webview inspector, Windows** — launch with
  `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9222`, then attach a CDP client (Chrome/Edge
  DevTools or Puppeteer/Playwright over CDP); the same env var appends args in every WebView2 host.
  `WEBVIEW2_WAIT_FOR_SCRIPT_DEBUGGER` pauses scripts until a debugger attaches. Note the docs' warning: exposing
  both pipe and port can expose your WebViews to other apps. Visual Studio can debug WebView2 JS only if it launches
  the app (no attach). `edge://inspect` lists WebView2 targets and Edge's Browser Task Manager shows per-process
  CPU/memory of the WebView2 content (Microsoft's own triage tools for high CPU and leaks).
- **Remote webview inspector, Linux** — `WEBKIT_INSPECTOR_SERVER=127.0.0.1:5000` (WebKit GTK-based browser at
  `inspector://127.0.0.1:5000`) or `WEBKIT_INSPECTOR_HTTP_SERVER=127.0.0.1:5000` (any browser); needs developer
  extras enabled in WebKitSettings.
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

### Tauri: IPC transport (the usual cause of "Rust is fast but the UI freezes")
- **What the docs say** — `invoke` is JSON-RPC-like: arguments and return values go through serde/JSON. Docs: a
  `Serialize` return value "can slow down your application if you try to return a large data such as a file";
  return `tauri::ipc::Response::new(bytes)` to deliver an `ArrayBuffer`, send binary requests by passing an
  `ArrayBuffer`/`Uint8Array` as the payload (read with `request.body()` as `InvokeBody::Raw`), and use
  `tauri::ipc::Channel` for streaming ("recommended mechanism for streaming data"). Events are one-way
  fire-and-forget for lifecycle/state changes; the docs steer ordered, high-throughput data to Channels.
- **Cost model** — each crossing pays serialize, copy, parse, and the parse/decode lands on the single JS main
  thread. Ask before each call: which boundary, what crosses, how big, how often. Many tiny calls and a few huge
  ones are both problems; measure call count and bytes per user action, not just per-call latency.
- **Measured (third-party, one M2 Max run, macOS WKWebView, Tauri 2; not reproduced here)** — 30 fps slideshow
  of a screenshot-sized image (main-thread block ms / frame stall ms / swaps completed of 60): base64 + JS `atob`
  891 / 1129 / 53; base64 into `<img src="data:...">` 0 / 251 / 60; `Vec<u8>` returned from `invoke` 48 / 1811 / 10;
  custom URI scheme serving raw bytes 0 / 46 / 57; `Channel` raw chunks 50 / 1672 / 17. For 200 thumbnails: 43
  dropped frames for JS-decoded base64, 0 for custom protocol and native base64. Bytes on the wire for the large
  image: raw 6.3 MB, base64 8.4 MB, `Vec<u8>` over `invoke` 22.5 MB (arrives as a JSON number array parsed inside
  `invoke` on the main thread, so a small "main-thread block" number hides it; read frame stalls). Caveat: that
  test returned a plain `Vec<u8>`, not `tauri::ipc::Response`, which the docs recommend; re-run with `Response` on
  your payload before concluding. Takeaway: images, files and other binary data that the page only displays should
  go through a custom protocol (`register_uri_scheme_protocol`, `<img src="myproto://localhost/id">`) or the asset
  protocol (`protocol-asset` feature and a scope) so the bytes never enter JavaScript; `Channel` for progressive data; `invoke` for small structured
  messages.
- **Harness for this** — WebKit (macOS) did not implement the Long Tasks API in that write-up, so time the
  synchronous JS with `performance.now()` and count dropped frames with a `requestAnimationFrame` heartbeat. The
  window must be focused and visible: browsers throttle timers and rAF in the background (Tauri's
  `backgroundThrottling` window option only exists on macOS 14+ and iOS 17+; Linux, Windows, Android: unsupported).
- **Per-platform transport** — the 2023 IPC design thread (discussion #5690) plans `postMessage` as the fallback
  on old WebKitGTK and a custom protocol elsewhere (the `ipc::request` span `kind` tells you which is in use); reports show the `fetch`-based path using `http://ipc.localhost`
  on Windows and `ipc://localhost` on macOS/Linux. A CSP that omits `connect-src ipc: http://ipc.localhost` was
  reported to break or degrade IPC on Windows (wealthfolio#2321, details not read): if `invoke` is slow on one
  OS only, check console CSP errors and the Network tab first.
- **Event cost and growth** — each `emit` to the webview is delivered as an evaluated script with the payload
  inlined. Issue #12724 (open, Windows, upstream label): 2 million events grew the frontend to ~1.1 GB and the
  backend to ~120 MB. A commenter's measurement: unique payloads grow WebView memory (25 -> 177 MB, unchanged after
  `gc()`), identical payloads stay flat, and `webview.eval` with unique strings grows the same way, so the growth
  follows distinct scripts, not listeners. Maintainers called events very time sensitive and a queue-based patch a
  last resort. Practical: don't emit high-rate events with unique payloads; batch them, or use a Channel (the same
  commenter saw Channel messages nobody read also grow WebView memory, 181 -> 290 MB, so read them).

### Tauri: threads, blocking and deadlocks
- **Who runs a command** — docs source (`calling-rust.mdx`): async commands run on `async_runtime::spawn` (tokio
  workers); commands without `async` run on the **main thread** unless declared `#[tauri::command(async)]`. A slow
  sync command freezes the window and every other IPC reply. Docs: async commands are preferred for heavy work.
- **CPU-bound work inside `async fn`** starves tokio workers (and other commands); move it to
  `tokio::task::spawn_blocking` or a thread (blog consensus; standard tokio behaviour). `tokio-console` can show
  stalled tasks (needs `tokio_unstable` and a console subscriber; not verified with Tauri's runtime here).
- **Deadlock pattern (issue #15891, open, needs triage; reproduced on OHOS only)** — a `#[command] async fn` holds
  a `Mutex` across a window getter (`is_maximized`, `inner_size`, ...). From a non-main thread these getters send a
  message to the event loop and block on `rx.recv()` until the main thread answers; if a main-thread
  `on_window_event` handler (Resized/Moved) wants the same lock, AB-BA. Never hold a lock across a window/webview
  getter. Symptom: frozen UI with ~0% CPU; get all-thread stacks (`sample <pid>` on macOS, `gdb -p <pid> -batch -ex
  'thread apply all bt'` on Linux) and look for the main thread parked on a lock and a worker in `recv`.
- **Windows: don't starve WebView2** — Microsoft: a heavy native workload with thread priorities set carelessly can
  starve WebView2's renderer processes. `WebviewWindowBuilder` docs: on Windows, creating a window from a
  synchronous command or event handler can deadlock (WebView2 issue); use async commands and separate threads.

### Tauri: Rust CPU and tracing tools
- **Sampling** — `samply record ./src-tauri/target/release/<app>` (see `samply`); `cargo flamegraph` also works: a
  Tauri app is a plain Rust binary, so `pnpm tauri build` then `flamegraph --root -- <path to release binary>`;
  `flamegraph.svg` is written when the app closes (macOS blog, Dec 2023). Profile the built binary, not `tauri dev`.
  Sampling shows CPU time only; waiting on I/O or locks needs spans or an off-CPU view.
- **Rust tracing spans** — enable the `tracing` cargo feature on `tauri` (`features = ["tracing"]`, also pulls
  `tauri-runtime-wry/tracing` and `wry/tracing`); Tauri then emits `trace_span!` spans such as `ipc::request`
  (`kind=custom-protocol` or `post-message`), `ipc::request::handle` (`cmd=...`), `ipc::request::deserialize`,
  `ipc::request::respond`, `ipc::request::response`, `ipc::request::decrypt_isolation_payload`. Collect with any
  `tracing` subscriber. Add your own `#[tracing::instrument]` spans around the command bodies you suspect.
- **`tracing-chrome`** (verified on docs.rs) — a `tracing-subscriber` layer that writes Chrome trace-viewer JSON,
  opened in https://ui.perfetto.dev or `chrome://tracing`. Its `FlushGuard` must be dropped to flush; keep it
  alive for the app lifetime and drop it on `RunEvent::Exit` (if the file is empty or truncated the guard never
  dropped; my inference, not tested). Use it to see `ipc::request::handle` durations on a timeline next to your
  own spans; `trace_processor` SQL works on the output (see `trace-processor`). `tracing-flame` + `inferno` gives
  folded stacks of span time instead (wall-clock, including waits).
- **Community plugins (unvetted, young, not run here)** — `tauri-plugin-tracing` 0.3.x (`fltsci`; default features
  off; `flamegraph` feature uses `tracing-flame`/`inferno`, create the flame layer before Tauri starts with
  `create_flame_layer_with_path`; `profiling` feature pulls the next one). `tauri-plugin-profiling` (git
  dependency, ~3 stars, last push Jan 2026): in-process sampling (pprof-rs SIGPROF on macOS/Linux,
  SuspendThread + StackWalk64 on Windows), Rust `start_cpu_profile()`/`stop_cpu_profile()` and JS
  `startCpuProfile({frequency: 100})`/`stopCpuProfile()` returning a flamegraph path. Handy to bracket one user
  action from the frontend; for evidence prefer `samply`/`perf`, and gate any plugin behind `debug_assertions` or a
  feature flag so it never ships.
- **Memory (Rust side)** — heap profilers from `heaptrack`/`dhat`/`valgrind` apply to the Rust process only; they
  don't see WebKit/WebView2 memory. Compare per-process numbers over time (next section).

### Tauri: memory across processes
- **Count every process** — the app process plus the webview children: Windows `msedgewebview2.exe` (Task Manager
  groups them under the app; Edge's Browser Task Manager gives per-tab figures), macOS `com.apple.WebKit.WebContent`
  and Networking (Activity Monitor "WebContent"), Linux `WebKitWebProcess`/`WebKitNetworkProcess`, Android a
  separate isolated renderer process (`SandboxedProcessService`) beside the host process (API 26+; single-process
  on low-RAM devices). Record host-only vs total RSS; a JS leak shows in the child, a Rust leak in the host.
- **Heap snapshots may not show everything** — webview native memory sits outside the JS heap (inference; the
  #12724 growth stayed after `gc()`), so watch process private bytes/RSS over time next to snapshots.
- **Android** — Android Studio Memory Profiler for native allocation categories and Activity leaks (Android
  developer guide on WebView memory); unmanaged WebViews cause leaks and OOM kills.
- **Leak by repetition** — to find a per-resource native leak, repeat the action N times (e.g. open/close a child
  webview 1000x) and read process private bytes or live-object counts from outside. This found a wry drag-drop
  handler leak on Windows (~4.2 KB per closed WebView; none for webviews with the handler disabled, i.e.
  `dragDropEnabled: false`); a fix was in review, status unknown. Old reports (Tauri 1, 2022, #3921: WebKitWebProcess
  grew when a command returned a 1 MB `Vec<u8>` every second) were attributed by maintainers to webkit2gtk itself
  and closed; recheck on your WebKitGTK version before trusting.

### Tauri: startup
- **Define "ready"** — Tauri's own benchmark (`tauri-apps/benchmark_results`) times process start to the
  `DOMContentLoaded` event with `hyperfine`, 3 warm-up and 10 measured runs, reporting mean, stddev, user, system,
  min, max. Copy the shape: pick one end marker (DOMContentLoaded, first meaningful paint, first successful `invoke`),
  have the app exit right after it, and let `hyperfine` time the binary (see `hyperfine`). The same repo records
  binary size (release), peak memory via `time -v`, thread count and total syscall count (how it counts was not
  checked; `strace -c -f` is the usual Linux way), and
  its apps (hello world, CPU-intensive primes in web workers, 3 MB file transfer) are useful baselines. Results from
  different OS runners are explicitly not comparable. `time -v` reports one process's peak RSS, so it misses
  webview children (my inference): sum processes yourself.
- **Hide the window until it can paint** — a white flash on launch is common; set the main window
  `"visible": false` in `tauri.conf.json` and show it from the frontend once ready. Tauri's splashscreen lab does
  this with a second window but says a splashscreen is "an admittance of defeat" and a spinner in a fast main
  window is usually better; measure time to first useful paint instead of hiding a slow start.
- **Windows cold start** — WebView2 guidance: don't use WebView2 for the initial UI (show a lightweight native
  screen first), keep the User Data Folder in the default local app-data location, avoid redundant WebView2
  instances, use the Evergreen runtime. Cold start (first launch, fresh UDF, runtime not in cache) differs from
  warm: record which one you measured.
- **Release flags matter** — compare with the profile you ship (`opt-level = "s"` favours size; `3` favours speed per
  the docs) and use the Tauri size options (`lto`, `codegen-units = 1`, `panic = "abort"`, `strip`) when sizing; for
  bundle contents `cargo bloat` (see `rust-size-build`) and the frontend bundler's visualizer.

### Tauri: Windows ETW (WebView2)
- Microsoft ships WPR profiles for WebView2 (WebView2Feedback `diagnostics/etw.md`): `WebView2_CPU.wprp`
  (recommended; includes CPU sampling) and `WebView2.wprp` (smaller, drops CPU sampling, for long captures). Close
  Edge and other WebView2 hosts first (widgets, Teams, Office), then in an elevated prompt `wpr -start
  WebView2_CPU.wprp -filemode`, reproduce, `wpr -stop trace.etl "trace"`. Merge the profile with your own `.wprp`
  to get app and WebView2 events in one ETL; open in WPA (see `wpr`, `wpa`). Keep it short (traces get large) and
  treat the ETL as sensitive. Microsoft recommends it for process launches, navigation timings and leaks.

### Tauri: scripted scenarios
- **WebDriver** — `tauri-driver` drives the native driver (msedgedriver / WebKitWebDriver) on Windows and Linux only;
  macOS has no WKWebView driver tool. WebdriverIO's Tauri service has an embedded WebDriver server that supports
  macOS; CrabNebula's fork covers all platforms (paid key for macOS). Use it to run the scenario while a profiler
  records, and read `performance.getEntriesByType('measure')` for numbers.
- **CDP** — WebView2 (Windows) and Android WebView accept Chrome DevTools Protocol, which allows scripted
  `Profiler`/`Tracing`/`HeapProfiler` captures; WKWebView and WebKitGTK use the WebKit inspector protocol.

## Reading the output
- Electron `contentTracing` Perfetto file: one track group per process, threads under each (names are Chromium's,
  e.g. `CrBrowserMain`, `CrRendererMain`; not verified in this pass); look at main-thread long tasks; frame events
  need the `disabled-by-default-devtools.timeline.frame` category.
- `getAppMetrics`: `Tab` = renderer; high `idleWakeupsPerSecond` while idle points to timers/polling. Memory from
  `MemoryInfo` is working set (check units in the structure doc).
- Renderer DevTools only shows that window; Electron main-process JS is visible only through the inspector Profiler.
- Tauri: the webview inspector shows only frontend time; IPC latency = time between frontend `invoke` and
  `ipc::request::response` span; Rust compute shows only in native profiles. A long gap between the frontend
  `invoke` and `ipc::request::handle` starting means the main thread or webview was busy (sync command, JS
  parse of a big payload), not that the command is slow; a long `handle` span with low CPU in `samply` means the
  command waits (I/O, lock, `await`), so use spans or an off-CPU view. Judge "UI blocked" by frame stalls and
  main-thread block time, not `invoke` latency alone.
- Engine differences: Safari/WebKitGTK profilers use different metrics and units than Chrome's.

## Headless and agent use
- Electron: write a tiny main-process harness: `startRecording` -> drive a scenario (`webContents.executeJavaScript`
  or Playwright) -> `stopRecording('/tmp/t.pftrace')`; then query with `trace_processor_shell -q` (see
  `trace-processor`) for long tasks or per-thread CPU. `app.getAppMetrics()` printed as JSON every 5 s gives a
  compact memory/CPU time series (`jq`).
- `--remote-debugging-port` with a CDP client (Playwright also has an Electron launcher, not verified here)
  `Performance.getMetrics`, `Profiler.start/stop`, `HeapProfiler.takeHeapSnapshot` gives scripted profiles without
  the GUI (CDP domain names from the Chrome DevTools Protocol, not verified against Electron docs here).
- Tauri: run the app with a `tracing` subscriber writing JSON lines to a file (or `tracing-chrome` and
  `trace_processor` SQL); grep span names `ipc::request::handle` for per-command durations. Drive the scenario with
  WebDriver (see "Tauri: scripted scenarios") and print only top-N spans. For the webview, WebView2 and Chromium-based Android allow CDP;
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
- Tauri template release profile has `strip = true`: profiles come back as hex addresses until you override it, but
  keep it for the shipped build. `opt-level = "s"` can differ from `3`: profile the profile you ship.
- Timers and `requestAnimationFrame` are throttled in unfocused or hidden webviews: keep the window focused and
  visible during frame-rate and jank measurements.
- A returned `Vec<u8>` / `Serialize` payload is JSON (number array for bytes), not an `ArrayBuffer`: use
  `tauri::ipc::Response`, a custom protocol or a `Channel`. Plain `emit` with unique payloads grows webview memory
  (issue #12724, open).
- Sync `#[tauri::command]` runs on the main thread; never hold a lock across a window/webview getter.
- Community profiling plugins are young and unvetted; confirm any number with `samply`/`perf` before reporting.
- WebView2 children are separate processes: sum them for the app's real memory; Task Manager "Microsoft Edge
  WebView2" entries belong to your app.
- `tauri dev` serves from a dev server with HMR and debug Rust: timings are not representative; profile `tauri
  build` output, optionally `--debug` for symbols and inspector.
- Different webview engines per OS mean a perf bug can be OS-specific (WebKitGTK compositing, old WebView2 runtime):
  record which runtime version (`tauri info`).

## Related
`devtools-performance-panel` (Chrome DevTools Performance panel), `perfetto-recording` / `trace-processor` (Electron
traces), `node-profiling` (main process V8 profiles), `samply` (Tauri Rust core), `instruments` (Safari/WKWebView,
macOS process), `etw-basics`/`wpr`/`wpa` (Windows native, WebView2 ETW), `hyperfine` (startup), `heaptrack` (Rust heap),
`tokio-console`, `rust-size-build` (binary size), `rust-bench`, `flamegraphs`.
