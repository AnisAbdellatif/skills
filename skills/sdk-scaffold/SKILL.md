---
name: sdk-scaffold
description: Create a new multi-language SDK (one sans-I/O Rust core bound to JavaScript/wasm, Python, Dart and Elixir, with CI, a tag-driven release pipeline and a GitHub Pages API site) from the sdk-template copier template, then fill it in for the target API. Also pulls template updates into an existing SDK or adopts the template in a hand-made one. Use when the user wants a new SDK, "another kicksdk/studipsdk", a client library for a service's API in several languages, or to sync an SDK with the template.
---

# SDK scaffold

Template: `AnisAbdellatif/sdk-template` (local: `~/dev/sdk-template`), distilled from `kicksdk` and `studipsdk` (`~/dev/kicksdk`, `~/dev/studipsdk`). Needs `uv` (`uvx copier`), `cargo`. Per-language checks need `node`, `dart`, `mix`, `uv`+`maturin`.

The template is a skeleton plus one example resource (`items`). The judgment is yours: what the API is, how it authenticates, how to shape types. The template removes the boilerplate, not the thinking.

## 1. Understand the API first
Only for services the user may use. If the API is undocumented, record it first with `derive-client` (HAR via `agent-browser`) or `reverse-engineer-anything`, and keep the result private (never commit HARs, cookies, tokens). Decide before scaffolding:
- **Name**: lowercase letters/digits, no hyphens (`foosdk`). It becomes the crate, package and C symbols.
- **Auth**: the template does bearer tokens only (`Request::bearer`). Anything else is a change in `crates/<name>/src/http.rs`; see "Beyond bearer" below.
- **One host or several**: `Endpoints` has one field `api`. Add fields (see kicksdk `http.rs`: `api`, `id`, `website`, `realtime`) if there are several.
- **Official or unofficial API**: unofficial means `docs/API.md` records where each fact was seen, and fixtures are the contract.

## 2. Scaffold
```sh
uvx copier copy gh:AnisAbdellatif/sdk-template ~/dev/<name>   # or ~/dev/sdk-template while unpublished
```
Answers: `name`, `display`, `description`, `api_url`, `github_owner`, `author`. Then:
```sh
cd ~/dev/<name> && git init -b main && cargo test --workspace --all-features
python3 scripts/docs/api_table.py --check      # must print nothing
git add -A && git commit -m "chore: scaffold from sdk-template"
```
Commit the scaffold untouched first: later `copier update` diffs stay readable. Default branch is `main`.

## 3. Fill it in (per resource, in this order)
Follow `docs/adding-a-module.md` in the generated repo. Summary:
1. `docs/API.md`: the endpoint, with where and when it was seen.
2. Fixture: `API_TOKEN=... node tools/record.mjs GET /things/t1 fixtures/things/thing.json`, then scrub it (no tokens, personal data).
3. Core `crates/<name>/src/`: `things.rs` (`*_request` builders that validate every input, `parse_*` that read leniently and return strict types), `ids.rs` (`id_type!`), `models.rs`, `lib.rs`, `dispatch.rs` (arm in `call` and name in `FUNCTIONS`), test in `tests/fixtures.rs`.
4. Bindings, one wrapper per function: Python `things.py`, Elixir `things.ex`, Dart class in `api.dart`, JS in `index.js` + `index.d.ts`. The wasm and NIF crates are generic forwarders to dispatch; leave them.
5. `api_table.py --check` lists every function a binding lacks. Zero output before you move on.
Delete the `items` example (module, fixtures, dispatch arms, wrappers) when the first real module lands.

Never change a parser by guessing what the service sends: fixture and `docs/API.md` first.

## 4. Verify (what the template's own test ran)
- Rust: `cargo test --workspace --all-features`, `cargo clippy --workspace --all-targets --all-features -- -D warnings`
- Python: `cd bindings/python && uv venv && uv pip install maturin pytest && .venv/bin/maturin develop --uv && .venv/bin/python -m pytest`
- JS: `scripts/build-js.sh && cd bindings/js && node --test test/`
- Elixir: `cd bindings/elixir && mix deps.get && mix test`
- Dart: `cd bindings/dart && dart pub get && dart analyze && dart test`
- Docs: `uvx --with markdown python scripts/docs/build_site.py /tmp/site` (full `scripts/build-docs.sh` needs every toolchain)
**Done-gate (must pass before declaring done):** all five bindings' tests pass (Rust, Python, JS, Elixir, Dart), `python3 scripts/docs/api_table.py --check` prints nothing, and one live smoke call against the real API succeeds (or a recorded fixture round trip if no credentials).
CI and release workflows are only name-checked by the template tests; they have not run for a new SDK until its first push. Before the first release read `docs/releasing.md` (registry setup) and `docs/preflight.md`.

## 5. Keep in step / adopt
- Update an SDK created from the template: commit, then `uvx copier update`. Resolve conflicts in domain files by keeping yours.
- Adopt the template in a hand-made SDK (kicksdk, studipsdk): `uvx copier copy <template> .` with the real name, review every diff, keep domain files, take shared machinery (workflows, `scripts/`, binding build glue). Expect work: they drifted (kicksdk has `deny.toml`, `docs.yml`, `dependabot.yml`; studipsdk lacked them).
- A fix that belongs in every SDK goes into the template repo first (`tests/render.sh` must pass), then `copier update` in each SDK.

## Beyond bearer
Not in the template; copy the working version (re-pin SHAs when files move):
- OAuth with PKCE, user tokens: `kicksdk@443cb15:crates/kicksdk/src/oauth.rs` (feature `oauth`)
- Webhook signature verification: `kicksdk@443cb15:crates/kicksdk/src/webhooks.rs` (feature `webhooks`; its RSA advisory needs a `deny.toml` ignore, see `kicksdk@ee8a7e3:deny.toml`)
- Realtime websocket session with backoff: `kicksdk@369c89b:crates/kicksdk/src/realtime/`
- Cookie session newtype (`Session`, redacted `Debug`), JSON:API pagination, HTML scraping: `studipsdk@a579dd5:crates/studipsdk/src/http.rs`, `studipsdk@72adee7:crates/studipsdk/src/{lenient,my_courses}.rs`
When adding one, also add it to the template if two SDKs now share it.

## Pitfalls
- Template syntax is `<[ ]>`, `<% %>`, `<# #>`: GitHub `${{ }}` and bash `[[ ]]` pass through. A template file containing that syntax must end in `.jinja` or it is copied verbatim and renders wrong; `tests/render.sh` greps for this.
- A name with hyphens or capitals is refused by the validator on purpose (crate, NIF and C symbol names).
- Package names: npm `<name>-js`, PyPI `<name>-py`, crates.io/pub.dev/hex `<name>`; check the names are free before the first release.
