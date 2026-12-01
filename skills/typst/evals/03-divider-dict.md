# Eval 03: `#divider()`, `dict.filter`/`map`, `range(inclusive: true)` (0.15 additions)

## Task prompt

Create a compact status report using Typst 0.15 additions:
filter a dictionary of scores (`>= 80`) with `dict.filter(v => ...)`, format values with `dict.map(v => ...)`,
separate sections with `#divider()`, and list steps 1..3 using `range(1, 3, inclusive: true)`.

## Solution

[`03-divider-dict.typ`](03-divider-dict.typ)

## Check

```bash
typst compile evals/03-divider-dict.typ /tmp/eval03.pdf
typst compile evals/03-divider-dict.typ - -f html --features html 2>/dev/null
```
