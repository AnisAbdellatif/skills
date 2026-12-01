# Eval 01: `curve()` and `tiling()` (0.15 removals)

## Task prompt

Upgrade a Typst 0.12/0.14 drawing that used `pattern()` and `path()` (both removed in 0.15) to Typst 0.15.1:
define a diagonal hatch `tiling` (`10pt x 10pt`) and use it to fill a closed triangle drawn with `curve()`.

## Solution

[`01-curve-tiling.typ`](01-curve-tiling.typ)

## Check

```bash
typst compile evals/01-curve-tiling.typ /tmp/eval01.pdf
typst compile evals/01-curve-tiling.typ '/tmp/eval01-{0p}.png' --ppi 80 --pages 1
```
