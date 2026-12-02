# Lighthouse (CLI, Node API, user flows, Lighthouse CI)
Google's lab auditor for web pages: loads a URL in Chrome, gathers artifacts (trace, network log, DOM), runs audits, scores four categories (performance, accessibility, best-practices, seo) and emits HTML/JSON/CSV. Also embedded in Chrome DevTools (Lighthouse panel), PageSpeed Insights and `chrome-devtools-mcp` (`lighthouse_audit`, no performance category). Apache-2.0, `npm i -g lighthouse` (Node 22 LTS or later per the docs), needs Chrome/Chromium. Lighthouse CI (`@lhci/cli`) runs it N times and asserts thresholds.
Checked against: Lighthouse main at v13.7.0 (changelog dated 2026-12-02, README `--help` text), Lighthouse CI docs on main, December 2026. Sources: https://github.com/GoogleChrome/lighthouse (readme.md, docs/{throttling,variability,user-flows,configuration,emulation,headless-chrome,authenticated-pages,plugins,lantern,hacking-tips}.md, changelog.md, core/config/{default-config,constants}.js), https://github.com/GoogleChrome/lighthouse-ci/blob/main/docs/configuration.md

## How it works
- Phases: gather (drive Chrome over CDP, collect artifacts) -> audit (pure functions over artifacts) -> report (LHR JSON, rendered to HTML/CSV). The phases can be split (`-G`, `-A`).
- Modes: **navigation** (default; cold page load, the only mode with the performance score and LCP), **timespan** (interactions over a period; layout shifts, TBT-like work, no score), **snapshot** (current DOM; a11y/best practices, no perf).
- Throttling (`throttlingMethod`): `simulate` (default) records an unthrottled load then models slow network/CPU with Lantern; `devtools` applies live CDP throttling (`Network.emulateNetworkConditions`, `Emulation.setCPUThrottlingRate`); `provided` leaves everything to you (external packet shaper). Timespan runs cannot be simulated, they fall back to devtools-style throttling.
- Mobile defaults: 4x CPU slowdown, simulated Slow 4G (150 ms RTT, 1638.4 Kbps; devtools: 562.5 ms HTTP RTT, 1474.56 down / 675 up). Desktop defaults: simulated 40 ms RTT, 10240 Kbps, 1x CPU, devtools method adds none.
- Performance score (default-config.js): FCP 10%, SI 10%, LCP 25%, TBT 30%, CLS 25%. INP and TTI weight 0 (not scored). Since v13 many old opportunity audits were replaced by "insight" audits (`*-insight`, weight 0, same engine as DevTools insights); `budgets`/`--budget-path` were removed in v12, PWA category removed in v12.
- Sees: one page load as a fresh visitor (storage cleared by default). Does not see: real-user variance, logged-in state, interactions (unless timespan/flow), non-Chrome browsers.

## Use it for / not for
- For: reproducible lab regression gates in CI (median of N), a11y/SEO/best-practices checks with DOM node pointers, quick opportunity lists, flows over a SPA journey, comparing a local build to a baseline.
- Not for: the "real" experience (use CrUX/web-vitals field data), root-causing a single slow task (use a DevTools trace), INP (needs real interactions: timespan/flow or field), server load.

## Setup and permissions
- Install: `npm i -g lighthouse` or `npx lighthouse`; Chrome via `CHROME_PATH` or auto-detected; headless: `--chrome-flags="--headless=new"`.
- Containers/CI: Chrome crashes when `/dev/shm` is 64 MB: add `--chrome-flags="--headless --no-sandbox --disable-dev-shm-usage"` or `docker run --shm-size=1g`; the CLI warns when /dev/shm is small (v13.7).
- First CLI run asks about anonymous error reporting: `--enable-error-reporting` / `--no-enable-error-reporting` to avoid the prompt in CI.
- Hardware (docs/variability.md): >=2 dedicated cores (4 recommended), >=2 GB RAM, no `--single-process`, no function-as-a-service or burstable instances; never run two Lighthouse runs on one machine at once.

## Core usage
1. `lighthouse <url> --only-categories=performance --output=json --output-path=./lh.json --quiet --chrome-flags="--headless=new"`
2. Desktop: `--preset=desktop` (other presets: `perf`, `experimental`; `--preset` is ignored when `--config-path` is given).
3. Several outputs: `--output=json --output=html --output-path=./reports/run1` writes `run1.report.json` and `run1.report.html`. `--output-path=stdout` pipes it.
4. Many URLs: `lighthouse --url-file=./urls.txt --output-path=./reports` (directory must exist; add `--fail-fast` to stop on first failure).
5. Authenticated headers: `--extra-headers='{"Authorization":"..."}'` or `--extra-headers=./h.json`.
6. Repeats + median: `npx -p @lhci/cli lhci collect --url https://x -n 5` then `lhci upload --target filesystem --outputDir ./out` (manifest marks `isRepresentativeRun`).
7. Node API: `const {lhr, report, artifacts} = await lighthouse(url, {port: chrome.port, output:'json', onlyCategories:['performance']}, config)` (`chrome-launcher` to start Chrome).

