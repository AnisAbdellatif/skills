#!/usr/bin/env bash
# Run a build/test command for a target OS on the build server, from inside a git repo.
#   remote-verify.sh <linux|linux-gui|windows|macos> [--with DIR]... [--] <cmd...>
# Syncs the repo (minus .git and git-ignored files) and its sibling path dependencies to
# ~/build/<repo>-<branch>/ on the server, then runs the command there in deskbox.
set -euo pipefail
HOST=${REMOTE_VERIFY_HOST:-ts-homeserver}
usage() { sed -n '2,5p' "$0" >&2; exit 2; }

[ $# -gt 0 ] || usage
target=$1; shift
withs=()
while [ $# -gt 0 ]; do
  case $1 in
    --with) [ $# -ge 2 ] || usage; withs+=("$2"); shift 2 ;;
    --) shift; break ;;
    *) break ;;
  esac
done
[ $# -gt 0 ] || usage

case $target in
  linux) mode=run ;;
  linux-gui) mode=gui ;;
  macos) echo "remote-verify: macOS builds run on this Mac; run the command locally." >&2; exit 3 ;;
  windows) mode=windows ;;
  *) usage ;;
esac

root=$(git rev-parse --show-toplevel)
name=$(basename "$root")
branch=$(git -C "$root" rev-parse --abbrev-ref HEAD)
# One directory per repo+branch: parallel agents on different branches never share a build/.
slug=$(printf '%s-%s' "$name" "$branch" | tr -c 'A-Za-z0-9._-' '-')
remote=build/$slug
# A worktree's siblings are usually not beside it; fall back to the main checkout's siblings.
main=$(git -C "$root" worktree list --porcelain | sed -n '1s/^worktree //p')

# Sibling path dependencies: `path: ../x` (pubspec) and `path = "../x"` (Cargo).
deps=$(cd "$root" && cat pubspec.yaml pubspec_overrides.yaml Cargo.toml 2>/dev/null \
  | grep -oE "path *[:=] *[\"']?\.\./[A-Za-z0-9._-]+" | sed -E 's#.*\.\./##' | sort -u || true)

files() { # what to send: git decides what is ignored (secrets, build output), not rsync, whose
  # filter rules misread gitignore (`!`) and, as macOS's openrsync, ignore it when deleting.
  # pubspec_overrides.yaml is sent although usually ignored: it decides which dependencies build.
  (cd "$1" && { git ls-files -co --exclude-standard 2>/dev/null \
                  || find . -type f ! -path './.git/*' | sed 's#^\./##'
                echo pubspec_overrides.yaml; } \
    | while IFS= read -r f; do if [ -f "$f" ]; then printf '%s\n' "$f"; fi; done | LC_ALL=C sort -u)
}

sync() { # local dir -> remote dir. No --delete: a manifest of what was sent last time removes
  # only files this script put there, never the server's build output.
  list=$(files "$1")
  printf '%s\n' "$list" | rsync -az --files-from=- "$1/" "$HOST:$2/"
  # shellcheck disable=SC2029
  printf '%s\n' "$list" | ssh "$HOST" "cd ~/$2 && cat > .rv-files.new && touch .rv-files \
    && LC_ALL=C comm -23 .rv-files .rv-files.new | xargs -r -d '\n' rm -f -- && mv .rv-files.new .rv-files"
}

# shellcheck disable=SC2029 # $remote is meant to expand locally
ssh "$HOST" "mkdir -p ~/$remote && { [ $mode = windows ] || test -x ~/dev/dev-setup/scripts/deskbox.sh; }" \
  || { echo "remote-verify: $HOST lacks ~/dev/dev-setup/scripts/deskbox.sh (sync dev-setup there)" >&2; exit 4; }
sync "$root" "$remote/$name"
for d in $deps "${withs[@]+"${withs[@]}"}"; do
  d=${d%/}; d=${d##*/}
  for src in "$(dirname "$root")/$d" "$(dirname "$main")/$d"; do
    if [ -d "$src" ]; then sync "$src" "$remote/$d"; continue 2; fi
  done
  echo "remote-verify: sibling '$d' not found next to $root or $main; skipped" >&2
done

echo "remote-verify: $HOST:~/$remote/$name ($target)" >&2
if [ "$mode" = windows ]; then
  # The deskbox-win VM: guestpilot ships the synced tree into the guest and runs the command there. It takes
  # ~/build/.vm.lock, so only one VM runs at a time (that lock also serializes runs on the same branch).
  gp=${GUESTPILOT_DIR:-$HOME/dev/guestpilot}
  [ -x "$gp/scripts/deskbox-win.sh" ] || { echo "remote-verify: $gp/scripts/deskbox-win.sh missing (set GUESTPILOT_DIR)" >&2; exit 4; }
  LIBVIRT_DEFAULT_URI=qemu+ssh://$HOST/system DESKBOX_WIN_HOST=$HOST exec "$gp/scripts/deskbox-win.sh" run "$slug" "$name" -- "$@"
fi
# shellcheck disable=SC2029 # the command is quoted with %q for the remote shell
# flock: two agents on the same branch run one after the other instead of clobbering build/.
# DESKBOX_OWNER: the container runs as root; its output is handed back to the server's user.
exec ssh "$HOST" "cd ~/$remote/$name && DESKBOX_OWNER=\$(id -u):\$(id -g) flock ~/$remote/.lock ~/dev/dev-setup/scripts/deskbox.sh $mode $(printf '%q ' "$@")"
