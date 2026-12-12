---
id: decode-functions-removed
tech: typst
kind: removed
since: 0.15
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.15.0/
verified_on: 2026-12-09
---
`json.decode`, `csv.decode`, `toml.decode`, `yaml.decode`, `xml.decode`, `cbor.decode`, `image.decode` removed: pass a string path or `bytes` to the top-level function.
`json(bytes("{}"))` or `json(bytes(s))`. Verified: `function json does not contain field decode` on 0.15.1.
