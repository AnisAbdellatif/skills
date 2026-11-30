#!/usr/bin/env bash
# Fails unless every manifest carries the same version. With an argument (a tag
# such as v1.2.0-beta.1, or a bare version) it must also equal that.
# Prints the version on success.
set -euo pipefail
cd "$(dirname "$0")/.."

# ADAPT: one line per manifest, constant or lockfile entry that embeds the
# version (grep the repo for the current version to find them all). Examples:
versions=(
  "pubspec.yaml=$(sed -nE 's/^version:[[:space:]]*([^+[:space:]]+).*/\1/p' pubspec.yaml)"  # Flutter: ignore +build
  # "Cargo.toml=$(sed -nE 's/^version = "(.*)"$/\1/p' Cargo.toml | head -1)"
  # "package.json=$(node -p 'require("./package.json").version')"
  # "pyproject.toml=$(sed -nE 's/^version = "(.*)"$/\1/p' pyproject.toml)"   # semver form here; PyPI normalizes on build
)

first=${versions[0]#*=}
for entry in "${versions[@]}"; do
  if [ -z "${entry#*=}" ] || [ "${entry#*=}" != "$first" ]; then
    echo "manifests disagree or a version is missing: ${versions[*]}" >&2
    exit 1
  fi
done

if [ $# -ge 1 ] && [ "${1#v}" != "$first" ]; then
  echo "version mismatch: wanted ${1#v}, manifests say $first" >&2
  exit 1
fi
echo "$first"
