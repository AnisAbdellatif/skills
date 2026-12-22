#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR=$(cd "$(dirname "$0")/.." && pwd)
PRUNE="$SKILL_DIR/scripts/prune-stale.sh"
RV="$SKILL_DIR/scripts/remote-verify.sh"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }

# (a) prune-stale.sh: deletes old-minus-new, ignores .. / absolute, no-op when equal
root="$tmp/root"
mkdir -p "$root/repo/sub"
: > "$root/repo/keep.txt"
: > "$root/repo/sub/stale.txt"
: > "$root/repo/stale2.txt"
: > "$tmp/outside.txt"

old="$tmp/old.manifest"
new="$tmp/new.manifest"
cat > "$old" <<EOF
repo/keep.txt
repo/sub/stale.txt
repo/stale2.txt
$tmp/outside.txt
../outside.txt
repo/../../outside.txt
..
EOF
cat > "$new" <<EOF
repo/keep.txt
EOF

deleted=$("$PRUNE" "$old" "$new" "$root" 2>"$tmp/prune.err")
[ -f "$root/repo/keep.txt" ] || fail "keep.txt was deleted"
[ ! -e "$root/repo/sub/stale.txt" ] || fail "sub/stale.txt was not deleted"
[ ! -e "$root/repo/stale2.txt" ] || fail "stale2.txt was not deleted"
[ -f "$tmp/outside.txt" ] || fail "outside.txt was deleted via unsafe path"

expected_deleted=$(printf 'repo/stale2.txt\nrepo/sub/stale.txt')
[ "$deleted" = "$expected_deleted" ] || fail "unexpected deleted list: [$deleted]"

noop_out=$("$PRUNE" "$new" "$new" "$root" 2>/dev/null)
[ -z "$noop_out" ] || fail "equal manifests deleted something: [$noop_out]"
[ -f "$root/repo/keep.txt" ] || fail "keep.txt deleted on equal manifests"

# (b) fake ssh/rsync: exit code pass-through (0 and 5) from linux-vm in a throwaway git repo
bin="$tmp/bin"
mkdir -p "$bin"
cat > "$bin/rsync" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$FAKE_RSYNC_LOG"
cat >> "$FAKE_RSYNC_LOG"
exit 0
EOF
cat > "$bin/ssh" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >> "$FAKE_SSH_LOG"
if printf '%s' "$*" | grep -q 'bash -s'; then
  cat > "$FAKE_SSH_STDIN"
  exit "${FAKE_SSH_EXIT:-0}"
fi
cat >/dev/null
exit 0
EOF
chmod +x "$bin/rsync" "$bin/ssh"

repo="$tmp/repo"
mkdir -p "$repo"
git -C "$repo" init -q
: > "$repo/a.txt"
: > "$repo/prüfung.py"

export FAKE_SSH_LOG="$tmp/ssh.log"
export FAKE_RSYNC_LOG="$tmp/rsync.log"
export FAKE_SSH_STDIN="$tmp/ssh.stdin"

for want in 0 5; do
  : > "$FAKE_SSH_LOG"
  : > "$FAKE_SSH_STDIN"
  set +e
  (cd "$repo" && PATH="$bin:$PATH" FAKE_SSH_EXIT="$want" "$RV" linux-vm -- true >/dev/null 2>&1)
  got=$?
  set -e
  [ "$got" = "$want" ] || fail "expected exit $want, got $got"
  grep -q 'bash -s' "$FAKE_SSH_LOG" || fail "fake ssh did not receive bash -s"
  grep -q '\.rv-files-all' "$FAKE_SSH_STDIN" || fail "remote script missing .rv-files-all"
  grep -q 'StrictHostKeyChecking=accept-new' "$FAKE_SSH_STDIN" || fail "missing accept-new"
  grep -q '\.deskbox-vm_known_hosts' "$FAKE_SSH_STDIN" || fail "missing known_hosts path"
done
grep -qxF 'prüfung.py' "$FAKE_RSYNC_LOG" || fail "a file with an accent in its name was not sent"
grep -q 'touch ~/build/repo-' "$FAKE_SSH_LOG" || fail "the build directory's date is not refreshed"
grep -q 'flock ~/build/repo-.*/\.lock rsync' "$FAKE_RSYNC_LOG" || fail "the copy does not take the run's lock"

# (c) clean works outside a git repo and passes days
: > "$FAKE_SSH_LOG"
(cd "$tmp" && PATH="$bin:$PATH" GUESTPILOT_DIR="$tmp/no-gp" FAKE_SSH_EXIT=0 "$RV" clean 7 >/dev/null 2>&1)
grep -q 'bash -s -- 7' "$FAKE_SSH_LOG" || fail "clean did not pass days=7"

echo "PASS"
