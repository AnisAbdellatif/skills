---
id: cupertino-page-transitions-moved
tech: flutter
kind: changed
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/decouple-page-transition-builders
verified_on: 2026-12-07
---
`CupertinoPageTransitionsBuilder` moved from Material (`material_ui`) to Cupertino (`package:cupertino_ui/cupertino_ui.dart`).
Import `package:cupertino_ui/cupertino_ui.dart` (or `package:flutter/cupertino.dart` before 3.50) when referencing it in `PageTransitionsTheme`.
