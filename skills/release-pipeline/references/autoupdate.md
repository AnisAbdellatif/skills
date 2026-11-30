# Auto-update with beta/stable channels

## Principles

- **Each channel gets its own static feed.** GitHub's `releases/latest` never
  returns a pre-release, and the unauthenticated REST API allows 60
  requests/hour per IP (shared networks hit it). So the app should not query
  the GitHub API; CI publishes one static feed per channel (GitHub Pages, R2,
  S3), whose items point at release assets.
- **Stable items also go into the beta feed**, so beta users move onto the next
  stable when it's newer than their beta.
- **Default channel = the channel the installed build came from**, with a
  setting to switch. Switching beta → stable never downgrades: it waits for
  the next stable newer than the installed build.
- **One rising build number across both branches.** Sparkle and WinSparkle
  compare `sparkle:version` (the bundle/build version), not the marketing
  semver. Betas from `dev` and stables from `main` must share one monotonically
  increasing counter, or updates are missed or wrong.
- **Updates must be signed** (EdDSA for Sparkle 2 / WinSparkle, minisign for
  Tauri) on top of OS code signing. Back up the private key outside CI: losing
  it means already-installed apps can never verify another update.
- On macOS, update only notarized, Developer ID-signed builds (`references/signing.md`).
- **One job assembles the feed after the whole build matrix**, verifies every
  signature against the public key, uploads the feed last, then publishes. A
  feed written per matrix leg races; one broken entry can block every platform.
- **Plan for key rotation before you need it.** Few updaters rotate keys for
  you (Tauri: only by setting the pubkey at runtime yourself); a lost or leaked
  key means a bridge release signed with the old key that ships the new public key.
- **Staged rollout and pause** are feed features (electron-updater
  `stagingPercentage`, Sparkle `sparkle:phasedRolloutInterval`, store phased
  releases). Pulling a bad version means removing its item or pausing; clients
  that already updated need a higher fix.
- **Side-by-side beta** (VS Code Insiders, Firefox Beta) is the alternative to
  channels: separate app id, name and data directory, so a beta can't corrupt
  stable data. Channels are simpler; pick one model per app.
- Versions in feeds carry no `v` prefix.
- **Mark betas in the name users see, not in what the machinery finds.** Derive
  it from the version (a pre-release part means beta) in one place per surface:
  the window title at runtime, and the macOS `CFBundleName`/`CFBundleDisplayName`
  ("App (Beta)") in the build script. Keep the bundle file name (`App.app`), the
  bundle identifier, the updater's lookup name, the cask's `app` stanza and the
  Windows installer `AppId`/`AppName` unchanged: renaming any of them breaks
  in-place updates, splits settings/data folders, or makes a beta install look
  like a different app next to the stable one. If a beta must be a separate app,
  that is the side-by-side model above, a bigger decision.

## Feed generation (the pattern Ghostty uses, works for any Sparkle app)

Per release, in the publish job after the assets are on the release:
1. Sign each archive: `sign_update -f <key-file> <archive>` (Sparkle) or
   `winsparkle-tool` (WinSparkle EdDSA; DSA is deprecated). Or let Sparkle's
   `generate_appcast` sign and build delta updates.
2. Download the channel's current appcast.
3. Remove any item with the same `sparkle:version` (duplicates make Sparkle
   report invalid signatures), append the new item, keep the last N items.
4. Upload the feed (Pages branch commit, or object storage).

On Windows the enclosure must be an installer (WinSparkle runs it), with the
`X.Y.Z.slot` version: `references/windows-packaging.md`.

Layout: `<channel>/appcast-<os>-<arch>.xml` (Sparkle's docs recommend separate
macOS and Windows feeds). Put `SUPublicEDKey` into Info.plist at build time.
Sparkle 2 also supports `<sparkle:channel>beta</sparkle:channel>` items in a
single feed filtered by `allowedChannels(for:)`; separate feeds are simpler to
reason about and to host.

Mutable feeds live outside the GitHub release (releases may be immutable).

## Picking an updater

| Stack | Updater | Notes |
|---|---|---|
| Flutter (macOS, Windows) | `auto_updater` (wraps Sparkle 2 + WinSparkle) | Most proven combination; used by AppFlowy with `appcast-{os}-{arch}.xml`. Needs macOS sandbox off and network client entitlement. Check which Sparkle/WinSparkle it bundles and use EdDSA on Windows. Package activity is slow (1.0.0, 2024-10). |
| Flutter, all three OSes | `velopack_flutter` (Velopack) or `desktop_updater` | Velopack: `vpk pack --channel`, installed app stays on its install channel, delta packages, Linux AppImage. Young (0.3.x). |
| Native macOS | Sparkle 2 directly | As above. |
| Tauri | updater plugin | `references/tauri.md` |
| Electron | electron-updater | `references/electron.md` |
| CLIs | axoupdater, built-in upgraders | `references/cli-binaries.md` |
| Mobile | app stores, Expo EAS Update | `references/mobile.md` |
| Linux | AppImage zsync, Flathub, or notify-only | AppImage update info `gh-releases-zsync|<user>|<repo>|latest|*.zsync` for stable, `latest-pre` for pre-releases only, `latest-all` for both. Flathub has a `beta` branch. Simplest first step: read the feed and link to the download page (AppFlowy does this). |

Running your own update server (Zed's `/releases/{stable|preview|nightly}`)
is only worth it at scale.

## Implementation checklist

1. Build number rises on every release, both branches (see the stack reference).
2. Generate EdDSA keys once; private key into a CI environment secret, plus an
   offline backup; public key into the app.
3. Publish job: sign archives, update `<channel>` feeds, upload.
4. App: feed URL chosen from the persisted channel (default: build's own
   channel, e.g. a compile-time `--dart-define=CHANNEL=beta`), "Check for
   updates" action, background check interval, a settings toggle.
5. Dry run must build the feed (without uploading it) so feed generation is
   tested before the first tag.
6. Test the whole loop once by hand: install release N, publish N+1 to the
   channel, confirm the update is offered, installs, and relaunches.
