---
id: web-viewport-fit-cover-safe-area
tech: flutter
kind: changed
since: 3.50
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/viewport-fit-cover-safe-area
verified_on: 2026-12-07
---
Flutter web honors `viewport-fit=cover` in `web/index.html` instead of stripping it, populating `FlutterView.viewPadding`, `MediaQuery.paddingOf`, and `SafeArea` from CSS `env(safe-area-inset-*)`.
