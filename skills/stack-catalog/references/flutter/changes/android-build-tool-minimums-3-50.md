---
id: android-build-tool-minimums-3-50
tech: flutter
kind: changed
since: 3.50
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/android-build-tool-minimum-versions
verified_on: 2026-12-07
---
Flutter 3.50 requires AGP 9.1.1-9.x (AGP 10 fails validation), Gradle 9.3.1+, KGP 2.4.10+ (when `android.builtInKotlin=false`), and Java 17+.
Template defaults are AGP 9.3.1, Gradle 9.5.0, KGP 2.4.20, `compileSdk`/`targetSdk` 36, `minSdk` 24; existing 3.44/3.47 `android/` dirs need manual updates.
