---
id: scroll-cache-extent
tech: flutter
kind: deprecated
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/scroll-cache-extent
verified_on: 2026-12-07
---
`cacheExtent` and `cacheExtentStyle` on `ListView`, `GridView`, `CustomScrollView`, `Viewport`, and `RenderViewport` are deprecated for `scrollCacheExtent`.
```dart
ListView(scrollCacheExtent: const ScrollCacheExtent.pixels(500.0))
Viewport(scrollCacheExtent: const ScrollCacheExtent.viewport(0.5), slivers: ...)
```
