---
id: scripting-additions-0-15
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
New: `dict.map/filter` and `arguments.map/filter`, named args by field access (`args.name`), `range(inclusive: true)`, `int(s, base: 16)`, `int.min/int.max`, `calc.asinh/acosh/atanh/erf`, `datetime.today(offset: duration)`, `xml` namespaces.
`panic("msg")` prints strings as-is (no repr). Minor breaking: `array/str.slice` errors if both `end` and `count` given; `str(x, base: 10)` rejected for non-integers.
Verified: `range(3, inclusive: true)`, `int("ff", base: 16)`, `text(variations:)` compile.
