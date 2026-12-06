---
name: release-pipeline
description: "Set up, extend, audit, run, or debug a tag-driven beta/stable release pipeline in GitHub for any stack (Rust, Python, Node, Go, Flutter, Electron, Tauri, mobile): dev/main branches, plan-gated release.yml, dry runs, preflight checklists, registry publishing (npm, PyPI, crates.io, hex, pub.dev, Go, GitHub Releases, app stores), desktop/mobile builds, signing/notarization, and auto-update channels (Sparkle, electron-updater, Tauri, appcasts). Trigger on release workflows, version bumping, tagging, \"cut a release\", \"ship a beta\", CHANGELOG scripts, app signing, update channels, or failed release runs."
---

# Release pipeline

Plain scripts and one tag-driven GitHub Actions workflow — no release framework. Confirm outward-facing or irreversible actions with the user even mid-task: creating/pushing/deleting tags or releases, publishing to registries, pushing to `main`, or changing repo settings (rulesets, environments, secrets).

## The model

- `main` is stable, `dev` is integration; CI runs on pushes and PRs to both.
- Tag `v<semver>`: pre-release suffix (`1.2.0-beta.1`) is beta, otherwise stable.
- `plan` job gates every run: validates tag format, tag == all manifests, commit is ancestor of `origin/dev` (beta) or `origin/main` (stable), no existing release, and outputs `version`, `tag`, `prerelease`.
- `workflow_dispatch` dry-runs plan and builds without publishing; only pushed tags publish.
- Never move or replace a released tag; fix forward with the next beta. Delete a tag/release only if no registry took the version.
- Cut stable from code already shipped as beta (promote store builds instead of rebuilding); destinations without pre-releases (Homebrew, winget, Scoop, `latest` container) skip when `prerelease == 'true'`.
- Least privilege: workflow `permissions: {}`, per-job grants, one GitHub environment per destination.

## Read X when Y

| When | Read |
|---|---|
| Setting up a new pipeline (steps 0–6) or adapting `templates/` | `references/setup.md` |
| Version formats, build numbers, tag-only (Go, VCS-versioned Python) | `references/versions.md` |
| Any registry (npm, PyPI, crates.io, hex, pub.dev), multi-package repos | `references/registries.md` |
| CLI/server binaries, Go modules, GoReleaser/cargo-dist, Homebrew, containers | `references/cli-binaries.md` |
| Flutter desktop (or any desktop app built per OS) | `references/flutter-desktop.md` |
| Windows packaging (setup `.exe`, MSIX, MSI, winget) | `references/windows-packaging.md` |
| macOS packaging (dmg, zip, Homebrew cask) | `references/macos-packaging.md` |
| Linux packaging (tar.gz, AppImage, deb/rpm, Flathub, Snap) | `references/linux-packaging.md` |
| Android packaging (APK, AAB, keystore) | `references/android-packaging.md` |
| iOS packaging (TestFlight, signing) | `references/ios-packaging.md` |
| Electron (`electron-builder`, `electron-updater`) | `references/electron.md` |
| Tauri | `references/tauri.md` |
| iOS/Android (native, Flutter, React Native/Expo), app stores, OTA | `references/mobile.md` |
| Auto-update / update channels (general rules) | `references/autoupdate.md` |
| macOS notarization, Windows signing | `references/signing.md` |
| Pre-flight checklist, failure log, known CI traps | `references/preflight.md` |

## Cutting a release

1. Run the pre-flight checklist for what changed.
2. `scripts/set-version.sh X.Y.Z-beta.N` on `dev` (stable: `X.Y.Z` on `main` after merging `dev`). Commit manifests, CHANGELOG, and lockfiles; push.
3. Wait for green CI on that exact commit.
4. Dry run: `gh workflow run release.yml --ref dev`; wait for green.
5. Ask, then `git tag vX.Y.Z-beta.N && git push origin vX.Y.Z-beta.N`.
6. Watch the tag's run to the end (`gh run watch <id>`). The dry run cannot catch registry-side failures, so "tag pushed" is not "released".
7. Verify the published artifact in a clean directory (`cd "$(mktemp -d)"`) and check its version:
   - **npm**: `npm install <pkg>@<ver> && node -e "console.log(require('<pkg>/package.json').version)"` (also check `npm view <pkg> dist-tags.latest`)
   - **PyPI**: `python -m venv .venv && .venv/bin/pip install <pkg>==<ver> && .venv/bin/python -c "import importlib.metadata; print(importlib.metadata.version('<pkg>'))"`
   - **crates.io**: `cargo install <crate> --version <ver> --root ./out && ./out/bin/<bin> --version` (library: `cargo add <crate>@=<ver>` in a scratch crate and `cargo check`)
   - **hex**: `mix escript.install hex <pkg> <ver>` or add `{:<pkg>, "== <ver>"}` in a scratch `mix.exs` and `mix deps.get`
   - **pub.dev**: `dart pub global activate <pkg> <ver>` (library: `dart pub add <pkg>:<ver>` in a scratch project and `dart pub deps`)
   - **GitHub Releases**: `gh release download v<ver> -R <owner>/<repo> -D .` and verify checksum (`sha256sum -c SHA256SUMS`) + `<bin> --version`

## When a run fails or a release is bad

- **Run failed:** Log it in `docs/preflight.md` (date, run, what failed, missed check). Prefer "Re-run failed jobs" on the tag's own run (publish jobs skip already-published versions). Workflow fixes cannot reach an existing tag — release as the next version.
- **Bad release:** Never delete or overwrite a published version; ship a fixed higher version and steer users off the bad one (ask first): PyPI/crates.io yank (`cargo yank --version X`), npm `npm deprecate pkg@X "msg"` (and `npm dist-tag add pkg@<stable> latest` if needed), Go `retract` in `go.mod` (`references/cli-binaries.md`), or pause/pull update feeds (`references/electron.md`, `references/mobile.md`).
