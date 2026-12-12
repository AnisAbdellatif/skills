---
id: list-tile-colored-ancestor-error
tech: flutter
kind: gotcha
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/list-tile-color-warning
verified_on: 2026-12-07
---
`ListTile` throws a debug assertion if an opaque colored widget (`Container`/`ColoredBox` with `color`) sits between it and its nearest `Material` ancestor.
Remove the intermediate background color or wrap the `ListTile` in its own `Material` widget.
