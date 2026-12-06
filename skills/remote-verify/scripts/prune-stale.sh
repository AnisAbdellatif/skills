#!/usr/bin/env bash
# Remove files listed in old-manifest that are absent from new-manifest under root.
#   prune-stale.sh <old-manifest> <new-manifest> <root>
set -euo pipefail

if [ $# -ne 3 ]; then
  echo "usage: $0 <old-manifest> <new-manifest> <root>" >&2
  exit 2
fi

old=$1
new=$2
root=$3

[ -f "$old" ] || exit 0
[ -f "$new" ] || { echo "prune-stale: missing new manifest: $new" >&2; exit 1; }
[ -d "$root" ] || { echo "prune-stale: missing root: $root" >&2; exit 1; }

while IFS= read -r p; do
  [ -n "$p" ] || continue
  case $p in
    /*|.|./) echo "prune-stale: refusing unsafe path: $p" >&2; continue ;;
  esac
  case "/$p/" in
    */../*) echo "prune-stale: refusing '..' path: $p" >&2; continue ;;
  esac
  target="$root/$p"
  if { [ -e "$target" ] || [ -L "$target" ]; } && { [ ! -d "$target" ] || [ -L "$target" ]; }; then
    rm -f -- "$target"
    printf '%s\n' "$p"
    dir=$(dirname "$p")
    while [ "$dir" != "." ] && [ "$dir" != "/" ]; do
      rmdir -- "$root/$dir" 2>/dev/null || break
      dir=$(dirname "$dir")
    done
  fi
done < <(LC_ALL=C comm -23 <(LC_ALL=C sort -u "$old") <(LC_ALL=C sort -u "$new"))
