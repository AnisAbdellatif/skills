# Firefox Profiler
Web-based profile viewer at profiler.firefox.com (open source, MPL-2.0): call tree, flame graph, stack chart, marker chart/table, network chart, per-thread activity graph, with importers for many non-Firefox formats. It is also the front end for Firefox's own built-in Gecko profiler. This file covers it as a universal viewer; recording with samply is in `samply.md`.
Platforms: as a viewer, runs in any modern browser on Linux, macOS, Windows (and Android/iOS browsers, not designed for it); can display profiles recorded on Linux (perf), Android (simpleperf, Android Studio/ART traces, Firefox for Android), macOS/Windows/Linux (samply, Gecko, Chrome traces), valgrind DHAT output, and any tool that writes its formats; its own recorder (Gecko profiler) runs in Firefox desktop (Windows/macOS/Linux) and Firefox for Android/GeckoView; no iOS or console recording.
Checked against: firefox-devtools/profiler `main` (last commit 2026-12-02) docs-user, docs-developer, README of `profiler-cli` 0.16.0, read Dec 2026. Sources: https://github.com/firefox-devtools/profiler (docs-user/, docs-developer/, profiler-cli/README.md, src/profile-logic/import/), https://profiler.firefox.com/docs/

## How it works
- Static web app.
  - A profile is loaded into the browser and processed client-side;
  - nothing leaves your machine until you press Upload (Sharing section).
- Everything is converted into the "processed profile" format (threads grouped by pid, sample/stack/frame/func tables, markers, counters);
  - importers target that or the Gecko format.
- Samples are by default one per interval;
  - the Call Tree, Flame Graph and Stack Chart all derive from the sample table.
  - Markers (instrumented events) are separate and feed Marker Chart/Table, Network Chart and the timeline.
- Symbolication is done in the browser or by the recorder (see below);
  - symbol tables are cached in IndexedDB.
- Not a recorder for arbitrary programs: use `samply`, `perf`, simpleperf or Firefox to record.

## Use it for / not for
- Use:
  - browsing sampled profiles from perf/samply/simpleperf with a good call tree, inverted tree, flame graph, search and range selection;
  - sharing a profile via URL;
  - correlating samples with markers and network on Firefox/web content;
  - heap profiles from DHAT;
  - collapsed-stack (flamegraph.pl) text.
- Not for:
  - instrumented-trace analysis at scale (use `perfetto`/`trace-processor`), huge traces (browser memory), GPU counters, off-CPU analysis from perf data (perf only samples running threads), SQL queries.

## Setup and permissions
- Nothing to install to view.
  - Open https://profiler.firefox.com and drag a file onto the page, or use "Load a profile from file".
- Firefox recording:
  - on the same page enable the profiler toolbar button (popup);
  - capture with `Start Recording` then `Capture`.
  - Keyboard: `Ctrl+Shift+1` start (or stop and discard), `Ctrl+Shift+2` capture.
  - The UI is cached locally after first load.
  - DevTools panel has the same settings but adds overhead.
- Local checkout:
  - `yarn start <profile-path>` serves a local profile;
  - `bin/launch-fp.sh` does it from any directory on Linux.
- Safari cannot import profiles from local http servers (127.0.0.1);
  - use Firefox/Chrome for local-URL loading.

## Core usage
- Linux perf:
  - `perf record -g -F 999 -p <pid>` (or `perf record -g -F 999 ./prog args`), then `perf script -F +pid > /tmp/test.perf`, load the `.perf` file;
  - it is auto-detected.
  - Expect no markers, no categories, many `[unknown]` frames, mangled symbols, no JS stacks.
- Android:
  - `./app_profiler.py -p com.example.app -a .MyActivity` (simpleperf), then either `simpleperf report-sample --show-callchain --protobuf -i perf.data -o perf.trace` or `./gecko_profile_generator.py | gzip > profile.json.gz`, and load the result.
  - Android Studio CPU Profiler `.trace` exports also load.
- DHAT:
  - `valgrind --tool=dhat ./prog` writes `dhat.out.<pid>`;
  - drag it in (four tracks:
  - Bytes at End, Bytes at Global Max, Maximum Bytes, Total Bytes;
  - call tree and flame graph only).
- URL load:
  - `https://profiler.firefox.com/from-url/<url-encoded-https-url>`;
  - the server needs HTTPS and `Access-Control-Allow-Origin` of `*` or `https://profiler.firefox.com`.
- Compare two profiles at `https://profiler.firefox.com/compare/` (enter two profile URLs).
- Agent/terminal use:
  - `profiler-cli load profile.json`, `profiler-cli thread samples`, `profiler-cli stop` (Headless section).

## Lesser-known features
### Loading and importing
- **Import formats** (src/profile-logic/import/):
  - Linux perf script text, Chrome trace JSON, Android ART trace (Debug API or Android Studio, sampling or method tracing, regular and streaming formats), simpleperf protobuf, Valgrind DHAT, and flamegraph.pl collapsed-stack text (`frame1;frame2;frame3 count`).
  - Gecko and processed JSON open directly.
  - `.gz` profiles open.
