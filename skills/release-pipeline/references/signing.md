# Code signing in CI

Secrets go in a dedicated GitHub environment (e.g. `macos-signing`,
`windows-signing`) restricted to `v*` tags; dry runs on branches then build
unsigned, so make signing steps skip when the secrets are absent rather than
fail.

## macOS: Developer ID + notarization

Needs a paid Apple Developer account, a "Developer ID Application" certificate
(`.p12` + password) and an App Store Connect API key (`.p8`, key ID, issuer ID).

1. Create a temporary keychain, import the `.p12`, allow codesign to use it:
   `security create-keychain`, `security import ... -T /usr/bin/codesign`,
   `security set-key-partition-list -S apple-tool:,apple: -k <pw> <keychain>`,
   add it to the search list.
2. Sign inside-out with the hardened runtime (`codesign -f -s "Developer ID
   Application: ..." -o runtime --timestamp`): nested helpers first (for Sparkle:
   `Downloader.xpc`, `Installer.xpc`, `Autoupdate`, `Updater.app`, then
   `Sparkle.framework`), then other frameworks/dylibs, then the app with its
   entitlements. `--deep` is not a substitute.
3. Notarize: `xcrun notarytool store-credentials <profile> --key <p8> --key-id
   <id> --issuer <issuer>`, then `xcrun notarytool submit <zip|dmg> --keychain-profile
   <profile> --wait --output-format json` and fail unless `status` is
   `Accepted`; don't trust the exit code alone (scripts report exit 0 on
   `Invalid`; Apple's docs are silent). On failure, `notarytool log <id>`
   says which binary.
4. `xcrun stapler staple` the `.app` and the `.dmg`, `xcrun stapler validate`
   them, then zip with `ditto -c -k --keepParent`.
5. Check: `spctl -a -vvv -t install <app>`, `codesign --verify --deep --strict`.

Gotchas:
- App sandbox and entitlements must match what the app needs at runtime;
  keychain access groups need a team-signed build (see the stack reference).
- Sparkle delta updates fail if code-signing extended attributes sit outside
  the bundle's proper locations; sign before archiving, archive with `ditto`.

## Windows

Signing does not remove SmartScreen warnings at first; reputation accrues per
file hash as downloads accumulate. Options:
- **SignPath Foundation**: free for open source. Requires an OSI license (no
  commercial dual-licensing), an already-released project, and signing only
  artifacts built by CI from the public repo.
- **Azure Artifact Signing** (formerly Trusted Signing): paid Azure
  subscription (free/trial refused), roughly $10/month for the basic tier,
  identity validation renewed periodically; availability for individual
  developers is limited by country. Signs from Actions with Microsoft's action.
- A traditional OV/EV certificate now requires a hardware token or cloud HSM,
  awkward in CI.

Sign inside-out: every exe/dll first, then build the installer from the signed
files, then sign the installer (`signtool sign /fd sha256 /tr <timestamp-url> /td sha256`).
Signing only the installer leaves the installed app unsigned.

## Linux

No OS-level signing. Ship `SHA256SUMS`, optionally GPG-sign it, and add build
provenance (`actions/attest`). Flathub and distro repos sign for you.
