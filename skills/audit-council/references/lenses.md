# Bug-class lenses

The lens sets are L (correctness), S (security), P (performance), U (UI/UX and accessibility) and M (maintainability). `aims.md` says which sets an audit runs.

Each lens is one cross-cutting pass over the WHOLE repo for a single class of bug, with one agent per lens. The narrow focus is the point: grep for the patterns and follow them across files rather than reading top to bottom. Examples in brackets are real misses from a multi-platform Rust/Kotlin/Swift audit.

Every item has an ID. A lens agent must close **every** item with one of these:
- `FOUND`: findings listed, with their IDs.
- `CLEARED`: give evidence the problem is absent, as file:line of the guard or mechanism, or the exact search that came back empty and why that search is sufficient.
- `UNPROVEN`: say what blocked the check and what next check would settle it.
- `N/A`: say why the item doesn't apply to this repo.

"Looked, found nothing" is not `CLEARED`.

## L1. Shared state and locking
- **L1.1 Accessor timeline.** For each shared resource (files, firewall tables, virtual devices, kernel trace sessions, drivers, named pipes, mutexes, sockets, temp names):
  - list every accessor, including other processes, other instances, other users, the CLI next to the GUI, and uninstall;
  - list what each accessor creates, mutates and destroys, and under which lock.
  [a config-dir lock guarding a global nft table; a second process stopping a shared ETW session]
- **L1.2 Lock scope.** A lock that is per user or per directory guarding a system-wide resource. A lock file unlinked while someone still holds it.
- **L1.3 Read-modify-write without a lock across processes.** This loses updates. [two CLI edits, last write wins]
- **L1.4 Cleanup tears down a live peer's resources.** `Drop`, uninstall or `--reset` removing what another live instance owns.
- **L1.5 Wrapping counters used for equality.** [a `u8` generation]

## L2. Persistence and corruption
- **L2.1 In-place writes.** `write` instead of writing a temp file and renaming it, or write errors ignored.
- **L2.2 Parse errors become empty defaults,** and the next save overwrites the user's data. [corrupt rules file treated as empty]
- **L2.3 Multi-store operations not atomic.** Import or migrate applies store 1, then fails on store 3.
- **L2.4 Normalization differs** between store and compare, so entries can't be removed. [domain imported raw, removal compares normalized]
- **L2.5 Temp-file names shared** by several writers.
- **L2.6 Cleanup lists incomplete.** Grep every filename literal the code writes and diff that list against uninstall or reset.

## L3. Resource and IO lifecycle
- **L3.1 Resource inventory.** For every resource acquired at startup or at runtime (fd, handle, socket, child process, thread, task, qdisc or filter, driver, temp file), match it to an idempotent cleanup on each path: success, error, timeout, cancellation and repeated shutdown. [tun fd leaked on an early-error path; cleanup deleting a whole qdisc another tool shares]
- **L3.2 TCP half-close.** EOF in one direction closes both. [macOS relay, and the same bug again in the Android relay]
- **L3.3 Waiting inside a `select!` arm.** Shutdown or policy changes aren't seen during the wait, and the code acts after waking without rechecking.
- **L3.4 Ownership across FFI** (JNI, Swift, C) on early-error paths.
- **L3.5 Caches marked done before the operation succeeds,** so failures are never retried. [interface recorded before its tc filter installed]
- **L3.6 State discovered only on config change,** never on environment change (network switch, new interface, route change).

## L4. Trust boundaries and input
- **L4.1 Updater and installer.** The verified bytes differ from the installed bytes (TOCTOU), staging is user-writable, or cleanup deletes another instance's staged files.
- **L4.2 CLI and IPC numbers.** NaN, infinity, negatives or overflow reaching panicking constructors (`Duration::from_secs_f64`).
- **L4.3 Size caps that silently skip enforcement.** [ClientHello over 4 KB, so no SNI, so allowed]
- **L4.4 Fail-open defaults** when attribution or lookup fails.
- **L4.5 Identity from mutable or reusable data:** a PID instead of an audit token, or lowercased paths on a case-sensitive filesystem.
- **L4.6 Untrusted text** (input, files, network, repo content) reaching shell, SQL, paths, templates or deserializers.

