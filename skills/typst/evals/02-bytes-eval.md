# Eval 02: `json(bytes(...))` and `typst eval --in` (0.15 removals)

## Task prompt

Replace removed `json.decode(...)` and `typst query` with Typst 0.15 equivalents:
parse an inline JSON string via `json(bytes(...))`, render its `items` array as a bullet list,
emit `#metadata(data.items.len()) <items>`, and query `<items>` with `typst eval --in`.

## Solution

[`02-bytes-eval.typ`](02-bytes-eval.typ)

## Check

```bash
typst compile evals/02-bytes-eval.typ /tmp/eval02.pdf
test "$(typst eval --in evals/02-bytes-eval.typ 'query(<items>).first().value')" = "3"
```
