---
id: pdf-tagged-accessible
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
PDF export is tagged (accessible) by default; `--pdf-standard ua-1` adds PDF/UA-1 checks (needs alt text, document title). `--no-pdf-tags` disables tagging.
New `pdf.artifact` marks decorative content; `figure.alt` and `math.equation.alt` set alt descriptions; heading bookmarks include numbering.
Experimental `pdf.header-cell`/`data-cell`/`table-summary` need the `a11y-extras` feature. Export rewritten on `krilla`: expect minor output diffs.
