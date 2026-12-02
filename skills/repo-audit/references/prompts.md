# Prompt templates

Fill the `<...>` parts. Every prompt is self-contained, since children don't see the parent's history. Always put the work dir, the read-only rule and the output contract in it.

## Shard reviewer
```
Review part of the repo at <REPO> for bugs and worthwhile improvements. READ-ONLY: no edits, commits or destructive commands.
Your files (and only these; read others just to follow a call): <AUDIT_DIR>/<shard>.txt
Project invariants, if present: <REPO>/ARCHITECTURE.md, <REPO>/CLAUDE.md.
Hunt correctness, concurrency, platform, security, error-handling and test-gap bugs. Verify every claim by reading the code; label anything unverified.
Write two files:
1. <AUDIT_DIR>/findings-<label>.md : one entry per finding:
   ID (<P>1, <P>2...) · severity high/med/low · file:line · description · concrete failure scenario · suggested fix
2. <AUDIT_DIR>/manifest-<label>-r<N>.tsv : one line per file in your list, tab-separated:
   <path>\t<reviewed|partial|not-reviewed>\t<note>
   `reviewed` means you read the whole file. Its note must name at least one `backticked` identifier from the file and say what you checked.
   Be honest: an unread file marked `reviewed` defeats the audit. `partial`/`not-reviewed` are fine; you will get another round.
Final answer: path of both files plus a one-line count.
```

## Coverage follow-up (rounds 2..N)
```
Continue the review of <REPO> (READ-ONLY). Previous findings: <AUDIT_DIR>/findings-<label>.md (append new ones, continue the IDs).
These files from your list are not yet proven reviewed:
<paste `check` output MISSING/UNPROVEN lines>
Review each of them fully now. Write <AUDIT_DIR>/manifest-<label>-r<N>.tsv with a line for each of those files (same format and rules as before).
```

## Lens pass
Same as the shard reviewer, but the scope is the whole repo and the instruction is:
`Hunt ONLY this bug class: <lens section from lenses.md>. Grep for the patterns, follow them across files. No manifest.`

## Cross-verification (one per model)
```
Project: <REPO>. READ-ONLY. Your findings: <AUDIT_DIR>/findings-<you>.md. Other reviewers' findings: <others>.
1. List the other findings that duplicate yours as "already found: X = Y".
2. Verify each remaining one against the code: CONFIRMED / PARTIAL / REFUTED, quote the decisive code, give a corrected severity. Do not take claims on trust.
3. For each CONFIRMED/PARTIAL: why did you miss it? (file not opened, skimmed, assumed fine, bug-class blind spot...). Be specific.
4. Report new bugs noticed while verifying.
Write <AUDIT_DIR>/verify-<you>.md; final answer: its path plus counts.
```

## Fix group
```
Fix the findings listed in <AUDIT_DIR>/group-<X>.md (scope, file ownership, finding list).
Work ONLY in worktree <WT> (branch <BRANCH>). Another agent fixes another group in parallel: don't touch files it owns; skip and report fixes that need them.
Re-verify each finding first; smallest correct fix; a focused test where practical; build and test.
Commit logically with conventional messages. Don't merge, rebase or remove the worktree.
Final answer: per finding FIXED (sha, test) / SKIPPED (why) / UNVERIFIED; test output; `git log --oneline <BASE>..HEAD`.
```

## Fix review (cross-model)
```
Review branch <BRANCH> (worktree <WT>, diff `git diff <BASE>...<BRANCH>`) against the findings in <AUDIT_DIR>/group-<X>.md. READ-ONLY.
For each fix: correct? complete? regressions or new bugs? tests meaningful? Verdict per finding APPROVE / CHANGES (with exact reason).
Overall: APPROVE or REQUEST CHANGES. Final answer: verdict list.
```
