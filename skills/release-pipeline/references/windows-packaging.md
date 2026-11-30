# Windows packaging

Ship a setup `.exe` plus a portable `.zip` of the same build. That is what
popular open-source desktop apps publish (AppFlowy, LocalSend: Inno Setup
`.exe` + `.zip`; Hiddify adds an `.msix`), and an installer is required anyway
for Sparkle-style auto-update: WinSparkle downloads the appcast's enclosure and
runs it, so the Windows appcast must point at the setup `.exe` (AppFlowy's does).

## Picking a format

| Format | Use it for | Notes |
| --- | --- | --- |
| **Inno Setup `.exe`** | Default | Free; Inno Setup 6.7.1 is preinstalled on GitHub's `windows-2022` and `windows-2025` images (upstream is at 7.x). Per-user install without UAC, Start-menu entry, uninstaller, closes the running app. winget accepts it and knows its silent flags. |
| Portable `.zip` | Users who don't want an installer | No shortcuts, no uninstall entry, no auto-update unless the app updates its own folder. |
| MSIX | Microsoft Store only | The Store signs it for you (no certificate to buy). Sideloaded MSIX needs a certificate the machine trusts, and the package runs with MSIX's file and registry virtualization; don't make it the main download. |
| MSI (WiX) | Company IT deploying via Intune/GPO | More work; numeric versions only (see `references/versions.md`). WiX 3.14 is on the runner images. |
| NSIS `.exe` | Same role as Inno Setup | Preinstalled only on `windows-2022`. Tauri and electron-builder default to it; keep the stack's default there. |
| Velopack | Installer + updater + delta updates in one | Replaces WinSparkle; channels built in. Flutter binding is young (0.3.x). |

Electron and Tauri build their own installers (`references/electron.md`,
`references/tauri.md`); this file is for stacks that produce a folder of files
(Flutter, Qt, native C++, .NET, Go/Rust GUI apps).

## Inno Setup recipe

Copy `templates/windows/installer.iss` to the repo (e.g. `packaging/windows/`)
and fill in its `ADAPT` lines. It was compiled and tested with Inno Setup 6.7.1
on Windows 11: install, upgrade over an older version, silent install, uninstall.

```yml
- if: matrix.platform == 'windows'
  shell: pwsh
  run: |
    & "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /Q `
      "/DAppVersion=$env:VERSION" "/DAppNumVersion=$env:WIN_VERSION" `
      "/DSourceDir=$PWD\build\windows\x64\runner\Release" "/DOutputDir=$PWD\dist" `
      "/DOutputName=$env:APP-$env:VERSION-windows-x64-setup" packaging\windows\installer.iss
```

ISCC resolves `SourceDir`/`OutputDir` against the folder of the `.iss`, not the cwd, so pass them absolute (`$PWD`); relative paths fail with "No files found matching ...\packaging\windows\build\...".

Rules the template encodes:
- **`AppId` is a GUID generated once and never changed.** It names the uninstall
  key (`<AppId>_is1`); a new AppId installs a second copy instead of upgrading.
- **Per-user install** (`PrivilegesRequired=lowest`, `{autopf}` →
  `%LOCALAPPDATA%\Programs`): no UAC prompt, and updates replace files without
  elevation. An all-users install (`Program Files`) needs admin for every update.
- **Two version values:** `AppVersion` is the full semver shown to users;
  `VersionInfoVersion` must be numeric `a.b.c.d` with **each field ≤ 65535**, so
  an encoded build number like `1020003` doesn't fit (ISCC: "Value of [Setup]
  section directive VersionInfoVersion is invalid"). Use `X.Y.Z.slot`, slot =
  pre-release number, 99 for stable (`references/versions.md`).
- **Closing the running app:** `CloseApplications=yes` closes it through Restart
  Manager (automatically when silent); `RestartApplications=no` plus a
  `Check: WizardSilent` [Run] entry relaunches it once after a silent update.
- **Never `[InstallDelete]` `{app}\*`**: the user may have installed into a folder
  that holds other files.

## Signing

- Unsigned installers get the SmartScreen "Windows protected your PC" prompt;
  signing plus download reputation removes it over time (`references/signing.md`).
- Sign the app's `.exe`/`.dll` files **before** ISCC packs them, then sign the
  setup `.exe`. To get a signed uninstaller too, use Inno's `SignTool=` directive
  (`iscc /S...`), so ISCC signs `unins000.exe` while compiling.
- Auto-update: sign the setup `.exe` with EdDSA for WinSparkle
  (`winsparkle-tool sign`), on top of Authenticode. AppFlowy's appcast still uses
  the deprecated DSA signature; don't copy that.

## Auto-update with an installer

- The Windows appcast's enclosure is the setup `.exe`; `sparkle:version` uses the
  same `X.Y.Z.slot` as the file version, so it compares correctly.
- `sparkle:installerArguments="/SILENT"` makes the update install without the
  wizard. There are old reports of WinSparkle ignoring it (winsparkle#201): check
  in the manual update test that the update really runs silently.
- The app must quit when WinSparkle launches the installer (WinSparkle's shutdown
  callback; `auto_updater` handles it). Otherwise Restart Manager closes it.

## winget (later)

Once stable releases exist, submit a manifest to `microsoft/winget-pkgs`
(`wingetcreate`, or a release-time action such as `vedantmgoyal9/winget-releaser`).
Stable only: winget has no pre-release channel.
