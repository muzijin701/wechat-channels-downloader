# GitHub Actions Four-Platform Automated Release Pipeline

[简体中文](0005-github-actions-release-pipeline.md)

Status: accepted

Adds `.github/workflows/release.yml` triggered by `v*` tags and `workflow_dispatch` (while keeping the CI workflow for regular push/PR verification and adding Windows coverage), implementing a three-stage fully automated release pipeline: an upfront `guard` job validates tag format, version parity with `pyproject.toml`, and that no published Release already exists for the tag (never overwriting a published release); a native build matrix across `windows-2022`, `ubuntu-24.04`, `macos-15`, and `macos-15-intel` runs type-checking, the full unit test suite, offline packaging, and artifact verification (including real PTY exit restoration on Linux/macOS); and the `publish` job collects all four platform artifacts, computes a unified `SHA256SUMS.txt`, generates build provenance attestations via `actions/attest-build-provenance`, and publishes a public GitHub Release directly (with GitHub-generated release notes). Distribution archives standardize on a flat layout and versioned filenames `wechat-channels-downloader-<version>-<os>-<arch>.(zip|tar.gz)` (`windows`/`linux`/`macos` and `x86_64`/`arm64`), and Releases attach only the platform archives plus `SHA256SUMS.txt` without duplicating `install.ps1`/`install.sh`.

## Considered Options

- **Build Linux/macOS test packages in CI while packaging Windows locally and publishing Releases manually**: Abandoned; manually syncing versions, checksums, and multi-platform uploads is error-prone and lacks build provenance attestations.
- **Create a Draft Release in CI and publish manually after confirmation**: Rejected; adds a manual step and conflicts with the public verification chain used by sibling projects such as `wx-mini-video`. Strong checks are moved upfront into `guard` and four-platform native verification, followed by direct automatic publication.
- **Keep unversioned archive names (`wechat-channels-downloader-windows-x64.zip`) or a top-level wrapper directory**: Rejected; versioned filenames with standardized `macos`/`x86_64` naming align with sibling projects, prevent accidental local download overwrites, and aid troubleshooting traceability; flat archives unify the archive structure across all four projects.
- **Maintain `CHANGELOG.md` and validate sections in `guard`**: Rejected; all four projects standardize on omitting `CHANGELOG.md` and using GitHub-generated release notes to reduce maintenance overhead.

## Consequences

- `publish` is the only job granted `contents: write`, `id-token: write`, and `attestations: write` permissions; build jobs retain minimal read-only permissions.
- `install.ps1` and `install.sh` are updated to match versioned archives by platform-suffix regex, enforce `SHA256SUMS.txt` verification, remove the bundled empty `data/` folder, and add install-directory marker checks and failure rollback; external Scoop and Homebrew manifests are updated against `SHA256SUMS.txt` after the public release.
- All four projects (`wechat-channels-downloader`, `matlab-shell`, `seu-lecture-reserve-http`, `wx-mini-video`) share the same tag-driven direct release, flat versioned archive, and upfront `guard` conventions.
