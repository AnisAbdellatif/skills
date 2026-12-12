---
id: cache-components
tech: nextjs
kind: added
since: 16.0
until: 
supersedes: 
source: https://github.com/vercel/next.js/blob/v16.2.9/docs/01-app/02-guides/upgrading/version-16.mdx
verified_on: 2026-12-06
---
Top-level `cacheComponents: true` in next.config replaces the deprecated experimental caching/PPR flags.
```ts
const nextConfig: NextConfig = { cacheComponents: true }
```