## L5. Platform parity
- **L5.1 Status shown versus enforcement.** The UI reports a state the enforcing code doesn't apply (the badge reads the raw rule, enforcement reads the gated rule).
- **L5.2 Protocols outside the main path skip policy:** ICMP, IPv6 extension headers, UDP/443.
- **L5.3 Sibling implementations** (other OS backend, relay, store, parser) diverge on a behaviour the others handle. The parity phase runs this item per confirmed finding.

## L6. Liveness and threading
- **L6.1 Heartbeats or leases renewed from a UI or event-loop callback** that may stop running (window minimized).
- **L6.2 Blocking work on the UI thread:** spawning processes, scanning /proc.
- **L6.3 Cross-thread flags** without `@Volatile` or atomics, and stop/start ordering between executors.
- **L6.4 Tests that mutate global state** (atomics, environment variables, current directory) while running in parallel.

## S1. Untrusted input to sinks
- **S1.1 Input inventory.** List every entry point that takes outside data: network, IPC, files, CLI, environment, clipboard, deep links, intents, URL schemes, imports.
- **S1.2 Tracing to sinks.** Trace each input to shell, SQL, paths, templates, HTML, deserializers, regexes and format strings, and note the validation and canonicalization on the way.
- **S1.3 Path handling.** Traversal, symlink following, and paths opened in a world-writable location.

## S2. Privilege and authorization
- **S2.1 Privilege transitions** (sudo, pkexec, UAC, setuid, root daemons, Android signature permissions, entitlements). What does the elevated side trust from the unelevated side?
- **S2.2 Authorization gaps.** An authorization check missing or done on the client only, insecure direct object access, or a default that isn't deny.
- **S2.3 Exported components.** Exported Android components, open IPC endpoints, and sockets or pipes without restrictive permissions or ACLs.

## S3. Secrets and crypto
- **S3.1 Exposed secrets.** Committed secrets, or secrets in logs, crash reports, backups or world-readable files.
- **S3.2 Signature and certificate checks.** Is it the right key? Is the check done on the exact bytes that get used (TOCTOU)? Downgrade and rollback?
- **S3.3 Weak crypto or randomness.** Homemade crypto, ECB, static IVs or nonces, non-CSPRNG randomness used for security.

## S4. Local attack surface
- **S4.1 Temp and staging files.** Predictable names, user-writable directories, races between check and use.
- **S4.2 Files written by privileged code** into directories a less privileged user controls.
- **S4.3 Fail-open paths.** Attribution, lookup or parsing failure that allows traffic, access or execution.

## S5. Supply chain and delivery
- **S5.1 Dependency advisories.** Advisories matched to the resolved versions, with reachability classified as confirmed, unknown or not applicable.
- **S5.2 CI and release.** Workflow permissions, untrusted PR triggers, unpinned actions, secrets exposed to forks, release signing.
- **S5.3 Update channel.** Transport, signature, rollback protection, and what happens when it fails.

## S6. Data exposure and privacy
- **S6.1 Telemetry and logs.** What personal or usage data is collected, logged, exported or kept after uninstall.
- **S6.2 Backup and export.** File permissions, encryption, and validation on import.

## P1. Hot paths
- **P1.1 Hot-path map.** Identify the per-packet, per-frame, per-tick and per-request paths. Note allocations, clones, locks, logging and syscalls on them.
- **P1.2 Polling.** Work repeated on every tick that could be event-driven or cached: spawning processes, scanning /proc, re-parsing.

