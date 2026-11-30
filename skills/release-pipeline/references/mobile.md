# Mobile apps (iOS, Android; native, Flutter, React Native/Expo)

Building, signing and uploading: `references/android-packaging.md`,
`references/ios-packaging.md`. This file covers versions, channels and rollout.

Stores change the model in three ways: the version formats are restricted, a
build number is burned once uploaded, and beta → production can (and should)
promote the same binary instead of rebuilding.

## Versions

- Marketing version: iOS `CFBundleShortVersionString` is digits and dots only,
  so strip `-beta.N` (`1.2.0`); Android `versionName` may keep it.
- Build number: one integer for both platforms (`versionCode`,
  `CFBundleVersion`), rising across all tracks and branches. Derive it from the
  tag (`references/versions.md`, encode semver) and write it into every manifest;
  `check-version.sh` verifies it. Max `versionCode` is 2,100,000,000.
- A number that reached a store is burned even if the release failed: fix forward
  with a higher one.

## Channels

Pick one per app:
- **Store tracks**: TestFlight (internal group, then external group, 90-day
  build expiry) and Play tracks (internal, closed, open, production). Beta =
  the beta track of the same app.
- **Separate app id** (`com.example.app.beta`, Thunderbird, Firefox Beta):
  installs side by side, opt in by installing it. Needs its own store listing.

## Promote, don't rebuild

- Production should ship the binary that was tested: Play `track_promote_to`
  (fastlane `supply`, Bitwarden) and, on iOS, submitting the existing TestFlight
  build for review.
- With a dev/main tag model: the stable tag `vX.Y.Z` promotes the build of the
  last beta tag when its commit differs only by the version bump, and the
  release notes record which beta tag supplied it. Rebuild only if no beta
  shipped that code. Note the marketing version baked into the promoted binary
  is the beta's stripped `X.Y.Z`, which is why the strip matters.

## Rollout and recovery

- Production uses a staged rollout (Play percentage, App Store phased release).
  Halting is not rolling back: a hotfix needs a higher build number.
- App Store review takes time; plan betas accordingly.

## OTA updates (Expo EAS Update and similar)

- An OTA push is a publish: give it the same plan-job gating as a store upload.
- Builds bind to a channel, a channel points at a branch (`eas channel:edit`).
- `runtimeVersion` with the `fingerprint` policy keeps JS updates off binaries
  with incompatible native code (`appVersion` policy fails if a bump is forgotten).
- Recovery: `eas update:rollback` (republish an older update or the embedded
  one), `eas channel:pause` to stop delivery.

## CI

- fastlane lanes per destination (`pilot` for TestFlight, `supply` for Play,
  `match` for iOS certificates); App Store Connect API key (`.p8`, key id,
  issuer) and the Play service-account JSON live in per-destination GitHub
  environments.
- `workflow_dispatch` on a branch builds and signs but never uploads (Immich
  deploys only in the `production` environment).
- Watch certificate and provisioning-profile expiry; an expired one fails the
  release, not CI.

## Sideloading

GitHub Release APKs (Obtainium) and F-Droid: mark betas as GitHub pre-releases.
F-Droid's reproducible builds want release APKs built from a clean tree at the
tag commit, with AGP's `vcsInfo` (git revision in the APK) left on; turn it
off (`vcsInfo { include false }`) only if you can't build from a clean tag.
