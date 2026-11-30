# CLIs and servers shipping binaries (Go, Rust, others)

## Tooling that already implements the model

- **GoReleaser** (Go, also Rust/Zig/others): `release.prerelease: auto` marks a
  semver pre-release tag as a GitHub pre-release; `release.draft: true` keeps
  the release a draft while artifacts upload; `replace_existing_artifacts` is
  false by default (from source; docs show only `true`): keep it so. Dry run: `goreleaser release
  --snapshot --clean` on `workflow_dispatch`. Split/merge (`--split`, then
  `continue --merge`) is a Pro feature; the free equivalent is a build matrix
  uploading artifacts plus one publish job.
- **cargo-dist** (Rust): tag-driven, plans on every PR, detects pre-releases from
  semver, builds installers (shell, PowerShell, MSI, Homebrew, npm). Its
  `publish-prereleases = false` default keeps betas out of Homebrew and similar.
- **release-plz** (Rust workspaces): version PRs plus crates.io publish; runs
  `cargo-semver-checks`.
- Use these only for a new repo; never next to an existing pipeline.

## Distribution channels without a beta concept

Homebrew (core and taps), winget, Scoop, Chocolatey, and most distro repos have
no pre-release channel. Publish to them only for stable (`if: needs.plan.outputs.prerelease == 'false'`),
or use a separate formula/package name (`<tool>@beta`) if betas must be
installable that way. A skipped job must not fail the release: dependent jobs
use `if: always() && !failure() && !cancelled()`.

## Container images

- `vX.Y.Z` and `vX.Y.Z-beta.N` tags are immutable; never re-push them.
- `latest` moves to stable only; `beta` (or `edge`) moves to the newest pre-release.
- Sign with cosign keyless (OIDC) and attach an SBOM (syft), like the binaries.

## Self-update and channels

- Built-in upgraders (Syncthing, `uv self update` via axoupdater) read a
  release list. Offer one setting with two values, "stable only" or "stable and
  release candidates", defaulting to the channel installed. axoupdater takes a
  token (`AXOUPDATER_GITHUB_TOKEN` for its standalone binary).
- Nightlies are a separate feed URL, never GitHub releases, so they never touch
  `latest`.
- Updaters calling the GitHub API unauthenticated hit the 60/h limit, in CI tests
  too: pass a token in CI, prefer a static feed for users.

## Release candidates (Syncthing model)

An rc ships the second Tuesday of the month, the stable the first Tuesday of
the next (about three weeks), barring blockers; later rcs carry only fixes and
the last rc is promoted to stable. Users pick "Stable releases only" or
"Stable releases and release candidates". Users on the rc
channel have tested exactly what ships.

## Go modules

- The tag is the version (see `versions.md`, tag-only projects); the Go module
  proxy and checksum database cache every tag forever.
- Never delete or move a tag. A bad version is retracted: publish a new, higher
  version whose `go.mod` has `retract vX.Y.Z // reason` (it may retract itself
  too). Retracted versions disappear from `@latest` and `go get` resolution,
  existing builds keep working.
- `Deprecated:` in `go.mod` is for a whole module, not a version.

## Supply chain

- `SHA256SUMS` signed with cosign keyless, plus an SBOM, plus `actions/attest`.
- Caddy's gate: a first `verify-tag` job checks the tag's SSH signature against
  an `allowed_signers` list and requires N maintainer approvals on a release
  proposal PR before the `release` job runs.
- Keep third-party actions out of the jobs that hold signing keys, or pin them by SHA.