## Lesser-known features
**Throttling and calibration**
- **CPU benchmark** — every report stores `environment.benchmarkIndex` (shown as "CPU/Memory Power"). Typical ranges: high-end desktop 1500-2000, low-end desktop 1000-1500, high-end mobile 800-1200, mid-tier mobile (Moto G4) 125-800, low-end mobile <125. If your machine is weak, lower the multiplier: `--throttling.cpuSlowdownMultiplier=2`; the docs list ranges per device pair (e.g. high-end desktop to mid-tier mobile 4x, 2-10). The CLI adds a warning in the report when under-powered.
- **Individual throttling knobs** — `--throttling-method=simulate|devtools|provided`, `--throttling.rttMs`, `--throttling.throughputKbps` (simulate), `--throttling.requestLatencyMs`, `--throttling.downloadThroughputKbps`, `--throttling.uploadThroughputKbps` (devtools), `--throttling.cpuSlowdownMultiplier` (both).
- **Packet-level network shaping + Lighthouse** — `throttle 3gfast` (`@sitespeed.io/throttle`, needs sudo, shapes the whole machine) then `lighthouse --throttling-method=devtools --throttling.requestLatencyMs=0 --throttling.downloadThroughputKbps=0 --throttling.uploadThroughputKbps=0 <url>`; stop it with `throttle --stop`. This keeps CPU throttling but removes request-level network emulation.
- **Real device / own emulation** — `--screenEmulation.disabled --throttling.cpuSlowdownMultiplier=1 --throttling-method=provided --no-emulatedUserAgent`; always set `--form-factor` (scoring and mobile-only audits depend on it, it does not emulate). With Puppeteer emulation in flows: `flags:{screenEmulation:{disabled:true}}` plus `desktopConfig` for desktop scoring.
- **Lantern data reuse** — `--lantern-data-output-path f.json` saves simulation observations; `--precomputed-lantern-data-path f.json` replays them (override observed RTT/server latency estimates).

