---
id: snackbar-action-no-auto-dismiss
tech: flutter
kind: changed
since: 3.38
until: 
supersedes: 
source: https://docs.flutter.dev/release/breaking-changes/snackbar-with-action-behavior-update
verified_on: 2026-12-07
---
`SnackBar` with an `action` no longer auto-dismisses by default for any user (previously only when TalkBack was enabled).
It stays visible until dismissed or the user triggers the action.
