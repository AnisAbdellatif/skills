---
id: font-covers
tech: typst
kind: added
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Which charset a font family covers can be configured: `#set text(font: (( name: "Inria Serif", covers: "latin-in-cjk"), "Noto Serif CJK SC"))` (dict shape compiles on 0.15.1).
Not a replacement for fallback lists; use to restrict e.g. Latin glyphs in CJK text.
