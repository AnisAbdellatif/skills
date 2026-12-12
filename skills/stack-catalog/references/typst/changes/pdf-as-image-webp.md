---
id: pdf-as-image-webp
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
`image` accepts PDF files (embedded directly in PDF export, rasterized in PNG, converted in SVG/HTML) and WebP images.
SVG images may reference external image files; clip paths are anti-aliased. JPEG2000/JBIG2 inside PDFs arrive in 0.15.
