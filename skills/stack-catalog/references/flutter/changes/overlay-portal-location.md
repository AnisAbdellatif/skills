---
id: overlay-portal-location
tech: flutter
kind: deprecated
since: 3.38
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/deprecate-overlay-portal-targets-root
verified_on: 2026-12-07
---
`OverlayPortal.targetsRootOverlay` is deprecated for `OverlayPortal(overlayLocation: OverlayChildLocation.rootOverlay)`; `Overlay.of` respects `LookupBoundary`.
If `Overlay.of`/`Overlay.maybeOf` must cross a `LookupBoundary`, use `context.findAncestorStateOfType<OverlayState>()`.
