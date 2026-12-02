---
name: repo-audit
description: Multi-agent whole-repository bug audit with enforced file coverage. Shards the repo, has reviewer subagents (optionally several models) report a per-file coverage manifest and re-review missing files until every file is proven reviewed, runs bug-class lens passes and a platform-parity pass, cross-verifies findings between models (with "why did you miss it" analysis), and can optionally fix findings in parallel worktrees with cross-model fix review and an integration merge. Use for "audit the whole repo", "have several models review the project", "find bugs across the codebase", "cross-check reviewers", or a full-coverage review. Not for reviewing a single diff or PR (use code-review) or for a security-only audit (use security-audit).
---

# Repo audit

The audit's recall depends on **which files get read**, not on which model reads them. In the run this skill comes from, two strong models overlapped on only about 4 of 34 findings. Every miss they admitted to was a file they never opened or a bug class they never considered. So this skill enforces coverage and gives each agent a separate focus. More models alone does not help.

Read `references/prompts.md` (templates) and `references/lenses.md` (bug-class checklists) before spawning anything. Use `model-chooser` for each subagent. When the user names models, use them.

## Modes
- **full**: shards with coverage loop, then lens passes, then parity, then cross-verify. Optionally fix.
- **lite**: lens passes and parity only, with no shards or cross-verify. Cheap, and still catches the cross-cutting classes.

State the expected agent count before starting. A full run on a mid-size repo is about 10–15 agents.

## Setup
1. Make the audit dir: `AUDIT=/tmp/audit-<repo>-<date>`. It holds findings, manifests and verification files. Never write to the repo during review.
2. Make the shards: `python3 <skill>/scripts/coverage.py plan <repo> $AUDIT/shards [--budget 2500]`. That gives about 2.5k lines per shard, with directories kept together.
   - You may regroup shards by component, for example one platform per shard. Keep two rules: every file stays in exactly one shard, and a shard stays under about 3k lines.
   - The cross-cutting bugs are caught by the lens passes, so shards can stay narrow.
3. Note whether `ARCHITECTURE.md`/`CLAUDE.md` state the invariants: which resources are system-wide, fail-open vs fail-closed, persistence rules. If they don't, recommend adding them in the report. Reviewers check stated invariants far better than they work them out.

## Phase 1: shard review with coverage loop
For each shard, spawn a reviewer (Shard reviewer template). With several models, give each model a share of the shards and rotate them, so every model sees different code.

When a reviewer returns, run:
```
python3 <skill>/scripts/coverage.py check <repo> $AUDIT/shards/shard-XX.txt $AUDIT/manifest-<label>-r1.tsv [r2.tsv ...]
```
- Pass every round's manifest in order. Later rounds override earlier ones.
- Exit 0 means every file is `reviewed`, with a note citing a real identifier from that file.
- Exit 1 prints `MISSING` lines (absent, `partial` or `not-reviewed`) and `UNPROVEN` lines (marked reviewed, but the note cites nothing from the file).

**Loop until it exits 0:**
1. Send the same reviewer the follow-up prompt containing only the MISSING/UNPROVEN files. Use `SendMessage`/continue the agent when you can, so it keeps its context. Otherwise start a new agent with the shard's findings file.
2. Run `check` again with all of the shard's manifests.
3. **Bound:** at most 4 rounds per shard.
   - Files still missing after 2 rounds: split them out to a fresh agent with only those files, since context exhaustion is the usual cause.
   - Files still missing after round 4: list them in the report as **unreviewed**. Never drop them silently.

The identifier check is a cheap guard, not proof. Spot-check one `reviewed` note per shard against the file yourself.

## Phase 2: lens passes
For each lens in `references/lenses.md`, spawn one whole-repo agent (Lens template). In full mode, run the lenses relevant to the repo's stack. In lite mode, run all of them. These catch bugs that span files and platforms, such as a lock scoped to one directory guarding a system-wide resource, which no single shard can see.

## Phase 3: parity pass
Take the merged list of confirmed findings and give it to one agent: "for each finding, search sibling implementations (other OS backend, other relay, other store or parser) for the same pattern". It's cheap and it pays off: a half-close bug found on macOS also existed in the separate Android relay.

## Phase 4: cross-verification (when there are several models)
1. Number the findings per model (O1.., G1..).
2. Give each model the others' findings (Cross-verification template). That covers dedup, CONFIRMED/PARTIAL/REFUTED with quoted code, corrected severity, why it missed each one, and new bugs.
3. Then:
   - drop REFUTED findings;
   - take the corrected severities for PARTIAL ones;
   - add the "new" findings;
   - turn every miss reason that names a bug class into a new pattern in `lenses.md`. That edit happens in the skill repo, so propose it to the user.

## Report
For each model:
- findings: severity, file:line, one line each;
- verification verdicts;
- miss reasons.

Then:
- **Consolidated:** a list ranked by fix order, with duplicates merged.
- **Coverage:** files reviewed out of the total per shard, plus the remaining **unreviewed** files and why.
- **Not checked:** anything left unbuilt or unrun, and platform behaviour that wasn't verified.

## Optional fix phase (only when the user asks)
1. **Group by file ownership, not by severity**, so that groups can merge without conflicts.
   - Shared files: split by region (for example lock code versus persistence code in `engine.rs`), or give the file to one group.
   - Write `$AUDIT/group-<X>.md` with scope, the files owned, the files that must not be touched, and the finding IDs.
2. One worktree per group: `git worktree add ../wt/<repo>/<slug> -b fix/<slug> <base>`, where the base is the branch that was audited. Spawn one fixer per group (Fix group template).
3. Once both finish, each model reviews the other group's branch (Fix review template). For CHANGES verdicts:
   - small ones, fix yourself;
   - otherwise send them back to that group's fixer, at most 2 rounds.
4. Integration:
   1. Create `fix/<name>` from the base and merge both branches with `--no-ff`.
   2. Resolve any conflict by reading both sides; never pick one side blindly.
   3. Run the full build and tests, plus lint or format checks where the project has them, on every platform target you can reach. Use the project's Linux container for Linux-only code.
   4. Report conflicts, regressions, and the code that couldn't be built (other OS, Kotlin/Swift without a toolchain).
5. Don't merge into `main`/`dev`, and don't remove worktrees, unless asked.

## Failure handling
- A provider or account error means: report it, don't retry it, and ask the user for a substitute or a skip. That follows the user's delegation rules.
- An agent returns without its manifest: treat every file in its shard as MISSING and run the coverage loop.
- Duplicate findings across shards are expected. Merge them in the consolidated list.
