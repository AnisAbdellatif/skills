# Intake

Ask as little as possible: skip what the person already said, at most 3 questions in one go (use the question tool if there is one). If they are away, take the defaults and say so in one line.

1. **What is it for?** An exam, a course over the term, curiosity, or work → `meta.purpose` (`exam`, `course`, `interest`, `work`). Unknown: `course`. Never assume an exam.
2. **Which look?** Recommend the one in the profile below → `meta.look`. The reader can switch any time in the book's Settings.
3. **Where should it go?** The HTML file (default), or also a private Claude artifact. Anything public needs an explicit yes in this conversation, naming the address; warn first if the book reproduces course material.

**Language** → `meta.language`: write the book in the language of the material (topic only: the language the person writes in) and say so. Ask only when the two differ: one of them, or both? More than one language means one is the original and the others are translated (SKILL.md, "Languages").

Ask only when it matters: deadline and hours per week; level and weak spots; the exam pattern (purpose `exam`, or a test they mention); which features to drop (only if they want to customise).

## Looks

| `meta.look` | What it is | Good for |
|---|---|---|
| `modern` | White page, teal cover band, sans-serif | Exams, courses |
| `notebook` | Graph paper, handwritten headings, taped notes, index cards | School, casual learning |
| `library` | Navy and gold, serif, framed title page. Dark on Auto, has a light theme | Night reading, humanities |
| `reader` | Quiet e-ink page, one serif column, almost no colour | Long texts, theory |
| `manual` | Dense, wide page, yellow chapter tab, signal-word panels | Work, reference |
| `contrast` | High contrast, large type, solid lines, Atkinson Hyperlegible | Low vision, bright sun. Chosen by itself when the reader's system asks for more contrast |

Every look has light and dark. The book also has study modes the reader switches on the page: Read, Skim, Step by step, Focus, Listen, search (`/`) and keyboard shortcuts (`?`). Settings can switch all quizzes, tests and flashcards off, and "Save as PDF" in the contents prints a chapter or the whole book. Nothing to configure.

## Purpose profiles

| | `exam` | `course` | `interest` | `work` |
|---|---|---|---|---|
| Look | `modern` | `modern` | `notebook` or `library` | `manual` |
| Voice | What gets marks, how questions are asked | Understanding first, then practice | Story: why it matters, where it came from | How to do it, trade-offs, pitfalls that cost time |
| Examples | `basic` → `standard` → `exam`, in their paper's style | `basic` → `standard` → `exam` | Everyday problems; hardest shows as "Challenge" | Realistic tasks; hardest shows as "Advanced" |
| Callouts | `exam`, `mistake`, `pattern`, `trick` | All, `exam` sparingly | `key`, `tip`, `eli5`, `note`; no `exam` | `tip`, `mistake`, `warning`, `key`; no `exam` |
| Quizzes | Exam style | Yes | Short, friendly | Scenarios: "what would you do" |
| `features.test` | On, their pattern | On | Off | Off |
| Flashcards | On | On | 4-5 per topic | Commands, terms, rules |

The engine changes its own wording to match, in the book's language (`Glance sheet`, `Revision sheet`, `Quick recap`, `Cheat sheet`).

## Features

All on by default, `"settings": {"minExamples": 3}`. A dropped feature is `false` in `features`: `levels`, `stepByStep`, `linking`, `map`, `patterns`, `examples`, `interactives`, `citations`, `quizzes`, `flashcards`, `test`, `glance`. Fewer levels: `"levels": ["simple", "detailed"]`.

## Exam pattern → `test`

Ask for sections, question types, counts, marks, negative marking and duration, or a photo of a past paper.

| They say | `test.sections` entry |
|---|---|
| "20 MCQs, 1 mark, −0.25 negative" | `{"name": "Section A: MCQ", "types": ["mcq", "multi"], "count": 20, "marks": 1, "negative": 0.25}` |
| "5 numericals of 2 marks" | `{"name": "Section B: Numerical", "types": ["numeric"], "count": 5, "marks": 2}` |
| "3 long questions, 10 marks each" | `{"name": "Section C: Long answer", "types": ["short"], "count": 3, "marks": 10}` |
| "True/false", "match the following", "assertion and reason" | `"types": ["mcq"]`; pairings or verdicts become the options |

Set `"pattern": "custom"`, the real `durationMin`, and `instructions` copied from the paper. Write enough questions (topic quizzes plus `bank`) to fill every section twice, so retakes differ.
