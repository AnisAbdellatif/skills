---
id: merged-threads-macos-windows
tech: flutter
kind: changed
since: 3.35
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/macos-windows-merged-threads
verified_on: 2026-12-07
---
UI and platform threads are merged by default on macOS and Windows (matching iOS/Android from 3.29), enabling direct FFI on the platform thread.
