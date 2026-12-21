# State files (`<book>/.study/`)

- `coverage.json`: `{"sections": {"<source section>": "<topic-id>" | "skipped: <reason>"}, "topics": ["id", ...]}`
- `progress.json`: `{"topics": {"<id>": {"status": "todo|taught|practiced|mastered", "assisted": 0, "independent": 0, "transfer": false, "delayed": false, "hints": 0, "rounds": 0}}, "last": "<iso date>"}`
- `cards.json`: `{"<card-id>": {"box": 1-5, "due": "YYYY-MM-DD", "reps": n, "lapses": n}}` (Leitner boxes 1,2,4,8,16 days)
- `unknowns.md`: claims not verified; never ship them as fact.

`scripts/study_state.py` is the only writer. A file that fails to parse is "blocked": report it and ask the user to restore; do not recreate over it.
