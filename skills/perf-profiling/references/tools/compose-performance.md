# Jetpack Compose performance tooling

Compose's runtime/compiler pair has several built-in diagnostic channels: the Compose compiler reports and metrics (what the compiler decided is stable, skippable, restartable), Layout Inspector composition/skip counts (what actually recomposed), composition tracing and recomposition tracing (composables and state reads inside Perfetto/Studio system traces), plus configuration that changes behaviour (strong skipping, stability configuration file, feature flags). Android-only for the tooling side (Layout Inspector, tracing); the compiler plugin ships with Kotlin 2.0+ (`org.jetbrains.kotlin.plugin.compose`). Free, Apache-2.0.

Checked against: Compose BOM 2026.11.x (runtime-tracing 1.13.0), Kotlin 2.0.20+ compiler plugin, developer.android.com pages last updated Sept-Dec 2026. Sources: https://developer.android.com/develop/ui/compose/performance/{stability/diagnose,stability/fix,stability/strongskipping,bestpractices,tracing} (tracing at /develop/ui/compose/tooling/tracing), https://developer.android.com/develop/ui/compose/tooling/debug, https://developer.android.com/studio/debug/layout-inspector, https://kotlinlang.org/docs/compose-compiler-options.html, https://github.com/JetBrains/kotlin/blob/master/plugins/compose/design/compiler-metrics.md

## How it works
- **Phases**: composition (run composables, build slot table) -> layout -> draw. State reads are tracked per phase: a read in composition invalidates the nearest enclosing restartable scope; a read inside a layout/draw lambda only re-runs layout/draw. Many fixes are "move the read to a later phase".
- **Restartable / skippable**: restartable = has a recompose scope that can be re-run; skippable = Compose may skip the call if all parameters are equal to last time. Without strong skipping only composables with all-stable params are skippable. Skipping is not free: parameters are stored in the slot table and compared each pass.
- **Strong skipping** (default since Kotlin 2.0.20): all restartable composables become skippable; stable params compare with `equals()`, unstable params with instance equality (`===`); lambdas inside composables are auto-`remember`ed keyed by their captures (opt out with `@DontMemoize`; opt a composable out of skipping with `@NonSkippableComposable`). Lambdas are always considered stable; unmemoized lambdas were what broke skipping before.
- **Stability inference**: compiler marks classes stable if all `val`s are stable types and it is compiled with the Compose compiler; classes from non-Compose modules, `List`/`Set`/`Map` interfaces, and generics may be unstable ("runtime" stability resolved at runtime). `@Stable`/`@Immutable` assert a contract the compiler cannot verify.
- **Tracing**: the compiler injects trace strings (`traceEventStart/End`) in every composable; `androidx.compose.runtime:runtime-tracing` wires them into `android.os.Trace`/Perfetto `track_event` so composables appear in system traces.
- Overhead: compiler reports only at build time; Layout Inspector counts need debuggable app; composition tracing is low overhead; recomposition tracing (state reads/writes) higher.

## Use it for / not for
- For: finding unnecessary recomposition, deciding whether parameters/models cause lost skipping, finding which state write triggered a recomposition, seeing composable cost in a Perfetto/Studio trace, scroll and animation performance in lazy lists.
- Not for: proving a perf problem exists (measure with Macrobenchmark `FrameTimingMetric` first), I/O or GC or main-thread contention (Perfetto system trace), optimising everything to be skippable. The docs warn against premature optimisation; skipped composables also cost.

## Setup and permissions
- Compiler reports (use a release build for accurate stability): in each module's `build.gradle.kts`:
```
composeCompiler {
    reportsDestination = layout.buildDirectory.dir("compose_compiler")
    metricsDestination = layout.buildDirectory.dir("compose_compiler")
}
```
  Then build: `./gradlew :app:assembleRelease` and read `build/compose_compiler/`.
- Without the Gradle plugin (raw compiler): `-P plugin:androidx.compose.compiler.plugins.kotlin:reportsDestination=<dir>` (and `metricsDestination`).
- Layout Inspector recomposition counts: debuggable app, API 29+, Compose 1.2.0+; Android Studio embedded Layout Inspector (Running Devices window -> Toggle Layout Inspector).
- Composition tracing: Android Studio Flamingo+, Compose UI/compiler 1.3.0+, device API 30+, dependency `androidx.compose.runtime:runtime-tracing:1.13.0` (BOM: omit version). App must be profileable and non-debuggable for accurate timing.
- Recomposition tracing: runtime-tracing 1.13.0+ (BOM 2026.11.00+), device API 29+.

