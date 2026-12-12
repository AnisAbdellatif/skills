---
id: android-release-flags-restricted
tech: flutter
kind: changed
since: 3.50
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/restrict-android-engine-flags-release-mode
verified_on: 2026-12-07
---
Android release builds ignore engine flags (`--dart-flags`, `--route`, etc.) in `Intent` extras and reject runtime flags with `--use-application-binary`.
Use profile mode or a fresh build to test custom engine flags.
