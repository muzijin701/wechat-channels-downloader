# Changelog

[简体中文](CHANGELOG.md)

## [Unreleased]

### Engineering, Licensing & Docs

- Added root `LICENSE` reflecting the MIT + Commons Clause v1.0 terms and standardized bilingual `THIRD-PARTY-NOTICES.md` / `THIRD-PARTY-NOTICES.en.md`.
- Renamed the CI workflow to `ci.yml` with `concurrency` protection and updated `release.yml` to extract bilingual release notes automatically from `CHANGELOG.md` and `CHANGELOG.en.md`.
- Renamed screenshots and poster images to English `kebab-case` with relative README paths; added `.gitattributes`, a redaction-aware bug report template, and bilingual core docs.

## v0.2.1 (2026-12-03)

### Breaking Changes

- **Unified installed-mode data directory**: Starting with `v0.2.1`, Scoop, Homebrew, and one-line script installs store user data under `~/.wechat-channels-downloader/` instead of legacy `persist/` or `var/` directories. **Upgrade steps**: Back up your previous data directory and follow the [upgrade guide](docs/upgrade.en.md) to migrate `session.json` and downloaded files.

### Added & Fixed

- Added the `wcd` short command alias along with Scoop, Homebrew, and one-line install script support.
- Enforced strict portable `data/` validation and fixed redirected stdout/UTF-8 console encoding in Windows builds.

## v0.2.0 (2026-11-26)

- Introduced the purple flat light/dark theme and personal tabby logo with automatic system appearance detection.
- Migrated macOS GitHub Actions builds to `macos-15` and expanded four-platform packaging checks.

## v0.1.0 (2026-10-23)

- Initial public release: download WeChat Channels videos and image posts via Yuanbao QR sign-in with an offline HTML viewer.
