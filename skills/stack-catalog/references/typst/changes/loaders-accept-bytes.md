---
id: loaders-accept-bytes
tech: typst
kind: changed
since: 0.13
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.13.0/
verified_on: 2026-12-09
---
File-taking functions accept a path string or `bytes`: `image`, `cbor`, `csv`, `json`, `toml`, `xml`, `yaml`, and also `plugin`, `bibliography`, `bibliography.style`, `cite.style`, `raw.theme`, `raw.syntaxes`.
Before: `json.decode(str)`; now: `json(bytes(str))` (read with `read(.., encoding: none)` for bytes). The `.decode` variants are deprecated in 0.13, removed in 0.15.
