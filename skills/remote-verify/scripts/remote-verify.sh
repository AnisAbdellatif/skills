#!/usr/bin/env bash
# Run a build/test command for a target OS on the build server, from inside a git repo.
#   remote-verify.sh <linux|linux-gui|linux-vm|linux-vm-gui|windows|macos> [--with DIR]... [--] <cmd...>
#   remote-verify.sh clean [days]
# Syncs the repo (minus .git and git-ignored files) and its sibling path dependencies to
# ~/build/<repo>-<branch>/ on the server, then runs the command there in deskbox.
set -euo pipefail
HOST=${REMOTE_VERIFY_HOST:-ts-homeserver}
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
usage() { sed -n '2,6p' "$0" >&2; exit 2; }

vm_prelude() {
  cat <<'EOF'
set -euo pipefail
mkdir -p ~/build; exec 8>>~/build/.vm.lock
echo "waiting for the VM lock..." >&2; flock 8
export LIBVIRT_DEFAULT_URI=qemu:///system
vm=deskbox-vm
virsh domstate "$vm" | grep -q running || virsh start "$vm" >/dev/null
kh=$HOME/build/.deskbox-vm_known_hosts
touch "$kh"
SSH=(ssh -i "$HOME/.ssh/deskbox-vm" -o StrictHostKeyChecking=accept-new -o "UserKnownHostsFile=$kh" -o LogLevel=ERROR -o BatchMode=yes -o ConnectTimeout=5)
ip=
for _ in $(seq 60); do
  ip=$(virsh domifaddr "$vm" --source agent 2>/dev/null | awk '/ipv4/ && $4 !~ /^127\./ {sub("/.*","",$4); print $4; exit}')
  if [ -n "$ip" ]; then
    err=$("${SSH[@]}" "dev@$ip" true </dev/null 2>&1) && break
    if printf '%s' "$err" | grep -qiE 'host key verification failed|identification has changed'; then
      printf '%s\n' "$err" >&2
      exit 1
    fi
  fi
  ip=; sleep 5
done
[ -n "$ip" ] || { echo "deskbox-vm did not come up" >&2; exit 1; }
EOF
}

[ $# -gt 0 ] || usage
target=$1; shift
if [ "$target" = clean ]; then
  [ $# -le 1 ] || usage
  days=${1:-14}
  case $days in ''|*[!0-9]*) usage ;; esac
  # Clean host and Linux VM under .vm.lock first; release lock before deskbox-win.sh takes it.
  ssh "$HOST" "bash -s -- $(printf '%q ' "$days")" < <(vm_prelude; cat <<'EOS'
days=$1
while IFS= read -r d; do
  rm -rf -- "$d"
  printf 'removed (host): %s\n' "$d"
done < <(find ~/build -mindepth 1 -maxdepth 1 -type d ! -name '.*' -mtime +"$days")
"${SSH[@]}" "dev@$ip" "bash -s -- $days" <<'EOG'
set -euo pipefail
days=$1
[ -d ~/build ] || exit 0
while IFS= read -r d; do
  rm -rf -- "$d"
  printf 'removed (linux-vm): %s\n' "$d"
done < <(find ~/build -mindepth 1 -maxdepth 1 -type d ! -name '.*' -mtime +"$days")
EOG
EOS
)
  gp=${GUESTPILOT_DIR:-$HOME/dev/guestpilot}
  if [ -x "$gp/scripts/deskbox-win.sh" ] && grep -qE '(^|[[:space:]|])clean[[:space:]]*\)' "$gp/scripts/deskbox-win.sh"; then
    LIBVIRT_DEFAULT_URI="qemu+ssh://$HOST/system" DESKBOX_WIN_HOST="$HOST" \
      "$gp/scripts/deskbox-win.sh" clean "$days" \
      || echo "remote-verify: warning: deskbox-win.sh clean failed" >&2
  fi
  exit 0
fi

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
  linux-vm) mode=vm ;;
  linux-vm-gui) mode=vmgui ;;
  macos) echo "remote-verify: macOS builds run on this Mac; run the command locally." >&2; exit 3 ;;
  windows) mode=windows ;;
  *) usage ;;
esac

