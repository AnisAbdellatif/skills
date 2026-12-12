---
id: android-built-in-kotlin
tech: flutter
kind: changed
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/migrate-to-built-in-kotlin
verified_on: 2026-12-07
---
AGP 9+ uses built-in Kotlin (`android.builtInKotlin=true` in 3.47+); apps and plugins applying legacy `kotlin-android` (KGP) must migrate off it.
Temporary workaround `android.builtInKotlin=false` keeps KGP building, while migrated plugins must constrain `flutter: ">=3.44.0"`.
