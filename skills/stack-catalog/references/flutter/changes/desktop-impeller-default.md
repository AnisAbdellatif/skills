---
id: desktop-impeller-default
tech: flutter
kind: changed
since: 3.47
until: 
supersedes: 
source: https://flutter.dev/blog/whats-new-in-flutter-3-47
verified_on: 2026-12-07
---
Impeller is the default renderer on macOS, Windows, and Linux; Wide Gamut Color is enabled by default on macOS.
Temporary opt-out: `FLTEnableImpeller=false` (`Info.plist`), `project.set_impeller_switch(Disabled)` (Windows), `fl_dart_project_set_enable_impeller(..., FALSE)` (Linux).
