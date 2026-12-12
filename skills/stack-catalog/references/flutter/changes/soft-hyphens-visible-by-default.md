---
id: soft-hyphens-visible-by-default
tech: flutter
kind: changed
since: 3.50
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/soft-hyphen-rendering
verified_on: 2026-12-07
---
Native platforms draw visible hyphens at soft hyphen (`\u00AD`) line breaks (`Hyphens.manual` default); `TextStyle.getParagraphStyle` adds `Hyphens? hyphens`.
Pass `hyphens: Hyphens.hidden` on `Text`/`RichText`/`TextPainter` to keep old invisible breaks; subclasses overriding `getParagraphStyle` must add `Hyphens? hyphens`.
