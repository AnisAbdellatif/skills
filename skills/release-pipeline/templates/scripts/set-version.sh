#!/usr/bin/env bash
# Sets the version everywhere scripts/check-version.sh looks and names the
# CHANGELOG's Unreleased notes after it:
#   scripts/set-version.sh 1.2.0          (stable, on main)
#   scripts/set-version.sh 1.2.0-beta.1   (beta, on dev)
# Commit every changed manifest and lockfile with it.
# The perl programs read $ENV{V}; single quotes keep the shell out of them.
# shellcheck disable=SC2016
set -euo pipefail
cd "$(dirname "$0")/.."

v=${1:-}
semver='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*)?$'
[[ $v =~ $semver ]] || { echo "usage: $0 <semver>  (got '$v')" >&2; exit 2; }

grep -qxF "## $v" CHANGELOG.md || grep -qx '## Unreleased' CHANGELOG.md ||
  { echo "CHANGELOG.md has no '## Unreleased' heading to rename" >&2; exit 1; }

# perl behaves the same on macOS and Linux (sed -i does not); first match only.
set_first() { V="$v" perl -0pi -e "$1" "$2"; }

# ADAPT: one line per place check-version.sh reads. Examples:
# Flutter keeps the +build suffix. If the app auto-updates, the build number must
# rise on every release of either branch: replace this line with one that bumps it.
set_first 's/^version:[^+\n]*/version: $ENV{V}/m' pubspec.yaml
# set_first 's/^version = ".*"$/version = "$ENV{V}"/m' Cargo.toml
# set_first 's/^  "version": ".*",$/  "version": "$ENV{V}",/m' package.json
# set_first 's/^version = ".*"$/version = "$ENV{V}"/m' pyproject.toml

grep -qxF "## $v" CHANGELOG.md || set_first 's/^## Unreleased$/## $ENV{V}/m' CHANGELOG.md

scripts/check-version.sh "$v" >/dev/null
echo "version set to $v"
