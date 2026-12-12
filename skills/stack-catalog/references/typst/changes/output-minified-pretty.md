---
id: output-minified-pretty
tech: typst
kind: changed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
HTML, SVG and PDF output is minified by default; add `--pretty` to `typst compile` (or the web-app checkbox) for readable output. SVG classes `typst-frame/doc/group/shape/text` are gone.
Dependent text-diff tests of generated HTML/SVG/PDF will break; pass `--pretty`.
