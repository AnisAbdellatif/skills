# Setting up the release pipeline in a repo

## 0. Read what exists first

Read the CI and release workflows, every manifest that carries a version, the
CHANGELOG, `docs/`, CONTRIBUTING, CLAUDE.md/AGENTS.md. Extend what is there;
never add a second release system next to an existing one. Work out the
targets, then read only the matching references from the routing table in
`SKILL.md`.

## 1. Branch model

Create `dev` from `main` if missing (in a separate worktree if the user has
uncommitted work). Point CI `on.push.branches` and `on.pull_request.branches`
at `[main, dev]`.

## 2. Version scripts

Copy and adapt `templates/scripts/set-version.sh` and
`templates/scripts/check-version.sh`. `set-version.sh <ver>` validates semver,
rewrites every manifest (and any lockfile or constant that embeds the
version), renames `## Unreleased` to `## <ver>` in CHANGELOG.md, then runs the
check. `check-version.sh [tag]` fails unless every manifest agrees (and equals
the tag), and prints the version. Grep the repo for the current version string
to find every place it lives; a missed one is a red release later.

## 3. Release workflow

Start from `templates/workflows/release.yml` (plan, build matrix, publish)
and fill in the build steps for the stack. Principles behind it:
- Publish only after every build succeeded, so no destination ends up with a
  version the others lack.
- A build job whose platform directory is missing on the branch skips itself
  instead of failing (useful while `main` lags `dev`).
- Never replace a file already on a release (`templates/scripts/upload-release-assets.sh`):
  checksums published elsewhere may name it. Keep existing, fail on differing bytes.
- Use current action majors (`checkout@v7`, `upload-artifact@v7`,
  `download-artifact@v8`); older ones warn about Node 20. Check the latest majors
  before copying them: the versions here go stale.
- No deprecated or end-of-life tooling: Node on a current/LTS line (never 20 or older),
  runner images and toolchains that are not being retired, no deprecated CLI flags.
  Pin versions explicitly (`node-version`, runner image) and read the dry-run logs for
  deprecation warnings; treat each as a failure to fix, not noise.
- `workflow_dispatch` returns 404 until `release.yml` exists on the default
  branch, so the first dry run needs the workflow on `main` (ask first).

## 4. Pre-flight checklist and failure log

Write `docs/preflight.md` from `templates/docs/preflight.md`: every command CI
runs, with CI's exact flags, grouped by what was touched, ending in a failure
log table. Link it from CONTRIBUTING.md under "Before you push". Add this rule
to the repo's CLAUDE.md (or AGENTS.md):

> Run `docs/preflight.md` before every push, and log every red CI or release
> run in its failure log (add a checklist item if none would have caught it).

The log is how the checklist improves: every miss becomes a check.

## 5. Docs

Write `docs/releasing.md` from `templates/docs/releasing.md`, with a Betas
section saying what each destination does with a pre-release.

## 6. Verify

Run every checklist item locally, plus `actionlint` and `shellcheck` on what
changed. Test `set-version.sh` with a good version, a bad one, and a missing
`## Unreleased`. Push `dev`, wait for green CI, then dry-run the release on
`dev` with a beta version already set (`gh workflow run release.yml --ref dev`,
`gh run watch`). Report what changed, what was verified, and what could not be
checked locally (missing toolchain: name the CI job that covers it).

## Templates

Every template marks lines to adapt with `ADAPT:`; grep for it after copying.
- `templates/workflows/ci.yml`, `templates/workflows/release.yml`
- `templates/scripts/set-version.sh`, `templates/scripts/check-version.sh`, `templates/scripts/upload-release-assets.sh`
- `templates/windows/installer.iss`: per-user Inno Setup installer
- `templates/ios/ExportOptions.plist`: App Store Connect export
- `templates/docs/preflight.md`, `templates/docs/releasing.md`
- `templates/brief.md`: prompt that set up a full pipeline in one pass; reuse when delegating setup to a subagent.
