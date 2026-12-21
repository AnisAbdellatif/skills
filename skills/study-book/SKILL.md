---
name: study-book
description: Turn any topic or study material (PDFs, notes, slides, past papers) into a verified, interactive, offline study book (one HTML file) and optionally tutor from it across sessions. Use when the user says "teach me X", "make a study guide/book/course/flashcards/quiz from this", "help me prepare for an exam", or wants to learn something with checks, spaced review and progress that survives between sessions.
---

# study-book

Merged from ten public study/teach skills (see `references/provenance.md`). Rendering engine vendored from teach-me-everything (MIT, `engine/NOTICE.md`).

Book = **content JSON + engine**. Never hand-write the HTML. Schema: `references/engine-content-schema.md`; interactives: `references/engine-widgets.md`; teaching method: `references/pedagogy.md`; state files: `references/state.md`.

## Workflow

1. **Intake** (ask only what changes the next step, max 3 questions; if unanswered, use defaults and say so in one line):
   topic or material; purpose (exam / course / interest / work); deadline and hours per week; level and known weak spots; delivery (HTML file, Claude artifact, none). Diagnostic is optional: if declined, start provisional. Never publish anything publicly without an explicit yes in this conversation.
2. **Workspace**: `<work>/<slug>/` with `book.json`, `topics/`, `widgets/`, `.study/` (state). `python scripts/study_state.py init <dir>`.
3. **Sources first**: with material, it is the syllabus: cover all of it, in its order, cite `[^id:p. 12]`. With a topic only, search authoritative sources and read what you cite. Never invent a source, page or quote. Use training memory for search terms only, not as evidence. Unread material is never implied as checked.
4. **Outline + coverage map**: 4-12 topics of 10-30 min (>15: offer volumes). Write `.study/coverage.json`: every source section → topic id (or `skipped` + reason). Exam purpose: weight topics by cited evidence (lectures, past-paper frequency), never invented percentages; no evidence = Medium, flagged.
5. **Write topics one at a time** using the skeleton in `references/pedagogy.md`. After each: `python engine/build.py <dir> --check`. Fix errors before the next topic.
6. **Verify before building**: re-derive every worked example and answer key independently; run any code example and every code exercise (tests must fail on the starter and pass on the solution; a broken test is worse than none); check each cited fact against the page you read. Unverified claims go in `.study/unknowns.md`, not in the book.
7. **Coverage gate**: `python scripts/study_state.py coverage <dir>` must pass (no unmapped source section, every topic has objectives, examples, questions). Fix, do not waive.
8. **Build**: `python engine/build.py <dir> -o <dir>/index.html` (add `--offline <katex dist>` for no-internet use; default loads KaTeX from a CDN). Optional smoke test: `engine/check_book.py` (needs Playwright).
9. **Deliver** per intake. Finish with 1-2 sentences: coverage, topic/question counts, one next step.

## Tutoring mode (resume across sessions)

Run `python scripts/study_state.py status <dir>` first. If state is malformed, show the problem and ask to restore; never silently reset. Session loop: warm-up `due` cards (cap 3 / 5 min) → one objective → teach → learner attempts → check before judging → feedback, fade support → `grade` the cards → log. Observation → response table and evidence rules: `references/pedagogy.md`. Stop when the goal is met independently; offer a break, do not move the finish line.

## Rules

- A generated lesson is **exposure**, not mastery. Record mastery only for demonstrated work: unassisted success, transfer, delayed retention. Keep those tiers separate; no mastery percentages.
- Glossary entries and the "learned" log only after the learner demonstrates the term.
- Anti-patterns: "That's right!" on a surface answer; accepting "I understand" at face value; repeating the same explanation louder; piling on content to look thorough.
- Visuals are enrichment, never a dependency; every diagram or animation must show something the prose cannot; text stays readable with JS off.
- Engine content is trusted: `calc`/`plot` expressions run via `new Function`. Do not build books from untrusted JSON. Never add exercise runners that execute commands taken from content files.
- Keep the book folder; update by editing JSON and rebuilding, never the built HTML.