**Run lifecycle and speed**
- **`-G` / `-A` / `-GA[=dir]`** — gather only (artifacts to `./latest-run/`), audit only from saved artifacts, or both and keep artifacts. Re-run audits/reports offline, bisect audit changes without reloading the page.
- **`--save-assets`** — writes the trace and devtools log files to disk: open the trace in DevTools Performance (note: with simulated throttling the trace is the UNTHROTTLED load; DevTools' "View Unthrottled Trace" menu item opens it).
- **`--only-audits`, `--only-categories`, `--skip-audits`** — additive subset selection; fewer artifacts gathered = faster. `--list-all-audits` and `--list-trace-categories` print what exists. `--additional-trace-categories=a,b` adds trace categories.
- **`--disable-full-page-screenshot`** — drops the big screenshot from the LHR. **`--max-wait-for-load <ms>`** — raise for slow pages (large values make big traces).
- **`--blocked-url-patterns`** (array) — block requests (ads, analytics) to isolate third-party cost; **`--disable-storage-reset`** — keep cache/storage for warm-load tests (default clears storage types `file_systems, shader_cache, service_workers, cache_storage`).
- **`--ignore-status-code`** — audit pages that return 4xx/5xx (warning instead of failure). **`--cli-flags-path flags.json`** — flags from a file, CLI still wins. **`--port 0`/`--hostname`** — attach to an already running Chrome (`--port=9222`) to reuse a logged-in profile.
- **`--chrome-ignore-default-flags`** — start Chrome without Lighthouse's default flags. `chrome-debug` binary (installed with the package) starts a debug Chrome for manual login, then run Lighthouse against its port.
- **`--locale`**, plugins: `--plugins lighthouse-plugin-x` adds a category; a plugin is an npm module named `lighthouse-plugin-*` that declares audits and a category (peerDepend on lighthouse).

**Config files** (`--config-path=./c.js`, ESM `export default {...}`)
- `extends: 'lighthouse:default'` then override `settings` (`onlyCategories`, `onlyAudits`, `skipAudits`, throttling, `formFactor`), `audits` (an entry `{path:'screenshot-thumbnails', options:{numberOfThumbnails:10}}` configures an audit), `categories` (`auditRefs[{id, weight, group}]` changes scoring), `artifacts` (`alwaysGather`), `locales`. Stock configs: core/config/{default,desktop,lr-mobile,lr-desktop,perf}-config.js; `import {desktopConfig} from 'lighthouse'`.

**User flows (Node API, v10+)**
```js
import puppeteer from 'puppeteer'; import {startFlow} from 'lighthouse'; import {writeFileSync} from 'fs';
const browser = await puppeteer.launch(); const page = await browser.newPage();
const flow = await startFlow(page);                          // startFlow(page,{config: desktopConfig}) for desktop
await flow.navigate('https://shop.test/');               // navigation step (or a callback that triggers one)
await flow.startTimespan(); /* interact, wait for UI to settle */ await flow.endTimespan();
await flow.snapshot();                                   // current DOM state
await flow.navigate(async () => { await page.click('a.pdp'); });
writeFileSync('flow.html', await flow.generateReport());
writeFileSync('flow.json', JSON.stringify(await flow.createFlowResult(), null, 2));
```
- `flow.startNavigation()/endNavigation()` bracket an interaction that causes navigation; `flow.dispose()` cleans up failed navigations. Keep timespans short and wait for transitions before `endTimespan`. Hard navigations: use navigation mode, not timespan. With a navigation initiated by callback Lighthouse cannot clear service workers/caches for you.
- Each step is one report; the flow report summarizes all steps. Flows are the only Lighthouse way to get interaction-based data (INP-like work, CLS during SPA transitions).

**Lighthouse CI (`lhci`)**
- `lhci autorun` = collect + assert + upload per `.lighthouserc.{json,js,yaml}`; child flags need `=` syntax: `lhci autorun --collect.numberOfRuns=5`. Detects `dist`/`build`/`out`/`public` as `staticDistDir`, or an npm script `serve:lhci` as `startServerCommand`. `lhci healthcheck [--fatal]` validates setup.
- `collect`: `url[]`, `numberOfRuns`, `staticDistDir`, `startServerCommand`+`startServerReadyPattern`+`startServerReadyTimeout`, `puppeteerScript` (login before runs), `method: "psi"` (PageSpeed Insights API, public sites only, other options ignored), `settings` (Lighthouse flags except `port, auditMode, gatherMode, output, outputPath, channel, cli-flags-path`), `additive` (keep `.lighthouseci`).
- `assert`: eslint-style `"audit-id": ["warn"|"error"|"off", {minScore, maxNumericValue, maxLength, aggregationMethod}]`; `categories:performance` for category scores; aggregation `median | optimistic (default) | pessimistic | median-run`; `user-timings:<kebab-name>` asserts your `performance.mark/measure`; `resource-summary:<type>:(size|count)` budgets (bytes here, KB in budget.json); `assertMatrix` with `matchingUrlPattern` per URL group; `preset` `lighthouse:recommended|all|no-pwa` (docs not yet updated for the PWA removal); `budgetsFile`; `includePassedAssertions`.
- `upload.target`: `temporary-public-storage` (public link, GCP, auto-deleted), `lhci` (own server), `filesystem` (`outputDir` with `manifest.json`, `reportFilenamePattern`, `locales`).

## Reading the output
- LHR JSON: `categories.performance.score` (0-1), `audits[id].{score,numericValue,numericUnit,displayValue,details}`, `audits['largest-contentful-paint'].numericValue` ms, `environment.benchmarkIndex`, `configSettings`, `runWarnings`, `timing.total`, `finalDisplayedUrl`, `fetchTime`, `lighthouseVersion`.
- Metrics are lab values after throttling simulation; opportunities estimate savings by re-simulating, not by measurement. `details.items` holds the resources/DOM nodes to fix.
- `runWarnings` and `environment` matter: slow-CPU warning, redirects, "page loaded too slowly", storage not cleared. Don't compare reports across Lighthouse versions or throttling methods.
- Insight audits (`lcp-breakdown-insight` etc., weight 0) carry the same analysis as DevTools Insights.

## Headless and agent use
```
lighthouse "$URL" --only-categories=performance --output=json --output-path=stdout --quiet \
  --chrome-flags="--headless=new --no-sandbox" \
| jq '{score:.categories.performance.score, lcp:.audits["largest-contentful-paint"].numericValue, tbt:.audits["total-blocking-time"].numericValue, cls:.audits["cumulative-layout-shift"].numericValue, bench:.environment.benchmarkIndex}'
```
- Repeat 5x and take medians in a script, or `lhci collect -n 5` + `manifest.json` `isRepresentativeRun`. Failing audits: `jq '[.audits[]|select(.score!=null and .score<0.9)|{id,score,displayValue}]'`.
- Never print the HTML or the whole LHR (hundreds of KB with the full-page screenshot); pass `--disable-full-page-screenshot` when you only need numbers.

## Gotchas
- Variability: median of 5 is about twice as stable as 1 run; sources are page nondeterminism, local network, client hardware and resource contention (docs/variability.md). Lantern is ~6-13% less accurate than devtools throttling on FCP/TTI in the project's study but far less noisy.
- `--preset=desktop` is ignored if `--config-path` is set; `--form-factor=desktop` alone changes scoring but not emulation.
- DevTools-panel Lighthouse with extensions or a logged-in profile gives different numbers than CLI; CPU throttle is relative to the host.
- INP is not in the score; do not claim "Lighthouse INP" from a navigation run.
- Budgets (`--budget-path`) no longer exist; use LHCI `resource-summary` assertions or `budgetsFile` in LHCI.
- v13 removed audits replaced by insights (e.g. offscreen-images, third-party-facades, uses-rel-preload, font-size, no-document-write); old IDs are missing in new LHRs, so migrate assertions to the `*-insight` IDs.
- Lighthouse in PSI/CI environments with burstable CPU gives inconsistent scores; fix the environment rather than averaging more.
- `--output-path` directories must already exist.

## Related
- chrome-devtools-mcp (`performance_start_trace` for diagnosis; `lighthouse_audit` for non-perf categories), devtools-performance-panel (read the trace behind a bad score), web-vitals (field data, INP), load-generators (server-side).
