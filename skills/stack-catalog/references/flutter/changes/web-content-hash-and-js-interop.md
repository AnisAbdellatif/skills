---
id: web-content-hash-and-js-interop
tech: flutter
kind: added
since: 3.50
until: 
supersedes: 
source: https://flutter.dev/blog/whats-new-in-flutter-3-50
verified_on: 2026-12-07
---
`flutter build web --web-content-hash` hashes JS/Wasm/assets and emits `precache_manifest.json`; `--no-deprecated-js-interop` fails builds using legacy `dart:html`/`dart:js`/`package:js`.
