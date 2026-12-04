---
name: worktree-workflow
description: One git worktree per top-level agent when several agents may edit the same repo. Use before the first edit in a git repo for any non-trivial change (feat/refactor, multi-file or long-running work), when another agent is active in the repo, or when deciding branch names.
---

# Parallel work: one worktree per agent

Applies to top-level agents (own session), not subagents. Several agents may work on the same repo at once. Skip for read-only tasks and non-git directories.

- Precheck first, reason briefly whether a worktree is needed. Skip it (edit the main checkout, still never commit big work to `main` unasked) for a small, quick fix (typo, one-line/config/doc tweak) when no other agent is active in the repo. Check activity with `git worktree list`, `git status` (uncommitted changes you did not make) and recent branches. Use a worktree for any larger feat/refactor, multi-file or long-running change, and ALWAYS when another agent is working or changing files in the repo at the same time. When unsure, use a worktree.
- Create your own worktree and branch from the default branch: `git worktree add ../wt/<repo>/<slug> -b <type>/<slug> main` (`<repo>` = the repo's directory name, `<slug>` = the branch slug, so `fix/login` goes in `../wt/<repo>/login`). Work only inside it; never commit to `main`.
- Branch names use a conventional prefix: `feat/`, `fix/`, `refactor/`, `docs/`, `chore/`, `test/`, `perf/`, then a short kebab-case slug (`fix/login-redirect`).
- Subagents use the worktree and branch of the agent that spawned them, unless the orchestrator says otherwise.
- Commit on your branch. When done: do NOT merge, rebase onto `main`, remove the worktree or branch, or message an orchestrator (there may be none). Report the result, stop, and wait; the branch and worktree are handled later, or more work arrives in the same session.
