---
id: bare-import-static-name
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Breaking: the name bound by a bare import (no `as`, no item list) is determined statically; dynamic imports without `as` (`import "ot" + "her.typ"`) are a hard error.
Use `#import "a" + "b.typ" as m` for computed paths.
