---
name: remote-verify
description: Run builds, tests or lint for a target OS (Linux, Linux VM and Windows) on the build server (`ts-homeserver`) instead of this Mac. Use for Linux desktop/Flutter builds, headless GUI tests, or to keep heavy builds off the laptop's battery. macOS builds stay local.
---

# Build and test on the build server

From anywhere inside a git repo (main checkout or worktree):
```
~/.agents/skills/remote-verify/scripts/remote-verify.sh linux flutter build linux --release
~/.agents/skills/remote-verify/scripts/remote-verify.sh linux flutter test --exclude-tags golden
~/.agents/skills/remote-verify/scripts/remote-verify.sh linux-gui flutter test integration_test
~/.agents/skills/remote-verify/scripts/remote-verify.sh linux cargo nextest run
```
Output streams back and the exit code is the command's.

## Targets
- `linux`: deskbox image (devbox + Flutter + GTK/libsecret; Rust, Python, Node, Dart, Elixir). Docs: `~/dev/dev-setup/docker/deskbox/README.md`.
- `linux-gui`: same, under Xvfb (1920x1080, software OpenGL) with D-Bus and an unlocked keyring. Rendering is llvmpipe: no hardware video decode, no GPU performance numbers.
- `windows`: the `deskbox-win` VM (Tiny11, helper, MSVC/Rust/Flutter/node/python toolchain). The synced tree is shipped into the guest at `C:\build\<repo>-<branch>\` (build output persists there; files deleted locally are not deleted in the guest) and the command runs there as the logged-in user, e.g. `remote-verify.sh windows cargo test`. guestpilot's Python suite runs there too (292 pass; 74 tests that run guest-side POSIX scripts locally or need AF_UNIX skip with a reason). Needs the guestpilot checkout (`GUESTPILOT_DIR`, default `~/dev/guestpilot`) with `scripts/deskbox-win.sh`. VM runs are serialized by `~/build/.vm.lock` on the server (one VM at a time; the host has 15 GB RAM); wrap any other VM use in `flock ~/build/.vm.lock`. Artifacts stay in the guest.
- `linux-vm`, `linux-vm-gui`: the `deskbox-vm` libvirt VM (Debian desktop, same toolchain, real kernel/systemd/desktop) instead of the container. The tree is tarred into `~/build/<repo>-<branch>/` in the guest (build output persists; stale synced files are pruned) and the command runs there in a login shell. `-gui` runs it on the autologin desktop (`DISPLAY=:0`). Starts the VM if it is off. Takes `~/build/.vm.lock` like `windows`, so one VM runs at a time. Artifacts stay in the guest.
- `macos`: run locally (exits 3).

## What it does
- Syncs the repo to `ts-homeserver:~/build/<repo>-<branch>/<repo>/` with rsync: no `.git`, **no git-ignored files** (secrets, `oauth_client.json`, `.env`, build output stay on the Mac). Untracked, non-ignored files are sent, and so is `pubspec_overrides.yaml` even when ignored, since it decides which dependencies build.
- Also syncs sibling path dependencies (`path: ../x` in `pubspec.yaml`/`pubspec_overrides.yaml`, `path = "../x"` in `Cargo.toml`), from beside the repo or, for a worktree, beside the main checkout. Add others with `--with ../dir`.
- Each branch gets its own directory, so its `build/` cache persists between runs (the first Flutter build is slow: fjs/kicksdk compile from Rust). Runs on the same branch are serialized with `flock`.
- Results stay on the server. To fetch an artifact: `rsync ts-homeserver:build/<repo>-<branch>/<repo>/<path> .`. Free space with `ssh ts-homeserver rm -rf build/<repo>-<branch>`.
- Clean build directories older than N days (default 14) on the server, Linux VM, and Windows VM with `remote-verify.sh clean [days]`.

## Rules
- Project rules still apply: a repo that forbids agent-run test campaigns or screenshots (Viewmux's AGENTS.md) forbids them on the server too unless it says otherwise.
- Push, sign and release from the Mac; the server holds no credentials.
- `REMOTE_VERIFY_HOST` overrides the host. Exit 4 means the server is missing `~/dev/dev-setup`: `rsync -a --exclude .git ~/dev/dev-setup/ ts-homeserver:dev/dev-setup/`, then `ssh ts-homeserver 'cd ~/dev/dev-setup && scripts/deskbox.sh build'`.
