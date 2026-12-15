---
name: t3-provider-sync
description: "Sync T3 Code provider settings (hidden/shown models, model order, favorites, default models, provider instances and their non-secret config) from one machine to the user's other linked T3 environments, or pull them back. Use when the user changed providers or models on one machine and wants the same on the others, asks to sync/copy/mirror T3 provider or model settings across machines or environments, or asks what differs between them."
---

# Sync T3 provider settings across linked environments

T3 Code has no sync between linked environments: each machine keeps its own `~/.t3/userdata/settings.json`. This skill copies the portable part from a source machine to targets. `scripts/sync.py` does every read and write; you decide what to sync and where, and run it.

## What moves and what never does
- **Moves (allowlist in `sync.py`):** `providerModelPreferences` (hidden models, model order), `favorites`, `defaultModelSelection`, `fallbackModelSelection`, `textGenerationModelSelection`; per provider instance `driver`, `displayName`, `accentColor`, `enabled`, `config.customModels`, `config.autoCompactWindow`, and `environment` entries marked `"sensitive": false`.
- **Stays on each machine:** `config.homePath`, `config.binaryPath`, `usageAccess`, sensitive or unmarked environment entries, everything else in `settings.json`, `secrets/`, CLI logins.
- Merging only adds or updates. It never deletes an instance, model preference or environment entry on a target.
- Hidden models and model order: the source decides for every model it lists; a model only the target lists (e.g. a newer model the source's CLI doesn't know yet) keeps its hidden state and place there.

## Rules
- Never edit `settings.json` by hand, with an edit tool or ad-hoc `jq`/Python. Only `sync.py apply` writes it: it backs up, merges only allowlisted keys and writes atomically while T3 runs (T3 reloads the file on its own).
- Never put a secret in a payload, a task or a reply. `extract` already leaves secrets out; don't add any.
- Never sign in, run `codex login`, `claude setup-token`, `agy` account commands or change accounts. Logins are the user's: say which instances need one.
- Don't change the allowlists to get past a warning. Propose the change to the user (see step 4).

## Procedure
1. **Find who runs T3** on each machine before touching it: `ps -eo user,args | grep '[t]3 serve'`. T3 can run as a service user other than the one you log in as (e.g. `claude` on a server you reach as `dietpi`); its live settings are then `/home/<user>/.t3/userdata/settings.json` and a `~/.t3` under your login is a stale leftover. Run `sync.py` as that user (`sudo -n -u <user> python3 ...`) with `--settings` set to that path. No passwordless sudo: tell the user and skip the machine.
2. **Locate the script** on each machine you use: `S=$(ls ~/.agents/skills/t3-provider-sync/scripts/sync.py ~/.claude/skills/t3-provider-sync/scripts/sync.py 2>/dev/null | head -1)`. Windows: run it with `py` or `python`. A machine without the skill: tell the user to install it there (`npx skills add AnisAbdellatif/skills --skill t3-provider-sync -g -y`) and skip that machine.
3. **Pick source and targets.** The source is this machine unless the user names another. List machines with `t3_environment_links`; targets are every reachable linked environment unless the user names some. An expired or unreachable one: report it, skip it.
4. **Extract on the source:** `python3 "$S" extract > payload.json`, or `--instances a,b` to limit it. Read stderr:
   - `unsynced key: providerInstances.<id>.<key>`: a field the allowlist doesn't know, probably from a newer T3. If it looks portable (a preference, not a path, token or account), tell the user and offer to add it to `INSTANCE_KEYS` or `CONFIG_KEYS` in `sync.py` as a separate reviewed change. Otherwise ignore it.
   - Instances tied to one account (an e-mail in the id or display name, e.g. `antigravity_<email>`) create a provider on targets that has no sign-in there. If the user didn't say, ask whether to include them; to leave them out, re-extract with `--instances` listing the rest.
5. **Apply on each target**, in parallel. Through T3 (preferred): `delegate_task` with `target.environmentId` set to the target, and this task (fill in the payload verbatim; it holds no secrets):

   ```
   Run exactly this on this machine and report its full output. Do not edit any file yourself.
   S=$(ls ~/.agents/skills/t3-provider-sync/scripts/sync.py ~/.claude/skills/t3-provider-sync/scripts/sync.py 2>/dev/null | head -1)
   python3 "$S" apply <<'PAYLOAD'
   <payload.json contents>
   PAYLOAD
   If $S is empty, report "skill not installed" and stop. If it prints "no T3 settings at", report that path and stop.
   ```

   Use `apply --dry-run` instead when the user only wants to see what differs. Fallback when T3 can't reach a target but ssh can: `ssh <host> 'python3 ~/.agents/skills/t3-provider-sync/scripts/sync.py apply' < payload.json` (as the T3 user from step 1: `sudo -n -u <user> python3 ... --settings <path>`). If the skill isn't installed there, copy `sync.py` to a `mktemp -d` folder on the host (mode 755/644 so the T3 user can read it), run it from there and delete the folder afterwards.
6. **Pull** (the user wants another machine's settings here): delegate `python3 "$S" extract` to that machine, save the JSON it returns as `payload.json`, then `python3 "$S" apply --dry-run < payload.json`, show the diff, and run `apply` when the user wants it.
7. **Report per machine:** the change lines (`+` added, `~` changed) or `no changes`, the backup path, and instances that are new there and need a sign-in. A machine whose T3 is much older than the source may ignore keys it doesn't know; mention it if a target's output looks odd.

## Output of `apply`
`+ key = value` and `~ key: old -> new` lines, then `backup: <path>` and `written: <path>`. It retries if T3 saves the file during the merge and writes nothing after three tries. Undo on a machine: copy the newest `settings.json.bak.t3ps.*` back over `settings.json`.

## Notes
- Settings path: `$T3CODE_HOME/userdata/settings.json`, default `~/.t3/userdata/settings.json`; pass `--settings <path>` if T3 keeps it elsewhere.
- Writing settings that change the provider a delegated child runs on (e.g. `claudeAgent`) makes T3 restart that provider, which kills the child mid-command with "The provider event stream closed unexpectedly". The write has usually landed: don't re-run blindly, check with a read-only `apply --dry-run` (`no changes` = done) or a `settings.json.bak.t3ps.*` from that minute.
- A remote environment linked with `auto` access may ask the user to approve the delegated command. Tell them to watch for it.
- Tests: `python3 -m unittest discover -s tests` from the skill folder.
