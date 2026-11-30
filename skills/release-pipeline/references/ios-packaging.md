# iOS packaging

Betas go to **TestFlight**, stables through App Store review, and the GitHub
release carries **no iOS asset**: an IPA only runs when signed for the device,
so a public one is useless to normal users (Signal-iOS, Element X, Nextcloud,
Firefox iOS releases have no assets; Immich, LocalSend, Bitwarden ship only
Android/desktop files). Versions, tracks, promotion, OTA: `references/mobile.md`.

Only apps whose audience is sideloaders (AltStore, SideStore, Delta, Feather,
LiveContainer) attach an unsigned `.ipa` (`CODE_SIGNING_ALLOWED=NO`, zip
`Payload/App.app`, name it `<app>-<version>-ios-unsigned.ipa`); it lacks
entitlements such as push.

## Signing in CI

| Approach | Use when |
| --- | --- |
| **Automatic signing with an App Store Connect API key**: `xcodebuild -allowProvisioningUpdates -authenticationKeyPath ... -authenticationKeyID ... -authenticationKeyIssuerID ...` | Default for small teams: no certificate or profile files to manage. Key role: App Manager or Admin. |
| fastlane `match` | Several apps or developers sharing certificates. |
| `.p12` + `.mobileprovision` into a temp keychain | Manual profiles; same keychain steps as macOS in `references/signing.md`. |

The `.p8` key downloads once; keep it, its key id and issuer id in a
`testflight` GitHub environment.

## Build and upload

```yml
runs-on: macos-26
environment: testflight
env:
  ASC_KEY_ID: ${{ vars.ASC_KEY_ID }}
  ASC_ISSUER_ID: ${{ vars.ASC_ISSUER_ID }}
steps:
  - uses: actions/checkout@v7
  - run: sudo xcode-select -s /Applications/Xcode_26.6.app   # ADAPT: pin a version listed in runner-images
  - name: API key
    env: {ASC_KEY_P8: '${{ secrets.ASC_KEY_P8 }}'}
    run: |
      mkdir -p ~/.appstoreconnect/private_keys
      printf '%s\n' "$ASC_KEY_P8" > ~/.appstoreconnect/private_keys/"AuthKey_$ASC_KEY_ID.p8"
  - name: Archive, export, upload
    run: |
      auth=(-allowProvisioningUpdates
        -authenticationKeyPath ~/.appstoreconnect/private_keys/"AuthKey_$ASC_KEY_ID.p8"
        -authenticationKeyID "$ASC_KEY_ID" -authenticationKeyIssuerID "$ASC_ISSUER_ID")
      xcodebuild archive -workspace App.xcworkspace -scheme App -configuration Release \
        -destination 'generic/platform=iOS' -archivePath build/App.xcarchive \
        MARKETING_VERSION="${VERSION%%-*}" CURRENT_PROJECT_VERSION="$BUILD" "${auth[@]}"
      xcodebuild -exportArchive -archivePath build/App.xcarchive -exportPath build/ipa \
        -exportOptionsPlist packaging/ios/ExportOptions.plist "${auth[@]}"
      xcrun altool --upload-app --type ios -f build/ipa/*.ipa --apiKey "$ASC_KEY_ID" --apiIssuer "$ASC_ISSUER_ID"
```
- `VERSION` and `BUILD` come from the plan job; the marketing version drops the
  pre-release part (`references/versions.md`).
- `templates/ios/ExportOptions.plist`: `method` `app-store-connect`,
  `signingStyle` `automatic`, and `manageAppVersionAndBuildNumber` **false**:
  it defaults to YES, letting Xcode change the build number on upload.
  `destination` `upload` makes `-exportArchive` upload itself, replacing altool.
- Flutter: `flutter build ipa --release --build-name="${VERSION%%-*}"
  --build-number="$BUILD" --export-options-plist=packaging/ios/ExportOptions.plist`
  → `build/ios/ipa/*.ipa`, then the same `altool` line (docs.flutter.dev/deployment/ios).
  Flutter isn't preinstalled on the runners.
- `altool --upload-app` is still supported for uploads (Apple "Upload builds" page);
  only altool *notarization* was retired. `notarytool` is for macOS, not iOS.
  fastlane `pilot` wraps the same upload and adds changelogs and tester groups.
- Dry run: archive and export without uploading, or `xcrun altool --validate-app`.

## Rules and traps

- **Xcode version gates uploads**: Apple requires a recent SDK (currently Xcode
  26+) and raises it yearly. Runner images default to different Xcodes; always
  `xcode-select` a pinned one that the runner-images README lists.
- **Build number**: must rise for each upload of a marketing version, and an
  uploaded one is burned even if processing fails (`references/versions.md`).
- **Export compliance**: set `ITSAppUsesNonExemptEncryption` to `NO` in
  Info.plist if the app uses only HTTPS/OS crypto; otherwise every build waits in
  "Missing Compliance" and external testing is blocked.
- **TestFlight**: internal testers (App Store Connect users) get builds without
  review; external testers and public links need Beta App Review. Builds expire
  after 90 days. Upload success isn't availability: processing takes minutes.
- macOS runner minutes are billed at a premium on private repos: run iOS jobs on
  tags and dispatches only.

## EU alternative distribution

Web distribution and alternative marketplaces (EU, DMA) need the App Store
Connect account to meet Apple's eligibility rules (e.g. two years in the program
plus an app with over a million first annual installs, for web distribution;
developer.apple.com/support/web-distribution-eu). Small projects don't qualify; skip.
