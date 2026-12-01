# skills
Personal [Claude Code](https://claude.com/claude-code) agent skills.

| skill | what |
|---|---|
| `typst` | write, debug, compile and package [Typst](https://typst.app) documents (verified against Typst 0.15.1) |
| `d2` | write, style and render [D2](https://d2lang.com) diagrams |
| `model-chooser` | selects the most appropriate AI model and reasoning effort for subagent tasks |
| `avdslim` | slim and speed up Android emulators with the [avdslim](https://github.com/kdbhalala/avdslim) CLI: low RAM/CPU launches, golden-snapshot instant boots, Android Studio shim, enable/disable features, repair |
| `site-api-client` | keep a private website API working inside an app: rotating GraphQL doc_ids, token refresh, REST/GraphQL fallbacks, cursor paging, defensive normalizers (pairs with `derive-client` for recording) |
| `release-pipeline` | tag-driven beta/stable release pipelines: dev/main model, plan job, dry runs, preflight + failure log, registry pre-releases, signing, auto-update channels |

## Install
```
npx skills add AnisAbdellatif/skills --skill typst -g -y
npx skills add AnisAbdellatif/skills --skill d2 -g -y
npx skills add AnisAbdellatif/skills --skill model-chooser -g -y
npx skills add AnisAbdellatif/skills --skill release-pipeline -g -y
npx skills add AnisAbdellatif/skills --skill avdslim -g -y
npx skills add AnisAbdellatif/skills --skill site-api-client -g -y
```
Or symlink: `ln -s "$PWD/skills/typst" ~/.claude/skills/typst`.

Binaries needed to compile/render: `brew install typst d2`. The `avdslim` skill needs the CLI: `brew tap kdbhalala/avdslim https://github.com/kdbhalala/avdslim.git && brew install avdslim`.

`tools/` holds maintainer scripts (not part of the skills).
