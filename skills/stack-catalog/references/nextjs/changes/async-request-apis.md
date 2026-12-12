---
id: async-request-apis
tech: nextjs
kind: changed
since: 15.0
until: 16.0
supersedes: 
source: https://github.com/vercel/next.js/blob/v16.2.9/docs/01-app/02-guides/upgrading/version-16.mdx
verified_on: 2026-12-06
---
`cookies`, `headers`, `draftMode`, `params`, `searchParams` became async in 15; synchronous access still worked temporarily.
Write `await cookies()` already in 15.
