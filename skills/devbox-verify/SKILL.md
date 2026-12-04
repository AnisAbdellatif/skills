---
name: devbox-verify
description: Run builds, tests or lint in the `devbox` Linux image (OrbStack). Use when verification needs Linux or toolchains missing on the Mac (SDK bindings, Elixir, CI parity).
---

# Verify in the `devbox` Linux image (OrbStack)

Run `~/dev/dev-setup/scripts/devbox.sh run <cmd>` (cwd mounted at `/work`). Read `~/dev/dev-setup/docker/devbox/README.md` first: contents, build step, caches, limits (single source of truth).
