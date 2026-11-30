# Android packaging

Ship **one `.aab` to Play** and **signed APKs on the GitHub release** (a
universal APK, optionally per-ABI APKs). Play requires an AAB and builds the
device APKs itself; GitHub, Obtainium and F-Droid users install APKs. Add Play
(internal → beta track) and F-Droid later. Versions, tracks, promotion, OTA:
`references/mobile.md`.

## Picking a format

| Format | Use it for | Notes |
| --- | --- | --- |
| `.aab` | Play upload only | Not installable by hand; never attach it to the GitHub release. |
| **Universal APK** | Default sideload download | All ABIs, 2-3x the size. Immich `app-release.apk`, Hiddify `-universal`. |
| Per-ABI APKs | Smaller downloads, Obtainium | `arm64-v8a` covers nearly every phone; plus `armeabi-v7a`, `x86_64`. Flutter: `flutter build apk --split-per-abi`. |
| Store-flavoured APK | When the Play build differs | LocalSend ships `-android-google-play.apk`; Bitwarden `-fdroid.apk` without Firebase. |

Rename outputs to `<app>-<version>-android-<abi>.apk` (Flutter writes
`build/app/outputs/flutter-apk/app-<abi>-release.apk` and `app-release.apk`) so
users and Obtainium's APK filter can tell them apart.

## CI recipe (Flutter; plain Gradle: `./gradlew assembleRelease bundleRelease`)

```yml
- uses: actions/setup-java@v6
  with: {distribution: temurin, java-version: 17}
- uses: subosito/flutter-action@v2
  with: {channel: stable, flutter-version: '${{ env.FLUTTER_VERSION }}', cache: true}
- name: Keystore
  env:
    KS_B64: ${{ secrets.ANDROID_KEYSTORE_BASE64 }}   # base64 -w0 release.jks
    STORE_PW: ${{ secrets.ANDROID_STORE_PASSWORD }}
    KEY_PW: ${{ secrets.ANDROID_KEY_PASSWORD }}
    KEY_ALIAS: ${{ secrets.ANDROID_KEY_ALIAS }}
  run: |
    echo "$KS_B64" | base64 -d > "$RUNNER_TEMP/release.jks"
    printf 'storePassword=%s\nkeyPassword=%s\nkeyAlias=%s\nstoreFile=%s\n' \
      "$STORE_PW" "$KEY_PW" "$KEY_ALIAS" "$RUNNER_TEMP/release.jks" > android/key.properties
- run: |
    # Copy after each build: don't rely on one build leaving the other's outputs alone.
    out=build/app/outputs/flutter-apk; mkdir -p dist
    flutter build apk --release --build-name="$VERSION" --build-number="$BUILD"
    cp "$out/app-release.apk" "dist/$APP-$VERSION-android-universal.apk"
    flutter build apk --release --split-per-abi --build-name="$VERSION" --build-number="$BUILD"
    for abi in arm64-v8a armeabi-v7a x86_64; do cp "$out/app-$abi-release.apk" "dist/$APP-$VERSION-android-$abi.apk"; done
    flutter build appbundle --release --build-name="$VERSION" --build-number="$BUILD"
    # The .aab goes to the Play job as its own artifact, not into dist/ (the GitHub release).
- name: Check the signing certificate
  env: {EXPECTED: '${{ vars.ANDROID_CERT_SHA256 }}'}
  run: |
    apksigner=$(find "$ANDROID_HOME/build-tools" -name apksigner | sort -V | tail -1)
    for f in dist/*.apk; do
      "$apksigner" verify --print-certs "$f" | grep -q "SHA-256 digest: $EXPECTED" ||
        { echo "::error::$f is not signed with the release key" >&2; exit 1; }
    done
```

- `android/app/build.gradle(.kts)` reads `key.properties` into
  `signingConfigs.release` (docs.flutter.dev/deployment/android). If it falls
  back to debug signing when the file is missing (handy for PR builds), the
  certificate check above is what stops a debug-signed release.
- The keystore and passwords live in a GitHub environment (`android-signing`)
  restricted to `v*` tags; a dry run builds debug-signed or skips signing.
- `--build-name` may keep the pre-release (`versionName` is free-form); the build
  number comes from `references/versions.md`.

## Signing keys

- **The sideload key is forever.** Android refuses an update signed by another
  certificate, so losing or changing the GitHub/Obtainium key strands every
  user (uninstall = data loss). Generate it once (RSA 2048+, validity past
  22 Oct 2033, which Play requires anyway), back it up offline and in a password
  manager. Rotation (APK Signature Scheme v3, `apksigner rotate`) is a last resort.
- **Play App Signing**: Google holds the app signing key; you sign uploads with an
  *upload key* Google can reset. Unless you enroll your own key as the app signing
  key, Play installs and GitHub APKs have different certificates: users can't
  switch between them without uninstalling. Say so in the README.
- **F-Droid** builds from source and signs with its own key, so the same
  applies, unless it publishes your signed APK after verifying a reproducible
  rebuild (`Binaries:` + `AllowedAPKSigningKeys` in the metadata; f-droid.org
  reproducible-builds docs).

## versionCode with split APKs

`--split-per-abi` sets each APK's versionCode to `abi * 1000 + base` (armeabi-v7a
1, arm64-v8a 2, x86_64 4; Flutter's `FlutterPlugin.kt`); the universal APK and
the AAB keep `base`. Within one ABI the order of releases is preserved, so any
rising base (including the semver encoding) works. Switching from a split APK
to the next version's universal APK looks like a downgrade, so users should stay
on one file type. Only the AAB goes to Play, so these codes never collide there.

## Betas

- GitHub pre-releases of the same app: Obtainium follows them only when the
  user enables "include prereleases" (`includePrereleases` in its GitHub source).
  A beta must have a higher versionCode than the installed stable, and the next
  stable a higher one than the beta (`references/versions.md`).
- Play: a testing track of the same app, or a separate `applicationIdSuffix ".beta"`
  build with its own label, listing and Firebase/OAuth registrations
  (Thunderbird ships `net.thunderbird.android.beta`).

## Play requirements (dated; re-check yearly)

- Target SDK: since 31 Aug 2026 updates must target Android 16 (API 36),
  extensions to 1 Nov 2026 (developer.android.com/google/play/requirements/target-sdk).
- 16 KB page size: apps with native `.so` targeting Android 15+ must support
  16 KB pages (new apps since 1 Nov 2025, updates by 1 Feb 2027). NDK r28+ and
  AGP 8.5.1+ align by default; update plugins with native code. Check with
  `zipalign -v -c -P 16 4 app.apk` (build-tools 35+).
- Self-updaters: Play forbids `REQUEST_INSTALL_PACKAGES` for self-updates, so an
  in-app "download the new APK" updater goes in a non-Play flavour only.
- Upload: `r0adkll/upload-google-play@v1` (`serviceAccountJsonPlainText`,
  `packageName`, `releaseFiles`, `track`, `status`, `userFraction`) or fastlane
  `supply`, with the service-account JSON in a `play` environment.

## Traps

- A base64 secret with line breaks or a password with a trailing newline gives
  "Keystore was tampered with, or password was incorrect".
- Old AGP/NDK or unaligned plugin `.so` files fail Play's 16 KB check at upload.
- Different signatures between Play, F-Droid and GitHub mean an uninstall to switch.
- Publish `SHA256SUMS` like other platforms; Bitwarden ships `*.apk-sha256.txt`.
