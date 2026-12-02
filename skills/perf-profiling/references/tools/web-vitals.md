# web-vitals library, CrUX (API, History API, BigQuery) and PageSpeed Insights API
Field (real-user) measurement of Core Web Vitals. The `web-vitals` JS library (Apache-2.0, ~3 KB brotli; attribution build ~+1.5 KB) wraps the browser performance APIs exactly like Chrome and CrUX compute them. CrUX is Google's aggregated real-user dataset (28-day rolling p75 by origin/URL, queryable by API, History API and BigQuery). The PageSpeed Insights (PSI) API returns CrUX data plus a Lighthouse lab run for a public URL. Use field data to decide WHAT is slow for real users, then lab tools to find WHY.
Checked against: web-vitals v6.2.3 (2026-10-05), CrUX API/History API/BigQuery docs and PSI v5 docs as published Dec 2026. Sources: https://github.com/GoogleChrome/web-vitals (README, CHANGELOG, docs/upgrading-to-v6.md), https://developer.chrome.com/docs/crux/{api,history-api,bigquery}, https://developers.google.com/speed/docs/insights/v5/get-started, https://developers.google.com/speed/docs/insights/rest/v5/pagespeedapi/runpagespeed

## How it works
- **Library**: registers `PerformanceObserver`s with `buffered:true` (so it can load late, defer it) for `largest-contentful-paint`, `layout-shift`, `event` (Event Timing), `paint`, `navigation`; computes the metric as Chrome does (CLS session windows, INP worst/98th-percentile interaction, LCP final on first input or hidden) and calls your callback when the value is final (page hidden/unloaded) or on change with `reportAllChanges`. v5+ metrics: CLS, FCP, INP, LCP, TTFB (FID removed).
- **Attribution build** (`web-vitals/attribution`, files `dist/web-vitals.attribution.*`): same functions, callback gets `metric.attribution` with the root cause (element selector, subparts, entries). INP attribution adds Long Animation Frame (LoAF) data when the browser supports it.
- **CrUX**: opted-in Chrome users' page-load data, aggregated per origin and per URL, by `formFactor` (PHONE/TABLET/DESKTOP). Only Chrome; only public pages with enough traffic. 28-day rolling window, daily update ~04:00 UTC (best effort).
- **Overhead**: negligible; no sampling needed. Cost is the beacon and your analytics storage.

## Use it for / not for
- For: real-user p75 per page/device/country, regression detection after deploys, "which element/script causes bad INP/LCP/CLS in production", comparing lab vs field, public-competitor benchmarks (CrUX).
- Not for: pages with little traffic (no CrUX rows), iframe content (APIs cannot see into iframes, CLS becomes DCLS), non-Chromium for CLS, pre-release builds (use lab), explaining one slow trace (use devtools-performance-panel).

## Setup and permissions
- `npm i web-vitals`; or CDN IIFE `<script>` (global `self.webVitals`). Attribution: `import {onLCP,onINP,onCLS} from 'web-vitals/attribution'`.
- CrUX API: Google Cloud API key for "Chrome UX Report API" (`key=` query param; safe to embed in URL). Quota 150 queries/min per project, shared by API and History API, cannot be raised.
- PSI API: works without key but a key is recommended for automated use; needs `url` (public).
- BigQuery: Google Cloud project, free tier monthly; dataset `chrome-ux-report`.

## Core usage
```js
import {onLCP, onINP, onCLS} from 'web-vitals/attribution';
function send(m){ navigator.sendBeacon('/vitals', JSON.stringify({name:m.name,value:m.value,delta:m.delta,id:m.id,rating:m.rating,nav:m.navigationType,url:m.navigationURL,attr:m.attribution})); }
onLCP(send); onINP(send); onCLS(send);
```
- CrUX p75 now: `curl -s -X POST "https://chromeuxreport.googleapis.com/v1/records:queryRecord?key=$KEY" -H 'Content-Type: application/json' -d '{"origin":"https://example.com","formFactor":"PHONE","metrics":["largest_contentful_paint","interaction_to_next_paint","cumulative_layout_shift"]}'` (use `"url"` instead of `"origin"` for page level).
- PSI: `curl "https://pagespeedonline.googleapis.com/pagespeedonline/v5/runPagespeed?url=$URL&strategy=mobile&category=PERFORMANCE&key=$KEY"`.

