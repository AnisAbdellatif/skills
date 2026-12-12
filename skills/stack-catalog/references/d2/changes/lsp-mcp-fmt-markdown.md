---
id: lsp-mcp-fmt-markdown
tech: d2
kind: added
since: 0.10.0
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.0
verified_on: 2026-12-09
---
New `d2 lsp` (language server) and `d2 mcp` (MCP server) commands; `d2 fmt` formats D2 fences in Markdown.
`d2 fmt --check --diff README.md` for CI; `d2 fmt -` echoes formatted stdin. `uvx d2lang` runs the CLI; GitHub Action `d2lang/setup-d2@v1`.
