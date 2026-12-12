---
id: composite-primary-keys
tech: d2
kind: added
since: 0.10.1
until: 
supersedes: 
source: https://github.com/terrastruct/d2/releases/tag/v0.10.1
verified_on: 2026-12-09
---
sql-table accepts composite keys: `primary-key: [tenant_id; project_id]`.
Adjacent key columns share one PK label, others get numbered labels; `primary-key: []` clears an inherited key.
