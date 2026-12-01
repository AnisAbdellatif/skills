# Relay persisted queries (Instagram / Meta web)
## Request shape
`POST /api/graphql` (some queries `/graphql/query`), form-encoded: `doc_id`, `variables` (JSON string), `fb_api_req_friendly_name`, `fb_api_caller_class=RelayModern`, `fb_dtsg`, `lsd`, `jazoest`, `av` (actor id), `__a=1`, `__comet_req=7`, `server_timestamps=true`.
Headers: `X-CSRFToken` (cookie), `X-FB-LSD`, `X-FB-Friendly-Name`, `X-ASBD-ID`, and for some queries `X-Root-Field-Name`. Browser-side `X-IG-App-ID`/`Origin`/`Referer` can be injected with a declarativeNetRequest rule when the call originates from an extension.
- `jazoest` = `"2" + sum of char codes of fb_dtsg`.
- Responses may be prefixed `for (;;);`: strip before `JSON.parse`.

## Variables
- `__relay_internal__pv__*relayprovider` booleans are feature flags the query declares; copy the exact set from a capture of the site's call. Missing or extra ones cause empty or errored responses.
- Relay connections: `{ after, before: null, first, last: null }`; next cursor in `page_info.end_cursor` with `has_next_page`.
- Mutations wrap args as `{ input: { actor_id, client_mutation_id, ... } }`.

## Finding IDs
- Live: the site's own calls (diagnostics log or HAR).
- Offline: bundles contain `__d("<Name>_instagramRelayOperation" ... exports = "<doc_id>")`. Download the JS chunks referenced by the logged-out home page and regex that; lazy route chunks (reels, profile tabs) are missing, so open the route logged in and capture instead. Variables are NOT in the bundles: read them from the calling component/hook.

## Tokens
fb_dtsg and lsd are inline JSON in the home page HTML (`"DTSGInitialData",[],{"token":"..."}`, `"LSD",[],{"token":"..."}`); also `actorID`, `client_revision` (`__rev`/`__spin_r`), `haste_session` (`__hs`).

## Capture without devtools
A WXT/MV3 extension's `webRequest.onBeforeRequest` (formData) + `onSendHeaders` can log the site's own calls (filter `initiator` not `chrome-extension`), redacting cookie/csrf/dtsg/lsd. AppleScript/CDP JS runs in an isolated world and cannot hook the page's fetch, so use webRequest instead. Replay read-only queries from the page tab and refuse names containing "Mutation".
