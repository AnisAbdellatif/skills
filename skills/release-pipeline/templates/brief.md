# Brief: set up beta/stable releases in a repo

Hand this to an agent (or follow it yourself). Fill in the bracketed parts.

---

Set up a `dev` branch that publishes beta releases, plus a pre-flight checklist
with a CI failure log, in [repo]. Read the existing CI and release workflows,
the manifests and the docs first. Fit the conventions already here. Don't add a
release system next to the one that exists.

## 1. Branch model
- `main` is stable. `dev` is the integration branch: feature branches merge into
  it, and it merges into `main` for a release. Create `dev` from `main` if it
  doesn't exist (in a separate worktree if the working tree has uncommitted work).
- CI runs on pushes to both `main` and `dev`, and on pull requests to either.

## 2. Versions and tags
- A release is a tag `v<semver>`. A pre-release part (`1.2.0-beta.1`) is a beta;
  anything else is stable.
- A `plan` job runs first in the release workflow:
  - the tag matches the version in every manifest (all packages must agree);
  - the tag's commit is an ancestor of `main` (stable) or `dev` (beta), fetching
    that branch first;
  - outputs `prerelease=true|false` for later jobs.
- `scripts/set-version.sh <version>`: validates semver, rewrites every manifest,
  lockfile or constant that embeds the version, renames `## Unreleased` in the
  CHANGELOG, ends by running the version check. shellcheck-clean, info level included.

## 3. Destinations
[List: GitHub Releases / registries / update feeds.] Mark a beta as a
pre-release everywhere, per `references/registries.md` of the release-pipeline
skill. Publish only after every build succeeded.

## 4. Pre-flight checklist (`docs/preflight.md`)
Every command CI runs, with CI's exact flags, grouped by area touched; scripts and
workflows (`bash -n`, `shellcheck`, `actionlint`); release-path dry run; before
tagging; missing toolchain; failure log table at the end. Link it from
CONTRIBUTING.md under "Before you push".

## 5. Docs and agent rule
`docs/releasing.md` with a Betas section. Add to CLAUDE.md/AGENTS.md: run
`docs/preflight.md` before every push and log every red pipeline in its failure log.

## 6. Verify
Run the checklist locally, `actionlint` on changed workflows, a release dry run
on `dev` with a beta version set, push and confirm CI is green.

Ask me before: creating or pushing tags, deleting releases or tags, publishing
anything, pushing to `main`, changing repo settings.

Report what changed, what was verified, and what couldn't be checked locally.
