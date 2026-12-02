# Bug-class lenses

Each lens is one cross-cutting pass over the WHOLE repo, looking for a single class of bug. One lens per agent. Its value comes from narrow focus, so the agent greps for the patterns below and follows them across files rather than reading top to bottom. Examples in brackets are real misses from a multi-platform Rust/Kotlin/Swift audit.

## 1. Shared state and locking
- A lock guards a per-user or per-dir resource while the thing it protects is system-wide (firewall tables, virtual devices, kernel trace sessions, drivers, named pipes). [config-dir lock around a global nft table]
- Fixed names for global resources such as a trace session, mutex, socket or temp file, which a second instance stops, deletes or overwrites. [the second process stops the ETW session it shares with the first]
- Read-modify-write over a file with no lock across processes means lost updates. [two CLI edits, last write wins]
- Cleanup paths (`Drop`, uninstall, `--reset`) that tear down resources another live instance owns, or that unlink a lock file someone still holds.
- Counters that wrap (a `u8` generation) when that wrap affects equality checks.

## 2. Persistence and corruption
- In-place `write` instead of writing a temp file and renaming it. Write errors ignored.
- A parse error on load becomes an empty default, and the next save overwrites the user's data. [corrupt rules file treated as empty]
- Multi-store operations (import, migrate) that apply store 1, then fail on store 3. They must be staged and validated before anything is committed.
- Data normalized one way when stored and another way when compared, which leaves entries that can't be removed. [domain imported raw, removal compares normalized]
- A shared temp-file name used by several writers.
- Uninstall or reset lists that miss files the code writes. Grep every filename literal and compare it with the cleanup list.

## 3. IO and connection lifecycle
- TCP half-close: EOF in one direction closes both. [found on macOS, and the same bug again in the Android relay]
- Waiting (sleep, pacing) inside a `select!` arm, so shutdown or policy changes aren't seen. After waking, the code acts without rechecking.
- Ownership of descriptors or handles across FFI (JNI, Swift, C): leaks on early-error paths.
- Caches marked "done" before the operation succeeds, so a failure is never retried. [interface recorded before its tc filter installed]
- State discovered only on config change, never on environment change (network switch, new interface, route change).

## 4. Trust boundaries and input
- Updater and installer: the bytes verified differ from the bytes installed (TOCTOU), staging lives in a user-writable directory, cleanup deletes another instance's staged files.
- CLI and IPC numbers: NaN, infinity, negatives and overflow reaching panicking constructors (`Duration::from_secs_f64`).
- Size caps that silently skip enforcement. [ClientHello over 4 KB, so no SNI, so allowed]
- Fail-open defaults when attribution or lookup fails ("unknown owner, allow forever").
- Identity taken from mutable or reusable data (a PID instead of an audit token, lowercased paths on a case-sensitive filesystem).

## 5. Platform parity
- For every confirmed finding, search sibling implementations (other OS backends, other relay, other store) for the same pattern. This is the cheapest high-yield pass.
- Features the UI shows as active but a platform doesn't enforce (status badge reads the raw rule, enforcement reads the gated rule).
- Protocols outside the main path (ICMP, IPv6 extension headers, UDP/443) that skip the policy check.

## 6. Liveness and threading
- Heartbeats or leases renewed from a UI or event-loop callback that may stop running (window minimized).
- Blocking work (spawning processes, scanning /proc) on the UI thread.
- Cross-thread flags without `@Volatile`/atomics, and stop/start ordering between executors.
- Tests that mutate global state (atomics, environment variables, current directory) while running in parallel.

## Extending
After each audit, add every miss that a lens should have caught here, phrased as a pattern, not as the project-specific bug.
