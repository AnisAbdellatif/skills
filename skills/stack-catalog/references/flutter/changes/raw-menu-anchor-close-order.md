---
id: raw-menu-anchor-close-order
tech: flutter
kind: changed
since: 3.44
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/raw-menu-anchor-close-order
verified_on: 2026-12-07
---
Closing a `RawMenuAnchor` now calls `onCloseRequested` top-down and `onClose` bottom-up for open descendants, skipping already-closed anchors.
