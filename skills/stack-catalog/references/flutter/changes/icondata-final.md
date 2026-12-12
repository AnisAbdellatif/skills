---
id: icondata-final
tech: flutter
kind: changed
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/icondata-class-marked-final
verified_on: 2026-12-07
---
`IconData` is now marked `final`, so classes can no longer `extend` or `implement` `IconData` (use composition or `const IconData(...)` instances).
