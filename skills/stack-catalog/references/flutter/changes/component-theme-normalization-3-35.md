---
id: component-theme-normalization-3-35
tech: flutter
kind: changed
since: 3.35
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/component-theme-normalization-updates
verified_on: 2026-12-07
---
`ThemeData.appBarTheme`, `bottomAppBarTheme`, and `inputDecorationTheme` changed to `*ThemeData` types.
`AppBarTheme.of(context)`, `BottomAppBarTheme.of(context)`, `InputDecorationTheme.of(context)`, and `DatePickerThemeData`/`TimePickerThemeData.inputDecorationTheme` now use `AppBarThemeData`, `BottomAppBarThemeData`, and `InputDecorationThemeData`.
