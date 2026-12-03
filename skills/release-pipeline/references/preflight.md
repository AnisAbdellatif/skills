# Pre-flight checklist and known CI traps

## How to build the checklist

- Derive it from the CI workflow: every command CI runs, with CI's exact
  flags, grouped by what was touched (always; each language or binding;
  scripts and workflows; release path; before a tag).
- Flags are where local and CI diverge: formatter line length, `--strict`,
  `-D warnings`, `--fatal-infos`. Copy them verbatim.
- When CI changes, change the checklist in the same commit.
- A check that can't run locally (missing toolchain) is named in the commit or
  PR, and that CI job is watched. Where practical, describe how to match the
  formatter by hand.
- End with the failure log table: `Date | Run | Failed | Missed check / fix`.
  Every red CI or release run gets a row; if no item would have caught it, add
  one. Installing the missing toolchain beats hand-formatting twice.

## Traps already paid for

| Failure | Rule |
|---|---|
| `npm publish --dry-run` refused a pre-release version; the first beta release failed | Every `npm publish` of a pre-release needs `--tag`. Always dry-run the release with a pre-release version set before the first beta. |
| shellcheck failed CI on SC2016 (`$ENV{..}` in single-quoted perl) and SC1007 (`CDPATH= cd`) | CI shellcheck fails on info-level findings. `# shellcheck disable=SC2016` with a one-line reason; `CDPATH=''`. |
| shellcheck step linted nothing | Lint `git ls-files '*.sh'`, not a glob that may match no file. |
| `dart format` failed in CI | CI used `--line-length 120`, the local default is 80. |
| `mix format --check-formatted` failed twice | No mix locally. Hand rules: an `assert pattern = call` over 98 columns breaks after `=`; a multi-line assert gets a blank line on both sides; a long list pattern puts one element per line. Better: install Elixir. |
| `mypy --strict` failed | `dict`/`list` need type arguments; tests import names from the module that exports them. |
| `gh workflow run release.yml` returned 404 | `workflow_dispatch` needs the workflow file on the default branch. |
| Node 20 deprecation warnings on every run | Use current action majors. |
| Deprecated or EOL runtime/runner/action used (Node 20, retired runner image) | Before any run, check Node, runner image, action majors and tool versions against their current supported releases; pin them; fix every deprecation warning in the dry-run log. |
| JS: unbound `window.fetch` threw "Illegal invocation" | Wrap it: `(...a) => globalThis.fetch(...a)`. |

Traps others paid for (from open-source projects; add the ones that apply):

| Failure | Rule |
| --- | --- |
| A beta became npm `latest` | Assert `npm view pkg dist-tags.latest` after publishing. |
| A library release broke dependents under a patch version | `cargo-semver-checks` (Rust), API diff tools elsewhere, in CI. |
| Notarization step passed but the app was rejected | Parse `notarytool` JSON `status`, `stapler validate`. |
| PyPI rejected a re-upload after a deleted file | File names are single-use; never rebuild a version. |
| Electron Windows update failed with `ERR_UPDATER_INSTALLER_VERSION_MISMATCH` (electron-updater 7) | Manifest version must equal the installer's ProductVersion: no `v`. |
| Any validly signed installer accepted as an Electron update (CVE-2026-49450) | Set `publisherName` in the Windows signing options. |
| Store rejected the build: build number already used | Derive it from the semver (`references/versions.md`). |

## Always-on items for any repo with this pipeline

```sh
for f in $(git ls-files '*.sh'); do bash -n "$f"; done
shellcheck $(git ls-files '*.sh')
actionlint
scripts/check-version.sh
```

Release path touched (`release.yml`, version scripts, a manifest's version):
`gh workflow run release.yml --ref <branch>` and `gh run watch`, with a
pre-release version set if a beta is next.
