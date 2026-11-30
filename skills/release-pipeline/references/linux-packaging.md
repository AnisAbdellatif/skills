# Linux packaging

Ship a **`.tar.gz`** of the bundle, an **AppImage** and a **`.deb`** for x86-64,
then add arm64 and `.rpm`. That is the common set (AppFlowy: AppImage, deb,
rpm, tar.gz; LocalSend adds arm64 and the AppImage `.zsync`; Hiddify: x64 +
arm64 of each). Flathub, Snap and AUR are separate channels with their own
review or maintainers; add them later. Build on the **oldest Ubuntu you
support**: a bundle built against a newer glibc/GTK won't start on older distros.

## Picking a format

| Format | Use it for | Notes |
| --- | --- | --- |
| **`.tar.gz`** | Default, universal | The built bundle folder as is; no install step, no updates. |
| **AppImage** | Default single-file download | Runs on most distros with a new enough glibc; the only format here with built-in (zsync) updates and channels. |
| **`.deb`** | Ubuntu, Debian, Mint | Installs the `.desktop` file, icon and `Depends:`; upgrades with `apt install ./x.deb`. No updates unless you run an apt repo (Signal, Element do). |
| `.rpm` | Fedora, openSUSE, RHEL | Same role as `.deb`. |
| Flathub | Later: sandboxed store with updates | Flathub builds from a manifest repo `flathub/<app-id>`, not your CI. Branches: `master` (stable), `beta`. |
| Snap | Optional | Channels `stable`, `candidate`, `beta`, `edge` map directly to the release model. |
| AUR | Only if asked | Usually community `<app>-bin` packages repackaging your assets (`appflowy-bin`); keep asset names stable. |

## Build (Flutter example)

```yml
strategy:
  matrix:
    include:
      - {arch: x64, runner: ubuntu-22.04}
      - {arch: arm64, runner: ubuntu-22.04-arm}
runs-on: ${{ matrix.runner }}
steps:
  - uses: actions/checkout@v7
  - run: sudo apt-get update && sudo apt-get install -y clang cmake ninja-build pkg-config libgtk-3-dev
    # plus each plugin's -dev package (tray: libayatana-appindicator3-dev, secure storage: libsecret-1-dev)
  - run: |
      flutter build linux --release        # -> build/linux/<x64|arm64>/release/bundle/
      tar -czf "dist/$APP-$VERSION-linux-${{ matrix.arch }}.tar.gz" -C "build/linux/${{ matrix.arch }}/release/bundle" .
```
- Getting Flutter on the arm64 runner: LocalSend clones the Flutter git repo at a
  pinned tag; check whether `subosito/flutter-action` supports Linux arm64 before
  relying on it [unverified].
- GitHub deprecates `ubuntu-22.04`/`ubuntu-22.04-arm` from 2026-09-17 and removes
  them 2027-04-17 (runner-images#14254); `ubuntu-latest` moves to 26.04. To keep an
  old glibc floor after that, build in a `container: ubuntu:22.04` job on a newer runner.
- Runtime libraries a Flutter bundle needs on the user's machine: `libgtk-3-0`,
  `libblkid1`, `liblzma5` (Flutter docs) plus your plugins' (e.g.
  `libayatana-appindicator3-1`). Run `ldd` on the binary in a clean container to
  find the rest; declare them as `.deb`/`.rpm` dependencies.

## AppImage

```sh
# AppDir/: the bundle, usr/share/applications/<id>.desktop, usr/share/icons/hicolor/256x256/apps/<id>.png
appimagetool --appimage-extract-and-run AppDir \
  -u "gh-releases-zsync|$OWNER|$REPO|latest|$APP-*-linux-x86_64.AppImage.zsync" \
  "dist/$APP-$VERSION-linux-x86_64.AppImage"
```
- `-u` embeds the update info and writes the `.zsync` next to it; upload both.
  Channel by the 4th field: `latest` (stable only), `latest-pre` (pre-releases
  only), `latest-all` (both). A beta build carries `latest-all`, a stable one
  `latest`. The `*` pattern keeps the URL stable across versions.