- **From-post-message**
  - `https://profiler.firefox.com/from-post-message/`:
  - another page opens it with `window.open`, waits for `{name:'ready:response'}` after posting `{name:'ready:request'}`, then posts `{name:'inject-profile', profile}`.
  - Lets a web app or test harness open results without files.
- **From Firefox** — `/from-browser/` loads via WebChannel; this is how the Capture button works.
- **Zip files**
  - profiles can be loaded from archives (src/profile-logic/zip-files.ts);
  - unverified beyond the source file existing.
- **Custom importer**
  - write a converter into the processed format (docs-developer/custom-importer.md):
  - keep `pid` correct to nest threads, give at least a start and end sample, timestamps are adjusted so all processes share one timeline, markers go in the raw marker table.
  - Any tool can therefore feed the viewer with a small script.
- **Sample weights**
  - importers must assume 1 sample = 1 interval;
  - variable durations are not supported (custom-importer.md).
### Navigation and filtering
- **Multi-thread merge** — Ctrl/Cmd-click several threads in the timeline to analyse them as one;
  - `Ctrl+A`/`Cmd+A` selects all visible threads; right-click a thread to hide it.
  - Track selection button above tracks shows or hides tracks (hidden tracks matter for upload, see below).
- **Range selection**
  - drag in the timeline to preview, click the zoom button to commit;
  - stack several committed ranges (breadcrumbs).
  - All panels recompute for the selection.
- **Search**
  - comma-separated terms match function name, resource, or URL anywhere in a stack;
  - samples without a match are dropped (e.g.
  - `js::`, `www.example.com/assets/scripts.js`).
- **Implementation filter**
  - restrict stacks to native (C++/Rust) or JavaScript frames;
  - samples with empty stacks drop out;
  - changes the call tree shape.
- **Invert call stack**
  - puts self time at the roots;
  - the quickest way to find where time is spent, but noisy.
- **Transforms** (right-click call node, or keyboard):
  - merge function / merge call node (self time goes to the parent), focus on subtree / function / category, **focus on function self** (keeps only samples where that function is the innermost implementation-filtered frame;
  - useful with the JS filter to see what engine code a JS function calls), collapse function / resource / recursion, drop samples with function (remove idle noise).
  - Transforms are recorded in the URL and shown as a breadcrumb trail.
- **Markers filter**
  - comma list of terms:
  - substring, `key:substring`, or `-key:substring` to exclude (a bare `-substring` does not work).
  - Keys: `name`, `cat`, `type`, and any field declared in the marker schema.
  - Example `DOM,cat:GC,-name:CSS`.
- **Activity graph**
  - Y axis is CPU usage;
  - greyed areas are samples filtered out;
  - click selects the sample and opens its stack in the tree.
- **Stack Chart caveat**
  - it reconstructs call sequences from samples, so a long bar may really be several short calls.
- **Call Tree sidebar**
  - shows a category breakdown for the selected function (JS/layout/GC etc.
  - on Gecko profiles).
### Memory
- **Allocations (Gecko Nightly)**
  - Memory track; "Native Allocations" feature (sampled allocations, biased to larger ones, high overhead so timing is skewed);
  - call tree and flame graph can summarize retained allocations, all allocations, or deallocations (de-allocations match only sampled allocations).
  - JS-only allocation sampling exists but is a subset.
- **Memory track**
  - shows change in memory over the committed range, not absolute use (it changes when you zoom).
### Gecko profiling extras
- **Startup**
  - launch Firefox with `MOZ_PROFILER_STARTUP=1` (optionally `MOZ_PROFILER_STARTUP_ENTRIES` default 1000000 about 9 MB, `MOZ_PROFILER_STARTUP_INTERVAL` default 1 ms, `MOZ_PROFILER_STARTUP_FEATURES`, `MOZ_PROFILER_STARTUP_FILTERS`), then capture from the popup.
  - `MOZ_PROFILER_HELP=1` lists all variables.
- **Shutdown** — `MOZ_PROFILER_SHUTDOWN=<file>` saves the profile to a file when Firefox exits.
- **Android**
  - remote profile Firefox for Android over `about:debugging` (see guide-remote-profiling.md);
  - GeckoView-example takes `--setenv MOZ_PROFILER_STARTUP=1 ...` via `./mach run`, or `adb shell am start -n org.mozilla.geckoview_example/.App --es env0 MOZ_PROFILER_STARTUP=1 ...`.
- **Web developers** add markers with `performance.mark`/`performance.measure`;
  - Gecko developers add markers in C++/Rust through the markers guide.
- **Perf vs Gecko**
  - Gecko samples wall-clock at a fixed rate on selected threads;
  - perf samples by CPU time on every thread of the process tree.
  - Perf has far lower overhead with many idle threads.
