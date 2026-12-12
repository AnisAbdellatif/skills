---
id: html-typed-api
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
Typed HTML API: `html.div`, `html.video(width: 400, src: "a.mp4")` with typed attributes (integer width, not string); `html.elem` accepts custom element names.
Before: `html.elem("video", attrs: (width: "400", src: ".."))`. HTML export now covers all Model elements (image, footnote, outline, bibliography, raw, ...), intra-doc links, `<meta>` from `document.authors/keywords`.
