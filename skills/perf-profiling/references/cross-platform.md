# Cross-platform tools

Prefer a tool that runs on every target the project ships to: one method, comparable numbers, one output format to read. Drop to the OS-native tool (xctrace, WPR/WPA, Perfetto, perf) when you need what only it sees: kernel scheduling, system-wide context, frame pipelines, power, or symbols the portable tool can't resolve.

Legend: ✓ works · ~ partial (see note) · – no. "Target" = where the profiled code runs.

## Native CPU and memory
| Tool | Linux | macOS | Windows | Android | iOS | Notes | Deep dive |
|---|---|---|---|---|---|---|---|
| samply | ✓ | ✓ | ✓ | – | – | one sampling profiler for all three desktops; Windows needs admin (ETW) | `samply` |
| Tracy | ✓ | ✓ | ✓ | ✓ | ~ | instrumentation zones plus sampling; best for games and real-time loops | `tracy` |
| Intel VTune | ✓ | – | ✓ | – | – | x86-64 only; full hardware analysis on Intel CPUs; macOS/Android not supported in current releases | `vtune` |
| AMD uProf | ✓ | – | ✓ | – | – | hardware counters and IBS on AMD CPUs | `amd-uprof` |
| hyperfine | ✓ | ✓ | ✓ | – | – | whole-command timing; peak RSS metric not on Windows | `hyperfine` |
| Flamegraph tooling (inferno, speedscope) | ✓ | ✓ | ✓ | (viewer) | (viewer) | renders folded stacks from any profiler | `flamegraphs` |
| Firefox Profiler (viewer) | ✓ | ✓ | ✓ | (import) | (import) | browser UI; imports perf, Chrome traces, simpleperf, dhat, samply | `firefox-profiler` |
| Valgrind, heaptrack, perf, bpftrace | ✓ | – | – | – | – | Linux-only; on macOS/Windows use a Linux VM or container for portable code | `valgrind`, `heaptrack`, `perf`, `bpf-tools` |

## Language runtimes (portable wherever the runtime runs)
| Tool | Linux | macOS | Windows | Notes | Deep dive |
|---|---|---|---|---|---|
| criterion, divan | ✓ | ✓ | ✓ | iai-callgrind/gungraun needs Valgrind → Linux | `rust-bench` |
| tokio-console | ✓ | ✓ | ✓ | | `tokio-console` |
| Go pprof / trace | ✓ | ✓ | ✓ | | `go-pprof` |
| py-spy | ✓ | ✓ | ✓ | also FreeBSD | `py-spy` |
| Scalene | ✓ | ✓ | ~ | Windows: memory profiling needs the VC++ redistributable, some features limited | `scalene` |
| memray | ✓ | ✓ | – | | `memray` |
| JFR, JMH | ✓ | ✓ | ✓ | any HotSpot JVM | `jfr`, `jmh` |
| async-profiler | ✓ | ✓ | – | | `async-profiler` |
| dotnet-trace/counters/gcdump, BenchmarkDotNet | ✓ | ✓ | ✓ | EventPipe, no admin needed | `dotnet-diagnostics`, `benchmarkdotnet` |
| Node `--cpu-prof`/inspector, 0x, clinic | ✓ | ✓ | ✓ | clinic is unmaintained; prefer built-ins | `node-profiling`, `node-flame-tools` |

## Cross-platform app frameworks
| Framework | Targets | Tool | Deep dive |
|---|---|---|---|
| Flutter | Android, iOS, macOS, Linux, Windows (web: use Chrome DevTools, DevTools perf views don't support it) | Flutter DevTools (profile mode), `integration_test` timeline summaries | `flutter-devtools` |
| React Native | Android, iOS | React Native DevTools, Hermes sampling profiler, Flashlight (Android only), Reassure (host-side, Jest) | `react-native-profiling` |
| Electron / Tauri | Linux, macOS, Windows (Tauri 2 also mobile) | Chrome DevTools / `contentTracing` (Electron); webview inspectors, samply and `tracing` spans on the Rust side, IPC transport choice, WebView2 ETW (Tauri) | `electron-tauri` |
| Kotlin Multiplatform, .NET MAUI, native shared core (Rust/C++) | all | profile the shared core with the portable tools above, the UI layer with each OS's native tool | — |

## Web and servers
Chrome DevTools MCP, Lighthouse and web-vitals run on any desktop OS (and against Android Chrome over remote debugging). Load generators, database EXPLAIN and Pyroscope SDKs are OS-independent; Pyroscope's eBPF agent and Parca need Linux.

## GPU
No single GPU profiler covers everything: RenderDoc (Windows, Linux, Android; Vulkan/D3D/OpenGL), Nsight Systems/Graphics (Windows, Linux; NVIDIA), PIX (Windows, D3D12), Xcode Metal tools (macOS, iOS), Android GPU Inspector (Android). See `gpu-profilers`.

## Strategy for a multi-platform project
1. Shared core (Rust/C++/Go/JVM/.NET): one portable profiler (samply, language profiler) and one benchmark harness on all hosts, so numbers compare across platforms.
2. Per-platform shell (UI, OS integration): the native tool for that platform (`apple.md`, `android.md`, `windows.md`).
3. Report per platform: a fix verified on one OS is unmeasured on the others.
