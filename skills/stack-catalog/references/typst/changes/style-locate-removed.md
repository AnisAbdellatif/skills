---
id: style-locate-removed
tech: typst
kind: removed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
Removed in 0.13: `style` and the `styles` argument of `measure`; the `locate` compat behavior; `state.display`; the `location` argument of `state.at`/`counter.at`/`query`; `counter.display` without context.
Use `context` instead: `#context { let h = measure(x).height; counter(heading).get() }`, `context state("k").get()`, `context query(<l>)`.
Verified on 0.15.1: `#style(s => s)` is `unknown variable: style`.
