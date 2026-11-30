# Flutter desktop (and other per-OS desktop builds)

## Build job

```yaml
- if: steps.has.outputs.yes == 'true' && matrix.platform == 'linux'
  run: sudo apt-get update && sudo apt-get install -y ninja-build libgtk-3-dev
  # plus each plugin's system deps, e.g. libsecret-1-dev (flutter_secure_storage), libjsoncpp-dev
- if: steps.has.outputs.yes == 'true'
  uses: subosito/flutter-action@v2
  with:
    channel: stable
    flutter-version: ${{ env.FLUTTER_VERSION }}  # pin it: an unpinned stable changes between runs
    cache: true
- if: steps.has.outputs.yes == 'true'
  shell: bash
  # Strip the pre-release from --build-name: macOS CFBundleShortVersionString takes digits only,
  # and the Windows file version ignores it anyway (only +N tells two betas apart).
  run: |
    flutter pub get
    flutter build "$PLATFORM" --release --build-name="${VERSION%%-*}"
    mkdir dist
    case "$PLATFORM" in
      linux) tar -czf "dist/$APP-$VERSION-linux-x64.tar.gz" -C build/linux/x64/release/bundle . ;;
      windows) 7z a "dist/$APP-$VERSION-windows-x64.zip" ./build/windows/x64/runner/Release/* ;;  # plus the setup .exe: references/windows-packaging.md
      macos) ditto -c -k --keepParent build/macos/Build/Products/Release/*.app "dist/$APP-$VERSION-macos.zip" ;;
    esac
```

- `--build-name` gets `${VERSION%%-*}` only (`1.2.0` for `1.2.0-beta.1`); the
  full version goes into artifact names.
- Matrix `ubuntu-latest` / `windows-latest` / `macos-latest`, `fail-fast: false`,
  each job skipping itself when `$PLATFORM/` is absent on the branch.
- Native dependencies built by hooks (Rust via native assets, FFI crates) need
  their toolchain on every runner; test that in the dry run before the first tag.

## Version

- `pubspec.yaml` `version: X.Y.Z[-pre]+N`. `set-version.sh` changes the semver
  part; `check-version.sh` ignores `+N`.
- `+N` is what the OS and updaters compare (`CFBundleVersion`, Windows file
  version, Sparkle's `sparkle:version`). Once auto-update exists, `N` must rise
  on every release across **both** branches. Prefer deriving it from the semver
  (Immich: `3.4.0-rc.0` → `3040000`), see `references/versions.md`; pass it as
  `--build-number`. On Windows `+N` becomes the 4th file-version field (max
  65535), so Windows builds get `--build-number=<slot>` (pre-release number, 99
  for stable) instead. Without that, betas and stables collide and users miss updates.
- `publish_to: none` means GitHub Releases is the only destination.

## CI checks

- `flutter analyze --no-fatal-infos` when the tree has pre-existing infos
  (plain `flutter analyze` exits 1 on them); warnings and errors still fail.
- No `dart format` gate on a tree that was never formatted: the first run
  would rewrite dozens of files nobody touched. Don't run `dart format .` to
  "fix" it either. If a repo does gate formatting, copy CI's `--line-length`.
- `flutter test`.

## macOS app

- `flutter_secure_storage` defaults to the data-protection keychain, which needs a
  `keychain-access-groups` entitlement that only a team-signed build has; without
  it every write fails with `-34018`. Working fix: `MacOsOptions(usesDataProtectionKeychain: false)`
  (login keychain), set `DEVELOPMENT_TEAM` in `macos/Runner/Configs/AppInfo.xcconfig`
  so local builds are team-signed (keeps keychain "Always Allow" across rebuilds),
  and app sandbox off in both entitlements files. The team ID is not secret
  (it is printed in every signed app's certificate).
- With `DEVELOPMENT_TEAM` set, a CI runner without the certificate may fail to
  sign. Either import the certificate (`references/signing.md`) or override
  signing for the CI build. Verify in a dry run.
- Sandbox off is also what `auto_updater` (Sparkle) requires.

## Linux packaging

- shellcheck flags `CDPATH= cd` (SC1007); write `CDPATH='' cd`.
- Lint `git ls-files '*.sh'`, not a hard-coded glob that may match nothing.
