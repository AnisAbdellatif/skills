# BenchmarkDotNet

.NET micro-benchmark harness. Generates, builds and runs each benchmark in its own process, handles JIT warmup, pilot, outlier removal and statistics, and bolts on diagnosers (allocations, disassembly, EventPipe/ETW profiles, hardware counters).

Checked against: BenchmarkDotNet v0.15.8 (released 2025-11-30), docs on master, Dec 2026. Not run locally (no .NET SDK). Sources: benchmarkdotnet.org docs (console-args, diagnosers, jobs, how-it-works, troubleshooting, columns, exporters) read from github.com/dotnet/BenchmarkDotNet/docs/articles. Attribute names in "Core usage" (`[Benchmark(Baseline=true)]`, `[Params]`, `[GlobalSetup]`) come from API knowledge, not re-fetched.

## How it works
- Per benchmark/job/param combination: generate a project, build in Release, launch it as a child process `LaunchCount` times (default 1). Process isolation prevents cross-benchmark JIT and GC contamination. For .NET (Core) and NativeAOT it generates a csproj and runs `dotnet restore/build`; for .NET Framework and Mono, a C# file compiled with Roslyn.
- Stages per launch: `GlobalSetup`, Jitting (also drives tiering promotions with sleeps), Pilot (doubles invocation count until iteration reaches `IterationTime`, 500 ms default), OverheadWarmup/Workload, ActualWarmup, ActualWorkload. `Result = ActualWorkload - median(Overhead)`.
- The method is called `UnrollFactor` (16) times per generated loop pass; `IterationSetup/Cleanup` run per iteration, not per operation.
- Outliers: default `OutlierMode.RemoveUpper` drops measurements above Q3-based fence. Iteration count is adaptive: min 15, max 100, until error < `MaxRelativeError`.
- With any diagnoser on, BDN does a separate extra run so diagnoser overhead does not touch timings (longer total runtime).

## Use it for / not for
- Use: ns-to-ms method benchmarks, A/B comparison across runtimes (`net8.0` vs `net10.0`), allocation per op, JIT disassembly diffs, regressions in CI via exported JSON/CSV.
- Not for: whole-app or I/O-dominated latency (use dotnet-trace, dotnet-counters), load tests, cold-start of a whole process (`ColdStart` strategy exists but measures only that method once).

## Setup and permissions
- NuGet `BenchmarkDotNet`; console app in Release: `dotnet run -c Release -- <args>`. A Debug build is refused ("optimizations disabled" validator) unless you use `DebugInProcessConfig`/`DebugBuildConfig`.
- Entry point must forward args: `BenchmarkSwitcher.FromAssembly(typeof(Program).Assembly).Run(args)`; otherwise no CLI flags work.
- Windows-only diagnosers need `BenchmarkDotNet.Diagnostics.Windows` and Admin: `EtwProfiler`, `ConcurrencyVisualizerProfiler`, `NativeMemoryProfiler`, `HardwareCounters`, `InliningDiagnoser`, `TailCallDiagnoser`, JIT stats.
- Non-trivial build setups (`.props`/`.targets`, native deps) may break generated project builds; see Gotchas.

## Core usage
```
dotnet run -c Release -- --filter '*Md5*' --job short --memory
dotnet run -c Release -- -f '*' --runtimes net8.0 net10.0 --statisticalTest 5%     # first runtime = baseline
dotnet run -c Release -- --list tree --filter '*Json*'                              # discover names, no run
dotnet run -c Release -- -f '*' -j Dry                                              # run each once: smoke test
dotnet run -c Release -- -f '*' -p EP --artifacts ./bdn                             # EventPipe profile (.nettrace)
dotnet run -c Release -- @run.rsp                                                   # response file
```
```cs
[MemoryDiagnoser, ShortRunJob]
public class Md5vsSha {
  [Params(100, 10_000)] public int N;
  [GlobalSetup] public void Setup() { /* build input from N */ }
  [Benchmark(Baseline = true)] public byte[] Md5() => ...;
  [Benchmark] public byte[] Sha() => ...;
}
```

## Lesser-known features

