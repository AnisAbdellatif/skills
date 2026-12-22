# skills
Personal [Claude Code](https://claude.com/claude-code) agent skills.

| skill | what |
|---|---|
| `stack-catalog` | per-change store of recent language/framework changes (Next.js, Rust, typst, d2, ...) refreshed from Context7 + GitHub releases, queried by version; needs node >= 22.13, `gh`, python3 >= 3.11 |
| `model-chooser` | selects the most appropriate AI model and reasoning effort for subagent tasks |
| `avdslim` | slim and speed up Android emulators with the [avdslim](https://github.com/kdbhalala/avdslim) CLI: low RAM/CPU launches, golden-snapshot instant boots, Android Studio shim, enable/disable features, repair |
| `site-api-client` | keep a private website API working inside an app: rotating GraphQL doc_ids, token refresh, REST/GraphQL fallbacks, cursor paging, defensive normalizers (pairs with `derive-client` for recording) |
| `apply` + 9 CV skills | job link to tailored one-page ATS CV PDF (Khormologia CV). Entry point `apply`; helpers `cv-design`, `master-profile-builder`, `job-eligibility-assessor`, `resume-tailor`, `resume-bullet-writer`, `resume-ats-optimizer`, `cover-letter-generator`, `linkedin-profile-optimizer`, `web-to-markdown`. Install all together |
| `release-pipeline` | tag-driven beta/stable release pipelines: dev/main model, plan job, dry runs, preflight + failure log, registry pre-releases, signing, auto-update channels |
| `sdk-scaffold` | new multi-language SDK (Rust core + JS/wasm, Python, Dart, Elixir, CI, release pipeline, Pages API site) from the `sdk-template` copier template; also template updates and adoption |
| `audit-council` | multi-agent, multi-model audit of a scope you name (commit, PR, branch, paths; whole repo on request) (correctness, security, performance, UI/UX + a11y, maintainability): sharded review with an enforced per-file coverage manifest (re-review until every file is proven read), bug-class lens passes, parity pass, cross-model verification, optional parallel worktree fixes |
| `perf-profiling` | performance measurement method and per-platform profiler catalogue (Linux/native, Rust, Go, Python, JVM, .NET, web/Node, Android, Apple, Windows, servers): which tool for which symptom, commands, reading output, traps; `detect.py` lists fitting tools and which are installed; cross-platform support matrix; 56 per-tool deep dives (internals, lesser-known features, headless use) |
| `t3-provider-sync` | sync T3 Code provider settings (hidden models, model order, favorites, default models, non-secret provider config) across linked T3 environments; `sync.py` does an allowlisted extract and an atomic, backed-up merge, the agent reaches each machine through T3 delegation; python3 |
| `study-book` | topic or material to a verified interactive study book (one HTML file, offline if asked, six looks) plus resumable tutoring with spaced review and evidence-tiered progress; merges ten public study/teach skills, engine vendored from teach-me-everything (MIT); python3 |

## Install
```
npx skills add AnisAbdellatif/skills --skill stack-catalog -g -y
npx skills add AnisAbdellatif/skills --skill model-chooser -g -y
npx skills add AnisAbdellatif/skills --skill release-pipeline -g -y
npx skills add AnisAbdellatif/skills --skill avdslim -g -y
npx skills add AnisAbdellatif/skills --skill site-api-client -g -y
npx skills add AnisAbdellatif/skills --skill sdk-scaffold -g -y
npx skills add AnisAbdellatif/skills --skill audit-council -g -y
npx skills add AnisAbdellatif/skills --skill perf-profiling -g -y
npx skills add AnisAbdellatif/skills --skill t3-provider-sync -g -y
npx skills add AnisAbdellatif/skills --skill study-book -g -y
```
CV skills (all 10 together, they call each other): `npx skills add AnisAbdellatif/skills --skill apply --skill cv-design --skill master-profile-builder --skill job-eligibility-assessor --skill resume-tailor --skill resume-bullet-writer --skill resume-ats-optimizer --skill cover-letter-generator --skill linkedin-profile-optimizer --skill web-to-markdown -g -y`.
Or symlink: `ln -s "$PWD/skills/<name>" ~/.claude/skills/<name>`.

The `avdslim` skill needs the CLI: `brew tap kdbhalala/avdslim https://github.com/kdbhalala/avdslim.git && brew install avdslim`.

The CV skills need `pip install reportlab pillow markdownify beautifulsoup4`; user data (`master-profile.md`, `output/`) lives in the user's own CV folder, never in this repo.

`tools/` holds maintainer scripts (not part of the skills).
