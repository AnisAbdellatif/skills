---
id: hotfix-3-50-2-runtime-and-dart
tech: flutter
kind: changed
since: 3.50.2
until:
supersedes:
source: https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3502
verified_on: 2026-12-07
---
Flutter 3.50.2 bumps bundled Dart to 3.14.2 and fixes runtime/tooling crashes across Windows, Linux, iOS, and Web tests.
Includes fixes for Windows IO/raster GPU crash, Linux rendering lockups, iOS post-shutdown channel crash, and `flutter test --platform=chrome` re-downloading assets per suite.