- `appimagetool` has only a rolling `continuous` release: pin it by checksum.
  LocalSend uses `appimage-builder` with a YAML recipe instead; `linuxdeploy` +
  its GTK plugin is the other common route.
- FUSE: CI containers have no `/dev/fuse`, hence `--appimage-extract-and-run`.
  Users on Ubuntu 22.04+ may need `libfuse2` (`libfuse2t64` on 24.04) for older
  runtimes; never tell them to install the `fuse` package on 22.04 (AppImageKit
  FUSE wiki).

## `.deb` / `.rpm`

- nfpm (`goreleaser/nfpm`, not preinstalled) packs the bundle, `.desktop` and icon
  into `/opt/<app>` with `depends:`, for both formats from one YAML.
  `dpkg-deb --build` (preinstalled) is enough for a `.deb` alone.
- **Pre-release versions need `~`**: `1.2.0~beta.1` sorts before `1.2.0` in both
  dpkg and rpm (Debian policy; rpm-version(7), rpm >= 4.10). `1.2.0-beta.1`,
  `+beta.1` or `_beta.1` sort *after* `1.2.0`, so the stable never replaces the
  beta (rustfs#8012 shipped `_rc.5` for rpm). Check:
  `dpkg --compare-versions 1.2.0~beta.1 lt 1.2.0`. Don't rely on a packager's
  automatic semver conversion without that check.
- One package name holds one install: a beta `.deb` replaces the stable one.
  Side-by-side needs a separate package name (`<app>-beta`).
- Arch names differ: deb `amd64`/`arm64`, rpm `x86_64`/`aarch64`, Flutter
  `x64`/`arm64`. Pick one scheme for asset names.

## Desktop integration

- Name the `.desktop` file after the reverse-DNS app id (`org.example.App.desktop`)
  and set `StartupWMClass` to the window's app id, or docks show a second icon
  (LocalSend patches both). Icons in `usr/share/icons/hicolor/<size>/apps/`.
- Validate with `desktop-file-validate`.
- Ship AppStream metadata, or appimagetool warns "AppStream upstream metadata is missing".
  Keep one `<id>.metainfo.xml` (id, name, summary, `metadata_license` CC0-1.0,
  `project_license`, description, `launchable`, url, `content_rating`). `.deb`:
  `usr/share/metainfo/<id>.metainfo.xml`. AppImage: `AppDir/usr/share/metainfo/<id>.appdata.xml`
  (the name appimagetool looks for). appimagetool then runs `appstreamcli validate`, where warnings fail
  the build: also copy the `.desktop` to `AppDir/usr/share/applications/` (else `desktop-file-not-found`),
  and a homepage `<url>` is required but a private repo's URL 404s (`url-not-reachable`), so while
  private pass `--no-appstream` to appimagetool (metadata is still embedded, only validation is skipped);
  drop the flag once the repo is public. Viewmux: `linux/packaging/*.metainfo.xml`, `scripts/package-linux.sh`.

## Signing and updates

- No OS-level signing: `SHA256SUMS` plus `actions/attest` (`references/signing.md`). Attestation fails on a
  user-owned private repo ("Feature not available"), which fails the publish job; gate the step with
  `if: ${{ !github.event.repository.private }}`.
  Apt repos sign their `Release` file; Flathub and Snap sign for you.
- AppImage: zsync updates via the embedded info (AppImageUpdate). Electron and
  Tauri use their own updaters on Linux (`references/electron.md`, `tauri.md`).
- `.deb`/`.rpm`/`.tar.gz`: no updater; the app can read the feed and link to the
  download page (AppFlowy ships `appcast-linux-x86_64.xml`; `references/autoupdate.md`).
- Flathub: updates through `flatpak update`; the `beta` branch is the beta channel.
