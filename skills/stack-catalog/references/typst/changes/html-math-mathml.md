---
id: html-math-mathml
tech: typst
kind: added
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
HTML export renders equations as MathML automatically (semantic, accessible); drop old `show math.equation: html.frame` SVG workarounds unless you need exact browser-independent layout.
`target()` works without the html feature flag. Root `<html>` gets `lang` from `text.lang`; `<img>` always gets width/height.