## Lesser-known features
**Library options and data**
- `reportAllChanges:true` fires only when the metric VALUE changes (not for every shift/interaction); good for debugging, not recommended in production. `delta` = change since last report (first report: delta == value); sum deltas with the same `id` if your backend cannot overwrite.
- `metric.id` is unique per page view AND per bfcache restore (restores create new metrics; `navigationType:'back-forward-cache'`). Other navigationTypes: `navigate, reload, back-forward, prerender, restore, soft-navigation`.
- `onINP(cb, {durationThreshold})` filters Event Timing entries faster than the threshold (the first-input entry is always observed). Attribution build: `includeProcessedEventEntries:true` (default false since v6) adds all event entries, `generateTarget(el)` customizes the selector strings (e.g. use `data-name`), `onLCP` option `resourceBufferSize` (default 50 extra Resource Timing entries).
- **Soft navigations (v6, Chromium 151+)**: `onLCP(cb, {reportSoftNavs:true})` reports CWV per soft navigation (user interaction + URL change + paint). TTFB is 0 for soft navs, INP/CLS reset per navigation, LCP is the largest paint after the soft nav. Register two callbacks (with and without the option) to see both views. Always read `metric.navigationURL` / `navigationId` / `navigationStartTime`; do not use `location.href` (metric may arrive after the URL changed).
- **Thresholds** exported: `CLSThresholds [0.1,0.25]`, `INPThresholds [200,500]`, `LCPThresholds [2500,4000]` (use `metric.rating` instead of recomputing).
- **Batch** metrics in a queue and flush in `visibilitychange` -> `hidden` with `sendBeacon` (not `beforeunload`/`unload`). Metrics may fire only after the page is backgrounded, so beacon reliably.
- v6.2.x fixes worth knowing when pinning: bfcache CLS spurious 0 (6.2.0), negative `inputDelay` (6.2.1), pending-LoAF memory leak cap (6.2.2), negative `resourceLoadDuration`, INP cleanup leak (6.2.3). Upgrade to the latest 6.x.

**Attribution objects** (what to log)
- `LCP`: `target`, `url`, `timeToFirstByte`, `resourceLoadDelay`, `resourceLoadDuration`, `elementRenderDelay` (the four LCP subparts sum to the value), `navigationEntry`, resource entry. Biggest subpart tells you which fix class (TTFB, discovery, size, render-blocking).
- `INP`: `interactionTarget`, `interactionType` (pointer|keyboard), `interactionTime`, `nextPaintTime`, `inputDelay`, `processingDuration`, `presentationDelay`, `loadState`, `longAnimationFrameEntries`, `longestScript {entry, subpart, intersectingDuration}`, `totalScriptDuration`, `totalStyleAndLayoutDuration`, `totalPaintDuration`, `totalUnattributedDuration`. Gives the script URL/function (from LoAF) behind a slow interaction in production.
- `CLS`: `largestShiftTarget`, `largestShiftTime`, `largestShiftValue`, `largestShiftEntry/Source`, `loadState`.
- `FCP`: `timeToFirstByte`, `firstByteToFCP`, `loadState`. `TTFB`: `waitingDuration`, `cacheDuration`, `dnsDuration`, `connectionDuration`, `requestDuration`, `navigationEntry` (read `serverTiming` from it).
- `loadState` values: `loading`, `dom-interactive`, `dom-content-loaded`, `complete`.

**CrUX API**
- Metrics available (API names): `largest_contentful_paint`, `interaction_to_next_paint`, `cumulative_layout_shift` (string, 2 decimals), `first_contentful_paint`, `experimental_time_to_first_byte`, `round_trip_time`, `navigation_types`, `form_factors` (only when no `formFactor`), LCP subparts `largest_contentful_paint_image_{time_to_first_byte,resource_load_delay,resource_load_duration,element_render_delay}` (p75 only), `largest_contentful_paint_resource_type`, and soft-nav variants `experimental_*_with_softnavs`. Ad metrics only for pages in the ad dataset.
- Response: `record.metrics.<m>.histogram[{start,end,density}]` (3 bins good/NI/poor), `percentiles.p75`, `collectionPeriod.{firstDate,lastDate}` (always 28 days, even for new pages), `urlNormalizationDetails` (URL you asked for vs normalized one). An empty/404 means not enough data for that URL; fall back to `origin`.
- **History API**: `POST .../v1/records:queryHistoryRecord`, same body plus `collectionPeriodCount` (1-40, default 25). Weekly collection periods (updated Mondays ~04:00 UTC, 2-day lag), each a 28-day window so adjacent points overlap (moving average); data covers up to 40 weeks. Gives trend lines and deploy-regression timing.
- **BigQuery** `chrome-ux-report`: monthly tables `all.YYYYMM` and `country_CC.YYYYMM` (released the second Tuesday of the next month), `experimental.{country,global}`, `materialized.{country_summary,device_summary,metrics_summary,origin_summary}` (fast/avg/slow fractions and p75 per origin per month; cheapest to query). Raw columns: `origin, effective_connection_type, form_factor, first_contentful_paint, largest_contentful_paint, layout_instability.cumulative_layout_shift, interaction_to_next_paint, round_trip_time, navigation_types, experimental.*`. Origin-level only (no URL-level). Filter by `_TABLE_SUFFIX`/exact table to control cost.
- Metric name mapping API -> BigQuery: `cumulative_layout_shift` -> `layout_instability.cumulative_layout_shift`, `experimental_time_to_first_byte` -> `experimental.time_to_first_byte`.

