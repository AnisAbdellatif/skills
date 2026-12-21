# Teaching method

## Topic skeleton (each topic, 15-25 min)
1. Objectives as verbs matched to the purpose (derive, explain why, compare, apply); exam purpose: match the exam's verbs.
2. Hook / why it matters; analogy with its limits stated.
3. Define before use; short text blocks; one bold term per paragraph.
4. Prediction before explanation (`details` reveal) at least once.
5. Worked example, fully annotated early; later examples fade to open challenges (scaffold, then fade).
6. "Don't copy" reference example when the learner must produce code or a derivation themselves.
7. Common pitfalls (specific mistakes, each with the fix).
8. Check-yourself questions placed early, not only at the end. Each "why" question names a concrete alternative ("why X instead of Y?").
9. Practice ends with a predict → run → investigate → modify prompt where code or a system is involved.
10. Summary. Answers live in a separate section so questions can be tried cold.

Practice share per chapter: aim 35-60% of blocks. Use mnemonics only where the material is arbitrary lists. Include a "confused terms" card set and A-vs-B comparison cards. Quiz distractors must be plausible misconceptions; add scenario "best answer" items.

## Question and card mix
Cards: definition + example, cause-effect, A-vs-B, application scenario, confused-terms. Quizzes: mcq, multi, numeric, short, truefalse (engine types). Never put the answer letter in prose.

## Provenance tags
`(added)` = not from the supplied material; `(default)` = assumed weight; `[?]` = missing evidence. Keep them visible in the book for exam purposes.

## Observation → response
| Observed | Do |
|---|---|
| Wrong but confident | Locate the first divergence; give a counterexample |
| Right, slow, hints used | Keep support, repeat with variation later |
| Frustrated / stuck twice | Change approach (analogy, smaller step), not more pressure |
| "I get it" | Ask for a transfer problem; do not accept at face value |
| Notation/typo trouble | Fix that first, before diagnosing the concept |
| Goal met independently | Close, recognise it, offer a break |

Adapt difficulty from the last 2 topics (hints requested, review rounds), silently. Fluency in the moment is not storage strength: verify with spaced retrieval.

## Evidence tiers (state.md fields)
assisted success < independent performance < transfer < delayed retention. A topic is "mastered" only with independent performance and one delayed check.

## Voice by purpose
exam: terse, patterns, traps. course: faithful to the syllabus. interest: story and examples. work: task-first, decisions and trade-offs. Always separate **trade-offs** (what this buys) from **limits** (where it breaks).

## Levels
Simple / Detailed / ELI5 switch text in place; keep identical headings across levels; ELI5 forbids jargon and runs one analogy throughout.

## Runtime grounding
When explaining code or a system, run it with a concrete input and report what you observed; remove any temporary instrumentation and confirm `git diff` is clean. If it cannot be run, label the explanation "static only".
