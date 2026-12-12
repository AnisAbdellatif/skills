---
id: reorderable-on-reorder-item
tech: flutter
kind: deprecated
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/deprecate-onreorder-callback
verified_on: 2026-12-07
---
`onReorder` on `ReorderableListView`, `ReorderableList`, and `SliverReorderableList` is deprecated in favor of `onReorderItem`.
`onReorderItem` adjusts `newIndex` automatically when `oldIndex < newIndex` (remove manual `if (oldIndex < newIndex) newIndex -= 1;`).
