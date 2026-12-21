# Vendored engine

`template.html`, `build.py`, `check_book.py`, `example-book/` and `../references/engine-*.md` come from
https://github.com/atharva557/teach-me-everything (commit 860e704, MIT, see `LICENSE-teach-me-everything`).

Local change: `build.py` finds `template.html` next to itself. Nothing else is modified.

Audit notes (read, not run):
- The built HTML loads KaTeX from cdn.jsdelivr.net unless `build.py --offline <katex dist>` is given.
- `template.html` evaluates `calc`/`plot` expressions with `new Function` (restricted math scope). Only build books whose content you wrote or reviewed.
