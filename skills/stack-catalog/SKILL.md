---
name: stack-catalog
description: Catalog of recent changes (new features, idioms, deprecations, breaking changes) for languages/frameworks, for agents whose training data predates them. Use before planning, designing, writing, or migrating code in React, Next.js, Python, TypeScript, Rust, Go, Flutter, Typst, D2, etc., or when asked "what's new in X", to use the stack's latest features instead of remembered ones. Refresh it from Context7 (library docs) and GitHub releases/official release pages when stale or missing.
---

# stack-catalog

Model training data lags releases: this catalog lets agents use a stack's latest features, not just avoid breakage. `references/<tech>/changes/<id>.md` holds one file per change (added/changed/deprecated/removed/gotcha) pinned to the version range where it applies. `references/<tech>/INDEX.md` is generated; never edit it. `references/<tech>/coverage` holds the lowest version with full coverage. Format: `references/_template.md`.

Scripts live in `~/.claude/skills/stack-catalog/scripts/` (python3 ≥ 3.11). Run them as plain `python3` (not `-I`).

## Use

1. `python3 scripts/detect.py [dir] [tech=version ...]` → `tech pinned floor-top verified status`.
   Status: `ok`; `stale` (notes >45 days old, or older than the pinned major); `missing`; `below-floor` (pinned version predates the notes: they are incomplete, extend history backwards before trusting them).
2. Per relevant tech, `ok` or after a refresh:
   - Planning, designing, or writing code on version V: `python3 scripts/changes.py query <tech> --version V` (full text of changes active at V; `--summary` for one line each). Notes override your memory where they conflict.
   - Migrating A→B: `python3 scripts/changes.py query <tech> --migrate A B`, then apply in order.
3. Never recommend an API newer than the pinned version without flagging the upgrade.

## Refresh (stale, missing, below-floor, or "refresh X")

Only the techs the task touches.
1. Find the sources:
   - Libraries (Context7, `npx -y ctx7`, Node ≥ 22.13, optional `CONTEXT7_API_KEY`): `npx -y ctx7 library <name> "<query>"` → pick the ID, prefer High reputation and the exact version tag (e.g. `/vercel/next.js/v16.2.9`); then `npx -y ctx7 docs <id> "migration guide upgrading from <old> to <new>, breaking changes, deprecated"`, plus a "what's new" query.
   - Release notes: `gh api repos/<org>/<repo>/releases/tags/<tag> --jq .body` (Next.js notes are PR-title lists: grep for breaking/deprecat/remove/stabilize). Languages: Rust `RELEASES.md` (`gh api repos/rust-lang/rust/contents/RELEASES.md -H "Accept: application/vnd.github.raw"`), Python docs.python.org/3/whatsnew/, go.dev/doc/devel/release, TypeScript releases. Fetch big pages with `tokenade web <url>` or save to /tmp and grep.
2. Write one file per change that would make a model's code wrong or outdated: breaking changes, removals, deprecations, new idioms, gotchas. Skip trivia. Each file: ≤ 15 lines, one-line summary first, a `source` URL, `verified_on` today. One `stabilized-apis-<version>` file per release is fine for std API lists.
3. If a change makes an older one obsolete, set the older file's `until` and/or put `supersedes: <old id>` on the new one. Never rewrite old entries otherwise. Skip changes that were reverted in the same release.
4. Unsure of a detail (`since`, replacement, config key)? State it in the body ("assumed", "title only", "from memory"), never guess silently. If sources disagree, record both.
5. `python3 scripts/changes.py index` lints all files and regenerates `INDEX.md`; fix every error it prints.
6. Extending history backwards: lower `references/<tech>/coverage` to the oldest version you fully processed (all of Language/Cargo/Compat/APIs sections). Never lower it for a partial pass. Don't backfill beyond what a project pins or a migration needs.

## Rules
- Never put secrets (API keys) in references.
- Re-verify the oldest `verified_on` first when auditing freshness.
- Tests: `python3 scripts/test_changes.py`.
