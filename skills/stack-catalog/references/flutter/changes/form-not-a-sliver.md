---
id: form-not-a-sliver
tech: flutter
kind: changed
since: 3.35
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/form-semantics
verified_on: 2026-12-07
---
`Form` now inserts a `Semantics` widget and can no longer wrap a sliver directly inside `CustomScrollView`.
Move `Form` outside `CustomScrollView` (wrapping the scroll view) or inside a `SliverToBoxAdapter`.
