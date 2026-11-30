# macOS packaging

Ship a **notarized `.dmg`** (drag to Applications) as the download, and if the
app updates through Sparkle, a **`.zip` of the stapled `.app`** as the update
archive (AppFlowy ships both; Ghostty zips the stapled app). One **universal**
app unless per-arch native libraries make it too big. Add a Homebrew cask
later; skip `.pkg` and the Mac App Store until someone needs them. Signing and
notarization steps: `references/signing.md`.

## Picking a format

| Format | Use it for | Notes |
| --- | --- | --- |
| **`.dmg`** | The download | Can itself be signed, notarized and stapled. Sparkle accepts it as an update archive too. |
| **`.zip`** | Sparkle update archive, scripts, Homebrew | Make it with `ditto -c -k --sequesterRsrc --keepParent App.app App.zip` (keeps symlinks and signatures; plain `zip` breaks frameworks). Trust comes from the stapled app inside. |
| `.tar.xz` / `.app.tar.gz` | Updater archives only | Sparkle accepts `.tar.*`; Tauri's updater uses `.app.tar.gz` + `.sig`. |
| `.pkg` | Root-installed helpers, daemons, MDM | Needs a second certificate (Developer ID Installer). Not for plain apps. |
| Mac App Store | Reach, paid apps | Sandbox mandatory, Apple Distribution signing, App Review, no Sparkle. A separate pipeline, shaped like `references/mobile.md`. |

## Universal or per-arch

- Flutter release builds are universal by default (`flutter build macos`;
  `build_macos.dart`), unless the "macOS arm64 only" feature flag is enabled.
  Check with `lipo -archs App.app/Contents/MacOS/App`.
- Universal: one file, one appcast, about twice the size (AppFlowy `-macos-universal`,
  Ghostty). Per-arch: Zed `Zed-aarch64.dmg`/`Zed-x86_64.dmg`, OBS `-Apple`/`-Intel`;
  then one appcast per arch (AppFlowy `appcast-macos-arm64.xml`) or items with
  `<sparkle:hardwareRequirements>arm64</sparkle:hardwareRequirements>` (Sparkle 2).
- Name files `<app>-<version>-macos-<universal|arm64|x86_64>.dmg`, stable enough
  for a cask `url` template.
- `macos-latest` runners are arm64; check runner-images for the current Intel label
  before building x86_64 natively. Universal builds don't need an Intel runner.

## Building the DMG

No DMG tool is preinstalled on the macOS runners.

| Tool | Notes |
| --- | --- |
| `hdiutil` (built in) | No layout or background, works everywhere. Recipe below (tested on macOS 27). |
| `sindresorhus/create-dmg` (`npm i -g create-dmg`) | Zero config, built-in layout, signs with `--identity=`, `--no-code-sign` for dry runs; doesn't notarize. Output name `App Name <ver>.dmg`: rename it. Ghostty uses it. |
| `dmgbuild` (Python) | Writes `.DS_Store` directly, no Finder, so deterministic on CI. Pick it for a branded background. |
| `create-dmg/create-dmg` (shell, Homebrew) | Many options, but drives Finder via AppleScript, which is flaky headless; AppFlowy retries it up to 10 times. |

```sh
mkdir stage && cp -R App.app stage/ && ln -s /Applications stage/Applications
hdiutil create -volname App -srcfolder stage -ov -format UDZO -fs HFS+ "dist/$APP-$VERSION-macos-universal.dmg"
```
`hdiutil` warns that `create`/`attach` are deprecated in favour of `diskutil image`;
they still work. "Resource busy" from Spotlight/Finder: retry.

## Order of operations

1. Sign the `.app` inside-out with the hardened runtime.
2. Build the DMG from the signed app; `codesign --timestamp` the DMG.
3. Notarize the DMG (`notarytool submit --wait`, check the JSON `status`); this
   covers the app inside.
4. Staple **both** the DMG and the `.app` (Ghostty does), then `stapler validate`.
5. Zip the **stapled** app for Sparkle, sign the zip with `sign_update` (EdDSA).

## Gatekeeper

- Browser downloads are quarantined, so Gatekeeper requires Developer ID signing
  plus notarization. Since macOS Sequoia, Control-click > Open no longer
  bypasses it: users must go to System Settings > Privacy & Security > Open
  Anyway (Apple developer news, 2024-08-06). Un-notarized betas are a support
  burden; notarize them too.
- Sparkle-downloaded updates aren't quarantined, but must still carry a valid
  EdDSA signature and Developer ID signature, and keep the same app name.

## Sparkle

- Archives: `.zip`, `.dmg`, `.tar.*`; the `.app` inside must have the same name as
  the installed one. `generate_appcast` can create and sign delta updates; deltas
  fail if code-signing xattrs or ACLs sit outside the bundle (sign before
  archiving, archive with `ditto`).
- Point each appcast item at one archive (the zip); don't make the feed depend
  on the DMG's layout tooling. Channels and feed layout: `references/autoupdate.md`.

## Homebrew cask (later; stable unless you add `@beta`)

- `Homebrew/homebrew-cask` is maintained by Homebrew and community PRs;
  notability rules apply, and casks must pass Gatekeeper (signed and notarized).
  Your own tap (`<you>/homebrew-tap`) has no notability rule.
- Pre-release casks use `@beta` / `@nightly` tokens with `conflicts_with` the
  stable cask (`zed@preview`, `firefox@nightly`).
- `auto_updates true` for Sparkle apps; `livecheck` with `strategy :sparkle`
  (reads the appcast) or `:github_latest`.
- Minimum macOS: `depends_on macos: :ventura` (a symbol). The string form `">= :ventura"` is deprecated
  and makes `brew` warn on every install.
- Version-stamped asset URLs only; a moving "latest" URL breaks the cask's sha256.
