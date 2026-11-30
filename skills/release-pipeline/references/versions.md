# Version formats and build numbers

One semver in the tag (`v1.2.0-beta.3`) has to be written in a different form
for each destination. Map it in `set-version.sh` / the build step, and have
`check-version.sh` compare each manifest in its own form.

## Where semver doesn't fit

| Destination | Accepts | Map `1.2.0-beta.3` to |
|---|---|---|
| Git tag, npm, crates.io, hex, pub.dev, Go modules | full semver | as is |
| PyPI (PEP 440) | `a`/`b`/`rc`, no dash | `1.2.0b3` (pip normalizes; compare normalized forms) |
| Windows version resource (exe file version, installer `VersionInfoVersion`) | four numeric fields, **each ≤ 65535** | `1.2.0.3` (`X.Y.Z.slot`, stable `X.Y.Z.99`); an encoded build number like `1020003` overflows the 4th field. Flutter drops the pre-release itself and puts `+N` in the 4th field |
| macOS `CFBundleShortVersionString` (Flutter `--build-name`) | up to three integers | `1.2.0` |
| Windows MSI (WiX, e.g. Tauri MSI) | numeric only | pre-release must be numeric (`1.2.0-3`) or ship NSIS only |
| iOS `CFBundleShortVersionString` | digits and dots | `1.2.0`; the beta-ness lives in the build number and track |
| Android `versionName` | free-form | `1.2.0-beta.3` is fine |
| Update manifests (electron-updater `latest.yml`, Tauri `latest.json`) | semver without `v` | `1.2.0-beta.3`, never the tag `v1.2.0-beta.3` |

## The build number

Stores and updaters (Sparkle, WinSparkle, Play `versionCode`, iOS
`CFBundleVersion`, MSIX) compare an integer build number, not the marketing
version. It must rise on every release of either branch, and once uploaded a
number is burned forever, even if that release failed.

Two ways to get one, both stateless enough for CI:

1. **Encode the semver** (Immich, Hiddify style):
   `build = MAJOR*1_000_000 + MINOR*10_000 + PATCH*100 + slot`, where a pre-release
   uses `slot = N` (0..98) and the stable uses `slot = 99` (Immich's `getMobileBuild`:
   `3.4.0-rc.0` → `3040000`, `3.4.0` → `3040099`), so `1.2.0-beta.3` →
   `1020003` < `1.2.0` → `1020099` < `1.2.1-beta.1` → `1020101`. Monotonic across
   `dev` and `main` automatically, derivable from the tag alone, and far below
   Play's 2,100,000,000 cap. A stable hotfix (`1.2.1`) stays below an already
   shipped higher beta (`1.3.0-beta.2`), which is correct: beta users are ahead.
2. **A counter**: `github.run_number` of the release workflow (shared by all
   tags), or a committed counter bumped by `set-version.sh`. Simple, but a
   re-run or a dry run must not consume numbers the stores never saw, and two
   repos/workflows must not share a store listing.

Dates or timestamps as build numbers collide when two builds share a slot, and
can't be derived again from the tag; avoid them.

Write the number into every manifest that carries one (Flutter `+N`, Gradle
`versionCode`, Xcode `CURRENT_PROJECT_VERSION`) and check it in `check-version.sh`.

Windows is the exception: version fields are 16-bit, so it gets `X.Y.Z.slot`
(same ordering, smaller numbers) as its file version and as `sparkle:version`
in the Windows appcast (`references/windows-packaging.md`).

## Tag-only projects

Go modules (and Python projects using setuptools-scm / hatch-vcs) have no
version in a manifest: the tag is the version, injected at build time
(`-ldflags -X main.version=...`, or computed from git). Then `set-version.sh`
only renames `## Unreleased` in the CHANGELOG, and `check-version.sh` checks
the built artifact reports the tag's version instead of reading manifests.

## Monorepos

Pre-release versions don't satisfy `^1.2.0`-style ranges, so internal
dependencies between packages of one repo must be bumped together
(`set-version.sh` rewrites the internal requirements too, `check-version.sh`
verifies them).
