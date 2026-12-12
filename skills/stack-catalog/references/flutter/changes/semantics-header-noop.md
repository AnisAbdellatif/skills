---
id: semantics-header-noop
tech: flutter
kind: changed
since: 3.47
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/semantics-header-heading-level
verified_on: 2026-12-07
---
`Semantics(header: true)` and `SemanticsProperties(header: true)` are now no-ops on iOS and Android; use `headingLevel: 1` (> 0) for headings.
