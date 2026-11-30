# Tauri v2 apps

## Versions

- Three manifests: `Cargo.toml`, `tauri.conf.json`, `package.json`.
  `tauri.conf.json` `version` may point at `../package.json` to drop one;
  `check-version.sh` compares the rest.
- Windows MSI (WiX) accepts numeric versions only: Tauri rejects `1.2.0-beta.1`
  for MSI. Either make pre-releases numeric (`1.2.0-1`, allowed since the fix for
  tauri#5286) and use that scheme on every OS, or ship NSIS only, which takes
  full semver. Decide once; mixing schemes changes ordering between OSes.

## Updater channels

- Channel = endpoint chosen at runtime from the stored channel (default: the
  build's own): `https://<host>/{beta|stable}/latest.json`, with `{{target}}`,
  `{{arch}}`, `{{current_version}}` variables available.
- `latest.json` needs `version`, `platforms.<target>.url` and `.signature` (the
  `.sig` file's contents, not a path). The whole file is validated before the
  version comparison, so one broken platform entry blocks every platform.
- Build `latest.json` in **one job after the whole build matrix** (Spacedrive's
  `updater-manifest` job runs `minisign -V` on every `.sig` against the pubkey in
  `tauri.conf.json`): download every `.sig`, verify each, write the file,
  upload it last, and only then publish the release. Uploading it from each
  matrix leg races, and a partial file breaks everyone.
- Downgrades are off by default; the Rust `UpdaterBuilder::version_comparator`
  can allow one (rollback).

## tauri-action

- Use `releaseDraft: true`, `prerelease` from the plan job, and pass `tagName`
  (e.g. `v__VERSION__`) so the release lands on the plan job's tag. Check the
  URLs in the generated `latest.json` in the dry run: a URL through
  `releases/latest/` never serves a pre-release.
- If you assemble `latest.json` yourself (above), turn off its own upload
  (`uploadUpdaterJson: false`).

## Updater key

- The config holds one `pubkey`; built-in rotation is an open request
  (tauri#7585). `Builder::pubkey(...)` can set the key at runtime, so rotation
  logic is possible but yours to write, and it must ship before it is needed.
  Otherwise a lost or leaked key means a bridge release: signed with the old key,
  shipping the new public key; installs that skip it need a manual reinstall.
- Back up the private key and its password in two places outside CI.
- Plan job check: the `pubkey` in `tauri.conf.json` matches the key the CI secret
  signs with (sign a test file and verify), so a mismatch fails before building.

## Dry runs

Spacedrive's dispatch inputs are a good shape: `dry_run` (boolean, default
true) and `sign` (boolean, default false: exercise signing without publishing),
plus a `signing-preflight` job that gates real runs.
