---
name: study-book
description: Turn any topic or study material (PDFs, notes, slides, past papers) into a verified, interactive study book (one HTML file, offline if asked, in any language or several) and optionally tutor from it across sessions. Use when the user says "teach me X", "make a study guide/book/course/flashcards/quiz from this", "help me prepare for an exam", "update/rebuild my study book", "translate my study book", or wants to learn something with checks, spaced review and progress that survives between sessions.
---

# study-book

Merged from ten public study/teach skills (see `references/provenance.md`). Rendering engine vendored from teach-me-everything (MIT, `engine/NOTICE.md`).

Book = **content JSON + engine**. Never hand-write the HTML. Schema: `references/engine-content-schema.md`; interactives: `references/engine-widgets.md`; teaching method: `references/pedagogy.md`; what good examples and traps look like per subject: `references/subjects.md`; state files: `references/state.md`.

Commands below are relative to this skill's folder: replace `<skill>` with its path. `<dir>` is the book's folder.

## Book already exists? Update it, do not start over
`<dir>/book.json` exists: run `coverage` (step 7). If it fails or there is no `index.html`, the book is unfinished: continue the workflow at the first missing step. Otherwise skip the workflow and do only what the change needs. The sources were read once; their facts are in the topics and in `.study/notes/`, the choices made at intake in `.study/intake.md`: do not ask again.
- **Skill updated, or another look or feature switch:** step 8 only. If the new build reports errors, fix the named JSON fields. Say what the reader will notice, or that nothing changed.
- **More or better text** (ELI5, cards, questions, examples, a rewritten topic): write it from the topic's JSON and the notes, then steps 6-8 for what changed. Open a source only for a fact missing from both, only at that section, and add it to the notes. In step 6, a fact that comes from the topic or the notes was checked before; check only new facts and new calculations.
- **New or changed source:** read only what is new, update its notes, `coverage.json` and its entry in `book.json` (year, note). Change every topic that cites it (`grep -l '\[^<source id>' <dir>/topics/*.json`; the coverage map names only the main one), and search all topics for the terms concerned: answers and cards often repeat a fact without citing it. Then steps 6-8.
- **Another language, or a changed text in a book that has several:** "Languages" below, then step 8.
- **No notes yet** (older books): start the file with the part you read now and say so in its first line; do not read the rest for it.
- **Only the HTML is left:** it holds everything. Save the JSON in `<script id="book-data">` as `<dir>/book.json` and each script that starts with `/* name.js */` as `<dir>/widgets/name.js`; then `init`, and `python3 <skill>/engine/translate.py recover <html> <dir>` for its other languages. Only notes, coverage map and tutor state are gone: such a book is finished, skip `coverage`.

Edit the JSON itself. Never rerun a script that once generated it: that undoes later edits.

Put the result where the reader has it now: same file, or the same artifact link. Their progress hangs on `meta.id`, topic ids and the position of cards and questions: keep the ids, add new ones at the end. The build refuses anything else; `--force` only when nobody has studied the book yet or the user agrees to lose that progress.

## Workflow (new book)

1. **Intake** (`references/intake.md`): purpose, look, delivery, plus the exam pattern when there is an exam. Max 3 questions; if unanswered, use the defaults and say so in one line. A diagnostic is optional: if declined, start provisional. Never publish anything publicly without an explicit yes in this conversation.
2. **Workspace**: `<work>/<slug>/`, in a folder the user keeps (never a temporary one; tell them the path), with `book.json`, `topics/`, `widgets/`, `.study/` (state). `python3 <skill>/scripts/study_state.py init <dir>`. Write the intake answers to `.study/intake.md` (`references/state.md`).
3. **Sources first**: with material, it is the syllabus: cover all of it, in its order, cite `[^id:p. 12]`. With a topic only, search authoritative sources and read what you cite. Never invent a source, page or quote. Use training memory for search terms only, not as evidence. Unread material is never implied as checked. While reading, write `.study/notes/<source id>.md` (`references/state.md`), so that no later change needs the source again.
4. **Outline + coverage map**: 4-12 topics of 10-30 min (>15: offer volumes). Write `.study/coverage.json`: every source section → topic id, or `skipped: reason`. With a topic only, the sections are the subtopics your sources treat as core. Exam purpose: weight topics by cited evidence (lectures, past-paper frequency), never invented percentages; no evidence = Medium, flagged.
5. **Write topics one at a time** using the skeleton in `references/pedagogy.md`. After each: `python3 <skill>/engine/build.py <dir> --check`. Fix errors before the next topic.
6. **Verify before building**: re-derive every worked example and answer key independently; run any code example and every code exercise (tests must fail on the starter and pass on the solution; a broken test is worse than none); check each cited fact against the page you read. Unverified claims go in `.study/unknowns.md`, not in the book.
7. **Coverage gate**: `python3 <skill>/scripts/study_state.py coverage <dir>` must pass (every section mapped or skipped with a reason; every topic mapped, with goals, examples and a quiz). Fix, do not waive.
8. **Build**: `python3 <skill>/engine/build.py <dir> -o <dir>/index.html`. The default loads KaTeX and fonts from the web. For no internet: `npm pack katex@0.19.1 && tar xf katex-0.19.1.tgz`, then add `--offline package/dist`. Smoke test every page, look and mode: `python3 <skill>/engine/check_book.py <dir>/index.html` (needs Playwright; `--browser PATH` for an existing Chrome). It also saves the PDF and lists pages that end with only a title or a scrap of text; fix every report (Rules, "PDF pages").
9. **Deliver** per intake. A PDF: the reader opens "Save as PDF" in the book's contents; no quizzes wanted: Settings has a switch, or set the features to `false` in `book.json`. Finish with 1-2 sentences: coverage, topic/question counts, one next step.

