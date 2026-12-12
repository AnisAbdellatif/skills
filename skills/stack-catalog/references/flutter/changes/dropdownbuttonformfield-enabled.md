---
id: dropdownbuttonformfield-enabled
tech: flutter
kind: added
since: 3.50
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/dropdownbuttonformfield-enabled-parameter
verified_on: 2026-12-07
---
In `package:material_ui` (1.8.0+), `DropdownButtonFormField` adds `enabled` and makes `onChanged` optional (`package:flutter/material.dart` does not).
Note: `enabled: false` disables the field's own autovalidation (`AutovalidateMode.always` errors stay hidden unless using `onChanged: null` without `enabled`).
