---
id: image-shape-fit-position
tech: d2
kind: added
since: 0.10.1
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.1
verified_on: 2026-12-09
---
`shape: image` takes `src`, `fit` (contain|cover|fill|none|scale-down) and `position`.
x: { shape: image { src: ./photo.png; fit: cover; position: center-right } }
Block form is from the release notes; `icon` sources still work. `icon.style.border-radius` rounds corners.
