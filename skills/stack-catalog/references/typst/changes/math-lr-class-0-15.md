---
id: math-lr-class-0-15
tech: typst
kind: changed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
Minor breaking math: `class(..)` applies to its direct body only (not recursive); more delimiter symbols (e.g. `chevron.l`) are callable producing `lr`; `lr(size: ..)` resolves relative to inner content height (not delimiters); stretching is relative to the base glyph.
Also: cramped styles match TeX/MathML Core, fraction/root lines respect `text.stroke`, `cancel` uses font-relative units.
