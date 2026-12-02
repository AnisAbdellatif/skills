# Bug-class lenses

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

## Extending
After each audit, add every miss that a lens should have caught as a new numbered item, phrased as a pattern rather than as the project-specific bug.
