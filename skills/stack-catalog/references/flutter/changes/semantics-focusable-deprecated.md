---
id: semantics-focusable-deprecated
tech: flutter
kind: deprecated
since: 3.38
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/deprecate-focusable
verified_on: 2026-12-07
---
`SemanticsProperties.focusable` and `SemanticsConfiguration.isFocusable` are deprecated in favor of nullable `focused` / `isFocused`.
Setting `focused`/`isFocused` to `true` or `false` enables focusability; `null` disables it.
