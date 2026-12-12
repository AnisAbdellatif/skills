---
id: material-ui-cupertino-ui-packages
tech: flutter
kind: added
since: 3.47
until: 3.50
supersedes: 
source: https://flutter.dev/blog/whats-new-in-flutter-3-47
verified_on: 2026-12-07
---
Standalone `package:material_ui` and `package:cupertino_ui` 1.0 launched opt-in on pub.dev, unbundling Material/Cupertino and `flutter_localizations` delegates.
Migrate imports with `dart fix --apply --code=migrate_design_widgets`; use `MaterialUiCompatibilityBridge` if dependencies still import SDK Material.