## Core usage
```
./gradlew :app:assembleRelease                                    # with reportsDestination/metricsDestination configured
grep -E "^(restartable|skippable)" app_release-composables.txt | grep -v skippable        # restartable-but-not-skippable composables
grep -E "unstable" app_release-classes.txt | head                 # unstable classes
cat app_release-module.json                                       # totals (skippable vs restartable, unstable classes...)
./record_recomposition_trace.py -p com.example.app -t 10          # recomposition trace -> <pkg>-recompose-<timestamp>.zip, open in Perfetto
adb shell am broadcast -a androidx.tracing.perfetto.action.ENABLE_TRACING PKG/androidx.tracing.perfetto.TracingReceiver   # enable composition tracing for a Perfetto CLI recording
```
In Studio: Layout Inspector -> Component Tree columns for composition and skip counts (View Options -> Show Recomposition Counts), `Reset` before the interaction; Profiler -> CPU timeline -> System Trace -> Record to see composables.

## Lesser-known features

### Compiler reports and metrics
- **Four outputs** — `<module>-classes.txt` (stability per class and per field, final `<runtime stability>` expression), `<module>-composables.txt` (each composable: `restartable`, `skippable`, `readonly`, param stability, defaults `@static`/`@dynamic`), `<module>-composables.csv` (same as CSV for scripts), `<module>-module.json` (counts: skippableComposables, restartableComposables, totalComposables, knownStableArguments, knownUnstableArguments, unknownStableArguments, markedStableClasses, inferredStableClasses, inferredUnstableClasses, effectivelyStableClasses, memoizedLambdas, singletonLambdas, composableLambdas, totalLambdas...). Track the JSON across commits in CI to catch stability regressions.
- **Lines to grep** — `restartable scheme("[androidx.compose.ui.UiComposable]") fun Name(` then one line per param `stable|unstable name: Type = @static|@dynamic default`. With strong skipping on, composables with unstable params are still `skippable`; the interesting rows are `restartable` without `skippable` (explicit `@NonSkippableComposable`, or strong skipping disabled) and `unstable` params that are fresh allocations on every parent recomposition.
- **`@dynamic` defaults** — default-parameter expressions marked `@dynamic` are evaluated each call and can defeat skipping; hoist them to constants/remembered values.
- **Release only** — the docs say always run reports on a release build for accurate results; generate from the same variant you measure.
- **Metrics ratio** — `knownUnstableArguments / totalArguments` and `memoizedLambdas / totalLambdas` summarise health; do not chase 100%.

### Stability configuration and strong skipping
- **Stability configuration file** (Compose compiler 1.5.5+): one class per line, comments `//`, wildcards `*` (one package level) and `**` (all sub-packages), full symbol names only (no `*Model*`), generic positions with `<*,_>` (`*` stable, `_` ignored). Enable: `composeCompiler { stabilityConfigurationFile = rootProject.layout.projectDirectory.file("stability_config.conf") }` (a plural `stabilityConfigurationFiles` list exists in newer plugin versions; not verified). Use for stdlib/library types you do not control (`java.time.LocalDateTime`, `kotlinx.collections.immutable.*`); each module can have a different file.
- **Strong skipping toggle** — default on (Kotlin 2.0.20+). Pre-2.0.20: `composeCompiler { enableStrongSkippingMode = true }`; Kotlin 2.0.20+ disable with `featureFlags = setOf(ComposeFeatureFlag.StrongSkipping.disabled())`. Feature flags can also be raw: `-P plugin:androidx.compose.compiler.plugins.kotlin:featureFlag=<flag name>`. Other documented flags: `ComposeFeatureFlag.OptimizeNonSkippingGroups`; `includeSourceInformation = true`.
- **When to add `@Stable`/`@Immutable`** — only for small flat types with cheap `equals()` that are re-allocated often. For models holding collections it forces element-by-element `equals()` on every pass (also true for `kotlinx.collections.immutable`): often slower in lazy lists than instance equality. Compose Compiler "stable by inference" applies automatically in Compose-compiled modules; non-Compose modules (data layer) are treated as unstable and skip by `===`.
- **`@NonSkippableComposable` / `@DontMemoize`** — opt out per composable or per lambda when the compare cost exceeds recomposition cost.

