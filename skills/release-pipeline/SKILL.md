---
name: release-pipeline
description: Set up, extend, audit or run a tag-driven beta/stable release pipeline in a GitHub repo for any stack (Rust, Python, Node, Go, Flutter, Electron, Tauri, mobile) - dev branch for betas, main for stable, a plan job that gates every release, dry runs, a pre-flight checklist with a CI failure log, pre-release publishing to registries (npm, PyPI, crates.io, hex, pub.dev, Go modules, GitHub Releases, app stores), desktop and mobile app builds, build numbers, code signing/notarization, and auto-update with beta/stable channels (Sparkle, WinSparkle, auto_updater, electron-updater, Tauri updater, appcasts). Use this whenever the user wants release workflows, beta or pre-release builds, version bumping, tagging, publishing a package, "cut a release", "ship a beta", release automation, CHANGELOG/version scripts, GitHub Actions release.yml, signing or notarizing an app, or adding auto-update/update channels to a desktop app, even if they don't say "pipeline". Also use it to diagnose a failed release run.
---

# Release pipeline

A tag-driven beta/stable release pipeline for any GitHub repo: apps, libraries,
or multi-language SDKs publishing to several registries. The model is deliberately small: plain
scripts and one workflow, no release framework. Most of the value here is in
the failures already paid for, so read the gotchas for the targets you touch.

## Things to ask before doing

These are outward-facing or irreversible, so confirm each one with the user
even mid-task: creating or pushing tags, deleting tags or releases,
publishing to any registry, pushing to `main`, changing repo settings
(rulesets, environments, secrets). Everything else (branches, workflows on
`dev`, dry runs) is fine.

## The model

- `main` is stable, `dev` is integration. Feature branches merge into `dev`;
  `dev` merges into `main` for a release. CI runs on pushes and PRs to both.
- A release is a tag `v<semver>`. A pre-release part (`1.2.0-beta.1`) makes it a
  beta; anything else is stable.
- The release workflow's first job, `plan`, gates everything: tag format, tag ==
  version in every manifest, tag's commit is an ancestor of `origin/dev` (beta)
  or `origin/main` (stable), no published release exists for the tag yet, and
  it outputs `version`, `tag`, `prerelease`.
- `workflow_dispatch` on a branch is a dry run: plan and every build, publishes
  nothing. Only a pushed tag publishes. This is what makes it safe to test the
  release path before tagging.
- A tag runs its own commit's workflow, so a failed tag cannot be fixed in
  place. Released versions are never moved or replaced; fix forward with the
  next beta. A tag and its GitHub release may be deleted only if no registry
  took the version.
- A stable is cut from code that already shipped as a beta (or `-rc.N`), so beta
  users tested what ships. Where a store can promote a build (TestFlight, Play
  tracks), promote the beta's binary instead of rebuilding.
- Destinations with no pre-release concept (Homebrew, winget, Scoop, `latest`
  container tag) get stables only; their jobs skip on `prerelease == 'true'`.
- Least privilege: workflow-level `permissions: {}`, each job grants only what
  it uses; publish credentials live in one GitHub environment per destination.

## Setting it up in a repo

### 0. Read what exists first

Read the CI and release workflows, every manifest that carries a version, the
CHANGELOG, `docs/`, CONTRIBUTING, CLAUDE.md/AGENTS.md. Extend what is there;
never add a second release system next to an existing one. Work out the
targets, then read only the matching references:

| Target | Read |
|---|---|
| Every project: version formats, build numbers, tag-only (Go, VCS-versioned Python) | `references/versions.md` |
| Any registry (npm, PyPI, crates.io, hex, pub.dev), multi-package repos | `references/registries.md` |
| CLI/server binaries, Go modules, GoReleaser/cargo-dist, Homebrew, containers | `references/cli-binaries.md` |
| Flutter desktop (or any desktop app built per OS) | `references/flutter-desktop.md` |
| What to ship per OS and how to build it in CI | `references/windows-packaging.md` (setup `.exe`, MSIX, MSI, winget), `macos-packaging.md` (dmg, zip, Homebrew cask), `linux-packaging.md` (tar.gz, AppImage, deb/rpm, Flathub, Snap), `android-packaging.md` (APK, AAB, keystore), `ios-packaging.md` (TestFlight, signing) |
| Electron (electron-builder, electron-updater) | `references/electron.md` |
| Tauri | `references/tauri.md` |
| iOS/Android (native, Flutter, React Native/Expo), app stores, OTA | `references/mobile.md` |
| Auto-update / update channels (general rules) | `references/autoupdate.md` |
| macOS notarization, Windows signing | `references/signing.md` |
| Pre-flight checklist, failure log, known CI traps | `references/preflight.md` |

### 1. Branch model

