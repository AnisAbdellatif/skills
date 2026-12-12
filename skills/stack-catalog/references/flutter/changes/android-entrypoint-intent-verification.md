---
id: android-entrypoint-intent-verification
tech: flutter
kind: changed
since: 3.50
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/stricter-android-entrypoint-intent-verification
verified_on: 2026-12-07
---
`FlutterActivity` and `FlutterFragmentActivity` verify `Intent` senders in release mode before reading entrypoint/route/cached-engine extras.
External `Intent` extras (`EXTRA_INITIAL_ROUTE`, `EXTRA_DART_ENTRYPOINT`, `EXTRA_CACHED_ENGINE_ID`, etc.) are ignored unless verified from the app itself.