### Layout Inspector (Compose)
- Component Tree shows two counters per node: recompositions and skips. Highlight overlay fades; stronger colour = more recompositions. Click a node: attributes and parameters (not for inline functions). Use `Reset` to measure one interaction. The doc warns: do not judge performance on counts alone (skips cost; an expensive `equals()` on a skipped composable can exceed a cheap recompose) — verify with Macrobenchmark or composition tracing.
- Semantics: "Highlight Semantics Layers" shows nodes with merged/declared semantics.
- Snapshots: Snapshot Export/Import to share. `android layout` (Android CLI) is documented as the command-line way to inspect layouts for non-Studio users (not verified further here).

### Tracing
- **Composition tracing** — add `implementation("androidx.compose.runtime:runtime-tracing")`; take a Studio system trace or a Perfetto trace with the app's `track_event` data source: composable names show as slices (double-click goes to source; flame chart shows file:line).
- **From the terminal** — add `androidx.tracing:tracing-perfetto:1.0.0` and `androidx.tracing:tracing-perfetto-binary:1.0.0` (do not ship the binary artifact: large APK impact); Perfetto config must include `data_sources { config { name: "track_event" } }` and `incremental_state_config { clear_period_ms: 5000 }`; enable with the broadcast `adb shell am broadcast -a androidx.tracing.perfetto.action.ENABLE_TRACING $package/androidx.tracing.perfetto.TracingReceiver`, then start the recording; pull and open in Perfetto.
- **In Macrobenchmark** — same two dependencies in the benchmark module plus instrumentation argument `androidx.benchmark.fullTracing.enable=true` (current name `perfettoSdkTracing.enable`).
- **Recomposition tracing** — `record_recomposition_trace.py -p PKG [-t SECONDS]` (Ctrl-C to stop) turns on composition + recomposition tracing, records a system trace, then disables tracing and writes `<package>-recompose-<timestamp>.zip`. In Perfetto, select a state write: the call stack that changed the state shows, with a flow arrow to the recomposition it caused. Higher overhead: debug cause, do not measure perf with it.
- **Trace strings in release** — the compiler injects unobfuscated trace strings in all apps (APK size); strip in production with `-assumenosideeffects public class androidx.compose.runtime.ComposerKt { boolean isTraceInProgress(); void traceEventStart(int,int,int,java.lang.String); void traceEventStart(int,java.lang.String); void traceEventEnd(); }`. Keep them in the profiled build so the profiled APK equals the shipped one.

### Runtime patterns the docs call out
- **Defer reads** — pass `() -> T` providers (`Title(snack) { scroll.value }`) and use lambda modifiers: `Modifier.offset { IntOffset(0, scroll.value) }` reads in layout; `Modifier.drawBehind { drawRect(color) }` / `graphicsLayer { }` read in draw. Skips composition entirely for fast-changing state (scroll, animation).
- **`derivedStateOf` vs `computedStateOf`** — `remember { derivedStateOf { listState.firstVisibleItemIndex > 0 } }` caches the result; Compose Runtime 1.13+ offers `remember { computedStateOf { ... } }`: re-evaluates every read, no cache, invalidates only when the output changes; cheaper for light conditions on fast-changing state. Do not pass the snapshot state inside as `remember` keys (recreates the derived state each change).
- **Lazy layouts** — stable unique Bundle-saveable `key` (never index or `hashCode()`), `contentType` for heterogeneous lists, `itemsIndexed` rather than `indexOf` in `items` (O(N^2)), hoist `CompositionLocal` reads and shared `Flow` collection above the list, plain `Row`/`Column` for 1-10 static items, tune `LazyLayoutCacheWindow` `aheadFraction` when items exceed 50% of the viewport (default prefetch window 10-50% of viewport).
- **Backwards writes** — writing state after it was read in the same composition causes recomposition loops; compute in event handlers or derive state instead.
- **Baseline Profiles** — listed in the official best-practices page as a Compose performance lever; measure with android-benchmark.

