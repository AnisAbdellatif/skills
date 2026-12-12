---
id: title-element
tech: typst
kind: added
since: 0.14
until: 
supersedes: 
source: https://typst.app/docs/changelog/0.14.0/
verified_on: 2026-12-09
---
`title` element displays the document title: `#set document(title: [My Doc])` then `#title()` (or `#title[Text]`); replaces hand-rolled `align(center, text(17pt)[..])`.
Style via `show title: ..`; also feeds PDF/UA and HTML `<title>`.
