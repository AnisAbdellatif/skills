---
id: flutter-material-cupertino-deprecated
tech: flutter
kind: deprecated
since: 3.50
until: 
supersedes: material-ui-cupertino-ui-packages
source: https://docs.flutter.dev/release/breaking-changes/material-ui-and-cupertino-ui
verified_on: 2026-12-07
---
`package:flutter/material.dart`, `package:flutter/cupertino.dart`, and their `flutter_localizations` delegates are deprecated; new projects default to `package:material_ui`.
Run `dart fix --apply --code=migrate_design_widgets` (and `flutter pub add material_ui cupertino_ui` if needed).
Avoid `ambiguous_import` by removing `flutter_localizations` or using `show GlobalWidgetsLocalizations`; `GlobalMaterialLocalizations.delegates` bundles Cupertino/Widgets.
Wrap `MaterialApp.builder` in `MaterialUiCompatibilityBridge` when third-party deps still use SDK Material.