### CLI (`--help` is the source of truth; it prints all flags for the installed version)
- Filters are globs on `namespace.Type.Method`; several patterns allowed (`-f '*ClassA*' '*ClassB*'`), plus `--join` to get one summary table. Type-name-only filters work (`-f ClassA ClassB`).
- `--anyCategories`, `--allCategories`, `--anyJobCategories` (inclusion only: jobs without categories are excluded), `--attribute <name>` selects by custom attribute.
- `--list flat|tree|json` honours `--filter`: great for agents to enumerate benchmarks first.
- `--runtimes` accepts `clr core mono`, TFMs (`net472 net8.0 net10.0`), `nativeaotN.0`, `monoN.0`. First listed is the baseline for the ratio column. `--ilcPackages <paths>` creates one NativeAOT job per local runtime build; `--coreRun <paths>` compares a locally built CoreRun (dotnet/runtime dev loop), `--monoPath`, `--ilCompilerVersion`.
- `--envVars KEY:value KEY2:value` per run; `--jitTieringMode Auto|Force|Skip`, `--memoryRandomization` (random-sized allocs between iterations, runs GlobalSetup/Cleanup per iteration), `--noForcedGCs`, `--affinity <mask>`, `--platform AnyCpu|X86|X64|Arm|Arm64|LoongArch64`.
- `--apples`: apples-to-apples comparison of the given jobs. `--statisticalTest <threshold>` adds a Mann-Whitney U column (`5%`, `10ms`, `100ns`; bare number = ns).
- `--hide Mean Ratio` hides columns by name (quote multi-word names: `"Alloc Ratio"`); `--allStats`, `--maxWidth N` (param column width, 20 default), `--title`, `--outliers DontRemove|RemoveUpper|RemoveLower|RemoveAll`.
- Run control: `--launchCount`, `--warmupCount`, `--iterationCount`, `--invocationCount` (must be a multiple of `--unrollFactor`), `--iterationTime` (ms), `--runOncePerIteration`, `--strategy Throughput|ColdStart|Monitoring`, `--evaluateOverhead`, `--stopOnFirstError`, `--resume` (continue a stopped run), `--wakeLock None|System|Display` (stop sleep during long runs).
- `-i/--inProcess` runs in the host process (fast, less accurate; many diagnosers unsupported). `--info` prints environment (CPU, OS, runtime, JIT, GC mode, hardware intrinsics).
- Programmatic defaults that CLI can still override: `DefaultConfig.Instance.AddJob(Job.Default.WithWarmupCount(1).AsDefault())`.

### Diagnosers (CLI shortcuts and attributes)
- `-m/--memory` (`MemoryDiagnoser`): Gen0/1/2 columns are collections per 1000 ops; `Allocated` is per-op with 1 kB = 1024 B. Uses `GC.GetAllocatedBytesForCurrentThread`; docs claim 99.5% accuracy with default or longer jobs. Not default since 0.12.
- `-t/--threading` (`ThreadingDiagnoser`, .NET Core 3.0+): completed work items, lock contentions per op. `--exceptions` (`ExceptionDiagnoser`): exceptions thrown per op.
- `-d/--disasm` with `--disasmDepth N` (recursive callees, default 1), `--disasmDiff` (diff reports across jobs), `--disasmFilter` (glob on full method signatures). Output includes asm, IL, C#/F# when pdbs exist. Needs `<DebugType>pdbonly</DebugType><DebugSymbols>true</DebugSymbols>`; target AnyCPU to compare platforms. .NET Core disassembly of the recursive kind was documented as Windows only in the diagnosers doc (may be stale; verify with `--help`); Mono disassembler has no recursion/IL/C#.
- `-p/--profiler EP|ETW|CV|NativeMemory`: `EP` = `EventPipeProfiler`, cross-platform; writes `.nettrace` to the artifacts dir (open in PerfView/VS, or convert with `dotnet-trace convert`). ETW/CV/NativeMemory are Windows + Admin; NativeMemory adds `Allocated native memory` and `Native memory leak` columns.
- `--counters CacheMisses+InstructionRetired` (`HardwareCounters`): Windows 8+ only, Admin, no Hyper-V guests, no in-process toolchain.
- `InliningDiagnoser`, `TailCallDiagnoser`, JIT stats: Windows package; they log which methods were inlined or tail-called.
- Attribute forms: `[MemoryDiagnoser]`, `[ThreadingDiagnoser]`, `[ExceptionDiagnoser]`, `[EtwProfiler]`, `[NativeMemoryProfiler]` etc., or `AddDiagnoser(...)` in a `ManualConfig`.