root=$(git rev-parse --show-toplevel)
name=$(basename "$root")
branch=$(git -C "$root" symbolic-ref --short HEAD 2>/dev/null || git -C "$root" rev-parse --abbrev-ref HEAD)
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
  (cd "$1" && { git -c core.quotepath=off ls-files -co --exclude-standard 2>/dev/null \
                  || find . -type f ! -path './.git/*' | sed 's#^\./##'
                echo pubspec_overrides.yaml; } \
    | while IFS= read -r f; do if [ -f "$f" ]; then printf '%s\n' "$f"; fi; done | LC_ALL=C sort -u)
}

sync() { # local dir -> remote dir. No --delete: a manifest of what was sent last time removes
  # only files this script put there, never the server's build output.
  # The run's lock is taken here too: a copy must not change files a running build reads.
  list=$(files "$1")
  { [ -z "$list" ] || printf '%s\n' "$list"; } \
    | rsync -az --rsync-path="flock ~/$remote/.lock rsync" --files-from=- "$1/" "$HOST:$2/"
  # shellcheck disable=SC2029
  { [ -z "$list" ] || printf '%s\n' "$list"; } | ssh "$HOST" "exec 9>>~/$remote/.lock; flock 9; cd ~/$2 && cat > .rv-files.new && touch .rv-files \
    && LC_ALL=C comm -23 .rv-files .rv-files.new | xargs -r -d '\n' rm -f -- && mv .rv-files.new .rv-files"
}

# touch: `clean` goes by this directory's date, which files deeper inside don't change.
# shellcheck disable=SC2029 # $remote is meant to expand locally
ssh "$HOST" "mkdir -p ~/$remote && touch ~/$remote && { case $mode in windows|vm|vmgui) true ;; *) test -x ~/dev/dev-setup/scripts/deskbox.sh ;; esac; }" </dev/null \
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
if [ "$mode" = vm ] || [ "$mode" = vmgui ]; then
  # The deskbox-vm VM: the server takes ~/build/.vm.lock (one VM at a time), starts the VM, tars the synced tree
  # into it over ssh and runs the command there in a login shell (toolchain on PATH). vmgui: on the autologin desktop.
  gui=0; [ "$mode" = vmgui ] && gui=1
  prune_sh=$(cat "$SCRIPT_DIR/prune-stale.sh")
  # shellcheck disable=SC2029
  exec ssh "$HOST" "bash -s -- $(printf '%q ' "$slug" "$name" "$gui" "$(printf '%q ' "$@")" "$prune_sh")" < <(vm_prelude; cat <<'EOS'
slug=$1; name=$2; gui=$3; cmd=$4; prune_sh=$5
cd ~/build/"$slug"
exec 9>>.lock; flock 9 # no copy from another run while the tree is packed
{ for m in */.rv-files; do [ -f "$m" ] || continue; p=${m%.rv-files}; sed "/^$/d; s#^#$p#" "$m"; done; } \
  | LC_ALL=C sort -u > .rv-files-all
{ cat .rv-files-all; printf '%s\n' .rv-files-all; } | tar -cf - -T - \
  | "${SSH[@]}" "dev@$ip" "mkdir -p build/$slug && { [ ! -f build/$slug/.rv-files-all ] || cp build/$slug/.rv-files-all build/$slug/.rv-files-all.old; } && tar -xf - -C build/$slug"
exec 9>&-
"${SSH[@]}" "dev@$ip" "if [ -f build/$slug/.rv-files-all.old ]; then bash -s -- build/$slug/.rv-files-all.old build/$slug/.rv-files-all build/$slug >&2; fi; rm -f build/$slug/.rv-files-all.old" <<<"$prune_sh"
env=; [ "$gui" = 1 ] && env="DISPLAY=:0 XAUTHORITY=/home/dev/.Xauthority "
"${SSH[@]}" "dev@$ip" "mkdir -p build/$slug/$name && cd build/$slug/$name && exec env ${env}bash -lc $(printf %q "$cmd")" </dev/null
EOS
)
fi
# shellcheck disable=SC2029 # the command is quoted with %q for the remote shell
# flock: two agents on the same branch run one after the other instead of clobbering build/.
# DESKBOX_OWNER: the container runs as root; its output is handed back to the server's user.
exec ssh "$HOST" "cd ~/$remote/$name && DESKBOX_OWNER=\$(id -u):\$(id -g) flock ~/$remote/.lock ~/dev/dev-setup/scripts/deskbox.sh $mode $(printf '%q ' "$@")"
