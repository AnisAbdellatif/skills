---
id: middleware-to-proxy
tech: nextjs
kind: changed
since: 16.0
until: 
supersedes:
source: https://github.com/vercel/next.js/releases/tag/v16.0.0
verified_on: 2026-12-06
---
`middleware` is deprecated in favour of `proxy` (Middleware API → Proxy API); codemods exist (#84127, #84824), the dev log prints `Compiled proxy`.
Open: exact file name/export signature not verified, check `ctx7 docs /vercel/next.js/v16.2.9 "proxy"`. PRs #84119, #84764.
