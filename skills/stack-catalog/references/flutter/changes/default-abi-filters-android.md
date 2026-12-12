---
id: default-abi-filters-android
tech: flutter
kind: changed
since: 3.35
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/default-abi-filters-android
verified_on: 2026-12-07
---
Flutter Gradle Plugin sets default `abiFilters` (`armeabi-v7a`, `arm64-v8a`, `x86_64`) for release Android builds.
Configure custom `abiFilters` in `defaultConfig` (after `abiFilters.clear()`), use `--splits-per-abi`, or pass `-Pdisable-abi-filtering=true` for `buildTypes`/`productFlavors` filters.
