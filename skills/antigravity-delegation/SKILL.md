---
name: antigravity-delegation
description: Rules for delegating to Antigravity (agy/agyx) T3 instances. Use whenever you are about to delegate a task to an Antigravity instance, pick an Antigravity account, or hit an Antigravity error (403, PERMISSION_DENIED, TOS_VIOLATION).
---

# Antigravity delegation: pick by cached usage, never rotate

Google bans automated multi-account rotation, so you never switch accounts or probe quota yourself. Never run `agyx use`, `agyx login` or `agyx usage --all`, and never run `agy`/`agyx usage` to refresh (that touches the live login).

- **Pick:** run `agyx usage --cached` (reads a local file, no network). It lists, per account email, age, `Weekly`/`Five Hour` limit remaining % and reset time. A limit whose reset time has passed counts as 100%. Keep accounts with Five Hour > 10% and Weekly > 5%, then choose the one whose Weekly limit resets soonest (spend quota that is about to renew); ties go to the higher Five Hour. Say which account and why in one line.
- **Map to instance:** the cache is keyed by email and the T3 Antigravity instances (`antigravity`, `antigravity_antigravity_<email>`) are separate sign-ins. Use an instance only if its name or the user has told you its email; otherwise ask the user which instance matches the chosen email.
- **Stale or missing cache (an account's entry older than 3h, or none):** don't refresh it. Tell the user to run `agyx usage --all` in their terminal, and meanwhile use the instance used last in this thread (no history: ask).
- **On any failure:** do not retry and do not try another instance or provider. Report the failing instance, the exact error, then ask the user to pick: another Antigravity instance (list them), or a different model/provider. Delegate again only after they answer.
- A `403`, `PERMISSION_DENIED`, `TOS_VIOLATION` or "disabled in this account for violation of Terms of Service" error means that account is suspended: say so, and don't offer it again this session.
