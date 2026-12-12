---
id: use-cache-directive
tech: nextjs
kind: added
since: 16.0
until: 
supersedes: 
source: https://github.com/vercel/next.js/blob/v16.2.9/docs/01-app/03-api-reference/01-directives/use-cache.mdx
verified_on: 2026-12-06
---
`'use cache'` at the top of a component/function caches its output; entries are reused when serialized props are identical.
Needs `cacheComponents: true`. Introduction version assumed 16.0 (verify against 15 canary docs).
