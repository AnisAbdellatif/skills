---
id: image-raw-pixel-formats
tech: typst
kind: added
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
`image` accepts raw pixel data (no encoding needed) so images can be generated inside Typst.
Also `image.scaling` ("smooth"/"pixelated") for PNG export and PDF viewers, and `image.icc` for the ICC profile.
Format auto-detection from raw bytes now includes SVG. Exact raw-format parameter shape: from memory, check docs (`format: (...)`).
