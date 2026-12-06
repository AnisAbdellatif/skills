---
name: avdslim
description: "Slim and speed up Android emulators (AVD) with avdslim. Use when an emulator eats RAM/CPU, boots slowly, won't boot, or shows a black screen; for instant golden-snapshot boots, low-RAM/headless AVDs, Studio/Flutter launches, or re-enabling disabled features. Triggers: avdslim, AVD, Android emulator RAM, emulator slow, emulator won't boot, qemu-system, lavapipe, lowram, golden snapshot, ps16k."
---
# avdslim
Zero-dependency Go CLI that cuts emulator host RAM (~8.5 GB to ~2.5 GB on Apple silicon) and idle CPU. It passes `-lowram` and `-gpu host`, tunes the AVD `config.ini`, disables ~45 bloat packages in the guest, and can bake a golden snapshot for ~1.5 s boots. Everything it changes in the guest is reversible with `avdslim off`.

## Workflow
0. **Discover devices**: run `adb devices` first to list ready devices. Prefer a running emulator (`emulator-*`) over a physical phone unless asked; boot an AVD (`avdslim start`) only if none is ready.
1. **Check the tool**: `avdslim version`. If missing, tell the user and offer `brew tap kdbhalala/avdslim https://github.com/kdbhalala/avdslim.git && brew install avdslim` (or `go install github.com/kdbhalala/avdslim/cmd/avdslim@latest`, or the one-line `install.sh`, which the user should run). Do not install silently.
2. **Diagnose first**: `avdslim doctor` is read-only (toolchain, AVDs, snapshots, 16K page overhead, software-GPU fallback, shim state, defaults file). `avdslim list` shows running emulators and saved AVDs.
3. **Pick the path** from the table below, run it, then verify with `avdslim measure` or `avdslim bench`.
4. For anything beyond this file, run `avdslim <command> --help` or read the README at github.com/kdbhalala/avdslim. Flags change between versions; trust `--help` over this file.

