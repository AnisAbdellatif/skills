---
name: site-api-client
description: "Turn a website's private web API into a maintainable client layer inside an app (extension, SPA, CLI) that reuses the user's own session: discover endpoints, replay them, handle auth tokens, rotating IDs and shape drift, paginate, and normalize raw payloads into stable app types. Use when building or fixing something that calls a site's undocumented API (Instagram and other Relay/GraphQL sites included), when an endpoint suddenly returns 200 without data, or after recording traffic with derive-client. Complements derive-client (recording and endpoint discovery), which this skill does not repeat."
---

# Site API client layer
Recording traffic and finding endpoints is covered by `derive-client` (HAR via `agent-browser`) and `reverse-engineer-anything` (bundles). This skill covers what comes after: keeping the client working and the app code insulated from the site.

Only for sites the user may access, with their own session, within terms and rate limits. Never commit HARs, cookies or tokens, and never paste HAR contents into chats, issues or PR descriptions.

## Structure (one file each, nothing leaks past them)
1. **`api`**: the only module that knows URLs, IDs, headers and token plumbing. Exposes typed functions (`feed(cursor)`, `profile(user)`).
2. **`normalize`**: raw payload -> app types. UI never reads raw JSON.
3. **App types** (`Post`, `Page = { items, cursor }`): stable; the site's churn stops at `normalize`.

## Rules learned the hard way
- **Quarantine volatile values.** Every rotating ID (GraphQL `doc_id`, operation names) lives in ONE const table, each with a comment naming the operation and where it was captured. A rotation is then a one-line edit.
- **Know the rotation symptoms**: HTTP 200 with no `data`, `PersistedQueryNotFound`, or a numeric error code (e.g. 1357004). On the first failure, refetch tokens and retry once; on the second, throw an error that says the ID is stale and how to refresh it.
- **A stable REST twin often exists.** When a GraphQL query rotates or 500s, try the REST endpoint the site's own page uses (`/api/v1/...`). Conversely some REST calls 404 while the GraphQL one works: probe both.
- **Replicate the site's request, not your idea of it.** Copy variables and headers from a capture of the site's own call (friendly-name, root-field header, app-id, CSRF, `X-FB-LSD`-style tokens). Diff yours against the site's in a diagnostics view; mismatches explain most 4xx.
- **Tokens come from the page HTML or cookies** (`csrftoken` cookie, `fb_dtsg`/`lsd` from the home page's inline JSON). Cache them, refetch on failure, never persist them.
- **Treat HTTP 200 as untrusted.** Check `data`/`status !== "fail"`; map checkpoint/challenge text to a distinct error so the UI can tell "log in again" from "blocked".
- **Dedupe first-page requests.** If grid and header need the same payload, share one in-flight promise with a short TTL (about 5 s) and drop it on error.
- **Throttle bulk reads** (about 700 ms/page) and cap total items; report progress; never loop unbounded.
- **Cursors are opaque and differ per endpoint** (`after`, `max_id`, `next_max_id`, a query-string fragment). Normalize to `{ items, cursor | null }` once, and prefix cursors (`c:`) when one logical feed has two backends.
- **Normalize defensively.** The same entity appears under different keys across endpoints. Use small recursive finders (`findKey(obj, "items")`, find the object whose `username` matches to get the user pk) instead of hardcoding deep paths, and keep fallbacks for missing fields. Unit-test the normalizer against saved payload fixtures; that is the cheapest drift alarm.
- **Mark every guess.** Anything not verified against a real capture gets a `shortcut:`/UNVERIFIED comment and a README risk entry (rated H/M/L). Verify before relying on it.
- **Writes are dangerous.** Capture and replay read-only; never fire likes/follows/comments from automation. Mutations get their own helper and an explicit user action.
- **Diagnostics beat guessing.** Ship a request log (name, doc_id, headers, body with secrets redacted) so a stale ID can be refreshed from a live session without a debugger.

## Refreshing a rotated ID
1. Open the site logged in, perform the feature once.
2. Read the request (friendly name + `doc_id` + variables) from the diagnostics log or `agent-browser network requests`.
3. Paste into the ID table, run the normalizer tests and the feature.
4. If the name isn't in the log (lazy route chunks), search the site's JS bundles: see `references/relay-persisted-queries.md`.

## Workflow for a new endpoint
1. Check for an existing HAR, fixture or recording before re-recording.
2. Otherwise capture it (`derive-client`) and add the ID/URL to the table.
3. Write the `api` function copying the site's variables and headers.
4. Verify against a live session that the response contains real data, not just HTTP 200.
5. Save one real payload as a fixture, then write the normalizer and its unit test.
6. Expose through the typed function and mark any unverified parts.
