# Registries: pre-releases, publishing, supply chain

## How each destination treats a beta

Check every registry's behaviour before assuming; these are verified.

| Destination | Beta handling | Trap |
|---|---|---|
| GitHub Releases | `gh release create ... --prerelease` | `releases/latest` never returns a pre-release, so it can't serve a beta channel |
| npm | `npm publish --tag <word>`: `beta` for `-beta.N`, `next` if the word is numeric, `latest` only for stable | Every `npm publish` of a pre-release, `--dry-run` included, refuses without `--tag`. Give the dry-run step a fixed tag (`--tag dry-run`). This cost a release. Widely reported but not in npm's docs: the **first** publish of a new package becomes `latest` whatever `--tag` says, so make a package's first version stable, or test with a throwaway package. After publishing, assert `npm view pkg dist-tags.latest` is the expected stable. |
| PyPI | Version normalizes: `0.4.0-beta.1` becomes `0.4.0b1`; pip needs `--pre` or `==` | Version checks must compare normalized forms (`packaging.version.Version`). File names are single-use forever, even after the project is deleted (docs.pypi.org troubleshooting): upload every sdist/wheel from one job after all builds; `skip-existing` is safe only when re-uploading the same build. |
| crates.io | Native semver pre-release; cargo skips it unless asked | Publishing is permanent and per crate: publish dependencies first and crates.io last among destinations. Run `cargo-semver-checks` in CI for libraries. The first publish of a new crate may need a token before trusted publishing can be configured [unverified]. |
| hex | Native; mix skips it unless asked | none |
| pub.dev | Native. Automated-publishing tag pattern `v{{version}}`; the docs' example workflow filter `'v[0-9]+.[0-9]+.[0-9]+'` misses `v1.2.0-beta.1`, so trigger on `v*` | Accepts automated publishes from **tag pushes only**, never `workflow_dispatch`. A dispatched re-run must leave pub out; publish by hand from a clean tag checkout. The first version of a package must go up by hand. Recipe: environment `pub-dev`, job `permissions: id-token: write`, `dart-lang/setup-dart`'s reusable `publish.yml` workflow or `dart pub publish --force` after `setup-dart`. |

## Multi-package / multi-registry repos

- One version everywhere (pre-releases don't satisfy `^` ranges, see
  `references/versions.md`, monorepos). `check-version.sh` reads every manifest
  (Cargo workspace version and the internal dependency requirement,
  `package.json`, `mix.exs`, `pyproject.toml`, `pubspec.yaml`, constants such as
  a native-asset build hook's `const version`) and fails on any disagreement.
- Order: builds (read-only permissions) → GitHub release created → binary
  assets uploaded → publish jobs, which start only after every build and upload
  succeeded. One failed target holds every registry back.
- Every publish job skips a version its registry already has (PyPI and
  crates.io per file / per crate), so re-running a release is idempotent.
- If packages embed checksums of release assets (hex `checksum-*.exs`, pub
  `hook/checksums.json`): never replace an asset (see
  `templates/scripts/upload-release-assets.sh`), pack tarballs reproducibly
  (one entry, owner 0, fixed mode, commit time as mtime, `gzip -n`), and have
  the publish job verify the release's bytes equal this run's build before
  publishing. Test the package the way a user gets it (binary downloaded from
  the release, no compiler on `PATH` to fall back to).
- A selective re-run input (`only=hex,crates`) on `workflow_dispatch` is worth it
  once there are 3+ registries. Validate it in the plan job: an unknown job name
  fails the run.
- Concurrency: one queued run per tag. GitHub keeps a single pending run per
  concurrency group, so a third run cancels the second; start re-runs one at a time.
- Linux native libraries: build in an old-glibc image (cross's CentOS 7 → glibc
  2.17) and check every `.so` against its floor. Windows MSVC: link the C runtime
  statically so no VC++ redistributable is needed. macOS: install name
  `@rpath/<file>`.

## Credentials and environments

- One GitHub environment per registry (`crates-io`, `pypi`, `npm`, `hex`,
  `pub-dev`), created on first use. Protection: deployment tags `v*` only,
  optionally required reviewers. Secrets live in the environment, not the repo:
  `gh secret set HEX_API_KEY --repo <owner>/<repo> --env hex`.
- Prefer trusted publishing (OIDC, job needs `permissions: id-token: write`),
  then delete the long-lived token:
  - PyPI: trusted publisher (owner, repo, workflow `release.yml`, environment). No secret.
  - npm: trusted publisher on the package, bound to the workflow file name and
    environment (renaming `release.yml` breaks publishing); needs npm CLI >=
    11.5.1, Node >= 22.14 and a GitHub-hosted runner (self-hosted unsupported);
    provenance is added automatically. Each publisher has "allowed actions":
    `npm dist-tag` over OIDC needs npm >= 11.21.0 and the "Allow npm dist-tag"
    toggle (off by default); `npm deprecate` still needs a token or a human. Granular tokens expire, another reason to switch.
  - crates.io: trusted publishing per crate, `rust-lang/crates-io-auth-action@v1`
    gives `cargo publish` a short-lived token.
  - pub.dev: Admin → Automated publishing, tag pattern `v{{version}}`, require
    the environment.
  - hex: no OIDC; `mix hex.user key generate --key-name <repo>-ci --permission api:write`.
- A registry that is not set up yet should fail only its own job.

## Release integrity

- Protect tags with a ruleset (target `v*`, restrict creation, update,
  deletion): a re-run uses the tag's workflow, and a moved tag would publish
  other code under an existing version.
- GitHub immutable releases lock assets once a release is published. They work
  only if the release is created as a **draft**, every asset is uploaded, and
  the release is published last. If assets are uploaded by later jobs to an
  already-published release, keep immutability off and rely on the tag ruleset
  plus never-replace uploads. New pipelines: prefer draft → upload → publish
  and turn immutability on. Anything that must change later (appcasts, update
  feeds) lives outside the release.
- Ship a `SHA256SUMS` file. Add build provenance with `actions/attest`
  (successor of `attest-build-provenance`); verify with `gh attestation verify`.
  Free plans: public repos only.

## Release tooling

The hand-rolled plan → build → publish workflow is the low-maintenance choice
for a solo maintainer. Consider instead only for a fresh repo: release-please
(`prerelease: true`, `prerelease-type: beta`) when writing changelogs is the
chore; cargo-dist for Rust CLIs needing installers; release-plz for Rust
workspaces. Never run one next to an existing pipeline.
