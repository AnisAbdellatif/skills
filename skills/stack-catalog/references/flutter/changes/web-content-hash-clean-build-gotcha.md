---
id: web-content-hash-clean-build-gotcha
tech: flutter
kind: gotcha
since: 3.50
until: 3.50.1
supersedes:
source: https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3501
verified_on: 2026-12-07
---
On Flutter 3.50.0, running `flutter build web` without `--web-content-hash` after a `--web-content-hash` build deletes `build/web/index.html`.
Fixed in 3.50.1; on 3.50.0, delete `build/web` or run `flutter clean` before switching flags.