Create `dev` from `main` if missing (in a separate worktree if the user has
uncommitted work). Point CI `on.push.branches` and `on.pull_request.branches`
at `[main, dev]`.

### 2. Version scripts

Copy and adapt `templates/scripts/set-version.sh` and
`templates/scripts/check-version.sh`. `set-version.sh <ver>` validates semver,
rewrites every manifest (and any lockfile or constant that embeds the
version), renames `## Unreleased` to `## <ver>` in CHANGELOG.md, then runs the
check. `check-version.sh [tag]` fails unless every manifest agrees (and equals
the tag), and prints the version. Grep the repo for the current version string
to find every place it lives; a missed one is a red release later.

### 3. Release workflow

Start from `templates/workflows/release.yml` (plan, build matrix, publish)
and fill in the build steps for the stack. Principles behind it:
- Publish only after every build succeeded, so no destination ends up with a
  version the others lack.
- A build job whose platform directory is missing on the branch skips itself
  instead of failing (useful while `main` lags `dev`).
- Never replace a file already on a release (`templates/scripts/upload-release-assets.sh`):
  checksums published elsewhere may name it. Keep existing, fail on differing bytes.
- Use current action majors (`checkout@v7`, `upload-artifact@v7`,
  `download-artifact@v8`); older ones warn about Node 20.
- `workflow_dispatch` returns 404 until `release.yml` exists on the default
  branch, so the first dry run needs the workflow on `main` (ask first).

### 4. Pre-flight checklist and failure log

Write `docs/preflight.md` from `templates/docs/preflight.md`: every command CI
runs, with CI's exact flags, grouped by what was touched, ending in a failure
log table. Link it from CONTRIBUTING.md under "Before you push". Add this rule
to the repo's CLAUDE.md (or AGENTS.md):

> Run `docs/preflight.md` before every push, and log every red CI or release
> run in its failure log (add a checklist item if none would have caught it).

The log is how the checklist improves: every miss becomes a check.

### 5. Docs

Write `docs/releasing.md` from `templates/docs/releasing.md`, with a Betas
section saying what each destination does with a pre-release.

### 6. Verify

Run every checklist item locally, plus `actionlint` and `shellcheck` on what
changed. Test `set-version.sh` with a good version, a bad one, and a missing
`## Unreleased`. Push `dev`, wait for green CI, then dry-run the release on
`dev` with a beta version already set (`gh workflow run release.yml --ref dev`,
`gh run watch`). Report what changed, what was verified, and what could not be
checked locally (missing toolchain: name the CI job that covers it).

## Cutting a release

1. Run the pre-flight checklist for what changed.
2. `scripts/set-version.sh X.Y.Z-beta.N` on `dev` (stable: `X.Y.Z` on `main`
   after merging `dev`). Commit manifests, CHANGELOG and lockfiles; push.
3. Wait for green CI on that exact commit.
4. Dry run: `gh workflow run release.yml --ref dev`; wait for green.
5. Ask, then `git tag vX.Y.Z-beta.N && git push origin vX.Y.Z-beta.N`.
6. Watch the tag's run to the end (`gh run watch <id>`). The dry run cannot
   catch registry-side failures, so "tag pushed" is not "released".

## When a run fails

- Log it in `docs/preflight.md`'s failure log (date, run, what failed, which
  check was missed); add a checklist item if none would have caught it.
- Prefer "Re-run failed jobs" on the tag's own run: same commit, keeps the
  builds. Publish jobs should skip versions their registry already has, so a
  re-run only does what is left.
- A fix to the workflow does not reach an existing tag: release it as the next
  version.

## When a release is bad
Never delete or overwrite a published version; registries and caches keep it.
Ship a fixed higher version, then steer users off the bad one (ask first,
each is outward-facing):
- PyPI, crates.io: yank (`cargo yank --version X`); pinned users still resolve it.
- npm: `npm deprecate pkg@X "msg"`; if a beta took `latest`,
  `npm dist-tag add pkg@<stable> latest`.
- Go: a new version with `retract` in `go.mod` (`references/cli-binaries.md`).
- Update feeds: pull the item from the feed, or pause a staged rollout
  (`references/electron.md`, `references/mobile.md`); clients already updated
  stay until the fix ships.

## Templates

- `templates/workflows/ci.yml`, `templates/workflows/release.yml`
- `templates/scripts/set-version.sh`, `check-version.sh`, `upload-release-assets.sh`
- `templates/windows/installer.iss`: per-user Inno Setup installer
- `templates/ios/ExportOptions.plist`: App Store Connect export
- `templates/docs/preflight.md`, `templates/docs/releasing.md`
- `templates/brief.md`: the prompt that set up a full pipeline in one pass;
  reuse it when delegating the setup to a subagent.

Every template marks the lines to adapt with `ADAPT:`; grep for it after copying.
