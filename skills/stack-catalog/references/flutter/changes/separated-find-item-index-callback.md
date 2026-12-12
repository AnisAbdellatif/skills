---
id: separated-find-item-index-callback
tech: flutter
kind: deprecated
since: 3.41
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/separated-builder-find-child-index-callback
verified_on: 2026-12-07
---
`findChildIndexCallback` on `ListView.separated` and `SliverList.separated` is deprecated in favor of `findItemIndexCallback`.
`findItemIndexCallback` uses item indices directly (remove the `* 2` separator offset workaround); passing both throws an assertion.
