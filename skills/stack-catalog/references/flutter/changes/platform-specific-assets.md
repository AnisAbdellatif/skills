---
id: platform-specific-assets
tech: flutter
kind: added
since: 3.41
until: 
supersedes: 
source: https://flutter.dev/blog/whats-new-in-flutter-3-41
verified_on: 2026-12-07
---
`pubspec.yaml` asset entries accept `platforms: [...]` (and `flavors: [...]` in 3.47) to bundle assets only for target platforms.
```yaml
flutter:
  assets:
    - path: assets/web_worker.js
      platforms: [web]
```
