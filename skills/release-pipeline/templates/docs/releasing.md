# Releasing
`main` is stable. `dev` is the integration branch: feature branches merge into
`dev`, and `dev` merges into `main` for a release. CI runs on pushes and pull
requests to both.

A release is a tag `v<semver>`. A version with a pre-release part
(`1.2.0-beta.1`) is a beta; anything else is stable. The tag's commit must be on
`main` (stable) or `dev` (beta), and the tag must match the version in every
manifest.

The `plan` job of `.github/workflows/release.yml` checks all of that first. Then
it builds every target and, for a pushed tag only, publishes. Running the
workflow by hand on a branch is a dry run: it builds and publishes nothing.

## Stable
Merge `dev` into `main`, then follow the steps below with a plain version on `main`.

## Betas
1. Make sure `CHANGELOG.md` has a `## Unreleased` heading with the notes.
2. `scripts/set-version.sh 1.2.0-beta.1`.
3. Commit the manifests, `CHANGELOG.md` and any lockfile that changed.
4. Push `dev`; wait for green CI.
5. Dry run: `gh workflow run release.yml --ref dev`; wait for green.
6. Tag that exact commit and push the tag:
   `git tag v1.2.0-beta.1 && git push origin v1.2.0-beta.1`. Watch the run to the end.

What each destination does with a beta:
- **GitHub release:** marked pre-release, so it is never "latest".
<!-- ADAPT: one line per destination (registry, update feed, store). -->

## When a tag fails
A release runs the tag's own workflow, so a failed tag cannot be fixed in place.
Never move or replace a published version. Re-run the failed jobs of the tag's
run if the cause was transient; otherwise fix forward with the next beta. If
nothing was published anywhere, the tag and its GitHub release may be deleted.
Log the failure in `docs/preflight.md`.

## One-time setup
- Tag ruleset: target `v*`, restrict creation, update and deletion to maintainers.
- One GitHub environment per publishing destination, deployment tags `v*`,
  secrets kept in the environment.
<!-- ADAPT: per-registry trusted publishing / signing setup. -->
