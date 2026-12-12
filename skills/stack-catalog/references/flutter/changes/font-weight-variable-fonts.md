---
id: font-weight-variable-fonts
tech: flutter
kind: changed
since: 3.41
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/font-weight-variation
verified_on: 2026-12-07
---
`FontWeight` now also sets the `wght` axis on variable fonts (arbitrary values 1-1000); `FontWeight.index` is deprecated for `FontWeight.value`.
Remove redundant `FontVariation('wght', ...)` or set `fontWeight: FontWeight.normal` if variable font weight shifts unexpectedly.
