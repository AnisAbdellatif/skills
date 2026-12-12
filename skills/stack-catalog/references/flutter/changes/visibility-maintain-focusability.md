---
id: visibility-maintain-focusability
tech: flutter
kind: changed
since: 3.35
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/visibility-maintainfocusability
verified_on: 2026-12-07
---
`Visibility(maintainState: true)` is no longer focusable by default when hidden (fixes `IndexedStack` focus leaks).
Pass `maintainFocusability: true` alongside `maintainState: true` to keep hidden descendants keyboard-focusable.
