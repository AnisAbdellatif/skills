---
id: radio-group-redesign
tech: flutter
kind: deprecated
since: 3.35
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/radio-api-redesign
verified_on: 2026-12-07
---
`Radio`, `CupertinoRadio`, and `RadioListTile` `groupValue`/`onChanged` are deprecated for `RadioGroup<T>`.
Wrap radios in `RadioGroup<T>(groupValue:, onChanged:, child: ...)`; individual `Radio(value:)` drops `groupValue`/`onChanged`.
Disable one item with `Radio(value: x, enabled: false)` instead of `onChanged: null`.