## P2. Complexity and growth
- **P2.1 Quadratic work.** O(n²) work or repeated scans over collections that grow with users, apps or connections.
- **P2.2 Unbounded growth.** Maps, caches, queues or logs with no eviction or cap. Memory that grows with uptime.

## P3. Blocking and IO
- **P3.1 Blocking on the wrong thread.** Blocking IO or waits on the UI thread or an async executor.
- **P3.2 Chatty IO.** Many small writes or queries, fsync in loops, N+1 access patterns.

## P4. Concurrency throughput
- **P4.1 Contended locks.** Locks held across IO or await points.
- **P4.2 Busy waiting.** Busy-wait or sleep-poll loops, timer resolution assumptions (1 ms sleep is about 15.6 ms on Windows by default), thundering herds.

## P5. Startup, power and footprint
- **P5.1 Cold start.** Work done at startup that could be lazy.
- **P5.2 Power on mobile.** Wakeups, wakelocks, background work, network keep-alives.
- **P5.3 Footprint.** Binary or app size, and assets shipped but unused.

## P6. Rendering
- **P6.1 Redraw rate.** Repaint or recomposition frequency. Do unchanged frames get redrawn? Are list keys stable? Is heavy work done in composables or render callbacks?

## U1. Accessibility
- **U1.1 Labels.** Interactive elements and images without accessible labels (contentDescription, accessibilityLabel, aria).
- **U1.2 Contrast and color.** Contrast below WCAG 2.2 AA, and state shown by color alone.
- **U1.3 Touch targets.** Targets smaller than 48dp (Android) or 44pt (Apple). Text that doesn't scale with dynamic type or font scale.
- **U1.4 Keyboard and focus.** Keyboard and focus navigation, focus order, and screen-reader announcements for state changes.

## U2. State and feedback
- **U2.1 Missing states.** Loading, empty, error and offline states missing or indistinguishable.
- **U2.2 Displayed state versus real state.** The UI shows something the backend doesn't enforce or that is out of date (see also L5.1).
- **U2.3 Destructive actions.** Actions without confirmation or undo. Errors with no recovery path.

## U3. Consistency and copy
- **U3.1 Wording.** Terminology, units and formatting differ between screens and platforms.
- **U3.2 Platform conventions.** Deviations from Material and the Apple HIG (navigation, back behaviour, dialogs) without a reason.

## U4. Internationalization
- **U4.1 Hardcoded text.** Hardcoded user-facing strings, string concatenation in place of templates, missing plurals.
- **U4.2 Locale formats.** Locale-unaware number, date and byte formatting. RTL layout.

## U5. Layout and responsiveness
- **U5.1 Layout breakage.** Small screens, rotation, window resize, large font scale and dark mode: clipping, overlap, unreadable text.

## U6. Flows
- **U6.1 First run and permissions.** Onboarding and permission prompts: is the reason explained, does denial degrade gracefully, can the user recover later?
- **U6.2 Dead ends.** Required steps that can't be discovered, and dead-end screens.

## M1. Dead and duplicate code
- **M1.1 Dead code.** Unreachable code, unused exports, obsolete flags, an old implementation left beside its replacement. Check reflection and registration before calling anything dead.
- **M1.2 Duplicated logic** that has to change together, such as the same bug fixed in only one copy.

## M2. Complexity hotspots
- **M2.1 Cognitive load,** not line count: god modules, deep nesting, boolean-mode APIs, thin pass-through layers.

## M3. Tests and enforcement
- **M3.1 Untested risk.** High-risk code (from triage) with no tests, and tests that can't fail.
- **M3.2 Gates that don't gate.** Skipped, quarantined or allowed-to-fail CI steps, and suppressed warnings.

## M4. Docs drift
- **M4.1 Docs contradicting code.** README, CLAUDE.md or architecture docs that contradict the code, or invariants the code relies on that aren't written down.

## Extending
After each audit, add every miss that a lens should have caught as a new numbered item, phrased as a pattern rather than as the project-specific bug.
