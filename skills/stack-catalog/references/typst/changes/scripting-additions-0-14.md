---
id: scripting-additions-0-14
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
`in` works on modules (`"x" in mod`); `default:` param on `array.first/last/join`, `str.first/last`; `array.sorted(by: cmp)`; `str.normalize`; `direction.from/to/sign`.
`toml(..)` returns a dictionary. 0.14.1 made sorting stricter: `array.sorted` errors if elements are not comparable (0.14.2 added a hint).
