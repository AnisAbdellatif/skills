---
id: plugin-function-module
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Breaking: `plugin` is now a function returning a module of normal Typst functions, replacing the old plugin type.
`#let p = plugin("hello.wasm")` then `#p.greet(..)` (import syntax also works). Plugins now run multi-threaded automatically.
New `plugin.transition` lets plugins do impure initialization without breaking purity guarantees.
