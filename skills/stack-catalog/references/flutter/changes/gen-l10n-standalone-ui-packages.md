---
id: gen-l10n-standalone-ui-packages
tech: flutter
kind: changed
since: 3.50.2
until:
supersedes:
source: https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3502
verified_on: 2026-12-07
---
`gen-l10n` supports standalone `material_ui` and `cupertino_ui` packages instead of emitting `flutter_localizations` and `flutter/widgets.dart` imports.
On 3.47-3.50.1, generated `app_localizations.dart` still imports `flutter_localizations`, which causes `ambiguous_import` alongside `material_ui` unless upgraded to 3.50.2+.
