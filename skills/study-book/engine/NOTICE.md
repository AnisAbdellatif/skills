# Vendored engine

`template.html`, `build.py`, `check_book.py`, `example-book/`, `../references/engine-*.md` and `../references/subjects.md` come from
https://github.com/atharva557/teach-me-everything (commit 860e704, MIT, see `LICENSE-teach-me-everything`). `../references/intake.md` is adapted from its `intake.md`.

Ours: `looks.css` (all looks except the base tokens), `modes.js` (looks, icons, study modes, the switch for quizzes, search, save as PDF, backup, shortcuts), `translate.py` and `lang/` (languages), `test_looks.py`, `test_build.py`.

Local changes, for re-syncing:
- `build.py`: finds its files next to itself, inlines `looks.css` and `modes.js` into the template, knows six looks; asks for ELI5 text only when the book offers that level; `--offline` books load no web fonts; `meta.id` is required; a rebuild that would lose progress or offline use needs `--force`; puts the translations into the page (`#lang-data`) and stops when one is missing or damaged; option letters, "all of the above" and hand-written numbers are also recognised in German, French, Spanish and Arabic.
- `check_book.py`: `--browser PATH`; also opens the PDF page and switches quizzes off; also tries every look and study mode, measures text contrast in every look, light and dark, reports arrows of the chapter map or a graph that run through a box, and saves the PDF to report pages that end with a title or a scrap of text; checks every language of the book and lists texts that stayed the same; its parts run side by side.
- `template.html`: every text goes through `T('English text {0}', value)`, or `N('…')` in tables read before the language is known. A new or changed text must be added to every file in `lang/` (`test_build.py` compares them). Language menu in the top bar; right-to-left pages (CSS uses logical properties: `margin-inline-start`, not `margin-left`); typed numbers are read with a decimal comma, thousands separators and units; a saved test that no longer fits the book is removed; two placeholders (`/*__LOOKS_CSS__*/`, `/*__MODES_JS__*/`) replace its look CSS and `LOOKS`; the duplicated `prefers-color-scheme` blocks are gone because JS always sets `data-theme`; every block has an anchor id; a link inside the open chapter scrolls instead of rebuilding it; chapter outline in the contents; icons instead of emoji; search button; printing always uses the light theme; small drawings are not enlarged past 1.3 times their size; `http` code is not coloured as a program; darker string and number colours; the chapter map shows only direct steps, runs top to bottom when it fits and leads long arrows around the boxes; a chapter names its direct neighbours and folds the other links; links in tables are short on a phone; the practice quiz has All and None; bars and trees scroll instead of overlapping; graph names fit their node and graph edges bend around other nodes.
- `subjects.md`: one file name.

Audit notes:
- A default build loads KaTeX from cdn.jsdelivr.net and fonts from fonts.googleapis.com. `build.py --offline <katex dist>` makes neither request; text then uses system fonts.
- `template.html` evaluates `calc`/`plot` expressions with `new Function` (restricted math scope). Only build books whose content you wrote or reviewed.
- Listen uses the browser's own speech voices; some browsers run those voices online.
