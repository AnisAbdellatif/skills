---
name: devbox-verify
description: Run builds, tests or lint in `devbox`, preferring the pre-configured VMs on `ts-asus-tuf` (`devbox-linux` and `devbox-win`) and falling back to the local `devbox` Linux image (OrbStack). Use when verification needs Linux, Windows, or toolchains missing on the Mac (SDK bindings, Elixir, CI parity).
---

# Verify in `devbox`

Try the libvirt VMs already set up on `ts-asus-tuf` first (via `guestpilot` MCP tools or `LIBVIRT_DEFAULT_URI=qemu+ssh://ts-asus-tuf/system`):

- **`devbox-linux`**: Debian 13 desktop guest with the `deskbox` toolchain. Manage/inspect with `guestpilot` (`vm_list`, `vm_start`, `vm_exec`, `vm_push`/`vm_pull`) or `virsh -c qemu+ssh://ts-asus-tuf/system`. Script reference: `~/dev/guestpilot/scripts/devbox-linux.sh`.
- **`devbox-win`**: Windows 11 (Tiny11) guest with QEMU guest agent and dev toolchain. Manage/inspect with `guestpilot` or `LIBVIRT_DEFAULT_URI=qemu+ssh://ts-asus-tuf/system ~/dev/guestpilot/scripts/devbox-win.sh status|run|clean|snapshot|revert`.

Notes:
- Both VMs live under `/var/lib/libvirt/images/` on `ts-asus-tuf` and may be `shut off` — start the one you need before running commands (e.g. `vm_start` or `virsh start`), and shut it down cleanly if you started it for a one-off check.
- Check `~/dev/guestpilot/README.md` for `guestpilot` backend setup and helper details.

## Local fallback (`devbox` Linux image on OrbStack)

If `ts-asus-tuf` or the VMs are unavailable (or you just need a quick Linux container locally), run `~/dev/dev-setup/scripts/devbox.sh run <cmd>` (cwd mounted at `/work`). Read `~/dev/dev-setup/docker/devbox/README.md` first: contents, build step, caches, limits (single source of truth).
