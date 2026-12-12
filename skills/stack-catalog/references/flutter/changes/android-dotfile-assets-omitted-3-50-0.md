---
id: android-dotfile-assets-omitted-3-50-0
tech: flutter
kind: gotcha
since: 3.50
until: 3.50.1
supersedes:
source: https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3501
verified_on: 2026-12-07
---
Android builds on Flutter 3.50.0 silently omit assets starting with `.` (such as `.env`) or inside `_` folders from APKs/AABs.
Upgrade to 3.50.1+ if the app bundles dotfile or underscore-prefixed assets on Android.
