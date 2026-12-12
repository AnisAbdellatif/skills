---
id: uiscene-lifecycle-adoption
tech: flutter
kind: changed
since: 3.38
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/uiscenedelegate
verified_on: 2026-12-07
---
iOS 27 / Xcode 27 mandates `UIScene` lifecycle; unmodified `AppDelegate` is auto-migrated starting in Flutter 3.41.
Apps with custom `AppDelegate` or plugins handling UI lifecycle events must manually migrate to `UISceneDelegate` or fail to launch on iOS 27.
