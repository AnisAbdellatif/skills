# State files (`<book>/.study/`)

Written only by `scripts/study_state.py`, except `coverage.json`, `intake.md`, `unknowns.md` and `notes/`, which you write.

- `coverage.json`: `{"sections": {"<source section>": "<topic id>" | "skipped: <reason>"}}`. The id is the topic's JSON `id`, not its file name.
- `progress.json`: per topic, what was logged: `taught`, `assisted` and `independent` (counts), `transfer`, `delayed`, `hints`, `rounds`, `quiz` (from an import). The status is derived: todo → taught → practiced (any success) → mastered (independent, plus a delayed check on a later day; `log delayed` refuses the same day).
- `cards.json`: `{"<topic id>:<index>": {"box": 0-6, "due": "YYYY-MM-DD", "reps": n, "lapses": n}}`. Same ids and boxes (0, 1, 2, 4, 8, 16, 32 days) as the flashcards in the book. A card without an entry is new and due. Add new cards at the end of a topic's list: inserting or reordering shifts the ids.
- `intake.md`: what the user chose, so that nobody asks twice: purpose, level, deadline, exam pattern, where the book was delivered (file path or artifact link), offline or not. It stays out of the book, which may be shared.
- `notes/<source id>.md`: what a source says, so that it is read only once. First line: title, edition, URL or file path, date read, and which parts were read. Then per section, each with its page or anchor: definitions, claims, numbers, formulas, conditions and exceptions, the source's own examples and exercises, and what you left out of the book. Your own words; quote only where the wording matters. `coverage` names the sources that have no notes.
- `unknowns.md`: claims not verified; never ship them as fact.

**Book and tutor in step:** progress made in the browser stays there until the learner saves it (Settings → Your progress → Save to a file) and you run `import`. It refuses a file from another book (`meta.id` must match). The newer review of a card wins. Finished chapters count as taught, never as more.

A file that does not parse is blocked: report it and ask the user to restore it; do not recreate over it.
