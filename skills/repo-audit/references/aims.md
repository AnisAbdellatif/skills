# Audit aims

The aim decides five things: the triage profile (`plan --aim`), the hunt line in shard prompts, the lens sets, the baseline tools and the severity rubric. One audit can have several aims (`correctness,security`). The triage profile then takes the highest risk across them, the lenses are the union, and every finding gets one severity on its own aim's rubric.

If the user names no aim, use `correctness`. If they say "everything", use `correctness,security,performance` and ask before adding `ui`, which needs UI files and possibly a device.

## Materiality gate (all aims)
A finding needs a concrete trigger and a concrete consequence: wrong output, a crash, data loss, exposure, measurable slowness, or a user who can't complete a task. Pattern matches are candidates, not findings. Taste, theoretical purity, hypothetical scale and "could use X instead" are not findings. Put improvement ideas that pass the gate in a separate `Improvements` list, never mixed into the bugs.

## correctness (default)
- **Triage:** `--aim correctness`: OS resources, FFI and unsafe code, processes, locks, persistence, IPC, parsers.
- **Hunt line:** `Hunt correctness, concurrency, platform, error-handling and test-gap bugs.`
- **Lenses:** L1–L6.
- **Baseline:** build, the full test suite, the strictest linter the repo supports (`clippy -W clippy::pedantic`, Android lint, `-Wall`).
- **Severity:**
  - high: wrong behaviour on a normal path, data loss, or enforcement silently off;
  - med: needs an uncommon but realistic condition;
  - low: edge case, or cosmetic with a workaround.

## security
- **Triage:** `--aim security`: privilege, auth, crypto, signatures, IPC, updater, input parsing, secrets, CI.
- **Hunt line:** `Hunt security defects. For each: attacker (who, from where, with what access), entry point, path to the sink, impact. No attacker model, no finding.`
- **Lenses:** S1–S6, plus L4.
- **Baseline:** dependency audit (`cargo audit`/`cargo deny`, `npm audit`, `pip-audit`, `osv-scanner`), a secret scan (`gitleaks`/`trufflehog` if installed), `semgrep --config auto` if installed. Results are leads to confirm, not findings.
- **Severity:** exploitability times impact.
  - critical: remote or unprivileged attacker, code execution, privilege gain or exposure of secrets or user data;
  - high: needs local access or user interaction, with the same impacts;
  - med: limited impact, or hard preconditions;
  - low: hardening.

  Name CWEs where they fit.
- For a deep threat model or penetration test of one component, hand over to the `security-audit` skill. This aim is about breadth across the repo.

## performance
- **Triage:** `--aim performance`: loops on hot paths, IO, process spawning, timers, rendering, allocation-heavy code.
- **Hunt line:** `Hunt performance defects. For each: the path and how often it runs, the cost per run, the realistic scale, the user-visible effect, and the measurement that would confirm it.`
- **Lenses:** P1–P6, plus L6.1–L6.2.
- **Baseline:** follow the `perf-profiling` skill: run its `detect.py` on the snapshot, then the existing benchmarks, a release build, and one short profile of the main flow with an installed tool it lists. Record numbers with units, run count and the capture contract. If the skill isn't installed, use existing benchmarks and a release build only.
- **Evidence:** label each finding `measured` (numbers in perf-profiling's reporting format) or `static, unmeasured`. Verifiers name the measurement and tool (from perf-profiling) that would confirm an unmeasured finding.
- **Severity:** user-visible impact at realistic scale.
  - high: freezes, battery drain or unbounded growth;
  - med: measurable slowness on common paths;
  - low: a gain under 10%, or only at unrealistic scale.

  Micro-optimizations without a measurement aren't findings.

## ui (UI/UX and accessibility)
- **Triage:** `--aim ui`: UI code, layouts, resources, strings, view models.
- **Hunt line:** `Hunt UI/UX and accessibility defects. For each: screen and element, the guideline broken (WCAG 2.2 SC, Material, HIG) or the concrete task the user cannot complete, and who is affected.`
- **Lenses:** U1–U6, plus L5.1.
- **Baseline:** Android lint (accessibility checks), `axe`/Lighthouse for web, the platform's accessibility inspector. Take screenshots with the `run` skill or a device tool only if the user allows it. Without running the app, label rendering claims as static-only.
- **Severity:**
  - high: blocks a task, or makes it inaccessible to assistive technology;
  - med: confusing or inconsistent behaviour that causes errors;
  - low: polish.

  Taste is not a finding.

## maintainability
- **Triage:** `--aim maintainability`: large files, high fan-in, low test coverage.
- **Hunt line:** `Hunt maintainability defects that cause bugs or slow changes: duplication that must change together, dead code, complexity hotspots, untested risky code, docs that contradict code.`
- **Lenses:** M1–M4.
- **Baseline:** linter warnings, dead-code tools (`cargo udeps`, `knip`, `vulture`), test coverage if cheap to get.
- **Severity:**
  - high: has already caused a bug, or blocks a needed change;
  - med: recurring cost;
  - low: tidy-up.

  For a cleanup-only report, `ponytail-audit` may be cheaper.
