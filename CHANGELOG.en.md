# Changelog

[简体中文](CHANGELOG.md)

## [0.3.0] - 2026-12-13

### Breaking Changes

- **Removed Portable Mode in favor of a single user Data Directory**: Starting with `v0.3.0`, standalone archives, one-line installers, Scoop, Homebrew, and source runs all store data in `~/.wechat-channels-downloader/` by default. Release archives no longer include an empty `data/` folder, and manually creating `data/` beside the program has no effect. **Migration steps**: Users already storing data in `~/.wechat-channels-downloader/` do not need to move files. If you previously used a portable `data/` folder beside the program, quit the app, back up your old folder (and `~/.wechat-channels-downloader/` if it already has data), copy the `session.json`, `config.json`, and downloaded folders you want to keep into `~/.wechat-channels-downloader/` following the [upgrade guide](docs/upgrade.en.md), and remove the old program folder only after verifying the new release works.
- **Upgraded config schema to `version: 2`**: `config.json` now uses an independent integer schema version `2` (decoupled from app release versions). On normal startup, valid legacy `version: 1` configs are validated and atomically upgraded in place to `version: 2` with no backup file; unknown newer versions (`> 2`) or malformed files fail closed without modifying the original file.

### Added & Improved

- Added `--data-dir <path>` override (combinable with normal startup or `--paths`; relative paths resolve from the invoking working directory and are preserved across Windows Terminal handoff; symlinks and Windows reparse points fail closed without falling back).
- Added zero-side-effect read-only flags `-v`/`--version`, `-h`/`--help`, and `--paths` (no directory/config/log/lock creation, config upgrades, or permission changes; `--paths` still prints all known paths and explains why the Download Directory cannot be determined when `config.json` is malformed or unreadable).
- Added an OS-level per-Data-Directory single-instance lock (`app.lock`) so duplicate launches against the same Data Directory exit cleanly while different `--data-dir` instances run independently.
- Hardened macOS/Linux permissions (`0700` for data/log directories, `0600` for sensitive files) and tightened overly broad existing sensitive files on normal startup without following symlinks or touching `downloads/`; added a non-blocking permission reminder on Windows when `--data-dir` is outside the user's home directory.
- Preserved non-blocking Linux `.desktop` icon refresh on normal startup whenever a regular non-symlink `.desktop` file sits beside the program; improved unavailable download-folder notices to show the exact path and allow retry without restarting.
- Updated `install.ps1` on Windows ARM64 to prefer native `windows-arm64.zip` and fall back with a notice to `windows-x86_64.zip` when x64 emulation is available; removed empty `data/` handling from packaging and installers.
- Engineering & release updates: added root MIT + Commons Clause v1.0 `LICENSE` and bilingual `THIRD-PARTY-NOTICES`, pinned all third-party GitHub Actions to 40-char commit SHAs on pinned runners, and enabled bilingual release notes extraction from `CHANGELOG.md` / `CHANGELOG.en.md`.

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