## Which command for which goal
| Goal | Run |
|---|---|
| Audit what costs RAM | `avdslim doctor` |
| Default slim launch (most users) | `avdslim tune-avd` then `avdslim start [avd\|index]` |
| Click ▶ in Android Studio, stay slim | `avdslim install-shim` (undo: `uninstall-shim`; not on Windows) |
| VS Code / Flutter | `avdslim start <avd>` first, then Run; or a `dart.flutterCustomEmulators` entry with `executable: avdslim`, `args: ["start","<avd>"]` |
| Slim without changing workflow | `avdslim watch` in the background |
| Slim an already-running emulator | `avdslim on` |
| ~1.5 s instant boot | `avdslim bake [avd]` (`--headless` for CI) |
| Keep my test apps/logins in the snapshot | launch, set up, then `avdslim snapshot` (alias `bake --live`) |
| Back to stock cold boots | `avdslim unbake` |
| Undo all guest changes | `avdslim off` / `restore` (also `unbake` if baked) |
| Re-enable one feature or app | `avdslim enable <feature\|alias\|package>` (see `references/enable-features.md`) |
| Black screen after stop/start | `avdslim repair [serial]` (needs `adb root`; Play Store images: cold boot with `-wipe-data`) |
| Lower CPU | `avdslim start --low-cpu` (bake with it too; snapshots don't cross) |
| Multi-window / split-screen testing | `avdslim start --no-lowram` |
| Stock services untouched | `avdslim start --no-slim` |
| New pre-tuned AVD | `avdslim create <name> [--api=N --device=pixel_6 --ram=2048]` |
| Restart with clean cache | `avdslim restart [serial]` |
| Stop, optionally refresh snapshot | `avdslim stop` (`--snap` saves state, `-f` forces) |
| Memory numbers | `avdslim measure [serial]` (host footprint/RSS + guest `dumpsys meminfo`), `avdslim bench` |
| See what gets disabled | `avdslim profiles` |

## Command reference (v1.0.17)
- `start|run|launch [avd]`: low-memory flags + auto-slim on boot; restores the golden snapshot if one exists. Flags: `--no-slim --no-lowram --headless --cold --ram=<MB> (default 1536) --low-cpu`. No argument opens a numbered menu.
- `tune-avd [avd]`: edits `config.ini` (`hw.ramSize`, `hw.gpu.mode=host`, no cameras/audio threads), purges stale `hardware-qemu.ini` and snapshots, keeps `config.ini.bak`. Flags `--ram=` (1536), `--heap=` (256). Turns quick boot off, so IDE launches are cold boots unless `start` or the shim is used.
- `on [device]`: flags `--aggressive` (also disables the Play Store updater), `--keep=<package>`, `--no-anim`, `--skip=<groups>`. Groups: `animations bluetooth bglimit sync location setup`. Defaults: animations on, `background_process_limit` and `max_cached_processes` = 4, auto-sync off, location off.
- `watch`: same options as `on`; slims any emulator that boots.
- `restore|off`: re-enables disabled packages, restores each setting to its previous value.
- `enable <target> [device] [--all]` / `disable <host-feature> [avd]`: see reference file.
- `bake [avd]`: `--ram --aggressive --skip --headless --live --low-cpu`. `snapshot|snap` captures the running emulator.
- `unbake`, `repair`, `restart`, `stop|kill`, `create`, `measure`, `bench`, `doctor`, `profiles`, `list`, `install-shim`, `uninstall-shim`, `version`.
- Defaults file (flags applied to `on watch tune-avd create start bake snapshot install-shim`; CLI flags win; `#` comments): macOS `~/Library/Application Support/avdslim/defaults`, Linux `~/.config/avdslim/defaults`. Example line: `--ram=2048 --skip=animations --keep=com.google.android.apps.maps`. The shim reads `--ram` at every launch; no reinstall needed.
- CI: GitHub Action `kdbhalala/avdslim@v1` with `ram: '1536'`, `install-shim: 'true'`.

## What it never touches
Firebase Cloud Messaging, Firebase Auth / Google Sign-In (`gms` core), Android System WebView, Flutter/React Native/native debugging, localhost sockets, Metro (`:8081`), `adb reverse`. `com.google.android.bluetooth` is boot-critical on Android 16+ and is never disabled (versions ≤ 1.0.8 did, hence `repair`).

## System image advice
- Use **Google APIs (4 KB)**: runs at 1536 MB, allows `adb root`, no Play Store updater. `create` only picks these.
- Avoid **Google Play** images: ~40% more RAM, no `adb root`.
- Avoid **`ps16k`** images: QEMU forces a 4096 MB RAM floor, ignoring `--ram`. Use only to debug 16K native alignment.
- Root causes of a bloated emulator: `hw.gpu.mode=auto` falling back to lavapipe (~4 GB of software-render buffers), 16K images, bloat daemons, stale snapshots.

## Gotchas
- **Shutdown**: stop emulators with `avdslim stop` or `adb -s <serial> emu kill`. Never `kill -9` / `pkill -9` qemu: a hard kill leaves userdata dirty, so cold boots hang and `boot_completed` never flips (or show a black screen). Recover by booting once with `-wipe-data`; for a black screen caused by slimming, run `avdslim repair [serial]` (needs `adb root`).
- **SDK root & tool servers**: exporting `ANDROID_HOME` in your shell does not reach an already-running tool server; check which SDK root `avdslim` sees with `avdslim doctor`.
- After an emulator update in Android Studio, the SDK Manager replaces the shim: re-run `install-shim` (`doctor` and `watch` warn). An update can also invalidate the golden snapshot: re-run `bake`.
- After upgrading avdslim, re-run `install-shim` so Studio launches pick up host-feature markers.
- Host features (`audio camera dpad bootanim`) live in `config.ini`: they need a cold boot (`avdslim restart <avd>`) and a re-`bake` if a snapshot exists.
- A snapshot baked with `--low-cpu` does not restore without it, and vice versa.
- After `bake`, `off` alone is not enough: also `unbake`, since the snapshot is slimmed.
- `create` needs SDK Command-line Tools (`avdmanager`) and Java 17+; it never downloads images or accepts licenses, it prints the `sdkmanager` command instead.
- Windows builds are community-tested; `list` and `measure` show no host memory there.
- `--low-cpu` renders the guest at 30 Hz: not for animation work or screen recordings. Measured on an M5 Pro, headless Pixel 8: stock 7.6 cores / 5.5 GB, `start` 1.5 cores / 3.7 GB, `--low-cpu` 1.0 core / 3.8 GB.
- Run `adb`-dependent commands only with an emulator up; multiple emulators: pass an index (`1`), serial (`emulator-5554`) or AVD name, or `--all` for `enable`.
- Trademark: names `AVD-SLIM` and `avdslim` are not MIT; use only official channels (see TRADEMARKS.md in the repo) and verify releases with `shasum -a 256 -c checksums.txt --ignore-missing`.