### Jobs and config
- Predefined: `-j Dry|Short|Medium|Long|Default`. Attribute `[ShortRunJob]`, `[SimpleJob(RuntimeMoniker.Net80, launchCount: 3, warmupCount: 10, iterationCount: 30)]`, or stacked attributes for multiple jobs. `Job.Dry` is a smoke test only.
- Job characteristic groups: Environment (Platform, Runtime, Jit, Affinity, `GcMode` Server/Concurrent/CpuGroups/Force/AllowVeryLargeObjects, EnvironmentVariables), Run (RunStrategy, counts), Accuracy (`MaxRelativeError`, `MaxAbsoluteError`, `MinIterationTime`, `MinInvokeCount` default 4, `EvaluateOverhead`, `OutlierMode`, `AnalyzeLaunchVariance`), Infrastructure (Toolchain, Clock, EngineFactory).
- `RunStrategy.Monitoring`: no overhead evaluation, a few target iterations; `ColdStart`: single invocation per iteration, for cold-start only.
- `job.WithArguments(new Argument[]{ new MsBuildArgument("/p:X=1") })` and `MsBuildProperty("DefineConstants","A","B")` (escapes list values), `WithCustomBuildConfiguration`.
- Config precedence: CLI args over config passed to `Run(args, config)`; `.AsDefault()` job lets CLI override only specific fields.

### Exporters and artifacts
- `-e GitHub StackOverflow RPlot CSV JSON HTML XML CSVMeasurements Markdown Atlassian Plain BriefJSON FullJSON Asciidoc BriefXML FullXML OpenMetrics`. `FullJSON` contains raw per-iteration measurements and stats; `CSVMeasurements` the raw measurements as CSV. `RPlot` needs R installed.
- `--artifacts <dir>` (default `BenchmarkDotNet.Artifacts/` in cwd: `results/` for exports, `.log`, build dirs). `--noOverwrite` keeps previous result files; `--disableLogFile`.
- `--keepFiles` keeps generated `gen.cs`, `gen.csproj`, `build.sh`/`build.bat`; `--logBuildOutput`, `--generateBinLog` (msbuild binlog), `--buildTimeout <s>`.

### In-code extras
- Columns: add `StatisticColumn.P95`, `RankColumn`, `BaselineRatioColumn`; summary `Ratio`, `RatioSD`, `Alloc Ratio` appear when a baseline exists (`Baseline = true`, or first runtime). `[GroupBenchmarksBy(...)]`/`[BenchmarkCategory]` with `[CategoriesColumn]` make logical baseline groups.
- `[ParamsSource]`, `[ArgumentsSource]`, `[Arguments]` for non-constant inputs; `[IterationSetup]` forces `invocationCount` to 1-per-iteration semantics for the iteration, so only for >100 ms methods.
- `DebugInProcessConfig` runs in-process with a debugger attachable; `[GlobalSetup]` can spin on `Debugger.IsAttached` or call `Debugger.Launch()`; attach to the child process (args `--benchmarkId N --benchmarkName X`), not the host.

## Reading the output
- Columns: `Mean`, `Error` (half of 99.9% CI), `StdDev`, `Ratio` vs baseline, `Gen0/Gen1/Gen2` (per 1000 ops), `Allocated`. `Median`/`P95` appear automatically when the distribution looks odd. Check `Error` and `StdDev` relative to Mean before trusting a ratio.
- Footer hints: "outliers were removed", "multimodal distribution" warnings; `MultimodalDistribution` often means tiering/GC noise or an unstable machine.
- `Mean` of `0.0000 ns` or <1 ns means the JIT eliminated the work: return/consume the result, use input from `[Params]`.
- The Mann-Whitney column marks Faster/Slower/Same at the given threshold; Same means within noise.

## Headless and agent use
- `--list flat` to discover, then `--filter` a single benchmark. `-j short` for iteration, default job for final numbers.
- Parse `BenchmarkDotNet.Artifacts/results/*-report-full.json` (via `-e FullJSON`) rather than the console table. Use `--exporters json` in CI and compare across commits.
- Keep the machine quiet: pin affinity (`--affinity`), plugged-in power, no turbo drift, `--wakeLock System`.

## Gotchas
- Build failure of the generated project: re-run with `--logBuildOutput`, then `--keepFiles` and run the printed `build.sh` in the artifacts folder to reproduce.
- `Allocated` is only meaningful with the memory diagnoser; without it the column is absent.
- In-process toolchain (`-i`) skips hardware counters and ETW-based diagnosers and shares JIT state across benchmarks.
- Params and instance fields are set per benchmark process; static state from `GlobalSetup` of one benchmark does not carry to others.
- `ShortRun` (1 launch, 3 warmup, 3 iterations) is noisy; report ratios only from default-ish jobs.
- CLI flags are version dependent; `--help` for the installed package beats these docs.

## Related
- dotnet-diagnostics.md (EventPipe sessions, gcdump), ../native.md for Linux perf with `perf` against the benchmark child process.
