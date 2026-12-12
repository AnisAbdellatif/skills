---
id: video-export-storyboard-lint
tech: d2
kind: added
since: 0.10.1
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.1
verified_on: 2026-12-09
---
Export MP4/WebM (needs FFmpeg >= 5.1); `d2 storyboard` makes one PNG of all boards; `d2 lint --motion` checks motion.
d2 --video-size 1920x1080 --video-quality high --video-duration 10s in.d2 tour.mp4
`--max-warnings`, `--json`, `--warn` apply to validate.
