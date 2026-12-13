# Development and Packaging Guide

[简体中文](development.md) · [User README](../README.en.md) · [Glossary](../GLOSSARY.en.md)

This guide is for source users and maintainers. Architectural trade-offs live in [ADRs](adr/).

## Running from source

Requires `uv` and Python 3.11:

```sh
uv sync --locked
uv run --locked playwright install chromium
uv run --locked python main.py
```

Source and packaged runs both default to `~/.wechat-channels-downloader/`. Pass `--data-dir <path>` to isolate development or test data (no parallel environment variable; beside-the-binary `data/` is no longer recognized). Supported flags: `-h`/`--help`, `-v`/`--version`, `--paths`, `--data-dir <path>`, `--smoke-test`, `--terminal-smoke-test`. For verbose troubleshooting logs, set `WCD_LOG_LEVEL=debug`.

The app uses Playwright-managed Chromium rather than system Chrome. On Linux CI, Chromium system libraries are installed via `uv run --locked playwright install --with-deps --no-shell chromium`.

## Checks and manual acceptance

```sh
uv run --locked mypy
uv run --locked python -m unittest discover -s tests -v
uv run --locked python main.py --smoke-test
```

Automated checks use real Chromium, temporary directories, and mock servers without reading real sign-in state. They cover TUI workflows, config v1→v2 in-place upgrades, per-directory single-instance locking, read-only queries, packaged smoke checks, and offline install/upgrade checks. Linux/macOS also verify real PTY exit restoration via `scripts/check_terminal.py`. Manual acceptance on desktop platforms still covers QR sign-in, session reuse, real downloads, and offline HTML playback.

## Packaging

```sh
uv run --locked python scripts/build.py
uv run --locked python scripts/check_install.py
```

Build natively on each target OS. The build script stages artifacts, runs offline checks (including `-v`/`--version`/`--paths`/`--smoke-test`), creates the flat archive (without `data/`) and `SHA256SUMS.txt`, and replaces `dist/` atomically on success. **Rebuilding clears previous `dist/` contents**—back up any files you stored inside `dist/` beforehand. `scripts/check_install.py` verifies the archive omits `data/` and tests offline install, upgrade, `--version`/`-v`, and `--paths` inside temporary home directories.

Linux `.desktop` icon refresh runs on normal Linux startup whenever a regular non-symlink `wechat-channels-downloader.desktop` exists beside the program (non-blocking if read-only; skipped for read-only queries). `install.sh` removes `.desktop` for installed copies.

## UI, icons, and poster

The TUI uses a purple flat light/dark palette (`#F7F6FC`/`#6D28D9` light, `#14121E`/`#8B5CF6` dark) persisted in `<data>/config.json` (`ui.appearance`). Icon assets live in `downloader/assets/` (`logo.png`, `logo-dark.png`, `logo.ico`, `logo.icns`) and render via Sixel/Kitty when supported, automatically collapsing when height < 32 rows while displaying a QR code.

To regenerate the 1800×2400 social poster (`docs/images/poster.png`) from local screenshots and icon assets:

```sh
uv run --locked python scripts/draw_poster.py
```

Pass `--font /path/to/Chinese-font.ttf` on non-Windows hosts.

## Data and privacy

**Data Directory** defaults to `~/.wechat-channels-downloader/` and is overridden only via `--data-dir <path>` (symlinks and Windows reparse points fail closed without falling back). It holds `config.json` (`version: 2`, auto-upgrading valid `version: 1` in place without backups), `session.json`, `app.lock` (OS-level per-directory instance lock), `logs/app.log` (1 MiB runtime rotation to `.prev`, strictly allowlisted fields), and default `downloads/` (relative `download.dir` resolves from the active Data Directory). On macOS/Linux, app-owned data/log directories use `0o700` and sensitive files use `0o600`, tightening overly broad existing sensitive files on normal startup without following symlinks or touching `downloads/`. On Windows, a non-blocking permission reminder is emitted if `--data-dir` points outside the user's home directory. See [upgrade guide](upgrade.en.md) for legacy data migration. Never commit or share sign-in state, QR images, or raw JSON archives.

## CI and releases

- [CI](https://github.com/muzijin701/wechat-channels-downloader/actions/workflows/ci.yml) runs type-checking, unit tests, packaging, and offline install/upgrade checks on pinned runners (`windows-2022`, `ubuntu-24.04`, `macos-15`, `macos-15-intel`) with all third-party Actions pinned to 40-char commit SHAs.
- [Release](https://github.com/muzijin701/wechat-channels-downloader/actions/workflows/release.yml) runs on `v*` tags or manual dispatch: validates version parity and `CHANGELOG` extraction, builds and verifies all four platforms, checks `SHA256SUMS.txt`, generates provenance attestations, extracts bilingual release notes from `CHANGELOG.md` and `CHANGELOG.en.md`, and publishes the [Release](https://github.com/muzijin701/wechat-channels-downloader/releases). Update Scoop and Homebrew only after public assets are verified.
