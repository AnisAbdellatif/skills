---
id: android-17-large-screen-orientation
tech: flutter
kind: changed
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/android-large-screens-restrictions-ignored
verified_on: 2026-12-07
---
Apps targeting Android 17+ ignore orientation, resizability, and aspect-ratio locks (`SystemChrome.setPreferredOrientations`) on displays >= 600dp wide.
