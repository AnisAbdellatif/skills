# Electron apps (electron-builder + electron-updater)

Versions checked: electron-builder 26.x / electron-updater 6.x stable, and
electron-builder 27 / electron-updater 7 alphas (late 2026). Re-check which
features reached stable before relying on a v27/v7 item.

## Channels

- electron-builder derives the channel from the version suffix for every
  provider (`1.1.0-beta.1` → `beta.yml`, no suffix → `latest.yml`), unless
  `detectUpdateChannel: false` or `publish.channel` is set. Clients opt in with
  `autoUpdater.channel = "beta"`.
- Setting `autoUpdater.channel` also sets `allowDowngrade = true` (in v7 you can
  reset it afterwards). Keep build numbers rising regardless.
- "Stable items in the beta feed": with a generic/S3 provider,
  `generateUpdatesFilesForAllChannels: true` makes a stable build write
  `latest.yml`, `beta.yml` and `alpha.yml`. With the GitHub provider the option
  has no effect; the updater picks a release from the GitHub releases feed instead.
- Pitfall (electron-updater 6.x, GitHub provider): a stable install with
  `allowPrerelease` and no channel takes the first entry of the releases Atom
  feed; if that release has no `latest*.yml` (another tag in the repo), every
  update check fails. v7 picks the highest semver release and skips non-semver
  tags. Tag only app releases `v*`.
- Use `1.2.3` as the manifest version, never the tag `v1.2.3`. electron-updater 7
  compares the Windows installer's ProductVersion with the manifest version
  exactly (`ERR_UPDATER_INSTALLER_VERSION_MISMATCH`).
- Side-by-side builds (VS Code Insiders model) need a separate product name, app
  id and data directory; "default channel = install channel" doesn't cover them.

## Staged rollout and pulling a release

- Rollout is `stagingPercentage: N` (0-100) in `latest*.yml`. electron-builder
  doesn't write it: edit the yml before upload. Pausing = `stagingPercentage: 0`.
  Fixing = a higher version; re-releasing the same version leaves users on the
  broken build.
- A draft GitHub release is invisible to the updater until published, which is
  what makes draft → upload → publish safe.

## Integrity

- Windows: set `publisherName` in the Windows signing options. Without it the
  updater checks only that the installer has a valid signature, not whose: any
  validly signed installer is accepted. This made Joplin Desktop for Windows
  < 3.7.2 exploitable (CVE-2026-49450) by anyone controlling the update path.
- Signed update manifests (v27 / electron-updater 7, Ed25519, required by default
  for `--publish` builds): `electron-builder create-update-key`, build config
  `updateManifest` (`signingKey`/`signingKeyFile`, `publicKey`), env
  `ELECTRON_BUILDER_UPDATE_SIGN_KEY`, updater property `updateManifestPublicKey`.
  Any hand edit (e.g. `stagingPercentage`) must be re-signed with
  `electron-builder sign-update-manifest dist/latest.yml`, or every client rejects
  it (`ERR_UPDATER_MANIFEST_SIGNATURE_INVALID`) and the release reaches nobody.
  Linux packages (AppImage, deb) get no OS signature check, so on 6.x there is no
  integrity check beyond HTTPS and `SHA256SUMS`.
- Code signing + notarization: `references/signing.md`.
- Before publishing, check every expected `latest*.yml` / `beta*.yml` and every
  `.blockmap` exists for each arch (macOS x64/arm64 zips, Windows, Linux).
- v27 `electronUpdaterCompatibility` (default `">=7"`) picks the `.blockmap`
  format: v3 only if every client runs electron-updater >= 7, else v2. If users
  still run 6.x clients, widen the range or they lose differential updates.

## Other feeds

update.electronjs.org: public GitHub repo, macOS and Windows only, macOS (and
MSIX) builds must be signed, no channel support. Channels or percentage
rollouts on Squirrel-style feeds need a custom server (Hazel, Nuts, Nucleus).
electron-builder's per-channel YAML on GitHub Releases or static hosting is the
simplest path.