**PageSpeed Insights API**
- Response: `loadingExperience` (CrUX for the URL, falls back to origin), `originLoadingExperience`, `lighthouseResult` (a full LHR, see lighthouse.md), `analysisUTCTimestamp`. Params: `category` (repeatable: PERFORMANCE, ACCESSIBILITY, BEST_PRACTICES, SEO; performance only if omitted), `strategy` (`desktop` default | `mobile`), `locale`, `utm_*`.
- The docs flag the "real-world data" part as soon to be discontinued; do not build new automation that depends on `loadingExperience` in PSI, call the CrUX API directly.
- PSI lab runs use simulated throttling on Google's hardware; useful as a neutral lab baseline (Lighthouse CI `method: "psi"`).

**Lab injection pattern** — to get the same attribution in a headless run, load the IIFE build before page scripts (Puppeteer `evaluateOnNewDocument` / MCP `navigate_page initScript`) and read results after interaction:
```js
// init script: paste dist/web-vitals.attribution.iife.js, then
webVitals.onLCP(m=>(window.__v=window.__v||[]).push(m),{reportAllChanges:true}); webVitals.onCLS(...); webVitals.onINP(...);
```

## Reading the output
- Judge p75 (75th percentile of page loads), not the mean. Good/NI/Poor: LCP <=2.5 s / <=4 s; INP <=200 ms / <=500 ms; CLS <=0.1 / <=0.25 (ratings: up to and including the first bound is good).
- Histogram densities sum to 1; "poor %" shows how many users are hurt even when p75 passes. `percentiles` come from raw data and may not equal an interpolation of the 3 bins.
- Compare field vs lab: much slower field = real devices/networks, third parties, cache state, geography, or interactions lab never performed. Field INP has no lab equivalent in a plain page load.
- Origin data aggregates all pages; one slow template can hide behind a good origin. Query URL-level for the template pages, split by `formFactor`.
- CrUX covers Chrome only and excludes users who opt out; sites with mostly Safari/iOS traffic are under-represented.

## Headless and agent use
```
curl -s -X POST "https://chromeuxreport.googleapis.com/v1/records:queryRecord?key=$KEY" -H 'Content-Type: application/json' \
 -d '{"url":"'$URL'","formFactor":"PHONE"}' | jq '.record.metrics|to_entries|map({m:.key,p75:.value.percentiles.p75,good:.value.histogram[0]?.density})'
curl -s "https://pagespeedonline.googleapis.com/pagespeedonline/v5/runPagespeed?url=$URL&strategy=mobile&key=$KEY" \
 | jq '{field:.loadingExperience.overall_category, lcp:.lighthouseResult.audits["largest-contentful-paint"].numericValue}'
```
- Never store API keys in the repo; read `$KEY` from env. Missing key or no data returns an error JSON (typically 404 for a URL without enough data); handle it.
- chrome-devtools-mcp already pulls CrUX p75 into trace summaries (disable with `--no-performance-crux`).

## Gotchas
- CrUX is a 28-day window: a fix takes about 4 weeks to fully show; check History API weekly points or your own RUM for faster feedback.
- `experimental_*` metric names can change; INP/LCP/CLS/FCP are stable.
- CLS in the library is Document CLS if the page has iframes; CrUX includes frames. Expect small differences between your RUM and CrUX (iframes, opt-in population, soft navs).
- Several metrics are final only when the page is hidden: flush in `visibilitychange` with `navigator.sendBeacon` (as the README does); crashes and killed tabs still lose data.
- `reportAllChanges` in production inflates events; v6 caps `requestIdleCallback` to 1 s so busy pages report more often.
- Soft-nav reporting changes how the initial page is finalized (CLS/INP locked at first soft nav), so numbers differ from classic reporting; keep both callbacks when migrating dashboards.
- Do not mix CrUX p75 and your RUM mean in one chart.

## Related
- lighthouse and devtools-performance-panel (lab diagnosis of what field data flags), chrome-devtools-mcp (field data in trace summary), load-generators (server throughput), continuous-profiling (server hotspots behind poor TTFB).