### Sharing and privacy
- **Upload**
  - "Upload Local Profile" lets you exclude:
  - hidden threads, other tabs' data, hidden time range, screenshots, resource URLs and paths, extension info, preference values, private-browsing data, JS tracing argument values, other identifiable data.
  - After upload the URL encodes the current view; a Permalink button gives a short URL.
  - Uploaded profiles are public to anyone with the link; delete from the Profile info panel or the Uploaded Recordings page (the list is local to that Firefox).
- **Scripted upload**
  - gzip the profile and POST it to `https://api.profiler.firefox.com/compressed-store` with `Accept:
  - application/vnd.firefox-profiler+json;version=1.0`;
  - the response is a JWT whose payload is the token for `/public/<token>` (docs-developer/loading-in-profiles.md has the script).
- **Local file save** keeps data local but not the current UI view.
### Symbolication
- Profiles from Gecko arrive unsymbolicated with library info and offsets.
  - The page checks an IndexedDB cache, then the Mozilla symbolication API (official Firefox builds, most Windows system libraries, some macOS ones; results not cached), then asks the recorder (the geckoProfiler WebExtension API) to produce tables (local Breakpad symbol file, `nm` on Linux/macOS, `dump_syms` on a Windows PDB).
  - Unresolved libraries stay as addresses.
- For samply or other local profiles, symbolication needs a symbol server that can see local binaries:
  - `profiler-cli load profile.json --with-samply` runs `samply load` for the session;
  - `samply load profile.json` is the interactive route.
- Binaries are identified by debugName + Breakpad ID (33 hex characters);
  - the Mozilla symbol server serves `https://symbols.mozilla.org/<debugName>/<breakpadId>/<debugName>.sym`.

## Reading the output
- Categories (colors) exist only for Gecko and some importers;
  - perf imports have none;
  - switch the activity graph from Categories to "Stack height" mode to see when perf samples were taken, since idle time has no samples and gaps are normal.
- Self vs total: call tree "Running Time" is inclusive, "Self" exclusive; invert to rank self.
- Perf stack-walk failures show up as mis-rooted subtrees at the top level;
  - kernel frames appear as `[unknown]` in `[kernel.kallsyms]` unless `perf_event_paranoid` is 1 or lower.
- Flame graph order is stable, so comparing two ranges or two profiles visually is easy;
  - width is time.

## Headless and agent use
- `profiler-cli` (npm `@firefox-devtools/profiler-cli`, alias `pq`, Node >= 24;
  - `npm install -g @firefox-devtools/profiler-cli@latest`, `profiler-cli self-update`): a daemon holds the loaded profile; sessions live in `~/.profiler-cli/` (override `PROFILER_CLI_SESSION_DIR`, keep the path short because Unix socket paths cap at 104/108 bytes).
- Flow:
  - `profiler-cli load <file-or-https-url>`, `profile info`, `thread list|info|select t-0`, `thread samples` (hot functions plus category breakdown), `thread samples-top-down`, `thread samples-bottom-up`, `thread functions`, `thread markers [--list]`, `thread network`, `thread page-load`, `profile markers --search ... --min-duration`, `profile logs`, `marker info m-1234`, `function info|expand|annotate f-123 [--mode src|asm|all]`, `zoom push 2.7,3.1`, `zoom pop|clear`, `filter push|pop|list|clear`, `sourcemap sources|apply`, `permalink [--short]`, `status`, `stop [--all]`, `session list|use`.
  - Run `profiler-cli guide` for tips.
- Output control:
  - `--json` (pipe to `jq`), `--limit N`, `--max-lines N` (default 100 for top-down/bottom-up), `--include-idle`, `--thread t-0`, `--session <id>`, `--scoring exponential-0.9|...|percentage-only`.
- Sample filters (ephemeral on `thread samples`/`thread functions`, or sticky with `filter push`, one flag per push):
  - `--excludes-function`, `--merge`, `--root-at`, `--includes-function`, `--includes-prefix`, `--includes-suffix`, `--during-marker --search`, `--outside-marker --search`.
- `--permalink` / `--short-permalink` on a command adds a profiler.firefox.com URL for published profiles.
- Sandbox: allow writing the session dir and creating Unix sockets, or run outside the sandbox.

## Gotchas
- `from-url` needs HTTPS (plus CORS);
  - `file://` does not work;
  - self-signed certs must be accepted in the browser first.
- Uploads are public-by-link;
  - review the exclusion checkboxes, especially resource paths and URLs, before sharing a profile of private code.
- The viewer assumes uniform sample weights; converted tools with irregular timing look distorted.
- Large perf scripts load slowly or run out of browser memory;
  - lower `-F` or limit the capture window.
- Perf output without `-g` has no call stacks;
  - frame-pointer-less builds give truncated or wrong stacks (use `--call-graph dwarf` if needed, at the cost of size).
- Stack Chart durations are reconstructed, not measured.
- Native Allocations data has heavy overhead;
  - treat timing in that profile as skewed.
  - It requires Nightly.

## Related
`samply` (recorder that targets this viewer), `perf` (source of `.perf` imports), `simpleperf` (Android), `flamegraphs` (collapsed stacks), `valgrind` (DHAT), `perfetto-recording` / `trace-processor` (system traces), `android-studio-profiler`.