## Languages
`meta.language` is the language the book is written in. All buttons and labels follow it. Texts for `en`, `de`, `fr`, `es` and `ar` are ready (`engine/lang/`); for any other language they are translated once per book with the commands below, and the build says so.

A book can carry more languages: the reader switches in the top bar, and place, answers and progress stay. Translate after step 6, when the text is final:
1. `python3 <skill>/engine/translate.py todo <dir> <lang>` writes the missing texts to `<dir>/lang/<lang>.todo/`, one file per topic: `{"1": "text", …}`.
2. Fix one term per concept first, with the learner's course terms if there are any, and keep them in `.study/notes/terms-<lang>.md`. Then write `NAME.out.json` next to each file: `{"1": "translation", …}`. Topics can go to parallel subagents that all get the term list. Translate the meaning for a student and use one form of address. Keep formulas (only words in `\text{}` change), code, `[[link targets]]`, `[^citations]`, `{0}` and bold marks. Labels of drawings and buttons stay about as short as the original. When a wrong answer or an example depends on wording, check that it still works.
3. `… translate.py add <dir> <lang>` checks and stores them in `<dir>/lang/<lang>.json`. Fix what it names and repeat.
4. Step 8. `check_book.py` visits every page in every language and reports texts that stayed the same. Look at the drawings in the longest language yourself.

After a text changes, `todo` lists only that text. A translation carries the facts of the original: a fact is corrected in the book, then translated again. To drop a language, delete its file and build with `--force`.

## Tutoring mode (resume across sessions)

Run `python3 <skill>/scripts/study_state.py status <dir>` first. If state is malformed, show the problem and ask to restore; never silently reset. Session loop: warm-up `due` cards (cap 3 / 5 min) → one objective → teach → learner attempts → check before judging → feedback, fade support → `grade` the cards → `log <dir> <topic> taught|assisted|independent|transfer|delayed`. If they studied in the browser, ask for their saved progress file and `import` it first. Observation → response table and evidence rules: `references/pedagogy.md`. Stop when the goal is met independently; offer a break, do not move the finish line.

## Rules

- A generated lesson is **exposure**, not mastery. Record mastery only for demonstrated work: unassisted success, transfer, delayed retention. Keep those tiers separate; no mastery percentages.
- Glossary entries and the "learned" log only after the learner demonstrates the term.
- Anti-patterns: "That's right!" on a surface answer; accepting "I understand" at face value; repeating the same explanation louder; piling on content to look thorough.
- Visuals are enrichment, never a dependency; every diagram or animation must show something the prose cannot; the text must make sense without it.
- Engine content is trusted: `calc`/`plot` expressions run via `new Function`. Do not build books from untrusted JSON. Never add exercise runners that execute commands taken from content files.
- **PDF pages:** no page may end with only a title, a subtitle, a line that announces what follows ("The steps:") or a line or two of something that goes on overleaf. The engine keeps these together when the content says what it is: write titles as headings or `title` fields, end an announcing line with a colon, use real lists, tables and steps. When `check_book.py` still reports a page, change the content there (join a one-line paragraph with the next, split a long table or list under its own heading). If the same pattern shows up again, add it to the `@media print` rules in `engine/looks.css`. Never push text down with empty lines or a break placed by hand: another look, level or paper size moves every page end. A figure or interactive taller than about half a page leaves a gap before it; split it, or put text that can fill the page before it.
- Keep the book folder; update by editing JSON and rebuilding, never the built HTML.