### Examples (from the official docs)
Stability configuration file (`stability_config.conf`):
```
// Consider LocalDateTime stable
java.time.LocalDateTime
// Consider my datalayer stable
com.datalayer.*
// Consider my datalayer and all submodules stable
com.datalayer.**
// Consider my generic type stable based off it's first type parameter only
com.example.GenericClass<*,_>
```
Composables report line, strong skipping disabled vs enabled for the same function:
```
restartable scheme("[androidx.compose.ui.UiComposable]") fun HighlightedSnacks(
  stable index: Int
  unstable snacks: List<Snack>          // not skippable before 2.0.20; skippable by === with strong skipping
  stable onSnackClick: Function1<Long, Unit>
  stable modifier: Modifier? = @static Companion
)
```
Classes report: the unstable field is named so you know what to change:
```
unstable class Snack {
  stable val id: Long
  unstable val tags: Set<String>
  <runtime stability> = Unstable
}
```
Strong skipping lambda memoization (what the compiler does for you):
```kotlin
val lambda = remember(unstableObject, stableObject) { { use(unstableObject); use(stableObject) } }   // keys: unstable by ===, stable by equals()
val raw = @DontMemoize { /* ... */ }                                                                  // opt out for one lambda
@NonSkippableComposable @Composable fun AlwaysRuns() {}                                               // opt out of skipping
```
Defer a fast-changing read to layout or draw:
```kotlin
Column(Modifier.offset { IntOffset(x = 0, y = scrollProvider()) }) { /* ... */ }   // layout phase, no recomposition
Box(Modifier.fillMaxSize().drawBehind { drawRect(color) })                         // draw phase
```
Derived state for a scroll-driven condition:
```kotlin
val showButton by remember { derivedStateOf { listState.firstVisibleItemIndex > 0 } }
// Compose Runtime 1.13+: remember { computedStateOf { listState.firstVisibleItemIndex > 0 } }
```
Lazy list keys and types:
```kotlin
LazyColumn { items(notes, key = { it.id }, contentType = { it.type }) { NoteRow(it) } }
```
Perfetto config fragment needed for composition tracing outside Studio (add to the record config):
```
data_sources: { config { name: "track_event" } }
incremental_state_config { clear_period_ms: 5000 }
```

## Reading the output
- `composables.txt`: `restartable skippable` is the healthy common case; a `restartable` without `skippable` under strong skipping means an explicit opt-out; `unstable` params are fine under strong skipping if the instance is stable across recompositions (same `===`).
- `classes.txt`: `unstable class X { unstable val tags: Set<String> }` names the field to fix; the `<runtime stability>` line shows the expression resolved at runtime (generics, external-module types).
- Layout Inspector counts are per interaction window; many recompositions of one cheap composable are usually not a bottleneck, a few of a heavy subtree (large `LazyColumn` item content) can be.
- In a trace, a composable slice contains its callees: use self time. State-write flow arrows (recomposition tracing) point to the writer.
- Macrobenchmark `frameOverrunMs` and `frameDurationCpuMs` decide whether any of this matters.

## Headless and agent use
- Compiler reports are plain text/CSV/JSON: parse `composables.csv` in a script or `jq` the module JSON; no UI needed. Example: `jq '{skippableComposables, restartableComposables, knownUnstableArguments, totalArguments}' build/compose_compiler/app_release-module.json`.
- Diff reports between commits: `git diff --no-index before/ after/` on the compose_compiler dirs.
- Tracing without Studio: `record_recomposition_trace.py` and the Perfetto broadcast flow are CLI; analyse the output with `trace_processor query` on slice names (`SELECT name, count(*), sum(dur) FROM slice WHERE name LIKE '%MyScreen%' GROUP BY name`).
- Layout Inspector needs Studio (or `android layout` CLI where installed); do not rely on it in headless flows, use Macrobenchmark + traces.

## Gotchas
- Reports from debug builds, or from modules without the Compose plugin, mislead; generate from release.
- Making everything stable via annotations can slow scrolling (collection equality); the official guidance is to keep collection-holding models unstable under strong skipping and compare by instance.
- `stabilityConfigurationFile` vs `stabilityConfigurationFiles` naming differs across docs/plugin versions; check your plugin version's API reference.
- `androidx.tracing:tracing-perfetto-binary` must not ship in production.
- Composition tracing needs API 30+ (recomposition tracing API 29+); older devices show no composables.
- Layout Inspector requires a debuggable process; counts reset on app restart or `Reset`.
- Old advice (wrap lists in `@Immutable`, use `ImmutableList` everywhere) predates strong skipping; re-measure before applying.
- Not verified here: exact `ComposeFeatureFlag` list beyond `StrongSkipping` and `OptimizeNonSkippingGroups`, `PausableComposition` status, Modifier.Node guidance.

## Related
- perfetto-recording: `track_event` data source configuration for composition tracing.
- android-benchmark: prove improvements; baseline profiles; `perfettoSdkTracing.enable`.
- android-studio-profiler: system trace UI with composables, Layout Inspector entry points.
- trace-processor: query composable slice cost.
